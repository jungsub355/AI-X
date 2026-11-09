"""0단계 : 옛 후보와 옛 점수를 도구 그대로 재현해 _cache에 둔다. 리포 파일은 읽기만 한다."""
import pickle
import time

import geopandas as gpd
import numpy as np

import common
from common import CACHE, WORK, base, c28, ex, load_ctx, rs

t0 = time.time()
FN = CACHE / "old_results.pkl"
out = {}

for no in (27, 28):
    ctx = load_ctx(no)
    if no == 27:
        rs.search(ctx)
        rs.judge(ctx)
        rs.sensitivity(ctx)
        turn, turn_ok = ctx.turn, ctx.turn_ok
    else:
        groups, reachable = c28.pick_vias(ctx, ctx.homes)
        ctx.via = [g[0] for g in groups]
        raw = c28.candidates(ctx, groups)
        ctx.routes, ctx.route_stops = rs.maeul_paths(ctx.oa, ctx.xy, ctx.undirected, ctx.center)
        c28.score_and_judge(ctx, raw)
        turn, turn_ok = [], None
    save = dict(cands=ctx.cands, table=ctx.table, ok=ctx.ok, turn=turn, turn_ok=turn_ok, via=ctx.via, routes=ctx.routes, route_stops=ctx.route_stops,
                t_before=ctx.scorer.t_before, z_home=ctx.scorer.z_home, groups=(groups if no == 28 else None))
    out[no] = save
    print(f"\n[군집 {no}] 옛 후보 {len(ctx.cands)}개, 통과 {len(ctx.ok)}개, 1위 {ctx.ok.iloc[0]['허브이름']} {ctx.ok.iloc[0]['길이']:,.0f} m S {ctx.ok.iloc[0]['S']:.2f} [{time.time() - t0:.0f}s]")
    saved = pickle.load(open(WORK / f"cluster{no}_route.pkl", "rb"))
    print(f"  저장본 1위 {saved['ok'].iloc[0]['허브이름']} {saved['ok'].iloc[0]['길이']:,.0f} m S {saved['ok'].iloc[0]['S']:.2f} | 재현 일치 : {abs(saved['ok'].iloc[0]['S'] - ctx.ok.iloc[0]['S']) < 1e-6}")

with open(FN, "wb") as f:
    pickle.dump(out, f, protocol=pickle.HIGHEST_PROTOCOL)

ctx = load_ctx(27)
gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
seoul = gu.union_all()
stations = base.read_stations(seoul)
hub2, members = base.make_hubs(ctx.oa, stations, base.read_turns(ctx.oa))
print("허브 표 일치 :", hub2.index.equals(ctx.hub.index), len(hub2))
with open(CACHE / "members.pkl", "wb") as f:
    pickle.dump(dict(members=members, stations=stations), f)
print(f"완료 {time.time() - t0:.0f}s")
