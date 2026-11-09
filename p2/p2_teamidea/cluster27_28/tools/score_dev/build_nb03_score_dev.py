"""p2_teamidea/03_군집27_28_점수식디벨롭.ipynb를 만든다. 시험을 통과한 코드를 같은 폴더의 파일에서 그대로 가져온다.

사용 (p2 가상환경)
  build_nb03_score_dev.py --test : 코드 셀을 순서대로 실행만 한다. 파일을 만들지 않는다.
  build_nb03_score_dev.py        : 커널로 처음부터 실행해 출력까지 저장한다. 오류가 나면 저장하지 않는다.
"""
import ast
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE
spec = importlib.util.spec_from_file_location("b02", HERE / "build_nb02_time_score.py")
b02 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b02)


def pick(fname, *names, drop=()):
    text = (SRC / fname).read_text(encoding="utf-8")
    lines = text.splitlines()
    tree = ast.parse(text)
    out = []
    for name in names:
        node = next(n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name)
        start = (node.decorator_list[0].lineno if node.decorator_list else node.lineno) - 1
        remove = set()
        if isinstance(node, ast.ClassDef):
            for m in node.body:
                if isinstance(m, ast.FunctionDef) and m.name in drop:
                    remove.update(range(m.lineno - 1, m.end_lineno))
        out.append("\n".join(l for i, l in enumerate(lines[start:node.end_lineno], start) if i not in remove))
    return "\n\n\n".join(out)


def rep(s, *pairs):
    for old, new in pairs:
        assert old in s, old
        s = s.replace(old, new)
    return s


M, C = "markdown", "code"
design = rep(pick("stopplan.py", "P", "densify", "Design", drop=("setup_now", "time_items")),
             ("    # ---------- 시간(시간 기준 노트북과 같은 가정) ----------\n", ""))
hubs_lines = rep(pick("common.py", "stop_table", "road_from_cluster") + "\n\n\n" + pick("run_all.py", "hub_table", "maeul_near") + "\n\n\n" + pick("hub_split.py", "line_data", "Now"),
                 ("common.road_from_cluster", "road_from_cluster"),
                 ('    f = CACHE / f"lines{ctx.no}.pkl"\n    if f.exists():\n        with open(f, "rb") as h:\n            return pickle.load(h)\n', ""),
                 ('    with open(f, "wb") as h:\n        pickle.dump(out, h, protocol=pickle.HIGHEST_PROTOCOL)\n', ""))
cands = rep(pick("run_all.py", "edge_mask", "generate", "finalize") + "\n\n\n" + pick("hub_split.py", "pick_core", "core_candidates"),
            ("common.road_from_cluster", "road_from_cluster"))
evals = rep(pick("hub_split.py", "evaluate", "compute", "line", "not_dominated", "report"),
            ("ra.OCC_CENTER", "OCC_CENTER"), ("ra.OCC_HUB", "OCC_HUB"),
            ("(보행 가중 {aw}, 대기 가중 {aq})", "(참고 시간의 보행 가중 {aw}, 대기 가중 {aq})"),
            ("지금 시간 건물 평균 :", "참고 : 지금 허브까지 시간 건물 평균 :"))
measure = rep(pick("hub_split.py", "measure"), ('RAW / "tpss', 'base.RAW / "tpss'))

CELLS = [
    (M, """# 군집 27·28 점수식 디벨롭 : 대규모·소규모 허브 분리

`01_군집27_노선설계.ipynb`의 노선 점수를 고친 판이다. 데이터 기준은 2022년 4월이다.

- 군집 근처에서 주민의 **걷는 시간을 얼마나 줄이는가**를 효과로 삼는다.
- 허브 크기는 점수에 넣지 않고, 대규모 허브와 소규모 허브를 **따로** 순위 낸다.
- `02_군집27_28_시간기준점수.ipynb`의 허브까지 시간은 참고 값으로만 적는다."""),
    (M, """## 고정한 규칙

**허브**
- 대규모 : 지하철역이거나 시내 노선 16개 이상. 소규모 : 역이 아니고 16개 미만이며, 묶음 안 한 정류장에 시내 노선 7개 이상. 두 기준값은 2022 마을버스가 실제로 잇는 허브의 중앙값이다.
- 군집에서 도로 거리 6,391 m(2022 마을버스 편도 90% 값) 안의 허브만 쓴다.
- 허브 크기는 허브 자격을 가를 때만 쓰고 노선 점수에는 넣지 않는다. 지하철역 허브가 아니어도 되고, 계산은 허브 도착에서 끝난다. 내린 뒤 지하철을 타든 시내버스를 타든 같게 본다(시행규칙 제8조 제7항 : 마을과 가장 가까운 철도역 또는 노선버스 정류소를 잇는 사업).

**정류장**
- 노선 위 기존 정류장(경로 40 m 안, 진행 방향 오른쪽)은 모두 경유한다. 시내버스와 겹치는 구간은 방향별 4곳까지다(서울시 조례 제10조 제4항). 군집 건물을 덮는 정류장을 우선하고 나머지는 고르게 둔다.
- 신규는 건물을 덮는 데 필요한 곳과, 기존 정류장 300 m 밖이면서 새로 덮는 주거 인구가 100명 이상인 곳만 둔다.

**노선** : 군집 28은 군집 건물을 많이 덮는 도로 지점을 먼저 고르고, 앞에서부터 그 지점을 지나는 노선을 허브마다 만든다. 군집 27은 북악산로 1곳이 건물 9개를 모두 덮는다.

**점수** : `S2 = 100 x (2 x 효과 + (1 - 운영 부담)) / 3`, 비교용 `S1 = 100 x (효과 + (1 - 운영 부담)) / 2`
- 효과 = 건물별 걷는 시간(경사 반영) 감소율의 평균. 지금 값은 가장 가까운 기존 정류장까지다.
- 운영 부담 = (운행 부담 + 군집 구간 겹침 + 신규 정류장 부담) / 3. 운행 부담은 필요 차량의 백분위, 신규 정류장 부담은 신규 수 ÷ 28(2022 마을버스 정류장 수 중앙값, 1 상한)이다.
- 필요 차량 = 왕복 운행시간 x 7/6 ÷ 배차. 모든 후보의 배차를 같게 두므로 길이는 여기에만 들어간다. 7/6은 조례 제10조 제7항(1회 운행 2시간 미만이면 운행시간 1시간당 10분 이상 휴식)이다.
- 효과 2배는 기존 식의 편익 2칸(효과, 연결) : 비용 1칸을 유지한 것이고 자료에서 나온 값이 아니다. 그래서 S1과 함께 적는다.

**기준값** : 2022년 4월 평일 운행 횟수(OA-21220)로 잰 종로구 마을버스 실측값. 속도는 노선마다 첫 정류장 쪽과 끝 정류장의 누적 통과 횟수 차이(달리는 차량)로 역산한 추정치다. 배차 상한 25분(조례 제10조 제5항).

**통과 조건** : 길이 한도 12,781 m(2022 마을버스 전체 길이 90% 값), 점유(2022 마을버스가 군집 중심 500 m 안과 후보 허브 150 m 안을 모두 지나면 탈락).

**판정** : 허브 종류별로 S2 1위를 낸다. 모든 항목(효과, 차량, 신규, 겹침, 포함)에서 뒤지는 후보를 세고, 효과 비중과 속도(실측 최소·최대)에서 1위가 뒤집히는지 적는다.

**포함률** : 군집 건물 중 새 노선 정류장에서 300 m 안에 드는 건물의 비율. 군집 28은 조건 없음을 본 순위로 두고, 포함 46%(인왕산로를 덮음)와 53%(자하문로까지 덮음, 최대) 조건을 나란히 적는다.

**참고 값** : 허브까지 시간은 2022년 실제 노선 경로와 운행 횟수로 내고 점수에는 넣지 않는다. 보행 1.507, 대기 1.749 가중은 서울 내부 통행 조사 논문(손상훈·최기주·유정훈 2007) 값이다.

**결과를 본 뒤 바꾼 것**
1. 허브 끝을 실제 허브 정류장에 연결했다. 광화문처럼 정류장이 많은 허브에도 신규가 생기는 결함이 있었다.
2. 왕복·회차 방향 나누기를 두 번 고치고, 같은 자리의 신규 정류장을 합쳤다. 회차 가정 1위가 바뀔 수 있는 결함이었다.
3. 효과를 (포함·수요·보행 감소의 평균) → 허브까지 시간 감소율 → 걷는 시간 감소율로 바꿨다. 앞의 둘은 후보 차이가 없거나, 효과가 거의 0이 되었다.
4. 허브 크기를 쓰던 연결 축을 뺐다. 점수 차이의 57–84%를 차지해 큰 허브가 이겼다.
5. 대규모와 소규모 허브를 나누고, 기존 정류장을 모두 경유하도록 정류장 규칙을 고쳤다(앞선 규칙은 기존 정류장까지 줄였다)."""),
    (C, """import contextlib
import io
import itertools
import re
import sys
import time
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path.cwd() / "cluster27_28" / "tools"))
import cluster27_baseline_hubs as base
import cluster27_route_search as rs
import cluster28_route_search as c28
import extract_cluster27_28 as ex

CAP, MAX_CORE, OVER_M = 4, 6, 30.0
SMALL_SINGLE = 7
OCC_CENTER, OCC_HUB = 500.0, 150.0
AW, AQ = 1.507, 1.749


def say(*a):
    print(*a, flush=True)"""),
    (M, """## 1. 입력

리포 도구로 2022-04-01 노선·정류장, 건물 인구, DEM, 표준노드링크를 읽고 `01` 노트북과 같은 후보를 다시 만든다. 도구의 긴 출력은 숨긴다."""),
    (C, """def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def load_cluster(no):
    ctx = quiet(rs.prepare, no)
    quiet(rs.demand, ctx)
    ctx.center = ctx.homes.mean(axis=0)
    ctx.limit = float(np.percentile(ctx.route["전체"], 90))
    ctx.spacing = ctx.route.attrs["간격 중앙값"]
    coo = ctx.forward.tocoo()
    ctx.weights = dict(zip(zip(coo.row.tolist(), coo.col.tolist()), coo.data.tolist()))
    groups = None
    if no == 27:
        quiet(rs.search, ctx)
        quiet(rs.judge, ctx)
        quiet(rs.sensitivity, ctx)
        turn, turn_ok = ctx.turn, ctx.turn_ok
    else:
        groups, _ = quiet(c28.pick_vias, ctx, ctx.homes)
        ctx.via = [g[0] for g in groups]
        raw = quiet(c28.candidates, ctx, groups)
        ctx.routes, ctx.route_stops = quiet(rs.maeul_paths, ctx.oa, ctx.xy, ctx.undirected, ctx.center)
        quiet(c28.score_and_judge, ctx, raw)
        turn, turn_ok = [], None
    old = dict(cands=ctx.cands, ok=ctx.ok, turn=turn, turn_ok=turn_ok, via=ctx.via, routes=ctx.routes, route_stops=ctx.route_stops, t_before=ctx.scorer.t_before, z_home=ctx.scorer.z_home, groups=groups)
    return ctx, old


t0 = time.time()
LOADED = {no: load_cluster(no) for no in (27, 28)}
gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
stations = base.read_stations(gu.union_all())
_, members = base.make_hubs(LOADED[27][0].oa, stations, base.read_turns(LOADED[27][0].oa))
MEM = dict(members=members, stations=stations)
for no, (ctx, old) in LOADED.items():
    print(f"군집 {no} : 건물 {len(ctx.homes)}개, 옛 후보 {len(old['cands'])}개, 회차 가정 {len(old['turn'])}개, 옛 식 1위 {old['ok'].iloc[0]['허브이름']} {old['ok'].iloc[0]['길이']:,.0f} m (S {old['ok'].iloc[0]['S']:.2f})")
print(f"{time.time() - t0:.0f}s")"""),
    (M, """## 2. 2022년 4월 실측 기준값

종로구 마을버스의 속도와 평일 낮(09–17시) 배차, 노선별 시간당 운행 횟수를 잰다. 달리는 차량이 1대 이상이고 속도가 5–40 km/h인 노선만 쓴다."""),
    (C, measure + """


RATES, GOOD = measure(LOADED[27][0])
Vs, H = GOOD["속도"].to_numpy(), float(GOOD["배차"].median())
print("종로구 실측 노선 :", list(GOOD.index))
print("속도(km/h) :", np.round(Vs, 2), "→ 중앙값", round(float(np.median(Vs)), 2))
print("평일 낮 배차(분) :", np.round(GOOD["배차"].to_numpy(), 1), "→ 중앙값", round(H, 2))"""),
    (M, """## 3. 정류장 설계

허브 끝 연결과 근처 정류장 경유(경로 변경)는 앞선 설계를 그대로 쓰고, 방향별 정류장 고르기만 위 규칙으로 바꾼다."""),
    (C, design),
    (C, pick("hub_split.py", "Design2")),
    (M, """## 4. 허브 표, 2022 노선 경로, 지금 허브까지 시간

허브까지 시간은 참고 값이다. 지금 시간은 건물마다 걸어서 가거나 2022년 직결 노선을 타는 쪽 중 빠른 값으로, 허브 종류별로 가장 빨리 닿는 허브를 기준으로 낸다."""),
    (C, hubs_lines),
    (M, """## 5. 효과가 큰 도로 지점과 후보

군집 건물을 많이 덮는 도로 지점을 고르고, 큰 허브·소규모 허브마다 후보를 만든다. 군집 27은 앞선 후보(왕복, 군집 앞 회차)에 소규모 허브 후보와 기존 정류장이 있는 길을 우선한 재탐색 후보를 더한다."""),
    (C, cands),
    (M, """## 6. 평가와 점수

후보마다 위 규칙으로 정류장을 다시 설계하고 항목을 잰 뒤, 허브 종류별 순위를 낸다."""),
    (C, evals),
    (C, """def run_cluster(no):
    ctx, old = LOADED[no]
    ctx.via, ctx.routes, ctx.route_stops, ctx.groups = old["via"], old["routes"], old["route_stops"], old["groups"]
    D = Design2(ctx, stop_table(ctx.oa), old["t_before"], old["z_home"])
    id2i = {n: i for i, n in enumerate(D.st["NODE_ID"])}
    D.hub_stops = {h: [id2i[n] for n in part["NODE_ID"] if n in id2i] for h, part in MEM["members"].groupby("허브")}
    print(f"\\n========== 군집 {no} : 건물 {len(ctx.homes)}개, 지금 가장 가까운 정류장까지 걷는 시간 평균 {old['t_before'].mean():.1f}분 ==========")
    big, small, _ = hub_table(ctx)
    ctx.small_index = set(small.index)
    allh = pd.concat([big, small])
    lines = line_data(ctx)
    D.si_tree = cKDTree(np.vstack([r["pts"] for r in lines.values() if r["kind"] == "시내" and len(r["pts"])]))
    now = Now(ctx, D, lines, big, small, RATES)
    routes_tree, near_routes = maeul_near(ctx, ctx.routes)
    maeul_all = cKDTree(np.vstack(list(ctx.routes.values())))
    ref = dict(길이=ctx.route["전체"].to_numpy(), m_stops=float(ctx.route["정류장"].median()))
    print("효과가 큰 도로 지점(건물을 많이 덮는 순) :")
    core = pick_core(ctx, ctx.homes)
    mask = edge_mask(ctx, D)

    def discounted(mu):
        f = ctx.forward.copy()
        f.data = f.data.copy()
        f.data[mask] *= mu
        return f

    g0, tr0 = quiet(generate, ctx, no, small, ctx.forward, ctx.limit, 3, ctx.groups)
    f1, tr1 = [], []
    for mu in (0.85, 0.7):
        g, t_ = quiet(generate, ctx, no, allh, discounted(mu), ctx.limit / mu, 1, ctx.groups)
        for c in g + t_:
            c["F"] = f"재탐색{mu}"
        f1 += g
        tr1 += t_
    for c in g0 + tr0:
        c["F"] = "소규모"
    main_set = [dict(c, F=c.get("F", "기존")) for c in old["cands"]] + finalize(ctx, g0) + finalize(ctx, f1)
    sets = [(f"군집{no} 본 순위", main_set)]
    if no == 28:
        sets = [(sets[0][0], main_set + finalize(ctx, core_candidates(ctx, allh, core)))]
    else:
        sets.append((f"군집{no} 회차 가정", [dict(c, F=c.get("F", "기존")) for c in old["turn"]] + finalize(ctx, tr0) + finalize(ctx, tr1)))
    done = []
    for name, cands in sets:
        cands = rs.dedupe([dict(c) for c in cands], ctx.xy)
        t, rec = evaluate(D, ctx, cands, allh, set(big.index), set(small.index), routes_tree, near_routes, maeul_all, P())
        print(f"평가 {name} : 입력 {len(cands)}개, 평가 {len(t)}개")
        done.append((name, t, rec))
    return dict(ctx=ctx, old=old, now=now, ref=ref, sets=done)


t0 = time.time()
CL = {no: run_cluster(no) for no in (27, 28)}
print(f"{time.time() - t0:.0f}s")"""),
    (M, """## 7. 군집 27 결과

걷는 시간은 모든 후보가 비슷하다(같은 길을 지나 건물 9개를 모두 덮는다). 그래서 허브 종류 안의 순위는 주로 운영 부담이 정한다."""),
    (C, """OUT = {}
c = CL[27]
for name, t, rec in c["sets"]:
    OUT[name], _ = report(name, t, rec, Vs, H, c["now"], c["ref"], c["ctx"], AW, AQ)"""),
    (M, """## 8. 군집 28 결과

건물 70개 중 37개만 도로에서 300 m 안에 둘 수 있다. 포함 조건 없음이 본 순위이고, 46%(32개)와 53%(37개) 조건을 나란히 본다."""),
    (C, """c = CL[28]
name, t, rec = c["sets"][0]
lv = np.sort(t["포함"].round(6).unique())[::-1]
for cover in (None, float(lv[1]), float(lv[0])):
    keep = np.ones(len(t), bool) if cover is None else (t["포함"].round(6) >= cover).to_numpy()
    tt, rr = t[keep].reset_index(drop=True), [r for r, k in zip(rec, keep) if k]
    label = "포함 조건 없음" if cover is None else f"포함 {cover * 100:.1f}% 이상({cover * len(c['ctx'].homes):.0f}개 / {len(c['ctx'].homes)}개)"
    OUT[f"{name} {label}"], _ = report(f"{name} {label}", tt, rr, Vs, H, c["now"], c["ref"], c["ctx"], AW, AQ)"""),
    (M, """## 9. 허브 종류별 1위 요약

대규모와 소규모의 1위를 나란히 적는다. 허브 크기는 점수에 없으므로, 둘 중 무엇을 낼지는 지하철 직결이 필요한지와 현장 조건으로 정한다."""),
    (C, """def brief(r):
    return (f"{r['허브']} {r['길이']:,.0f} m : 걷기 {r['보행전']:.1f}→{r['평균보행']:.1f}분(효과 {r['효과']:.3f}), 차량 {r['차량']:.1f}대, 정류장 {r['정류장']}곳(기존 {r['기존']}, 신규 {r['신규']}), "
            f"포함 {r['포함'] * 100:.0f}%, 군집 구간 겹침 {r['겹침'] * 100:.0f}%, S2 {r['S2']:.2f}, S1 {r['S1']:.2f}, 지하철역 {'O' if r['역'] else 'X'}")


for name, res in OUT.items():
    print(f"\\n[{name}]")
    for cls in ("대규모", "소규모"):
        print(f"  {cls} : " + (brief(res[cls]) if cls in res else "후보 없음"))
print("\\n참고 : 옛 식(지금 점수식)의 1위")
for no in (27, 28):
    o = CL[no]["old"]
    print(f"  군집 {no} : {o['ok'].iloc[0]['허브이름']} {o['ok'].iloc[0]['길이']:,.0f} m (S {o['ok'].iloc[0]['S']:.2f})")"""),
    (M, """## 10. 한계와 남은 확인

- 속도는 시간당 운행 횟수로 역산한 추정치다. 종로구 10개 노선 중 6개만 계산된다. `OA-21217`(구간별 평균 운행시간, 2022년 4월)을 쓰면 직접 잴 수 있다.
- 필요 차량은 계산값이다. 노선별 공식 인가 대수는 구하지 못했다.
- 정류장은 km당 1.1–3.0곳으로 같은 길이대 2022 마을버스(3.2–5.1곳)보다 적다. 신규를 줄인 규칙과 조례의 4곳 제한의 결과다.
- 군집 27은 건물이 9개다. 왕복과 회차 가정은 북악산로의 회차 공간 확인이 필요하다.
- 군집 28의 핵심 도로인 인왕산로가 버스가 다닐 폭인지 확인되지 않았다. 건물 33개는 300 m 안에 버스 도로가 없다.
- 시내버스와 겹치는 구간은 2022 시내 노선 경로에서 30 m 안으로 판정했다.
- 보행·대기 가중(참고 시간)은 통근·통학 조사 논문의 초록 값이며 공식 문서가 아니다. 효과 계산에는 쓰지 않는다."""),
]

b02.NB_PATH = b02.TEAM / "03_군집27_28_점수식디벨롭.ipynb"
b02.CELLS = CELLS

if __name__ == "__main__":
    b02.test() if "--test" in sys.argv else b02.build()
