"""군집 28 노선 후보를 군집 27과 같은 점수 체계로 계산한다.

군집 28 안쪽에는 표준노드링크 도로가 없어(건물–도로 중앙값 약 280 m) 주변 도로를 지나게 한다.
후보 : 허브 → 통과 지점(1–3곳, 순서와 방향별) → 허브
통과 지점 : 군집 건물을 300 m 안에 가장 많이 넣는 도로 점을 탐욕법으로 고른다. 교차점이 아닌 도로 점만 쓴다.
점수 식, 기준값, 통과 조건, 가중치 검정은 cluster27_route_search.py와 같다. 인접한 내부순환도로 등 도시고속도로는 경로에서 뺀다.

사용 : cluster28_route_search.py [--save]
  --save : p2/tools/_work/cluster28_route.pkl, cluster28_stops.pkl에 저장한다.
"""
import argparse
import itertools
import pickle

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

import cluster27_route_search as rs
import cluster27_stops as stops

NO = 28
MAX_VIA = 3
SEARCH_M = 500                # 건물에서 이 거리 안의 도로 점만 통과 지점 후보로 본다
RESULT = rs.RESULT.with_name("cluster28_route.pkl")
STOPS_RESULT = rs.RESULT.with_name("cluster28_stops.pkl")


def pick_vias(ctx, homes):
    """건물을 많이 덮는 위치를 고르고, 위치마다 방향별 도로 점을 둔다."""
    xy, forward, names = ctx.xy, ctx.forward, ctx.names
    tree = cKDTree(xy)
    near = np.unique(np.concatenate([np.array(n, dtype=int) for n in tree.query_ball_point(homes, SEARCH_M)]))
    plain = near[(forward.indptr[near + 1] - forward.indptr[near]) == 1]
    cover = np.hypot(xy[plain][:, None, 0] - homes[:, 0], xy[plain][:, None, 1] - homes[:, 1]) <= rs.STOP_REACH
    reachable = int(cover.any(axis=0).sum())
    print(f"\n[통과 지점] 건물 {rs.STOP_REACH} m 안에 든 도로 점으로 덮을 수 있는 건물 {reachable}개 / {len(homes)}개")
    left = np.ones(len(homes), bool)
    spots = []
    while left.any() and len(spots) < MAX_VIA:
        gain = (cover & left).sum(axis=1)
        if gain.max() == 0:
            break
        best = int(np.argmax(gain))
        spots.append(best)
        print(f"  위치 {len(spots)} : 도로 {names[plain[best]]}, 새로 덮는 건물 {int(gain[best])}개")
        left &= ~cover[best]
    print(f"  {len(spots)}곳으로 덮는 건물 {int((~left).sum())}개 / {len(homes)}개")

    def heading(n):
        d = xy[forward.indices[forward.indptr[n]]] - xy[n]
        return d / max(np.hypot(*d), .01)

    groups = []
    for s in spots:
        n = int(plain[s])
        group = [n]
        around = np.array(tree.query_ball_point(xy[n], rs.base.START_M), dtype=int)
        for m in around[np.argsort(np.hypot(*(xy[around] - xy[n]).T))]:
            m = int(m)
            if forward.indptr[m + 1] - forward.indptr[m] == 1 and names[m] == names[n] and np.dot(heading(m), heading(n)) <= rs.VIA_COS:
                group.append(m)
                break
        groups.append(group)
    return groups, reachable


def candidates(ctx, groups):
    forward, xy, hubs, limit = ctx.forward, ctx.xy, ctx.passed, ctx.limit
    tree = cKDTree(xy)
    near = {h: np.array(n, dtype=int) for h, n in zip(hubs.index, tree.query_ball_point(hubs[["x", "y"]].to_numpy(), rs.base.ACCESS_M))}
    rev = forward.T.tocsr()
    nodes = sorted({v for g in groups for v in g})
    go, back = {}, {}
    for v in nodes:
        go[v] = dijkstra(forward, indices=v, return_predecessors=True)
        back[v] = dijkstra(rev, indices=v, return_predecessors=True)
    seqs = []
    for k in range(1, len(groups) + 1):
        for order in itertools.permutations(range(len(groups)), k):
            seqs += list(itertools.product(*[groups[i] for i in order]))
    print(f"통과 순서 {len(seqs)}가지, 허브 {len(hubs)}곳")
    out = []
    for h, seq in itertools.product(hubs.index, seqs):
        n = near[h]
        if not len(n):
            continue
        first, last = seq[0], seq[-1]
        middle = sum(go[a][0][b] for a, b in zip(seq[:-1], seq[1:]))
        node = int(n[np.argmin(back[first][0][n] + go[last][0][n])])
        total = back[first][0][node] + middle + go[last][0][node]
        if not np.isfinite(total) or total > limit:
            continue
        walk = rs.walk_back(back[first][1], node, first)
        for a, b in zip(seq[:-1], seq[1:]):
            walk += rs.walk_back(go[a][1], b, a)[::-1][1:]
        walk += rs.walk_back(go[last][1], node, last)[::-1][1:]
        out.append({"모양": "왕복", "허브": (h,), "경로": walk, "허브왕복": None})
    return out


def score_and_judge(ctx, raw):
    """후보 길이를 재고, 같은 점수와 검정을 적용한다."""
    coo = ctx.forward.tocoo()
    ctx.weights = dict(zip(zip(coo.row.tolist(), coo.col.tolist()), coo.data.tolist()))
    for c in raw:
        c["길이"] = rs.road_length(ctx.xy, np.array(c["경로"]), ctx.weights)
    passing = [c for c in raw if c["길이"] <= ctx.limit]
    ctx.cands = rs.dedupe(passing, ctx.xy)
    ctx.n_raw, ctx.n_line_raw, ctx.n_passing = len(raw), 0, len(passing)
    print(f"경로 {len(raw)}개 → 길이 한도 안 {len(passing)}개 → 같은 경로를 뺀 후보 {len(ctx.cands)}개")
    if not ctx.cands:
        raise SystemExit("길이 한도 안의 후보가 없다")
    ctx.scorer = rs.Scorer(dict(oa=ctx.oa, center=ctx.center, homes=ctx.homes, routes=ctx.routes, z=ctx.z, tr=ctx.tr, dem_crs=ctx.dem_crs, xy=ctx.xy, via=ctx.via, spacing=ctx.spacing,
                                tree=ctx.tree, area=ctx.area, people=ctx.people, slope_fn=ctx.slope_fn, model=ctx.model, smear=ctx.smear, jongno=ctx.jongno, passed=ctx.passed,
                                route=ctx.route, use_model=ctx.use_model, ref_pop=ctx.ref_pop))
    print(f"군집 건물의 지금 보행 시간(가장 가까운 정류장, 직선 거리) : 평균 {ctx.scorer.t_before.mean():.1f}분, 최대 {ctx.scorer.t_before.max():.1f}분")
    for c in ctx.cands:
        ctx.scorer.fill(c)
    ctx.table = ctx.scorer.table(ctx.cands)
    rs.judge(ctx)
    rs.occupancy(ctx)
    ctx.turn, ctx.turn_ok, ctx.turn_rate = [], pd.DataFrame(), pd.Series(dtype=float)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args()
    ctx = rs.prepare(NO)
    rs.demand(ctx)
    ctx.center = ctx.homes.mean(axis=0)
    ctx.limit = float(np.percentile(ctx.route["전체"], 90))
    ctx.spacing = ctx.route.attrs["간격 중앙값"]
    groups, reachable = pick_vias(ctx, ctx.homes)
    ctx.via = [g[0] for g in groups]
    print(f"\n=== 3-2. 노선 후보 ===\n정류장 간격 {ctx.spacing:,.0f} m, 전체 길이 한도 {ctx.limit:,.0f} m, 허브 후보 {len(ctx.passed)}곳")
    raw = candidates(ctx, groups)
    ctx.routes, ctx.route_stops = rs.maeul_paths(ctx.oa, ctx.xy, ctx.undirected, ctx.center)
    score_and_judge(ctx, raw)
    res = rs.result_of(ctx)
    res["reachable"] = reachable
    st = stops.run(res, keys=("본 순위",))
    if args.save:
        for path, value in ((RESULT, res), (STOPS_RESULT, st)):
            with open(path, "wb") as f:
                pickle.dump(value, f)
        print("\n[저장]", RESULT, STOPS_RESULT)


if __name__ == "__main__":
    main()
