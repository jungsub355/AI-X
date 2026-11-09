"""p2_teamidea/02_군집27_28_시간기준점수.ipynb를 만든다.

사용 (p2 가상환경)
  build_nb02_time_score.py --test : 코드 셀을 순서대로 실행만 한다. 파일을 만들지 않는다.
  build_nb02_time_score.py        : 커널로 처음부터 실행해 출력까지 저장한다. 오류가 나면 저장하지 않는다.
"""
import json
import os
import sys
import time
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TEAM = Path(__file__).resolve().parents[3]
NB_PATH = TEAM / "02_군집27_28_시간기준점수.ipynb"
KERNEL_DIR = TEAM.parent / "tools" / "_work" / "kernels" / "aixp2"

M, C = "markdown", "code"
CELLS = [
    (M, """# 군집 27·28 시간 기준 점수

지금 노선 점수(`S = 100 x (효과 + 연결 + (1 - 비용)) / 3`) 대신, **같은 차량 대수에서 군집 주민이 집 앞과 허브 사이를 오가는 시간**으로 노선을 비교한다. 데이터 기준은 2022년 4월이다.

- 노선 후보는 `01_군집27_노선설계.ipynb`와 `cluster27_28/tools`의 저장 결과(`p2/tools/_work/cluster*_route.pkl`)를 그대로 쓴다.
- 옛 식의 겹침 기준으로 탈락했던 후보도 다시 넣어, 아래 통과 조건으로 새로 거른다.
- 맨 끝 절의 정류장 공유 변형은 별개 계산이고, 본 순위를 바꾸지 않는다."""),
    (M, """## 고정한 규칙 (계산 전에 정함)

**시간** : 건물마다 `T = (집 → 허브 + 허브 → 집) / 2 + a_q x 배차 / 2`

- 한 방향 시간 = 정류장 중 최솟값(`a_w x 보행 + 차내`). 보행은 직선 거리 x 우회 계수와 90 m DEM의 토블러 함수, 차내는 노선 위 거리 ÷ 속도다.
- 배차 = (노선 길이 ÷ 속도 + 회차 여유) ÷ 차량 대수. 길이는 이 식으로 한 번만 들어간다.
- 군집 안에서는 건물 평균, 두 군집을 함께 볼 때는 군집을 같게 가중한다(건물 수 가중은 참고).

**기준 가정** : 차량 4대, 시속 15 km, 회차 여유 6분, 우회 계수 1, 500 m 재구성 정류장, 보행·대기 가중치 1·1. 보행 2·대기 1.5도 나란히 본다. 속도, 차량, 회차 여유, 가중치는 분석자 가정이고 출처 자료가 없다.

**통과 조건**
1. 운행 : 회차 가능 여부는 점수에 넣지 않고 본 순위와 회차 가정으로 나눈다.
2. 점유 : 2022 마을버스마다 (가) 군집 중심 500 m 안을 지나는가, (나) 후보 허브 150 m 안을 지나는가, (다) 군집 건물 300 m 안에 정류장이 있는가를 본다. (가)와 (나)가 모두 맞으면 탈락, (가)만 맞으면 부분 점유로 표시한다. 허브 쪽 겹침은 탈락 사유가 아니다.
3. 포함 : 군집 28은 군집 건물 300 m 안 비율 0.44 이상. 이 값은 시험 결과를 본 뒤 나온 값이라 0.35와 0.53도 함께 보고한다.

**불확실성** : 속도 U(12, 18), 회차 여유 U(3, 10), 차량 {3, 4, 5}, 우회 계수 {1, 1.25, 1.5}, 정류장 {간격 배치, 500 m 재구성}, 보행 가중 U(1, 2.5), 대기 가중 U(1, 2), 건물 부트스트랩. 2,000번, 씨앗 42.

**판정** : 기준 1위와 다른 후보를 같은 표본에서 짝지어 비교한다. 1위가 앞선 비율 90% 이상, 차이의 90% 구간 하한이 0 초과, 차이 중앙값 1분 이상을 모두 만족해야 구분된 것으로 본다. 구분되지 않는 후보는 1위와 같은 묶음이고, 묶음 안에서는 가까운 허브 → 신규 정류장 수 → 차량 → 허브 노선 수 순서로 고른다.

**허브 품질** : 점수에 넣지 않고, 다른 허브가 이기려면 1회 이동당 몇 분의 가치가 있어야 하는지로 보고한다.

**옛 식** : 지금 식의 순위를 나란히 적는다."""),
    (C, """import pickle
import re
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path.cwd() / "cluster27_28" / "tools"))
import cluster27_baseline_hubs as base
import cluster27_route_search as rs
import cluster27_stops as stops
import extract_cluster27_28 as ex

WORK = Path.cwd().parent / "tools" / "_work"
BASE = dict(v=15.0, tau=6.0, N=4, f=1.0, cfg="500m", aw=1.0, aq=1.0)
ALT = dict(BASE, aw=2.0, aq=1.5)
F_GRID = (1.0, 1.25, 1.5)
N_MC, SEED = 2000, 42
OCC_CENTER_M, OCC_HUB_M, OCC_HOME_M = 500, 150, 300
COVER_MAIN, COVER_OTHERS = 0.44, (0.35, 0.53)
MIN_WIN, MIN_DIFF = 0.90, 1.0


def load(name):
    with open(WORK / name, "rb") as f:
        return pickle.load(f)


R27, R28, RL = load("cluster27_route.pkl"), load("cluster28_route.pkl"), load("cluster2728_route.pkl")
print("후보 수 : 군집27 본 순위", len(R27["cands"]), "/ 회차 가정", len(R27["turn"]), "/ 군집28", len(R28["cands"]), "/ 원형", len(RL["cands"]))"""),
    (M, """## 1. 입력

2022-04-01 노선·정류장, 건물 인구, DEM, 표준노드링크를 읽고 2022년 4월 평일 08시 마을버스 배차 간격 중앙값을 잰다."""),
    (C, """gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
seoul = gu.union_all()
oa = base.read_routes(seoul)
regular = oa[oa["유형"].isin(["시내", "마을", "심야"])]
stop_tbl = regular.groupby("NODE_ID").agg(NODE_NM=("NODE_NM", "first"), x=("x", "first"), y=("y", "first"), 노선=("ROUTE_ID", "nunique"),
                                          마을=("ROUTE_NM", lambda v: " ".join(sorted({n for n in v if base.route_type(n) == "마을"})))).reset_index()
_, tree_b, _, people_all = stops.read_people(gu)
z, _, tr, dem_crs = ex.read_dem()
xy, names, forward, undirected, edges, links = base.build_graph(np.r_[np.array(gu.total_bounds[:2]) - 2000, np.array(gu.total_bounds[2:]) + 2000])
routes, route_stops = rs.maeul_paths(oa, xy, undirected, R27["homes"].mean(axis=0))
route_tree = {q: cKDTree(p) for q, p in routes.items()}

cols = ["기준_날짜", "노선명", "버스운행횟수_일", "버스운행횟수_08시"]
with zipfile.ZipFile(base.RAW / "tpss_sta_route_hturn_202204.zip") as zf, zf.open(zf.infolist()[0]) as f:
    turns = pd.read_csv(f, encoding="cp949", usecols=cols, dtype={"노선명": str, "기준_날짜": str})
turns = turns[turns["노선명"].fillna("").map(lambda s: bool(re.match(r"^[가-힣]+\\d+", s)))]
turns["날짜"] = pd.to_datetime(turns["기준_날짜"], format="%Y%m%d")
turns = turns[turns["날짜"].dt.dayofweek < 5]
runs = turns.groupby(["노선명", "날짜"])[cols[2:]].max().groupby("노선명").median()
H0 = float(np.nanmedian(60 / runs["버스운행횟수_08시"].replace(0, np.nan)))
print(f"마을버스 노선 {len(runs)}개, 평일 08시 배차 간격 중앙값 {H0:.1f}분")"""),
    (M, """## 2. 시간 계산

후보마다 500 m 재구성 정류장을 다시 만들고, 정류장 구성과 우회 계수별 보행 시간을 미리 계산한다."""),
    (C, """def positions(path, pts):
    out, j = [], 0
    for s in pts:
        j += int(np.argmin(np.hypot(*(path[j:] - s).T)))
        out.append(j)
    return np.array(out)


def walk_matrix(homes, zh, pts, f):
    d = np.hypot(homes[:, None, 0] - pts[:, 0], homes[:, None, 1] - pts[:, 1])
    dz = zh[:, None] - ex.sample(pts, z, tr, dem_crs)[None, :]
    return rs.tobler_minutes(d * f, np.where(np.isfinite(dz), dz, 0))


def build_set(name, res, cands, old, circular=False):
    homes = res["homes"]
    zh = ex.sample(homes, z, tr, dem_crs)
    sizes = [len(h) for h in res["homes_of"].values()] if "homes_of" in res else [len(homes)]
    w0 = np.concatenate([np.full(n, 1 / (len(sizes) * n)) for n in sizes])
    spacing, max_gap = res["spacing"], float(np.percentile(res["route_attrs"]["간격"], 90))
    st = res["stops"][["x", "y"]].to_numpy()
    st = st[np.hypot(*(st - homes.mean(axis=0)).T) <= 3000]
    existing = {}
    for f in F_GRID:
        w = walk_matrix(homes, zh, st, f)
        w = np.where(np.isfinite(w), w, np.inf)
        j = w.argmin(axis=1)
        existing[f] = (w[np.arange(len(homes)), j], st[j])
    cs = []
    for n, c in enumerate(cands):
        hub_short = c["허브이름"].split(" ↔ ")[0].split(".")[0]
        full = stops.build_plan(c["경로"], spacing, max_gap, stop_tbl, hub_short, c["길이"], circular)
        plan = stops.rebuild_gap(full, c["경로"], homes, tree_b, people_all)
        kept = plan[plan["판단"] == "유지"]
        L = float(c["길이"])
        path = np.asarray(c["경로"])
        cum = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
        mech = np.asarray(c["정류장"])
        cfg = {"기계": (mech, cum[positions(path, mech)] * L / cum[-1]), "500m": (kept[["x", "y"]].to_numpy(), kept["km"].to_numpy() * 1000)}
        hub = res["passed"].loc[c["허브키"]]
        mats, old_mats = {}, {}
        for key, (pts, km) in cfg.items():
            for f in F_GRID:
                mats[(key, f)] = (walk_matrix(homes, zh, pts, f), L - km, km)
        for f in F_GRID:
            walk0, near = existing[f]
            old_mats[f] = (walk0, 1.3 * np.hypot(near[:, 0] - hub["x"], near[:, 1] - hub["y"]))
        d = np.hypot(homes[:, None, 0] - cfg["500m"][0][:, 0], homes[:, None, 1] - cfg["500m"][0][:, 1])
        cs.append(dict(n=n, label=f"{c['허브이름']} {L:,.0f} m", hub=c["허브이름"], key=c["허브키"], L=L, mats=mats, old=old_mats, w=w0, plan=kept, 포함=float((d.min(axis=1) <= rs.STOP_REACH).mean()),
                       신규=int((kept["구분"] == "신규").sum()), 정류장=len(kept), 도로거리=float(hub["도로 거리"]), 노선수=int(hub["노선수"]), hub_xy=(float(hub["x"]), float(hub["y"]))))
    return dict(name=name, res=res, cs=cs, sizes=sizes, old=old)


def door_time(c, p):
    walk, out_m, in_m = c["mats"][(p["cfg"], p["f"])]
    mpm = p["v"] * 1000 / 60
    go = (p["aw"] * walk + out_m[None, :] / mpm).min(axis=1)
    back = (p["aw"] * walk + in_m[None, :] / mpm).min(axis=1)
    return (go + back) / 2


def cycle(c, p):
    return c["L"] / (p["v"] * 1000 / 60) + p["tau"]


def total_time(c, p, headway=None):
    h = cycle(c, p) / p["N"] if headway is None else headway
    return door_time(c, p) + p["aq"] * h / 2


def mean_time(c, p, w=None):
    return float(np.average(total_time(c, p), weights=c["w"] if w is None else w))


def draw(rng):
    return dict(v=rng.uniform(12, 18), tau=rng.uniform(3, 10), N=int(rng.choice([3, 4, 5])), f=float(rng.choice(F_GRID)), cfg=str(rng.choice(["기계", "500m"])), aw=rng.uniform(1, 2.5), aq=rng.uniform(1, 2))


def boot(sizes, rng):
    return np.concatenate([rng.multinomial(n, np.ones(n) / n) / (len(sizes) * n) for n in sizes])


def simulate(S):
    rng = np.random.default_rng(SEED)
    out = np.zeros((N_MC, len(S["cs"])))
    for k in range(N_MC):
        p, w = draw(rng), boot(S["sizes"], rng)
        out[k] = [mean_time(c, p, w) for c in S["cs"]]
    return out


SETS = {
    "군집27 본 순위": build_set("군집27 본 순위", R27, R27["cands"], R27["ok"]),
    "군집27 회차 가정": build_set("군집27 회차 가정", R27, R27["turn"], R27["turn_ok"]),
    "군집28": build_set("군집28", R28, R28["cands"], R28["ok"]),
    "원형": build_set("원형", RL, RL["cands"], RL["ok"], circular=True),
}
for S in SETS.values():
    S["T"] = simulate(S)
    print(S["name"], "후보", len(S["cs"]), "개, 기준 시간 범위", f"{min(mean_time(c, BASE) for c in S['cs']):.2f}–{max(mean_time(c, BASE) for c in S['cs']):.2f}분")"""),
    (M, """## 3. 점유 조건

`(가) 군집 중심 500 m`, `(나) 후보 허브 150 m`, `(다) 군집 건물 300 m 안 정류장`을 2022 마을버스 노선별로 본다."""),
    (C, """for S in SETS.values():
    res = S["res"]
    homes_sets = list(res["homes_of"].values()) if "homes_of" in res else [res["homes"]]
    centers = [h.mean(axis=0) for h in homes_sets]
    near = sorted(q for q, t in route_tree.items() if min(t.query(c)[0] for c in centers) <= OCC_CENTER_M)
    for q in near:
        pts = route_stops.loc[route_stops["ROUTE_NM"] == q, ["x", "y"]].to_numpy()
        d = np.hypot(res["homes"][:, None, 0] - pts[:, 0], res["homes"][:, None, 1] - pts[:, 1]).min()
        print(f"{S['name']} : {q}는 군집 중심 {OCC_CENTER_M} m 안을 지남, 군집 건물에서 가장 가까운 정류장 {d:.0f} m ({'300 m 안' if d <= OCC_HOME_M else '300 m 밖'})")
    for c in S["cs"]:
        c["점유"] = [q for q in near if route_tree[q].query(c["hub_xy"])[0] <= OCC_HUB_M]
        c["부분점유"] = [q for q in near if q not in c["점유"]]
    gone = [c["label"] for c in S["cs"] if c["점유"]]
    print(f"{S['name']} : 점유 노선 {near or '없음'}, 탈락 후보 {len(gone)}개 {gone[:6]}")"""),
    (M, """## 4. 순위와 판정

기준 가정의 상위 후보, 불확실성 표본의 1위 비율, 판정 결과를 적는다."""),
    (C, """def judge(S, idx, title):
    cs, T = S["cs"], S["T"][:, idx]
    t0 = np.array([mean_time(cs[i], BASE) for i in idx])
    t1 = np.array([mean_time(cs[i], ALT) for i in idx])
    order = np.argsort(t0)
    first = int(order[0])
    win = T.argmin(axis=1)
    same = [first]
    print(f"\\n=== {title} : 후보 {len(idx)}개")
    for rank, j in enumerate(order[:6], 1):
        c = cs[idx[j]]
        extra = ""
        if j != first:
            gap = T[:, j] - T[:, first]
            lo, hi, med, lead = np.percentile(gap, 5), np.percentile(gap, 95), np.median(gap), (gap > 0).mean()
            extra = f" | 1위와 차이 중앙값 {med:+.2f}분 [{lo:+.2f}, {hi:+.2f}], 1위가 앞선 비율 {lead * 100:.1f}%"
        print(f"{rank}. {c['label']} : {t0[j]:.2f}분 (보행 2·대기 1.5면 {t1[j]:.2f}분) | 정류장 {c['정류장']}곳, 신규 {c['신규']}곳, 포함 {c['포함'] * 100:.0f}%, 차량 {cycle(c, BASE) / H0:.1f}대, 허브 노선 {c['노선수']}개 | 1위 비율 {(win == j).mean() * 100:.1f}%{extra}")
    for j in order[1:]:
        gap = T[:, j] - T[:, first]
        if not ((gap > 0).mean() >= MIN_WIN and np.percentile(gap, 5) > 0 and np.median(gap) >= MIN_DIFF):
            same.append(int(j))
    pick = min(same, key=lambda j: (cs[idx[j]]["도로거리"], cs[idx[j]]["신규"], cycle(cs[idx[j]], BASE), -cs[idx[j]]["노선수"]))
    share = np.isin(win, same).mean()
    alt_first = idx[int(np.argmin(t1))]
    print(f"판정 : 구분되지 않는 묶음 {len(same)}개 {[cs[idx[j]]['label'] for j in same[:6]]}, 묶음의 1위 비율 {share * 100:.1f}% → {'1위 확정' if len(same) == 1 else '동점 순서로 고름'} : {cs[idx[pick]]['label']}{'' if share >= MIN_WIN else ' (묶음의 1위 비율이 90% 미만이라 결론 유보)'}")
    print(f"보행 2·대기 1.5의 1위 : {cs[alt_first]['label']}")
    S.setdefault("order", {})[title] = [idx[j] for j in order]
    return idx[pick]


for name in ("군집27 본 순위", "군집27 회차 가정", "원형"):
    S = SETS[name]
    S["pick"] = judge(S, [c["n"] for c in S["cs"] if not c["점유"]], name)
S = SETS["군집28"]
base_idx = [c["n"] for c in S["cs"] if not c["점유"]]
judge(S, base_idx, "군집28 포함 하한 없음")
S["pick"] = judge(S, [i for i in base_idx if S["cs"][i]["포함"] >= COVER_MAIN], f"군집28 포함 {COVER_MAIN} 이상")
for th in COVER_OTHERS:
    idx = [i for i in base_idx if S["cs"][i]["포함"] >= th]
    if idx:
        judge(S, idx, f"군집28 포함 {th} 이상")
    else:
        print(f"\\n군집28 포함 {th} 이상 : 후보 없음")"""),
    (M, """## 5. 허브 품질의 손익분기와 지금 식과의 비교

허브별 최선의 시간 차는, 더 먼 허브가 이기려면 환승 이점이 1회 이동당 몇 분의 가치여야 하는지를 뜻한다. 군집 28은 포함 하한 0.44를 통과한 후보로 비교한다."""),
    (C, """for S in SETS.values():
    cs = [c for c in S["cs"] if not c["점유"] and (S["name"] != "군집28" or c["포함"] >= COVER_MAIN)]
    t = pd.Series([mean_time(c, BASE) for c in cs], index=[c["hub"] for c in cs]).groupby(level=0).min().sort_values()
    print(f"\\n[{S['name']}] 허브별 최선 : " + ", ".join(f"{k} {v:.2f}분(+{v - t.iloc[0]:.2f})" for k, v in t.head(5).items()))
    old = S["old"].sort_values("S", ascending=False).reset_index(drop=True)
    old_rank = {int(n): i + 1 for i, n in enumerate(old["번호"])}
    rate = S["old"].set_index("번호")["유지율"] if "유지율" in S["old"] else None
    top_old = S["cs"][int(old.iloc[0]["번호"])]
    order = sorted(cs, key=lambda c: mean_time(c, BASE))
    new_rank = {c["n"]: i + 1 for i, c in enumerate(order)}
    print(f"  지금 식 1위 : {top_old['label']} (S {old.iloc[0]['S']:.2f}) → 시간 기준 {new_rank.get(top_old['n'], '탈락')}위, {mean_time(top_old, BASE):.2f}분")
    best = order[0]
    print(f"  시간 기준 1위 : {best['label']} ({mean_time(best, BASE):.2f}분) → 지금 식 {old_rank.get(best['n'], '옛 겹침 기준으로 탈락')}{'위' if best['n'] in old_rank else ''}")
    pick = S["cs"][S["pick"]]
    walk0, ride0 = pick["old"][BASE["f"]]
    mpm = BASE["v"] * 1000 / 60
    now = BASE["aw"] * walk0 + BASE["aq"] * H0 / 2 + ride0 / mpm
    t_new = total_time(pick, BASE)
    print(f"  판정한 노선 {pick['label']} : 지금 버스 이용(낙관적 근사) {np.average(now, weights=pick['w']):.1f}분 → 1회 편익 {np.average(now - np.minimum(now, t_new), weights=pick['w']):.2f}분, 새 노선이 더 빠른 건물 {(t_new < now).mean() * 100:.0f}%")"""),
    (M, """## 6. 같은 8대로 따로 운행 vs 원형

군집 27과 28을 따로 운행하면 두 노선의 배차를 같게 나누고, 원형은 8대를 한 노선에 넣는다. 짝지은 표본으로 원형 − 따로의 차이를 잰다."""),
    (C, """H27_n, H28_n = SETS["원형"]["sizes"]
loop = SETS["원형"]["cs"][SETS["원형"]["pick"]]
c28 = SETS["군집28"]["cs"][SETS["군집28"]["pick"]]


def separate(c27, p, w=None):
    h = (cycle(c27, p) + cycle(c28, p)) / 8
    t27, t28 = total_time(c27, p, h), total_time(c28, p, h)
    return t27, t28


def together(p):
    t = total_time(loop, p, cycle(loop, p) / 8)
    return t[:H27_n], t[H27_n:]


rng = np.random.default_rng(SEED)
samples = [(draw(rng), rng.multinomial(H27_n, np.ones(H27_n) / H27_n) / H27_n, rng.multinomial(H28_n, np.ones(H28_n) / H28_n) / H28_n) for _ in range(N_MC)]
for name in ("군집27 본 순위", "군집27 회차 가정"):
    c27 = SETS[name]["cs"][SETS[name]["pick"]]
    print(f"\\n[{name}] 따로 : {c27['label']} + 군집28 {c28['label']} / 원형 : {loop['label']}")
    for label, p in (("가중 1·1", BASE), ("보행 2·대기 1.5", ALT)):
        a, b = separate(c27, p)
        x, y = together(p)
        print(f"  {label} : 따로 군집27 {a.mean():.2f}분, 군집28 {b.mean():.2f}분 / 원형 군집27 {x.mean():.2f}분, 군집28 {y.mean():.2f}분 | 군집 같은 가중 차이(원형 − 따로) {((x.mean() + y.mean()) - (a.mean() + b.mean())) / 2:+.2f}분, 건물 수 가중 {np.r_[x, y].mean() - np.r_[a, b].mean():+.2f}분")
    gaps = []
    for p, w27, w28 in samples:
        a, b = separate(c27, p)
        x, y = together(p)
        gaps.append(((x @ w27 + y @ w28) - (a @ w27 + b @ w28)) / 2)
    g = np.array(gaps)
    clear = (g > 0).mean() >= MIN_WIN and np.percentile(g, 5) > 0 and np.median(g) >= MIN_DIFF
    print(f"  표본 차이 중앙값 {np.median(g):+.2f}분, 90% 구간 [{np.percentile(g, 5):+.2f}, {np.percentile(g, 95):+.2f}], 따로 운행이 앞선 비율 {(g > 0).mean() * 100:.1f}% → {'구분됨 : 따로 운행이 빠름' if clear else '구분되지 않음'}")"""),
    (M, """## 7. 변형 1단계 : 신규 정류장에 다른 노선이 설 수 있는가

본 순위를 바꾸지 않는 별개 계산이다. 시간 기준 상위 후보의 신규 정류장마다 2022년 시내·마을버스가 설 수 있는지 개수만 센다.

- **바로 정차** : 노선 추정 경로가 정류장 30 m 안을 진행 방향 오른쪽으로 지나는 경우. 기존 정류장 판정과 같은 규칙이다.
- **짧은 우회** : 마을버스만 본다. 앞뒤 정류장 사이에 이 정류장을 끼워 넣을 때 늘어나는 도로 거리로 458 m(2022 정류장 간격 90% 값) 이하, 1,000 m 이하를 센다.
- 군집 건물 300 m 안의 신규 정류장(핵심)을 따로 적는다."""),
    (C, """def line_paths(center, kinds=("시내", "마을"), radius=4000):
    g = oa[oa["유형"].isin(kinds)].copy()
    g["a"] = cKDTree(xy).query(g[["x", "y"]].to_numpy())[1]
    g["b"] = g.groupby("ROUTE_ID")["a"].shift(-1)
    g["직선"] = np.hypot(g["다음x"] - g["x"], g["다음y"] - g["y"])
    g = g[np.hypot(g["x"] - center[0], g["y"] - center[1]) <= radius].dropna(subset=["b"]).astype({"b": int})
    seg = {}
    for a, part in g[["a", "b", "직선"]].drop_duplicates(["a", "b"]).groupby("a"):
        d, pred = dijkstra(undirected, indices=a, limit=max(3000.0, 6 * part["직선"].max()), return_predecessors=True)
        for b, line in zip(part["b"], part["직선"]):
            short = line < base.SHORT_PAIR_M and d[b] <= base.SHORT_ROAD_M
            if np.isfinite(d[b]) and (short or base.RATIO_OK[0] <= d[b] / max(line, 1) <= base.RATIO_OK[1]):
                path = [b]
                while path[-1] != a:
                    path.append(int(pred[path[-1]]))
                seg[(a, b)] = (path, float(d[b]))
    out = {}
    for name, part in g.groupby("ROUTE_NM"):
        pts, ab = [], []
        for a, b, x0, y0, x1, y1, line in zip(part["a"], part["b"], part["x"], part["y"], part["다음x"], part["다음y"], part["직선"]):
            if (a, b) in seg:
                pts.append(xy[seg[(a, b)][0]])
                ab.append((a, b, seg[(a, b)][1]))
            else:
                t = np.linspace(0, 1, max(2, int(line // 20) + 1))
                pts.append(np.c_[x0 + (x1 - x0) * t, y0 + (y1 - y0) * t])
                ab.append((a, b, float(line)))
        out[name] = dict(kind=part["유형"].iloc[0], pts=np.vstack(pts), ab=np.array(ab))
    return out


LINES = line_paths(R27["homes"].mean(axis=0))
print("주변 노선", len(LINES), "개 :", pd.Series([v["kind"] for v in LINES.values()]).value_counts().to_dict())
g_tree, rev, LIM, reach_cache = cKDTree(xy), forward.T.tocsr(), 3000.0, {}


def reach(pt):
    key = tuple(np.round(pt, 1))
    if key not in reach_cache:
        nodes = g_tree.query_ball_point(pt, 30) or [int(g_tree.query(pt)[1])]
        reach_cache[key] = (dijkstra(rev, indices=nodes, limit=LIM, min_only=True), dijkstra(forward, indices=nodes, limit=LIM, min_only=True))
    return reach_cache[key]


def count_shared(c, homes):
    new = c["plan"][c["plan"]["구분"] == "신규"].reset_index(drop=True)
    pts = new[["x", "y"]].to_numpy()
    core = np.hypot(homes[:, None, 0] - pts[:, 0], homes[:, None, 1] - pts[:, 1]).min(axis=0) <= rs.STOP_REACH
    table = new.assign(NODE_ID=new.index, NODE_NM="신규", 노선=0, 마을="")
    direct, detour = {}, {}
    for q, v in LINES.items():
        cum = np.r_[0, np.cumsum(np.hypot(*np.diff(v["pts"], axis=0).T))]
        hit = stops.existing_on_route(v["pts"], cum, table)
        if len(hit):
            direct[q] = set(hit["ID"].astype(int))
    best13 = np.inf
    for s, pt in enumerate(pts):
        to_s, from_s = reach(pt)
        for q, v in LINES.items():
            if v["kind"] != "마을" or s in direct.get(q, ()):
                continue
            a, b, ab = v["ab"][:, 0].astype(int), v["ab"][:, 1].astype(int), v["ab"][:, 2]
            extra = to_s[a] + from_s[b] - ab
            extra = extra[np.isfinite(extra)]
            if len(extra):
                e = max(float(extra.min()), 0.0)
                detour.setdefault(q, {})[s] = e
                if q == "종로13":
                    best13 = min(best13, e)
    pairs = lambda d: sum(len(v) for v in d.values())
    near = {q: {s: e for s, e in v.items() if e <= 458} for q, v in detour.items()}
    wide = {q: {s: e for s, e in v.items() if e <= 1000} for q, v in detour.items()}
    near, wide = {q: v for q, v in near.items() if v}, {q: v for q, v in wide.items() if v}
    cores = set(np.flatnonzero(core).tolist())
    used = lambda d: set().union(*[set(v) for v in d.values()]) if d else set()
    print(f"{c['label']} : 신규 {len(new)}곳(핵심 {len(cores)}곳)")
    road = sorted({str(names[int(g_tree.query(pts[s])[1])]) for s in used(direct)})
    print(f"  바로 정차 : 정류장 {len(used(direct))}곳, 노선–정류장 쌍 {pairs(direct)}개(핵심 정류장 {len(used(direct) & cores)}곳) | 도로 {road} | 노선 {sorted(direct)[:12]}")
    print(f"  짧은 우회 458 m 이하 : 정류장 {len(used(near))}곳, 쌍 {pairs(near)}개(핵심 {len(used(near) & cores)}곳) | 노선 {sorted(near)[:12]}")
    print(f"  짧은 우회 1,000 m 이하 : 정류장 {len(used(wide))}곳, 쌍 {pairs(wide)}개(핵심 {len(used(wide) & cores)}곳) | 노선 {sorted(wide)[:12]}")
    print(f"  종로13 최소 우회 : {'도달 없음' if not np.isfinite(best13) else f'{best13:,.0f} m'}")


for S in SETS.values():
    if S["name"] == "원형":
        continue
    print(f"\\n[{S['name']}]")
    picks = [S["pick"]] + [i for i in sorted((c["n"] for c in S["cs"] if not c["점유"]), key=lambda i: mean_time(S["cs"][i], BASE)) if i != S["pick"]][:2]
    for i in picks:
        count_shared(S["cs"][i], S["res"]["homes"])"""),
]


def label(kind, src, no):
    return f"# [셀 {no}]\n{src}" if kind == C else f"[셀 {no}]\n\n{src}"


def lines(text):
    return text.splitlines(keepends=True)


def test():
    os.chdir(TEAM)
    ns = {"__name__": "__nb__"}
    t_all = time.time()
    for no, (kind, src) in enumerate(CELLS, 1):
        if kind != C:
            continue
        t0 = time.time()
        print(f"\n########## 셀 {no}", flush=True)
        exec(compile(src, f"cell{no}", "exec"), ns)
        print(f"[셀 {no} 완료 {time.time() - t0:.1f}s]", flush=True)
    print(f"\n시험 완료, 전체 {time.time() - t_all:.0f}s")


def build():
    from jupyter_client.kernelspec import KernelSpecManager
    from jupyter_client.manager import KernelManager

    nb = {"cells": [], "metadata": {"kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"}, "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    for no, (kind, src) in enumerate(CELLS, 1):
        cell = {"cell_type": kind, "id": uuid.uuid4().hex[:8], "metadata": {}, "source": lines(label(kind, src, no))}
        if kind == C:
            cell.update(execution_count=None, outputs=[])
        nb["cells"].append(cell)
    KERNEL_DIR.mkdir(parents=True, exist_ok=True)
    (KERNEL_DIR / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"], "display_name": "aix-p2", "language": "python"}), encoding="utf-8")
    ksm = KernelSpecManager()
    ksm.kernel_dirs = [str(KERNEL_DIR.parent)]
    km = KernelManager(kernel_name="aixp2", kernel_spec_manager=ksm)
    km.start_kernel(cwd=str(TEAM))
    kc = km.client()
    kc.start_channels()
    kc.wait_for_ready(timeout=120)
    t_all = time.time()
    try:
        for i, cell in enumerate(nb["cells"], 1):
            if cell["cell_type"] != C:
                continue
            t0 = time.time()
            msg_id = kc.execute("".join(cell["source"]))
            outputs, count, err = [], None, False
            while True:
                msg = kc.get_iopub_msg(timeout=1800)
                if msg["parent_header"].get("msg_id") != msg_id:
                    continue
                t, c = msg["msg_type"], msg["content"]
                if t == "status" and c["execution_state"] == "idle":
                    break
                if t == "execute_input":
                    count = c["execution_count"]
                elif t == "stream":
                    if outputs and outputs[-1]["output_type"] == "stream" and outputs[-1]["name"] == c["name"]:
                        outputs[-1]["text"] = lines("".join(outputs[-1]["text"]) + c["text"])
                    else:
                        outputs.append({"output_type": "stream", "name": c["name"], "text": lines(c["text"])})
                elif t in ("display_data", "execute_result"):
                    data = {k: (lines(v) if k.startswith("text/") and isinstance(v, str) else v) for k, v in c["data"].items()}
                    out = {"output_type": t, "data": data, "metadata": c.get("metadata", {})}
                    if t == "execute_result":
                        out["execution_count"] = c["execution_count"]
                    outputs.append(out)
                elif t == "error":
                    outputs.append({"output_type": "error", "ename": c["ename"], "evalue": c["evalue"], "traceback": c["traceback"]})
                    err = True
            cell["outputs"], cell["execution_count"] = outputs, count
            print(f"셀 {i:>3} {time.time() - t0:6.1f}s {'ERROR' if err else 'OK'}", flush=True)
            if err:
                print("\n".join(next(o for o in reversed(outputs) if o["output_type"] == "error")["traceback"])[-3000:])
                sys.exit(f"오류로 멈춤 : 셀 {i}. 노트북은 저장하지 않았다")
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
    NB_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"완료 : {NB_PATH} ({NB_PATH.stat().st_size / 1024:.0f}KB), 전체 {time.time() - t_all:.0f}s")


if __name__ == "__main__":
    test() if "--test" in sys.argv else build()
