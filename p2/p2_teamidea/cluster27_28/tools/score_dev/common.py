"""score_dev 공통 : 입력 읽기와 캐시. 캐시는 p2/tools/_work/cluster2728_score_cache에만 쓴다."""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parents[1]
WORK = TOOLS.parents[2] / "tools" / "_work"
RAW = TOOLS.parents[2] / "rawfiles"
CACHE = WORK / "cluster2728_score_cache"
CACHE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(TOOLS))
import cluster27_baseline_hubs as base  # noqa: E402
import cluster27_route_search as rs  # noqa: E402
import cluster27_stops as stops  # noqa: E402
import cluster28_route_search as c28  # noqa: E402
import extract_cluster27_28 as ex  # noqa: E402

pd.set_option("display.width", 250, "display.max_columns", 50, "display.max_rows", 300)


def load_ctx(no):
    """rs.prepare + rs.demand. 캐시가 있으면 읽는다."""
    f = CACHE / f"ctx{no}.pkl"
    if f.exists():
        with open(f, "rb") as h:
            ctx = pickle.load(h)
    else:
        ctx = rs.prepare(no)
        rs.demand(ctx)
        fn = ctx.slope_fn
        del ctx.slope_fn
        with open(f, "wb") as h:
            pickle.dump(ctx, h, protocol=pickle.HIGHEST_PROTOCOL)
        ctx.slope_fn = fn
    if not hasattr(ctx, "slope_fn"):
        z, slopes, tr, dem_crs = ex.read_dem()
        ctx.slope_fn = lambda p: ex.sample(p, slopes["gradient"], tr, dem_crs)
    ctx.center = ctx.homes.mean(axis=0)
    ctx.limit = float(np.percentile(ctx.route["전체"], 90))
    ctx.spacing = ctx.route.attrs["간격 중앙값"]
    coo = ctx.forward.tocoo()
    ctx.weights = dict(zip(zip(coo.row.tolist(), coo.col.tolist()), coo.data.tolist()))
    return ctx


def stop_table(oa):
    """2022-04-01 시내·마을·심야 정류장(관광 제외). 노선별 정류장 명단과 같은 기준이다."""
    regular = oa[oa["유형"].isin(["시내", "마을", "심야"])]
    t = regular.groupby("NODE_ID").agg(NODE_NM=("NODE_NM", "first"), x=("x", "first"), y=("y", "first"), 노선=("ROUTE_ID", "nunique"),
                                       시내=("유형", lambda v: int((v == "시내").sum())),
                                       마을=("ROUTE_NM", lambda v: " ".join(sorted({n for n in v if base.route_type(n) == "마을"})))).reset_index()
    return t


def road_from_cluster(ctx):
    """허브 표의 도로 거리 : base.score와 같은 방법(가는 길과 오는 길의 평균)."""
    tree = cKDTree(ctx.xy)
    _, start = tree.query(ctx.center)
    starts = tree.query_ball_point(ctx.xy[start], base.START_M)
    go = dijkstra(ctx.forward, indices=starts, min_only=True)
    back = dijkstra(ctx.forward.T.tocsr(), indices=starts, min_only=True)
    return go, back, tree
