"""군집 4(관악08 C015 경유안)와 군집 16(안 A, 안 B)의 5개 지표 평가.

비용 = 운영 부담 = (운행 부담 + 군집 구간 겹침 + 신규 정류장 부담) / 3  (군집 27·28 총정리 v3과 같은 식)
  필요 차량 = 왕복 길이 / 14.33 km/h x 7/6 / 배차 9.76분, 운행 부담 = 2022 마을버스 247개 노선 분포에서의 백분위
  군집 구간 겹침 = 군집 구간(건물 300 m 또는 중심 500 m 안) 중, 군집 중심 500 m 안을 지나는 2022 마을버스 경로 30 m 안 비율
  신규 정류장 부담 = min(신규 수 / 28, 1)
입력은 읽기만 하고, 결과는 화면과 _work/cluster4_16/eval.pkl에만 쓴다.
"""
import pickle
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
sys.path.insert(1, str(geo.TOOLS27))
import cluster27_baseline_hubs as base  # noqa: E402
import reproduce_clusters as rc  # noqa: E402

pd.set_option("display.width", 250, "display.max_columns", 30)
V, HW = 14.33, 9.76
MPM = V * 1000 / 60
OVER_M, SEC_HOME, SEC_CENTER = 30.0, 300.0, 500.0

ctx = pickle.load(open(geo.CTX27, "rb"))
xy, und, fwd, oa = ctx.xy, ctx.undirected, ctx.forward, ctx.oa
node_tree = cKDTree(xy)
REF_L = ctx.route["전체"].to_numpy()
M_STOPS = float(ctx.route["정류장"].median())
print(f"기준 : 2022 마을버스 {len(REF_L)}개 노선, 정류장 수 중앙값 {M_STOPS:.0f}, 속도 {V} km/h, 배차 {HW}분")


def burden(L, n_new, over):
    veh = L / MPM * 7 / 6 / HW
    op = float(base.pct([veh], REF_L / MPM * 7 / 6 / HW)[0])
    nb = min(n_new / M_STOPS, 1.0)
    return dict(길이=L, 차량=veh, 운행=op, 겹침=over, 신규=n_new, 신규부담=nb, 운영부담=(op + over + nb) / 3)


def densify(p, step=5.0):
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.ceil(np.hypot(*(b - a)) / step)))
        out.extend(a + (b - a) * k / n for k in range(1, n + 1))
    return np.array(out)


def path_nodes(src, dst, graph):
    d, pred = dijkstra(graph, indices=src, return_predecessors=True)
    if not np.isfinite(d[dst]):
        return None, np.inf
    p = [dst]
    while p[-1] != src:
        p.append(int(pred[p[-1]]))
    return p[::-1], float(d[dst])


def route_line(rows, replace=None):
    """한 노선의 정류장을 순서대로 도로(무방향)로 잇는다. 기존 도구 maeul_paths와 같은 판정(도로/직선 비율)."""
    pts = []
    s = rows[["x", "y"]].to_numpy()
    snap = node_tree.query(s)[1]
    for i in range(len(rows) - 1):
        key = (rows.iloc[i]["STTN_NO"], rows.iloc[i + 1]["STTN_NO"])
        if replace and key in replace:
            pts.append(replace[key])
            continue
        a, b = snap[i], snap[i + 1]
        line = float(np.hypot(*(s[i + 1] - s[i])))
        d, pred = dijkstra(und, indices=a, limit=max(3000.0, 6 * line), return_predecessors=True)
        ok = np.isfinite(d[b]) and ((line < base.SHORT_PAIR_M and d[b] <= base.SHORT_ROAD_M) or base.RATIO_OK[0] <= d[b] / max(line, 1) <= base.RATIO_OK[1])
        if ok:
            p = [b]
            while p[-1] != a:
                p.append(int(pred[p[-1]]))
            pts.append(xy[p[::-1]])
        else:
            pts.append(np.array([s[i], s[i + 1]]))
    return np.vstack(pts)


def maeul_near(center, radius=2500.0):
    g = oa[(oa["유형"] == "마을")]
    ids = g.loc[np.hypot(g["x"] - center[0], g["y"] - center[1]) <= radius, "ROUTE_ID"].unique()
    lines = {}
    for rid in ids:
        rows = g[g["ROUTE_ID"] == rid].sort_values("순번")
        lines[rows["ROUTE_NM"].iloc[0] + f"#{rid}"] = densify(route_line(rows), 10.0)
    near = {k: v for k, v in lines.items() if cKDTree(v).query(center)[0] <= SEC_CENTER}
    return near


def overlap(path, homes, center, near, exclude=()):
    dense = densify(path, 5.0)
    seg = np.hypot(*np.diff(dense, axis=0).T)
    sec = ((cKDTree(homes).query(dense)[0] <= SEC_HOME) | (np.hypot(*(dense - center).T) <= SEC_CENTER))[:-1]
    use = [k for k in near if k.split("#")[0] not in exclude]
    by = {}
    hit = np.zeros(len(seg), bool)
    for k in use:
        h = cKDTree(near[k]).query(dense[:-1])[0] <= OVER_M
        by[k.split("#")[0]] = float(seg[sec & h].sum())
        hit |= h
    tot = float(seg[sec].sum())
    return (float(seg[sec & hit].sum() / tot) if tot else 0.0), tot, by


# ---------------- 지표 : 평균 정류장 거리, 건물 수, 고령인구, 고도 차 ----------------
ELDER = {"관악구": 80686, "은평구": 88418, "종로구": 28064, "성북구": 75719, "서대문구": 55012}   # 교재 1.3 seoul_people.csv, 2022.1/4
z, slopes, tr, dem_crs = rc.load_slope_elev()
stops = rc.load_stops()
stops = stops[stops["STDR_DE"] == "20220401"]
stop_xy = stops.drop_duplicates("STTN_NO").set_index("STTN_NO")[["x", "y"]]

base_ind = {}
for no in (4, 16):
    t, H = geo.homes(no)
    zh = rc.sample(H, z, tr, dem_crs)
    sxy = stop_xy.loc[t["최근접정류장ARS"]].to_numpy()
    zs = rc.sample(sxy, z, tr, dem_crs)
    dz = zh - zs
    dchk = np.hypot(*(H - sxy).T)
    print(f"\n[군집 {no}] 건물 {len(t)}개 · {t['자치구'].iloc[0]}")
    print(f"  DEM 고도 대조 : 목록 고도_m과 차이 중앙값 {np.median(np.abs(zh - t['고도_m'])):.2f} m / 정류장 거리 재계산과 목록 차이 중앙값 {np.median(np.abs(dchk - t['최근접정류장거리_m'])):.1f} m")
    print(f"  평균 정류장 거리 {t['최근접정류장거리_m'].mean():.2f} m, 평균 경사 {t['경사도'].mean():.2f}도, 평균 고도 {t['고도_m'].mean():.2f} m")
    print(f"  집 − 최근접 정류장 고도 차 : 평균 {dz.mean():+.2f} m, 중앙값 {np.median(dz):+.2f} m, |차| 평균 {np.abs(dz).mean():.2f} m, 집이 더 높은 건물 {(dz > 0).sum()}/{len(dz)}")
    base_ind[no] = dict(평균정류장거리=float(t["최근접정류장거리_m"].mean()), 취약건물수=len(t), 고령인구=ELDER[t["자치구"].iloc[0]],
                        왕복고도차=float(np.abs(dz).mean()), 편도고도차=float(dz.mean()), H=H, center=H.mean(0), t=t)

# ---------------- 군집 16 : 안 A, 안 B ----------------
r16 = pickle.load(open(geo.WORK / "route16.pkl", "rb"))
c16 = base_ind[16]
near16 = maeul_near(c16["center"])
print(f"\n[군집 16] 중심 500 m 안을 지나는 2022 마을버스 : {sorted(k.split('#')[0] for k in near16)}")
costs = {}
for plan, n_new in (("안A", 3), ("안B", 4)):
    over, tot, by = overlap(r16[plan]["xy"], c16["H"], c16["center"], near16)
    b = burden(r16[plan]["L_report"], n_new, over)
    b2 = burden(r16[plan]["L_trace"], n_new, over)
    costs[f"16{plan}"] = b
    print(f"  {plan} : 길이 {b['길이']:,.0f} m(복원 {r16[plan]['L_trace']:,.0f} m), 차량 {b['차량']:.2f}대 → 운행 부담 {b['운행']:.3f} | 군집 구간 {tot:,.0f} m 중 겹침 {over * 100:.1f}% {({k: round(v) for k, v in by.items() if v > 0})} | 신규 {n_new}곳 → {b['신규부담']:.3f} | 운영 부담 {b['운영부담']:.3f} (복원 길이로 {b2['운영부담']:.3f})")

# ---------------- 군집 4 : 관악08 C015 경유 ----------------
c4 = base_ind[4]
g08 = oa[oa["ROUTE_NM"] == "관악08"].sort_values("순번").reset_index(drop=True)
iA = g08.index[g08["STTN_NO"] == "21867"].tolist()
iB = g08.index[g08["STTN_NO"] == "21873"].tolist()
print(f"\n[관악08] 정류장 {len(g08)}곳, 21867 순번 {[g08.at[i, '순번'] for i in iA]}, 21873 순번 {[g08.at[i, '순번'] for i in iB]}")
A = g08.loc[iA[0], ["x", "y"]].to_numpy(float)
B = g08.loc[iB[0], ["x", "y"]].to_numpy(float)
print(f"  21867 → 21873 직선 {np.hypot(*(B - A)):.1f} m (보고서 기존 A→B 375.72 m), 다음 순번인가 : {iB[0] == iA[0] + 1}")

# 그림 11 왼쪽 : 건물 점(빨강·회색) 무게중심 ↔ 건물 목록 무게중심, 검은 삼각형 ↔ 21867. 회전 0, 축척·이동만
img = np.asarray(Image.open(geo.WORK / "c4_zoom.png").convert("RGB")).astype(int)
red = np.abs(img - [217, 83, 79]).max(2) <= 25
gray = (np.abs(img[:, :, 0] - img[:, :, 1]) < 10) & (np.abs(img[:, :, 1] - img[:, :, 2]) < 10) & (img[:, :, 0] > 95) & (img[:, :, 0] < 140)
dots = red | gray
lab, n = ndimage.label(img.max(2) < 40)
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
tri = np.array(ndimage.center_of_mass(lab == (np.argmax(sizes) + 1)))[::-1]
starm = np.abs(img - [23, 104, 172]).max(2) <= 15
slab, sn = ndimage.label(starm)
ssz = ndimage.sum(starm, slab, range(1, sn + 1))
star = np.array(ndimage.center_of_mass(slab == (np.argmax(ssz) + 1)))[::-1]
yy, xx = np.nonzero(dots)
P = np.array([[xx.mean(), -yy.mean()], [tri[0], -tri[1]]])
best_cover = -1
for stop_name, W2 in (("21867", A), ("21873", B)):
    Wt = np.array([c4["H"].mean(0), W2])
    s = np.hypot(*(Wt[1] - Wt[0])) / np.hypot(*(P[1] - P[0]))
    tt = Wt[0] - s * P[0]
    ang = np.degrees(np.arctan2(*(Wt[1] - Wt[0])[::-1]) - np.arctan2(*(P[1] - P[0])[::-1]))
    pts = s * np.c_[xx, -yy] + tt
    cover = (cKDTree(pts).query(c4["H"])[0] <= 10).mean()
    print(f"  삼각형 = {stop_name}로 맞출 때 : 축척 {s:.3f} m/px, 남는 회전 {ang:+.1f}도, 건물 목록이 그림 점 10 m 안에 드는 비율 {cover * 100:.0f}%")
    if cover > best_cover and abs(ang) < 10:
        best_cover, s0, t0, tri_is = cover, s, tt, stop_name
C015 = s0 * np.array([star[0], -star[1]]) + t0
print(f"  삼각형은 {tri_is}로 본다(회전이 거의 없고 건물이 더 많이 맞는 쪽)")
print(f"  C015 추정 좌표 (EPSG:5179) {C015.round(1)}, 군집 중심에서 {np.hypot(*(C015 - c4['center'])):.0f} m")

# 도로망 위 경로 : 21867 → C015 → 21873 (방향 그래프). C015 주변 노드 중 길이가 1,077.39 m에 가장 가까운 곳도 본다
a_n = node_tree.query(A)[1]
b_n = node_tree.query(B)[1]
dA = dijkstra(fwd, indices=a_n)
dB = dijkstra(fwd.T.tocsr(), indices=b_n)
cand = node_tree.query_ball_point(C015, 80)
tot = dA[cand] + dB[cand]
c_star = node_tree.query(C015)[1]
print(f"  도로 경로 : 직접 21867→21873 {dA[b_n]:.1f} m / C015 추정점 경유 {dA[c_star] + dB[c_star]:.1f} m (보고서 375.72 / 1,077.39 m)")
best = cand[int(np.nanargmin(np.abs(tot - 1077.39)))]
print(f"  추정점 80 m 안에서 1,077.39 m에 가장 가까운 노드 : 경유 {dA[best] + dB[best]:.1f} m, 추정점에서 {np.hypot(*(xy[best] - C015)):.0f} m")
c_node = c_star
p1, _ = path_nodes(a_n, c_node, fwd)
p2, _ = path_nodes(c_node, b_n, fwd)
detour = xy[p1 + p2[1:]]
direct, _ = path_nodes(a_n, b_n, fwd)
detour_extra = (dA[c_node] + dB[c_node]) - dA[b_n]
print(f"  복원 경유 추가 거리 {detour_extra:.1f} m (보고서 +701.67 m)")

L08 = float(ctx.route.loc[ctx.route["이름"] == "관악08", "전체"].iloc[0])
line08 = route_line(g08, replace={("21867", "21873"): detour})
near4 = maeul_near(c4["center"])
print(f"\n[군집 4] 중심 500 m 안을 지나는 2022 마을버스 : {sorted(k.split('#')[0] for k in near4)}")
over_ex, sec_tot, by_ex = overlap(line08, c4["H"], c4["center"], near4, exclude=("관악08",))
over_in, _, by_in = overlap(line08, c4["H"], c4["center"], near4)
b4 = burden(L08 + 701.67, 1, over_ex)
b4_in = burden(L08 + 701.67, 1, over_in)
b08_now = burden(L08, 0, overlap(route_line(g08), c4["H"], c4["center"], near4, exclude=("관악08",))[0])
costs["4경유"] = b4
print(f"  경유안(노선 전체) : 길이 {L08:,.0f} + 701.67 = {b4['길이']:,.0f} m, 차량 {b4['차량']:.2f}대 → 운행 부담 {b4['운행']:.3f} | 군집 구간 {sec_tot:,.0f} m 중 겹침 {over_ex * 100:.1f}%(관악08 자신 제외) {({k: round(v) for k, v in by_ex.items() if v > 0})} | 신규 1곳 → {b4['신규부담']:.3f} | 운영 부담 {b4['운영부담']:.3f}")
print(f"    (관악08 자신을 넣으면 겹침 {over_in * 100:.1f}%, 운영 부담 {b4_in['운영부담']:.3f}) / 지금 관악08 : 차량 {b08_now['차량']:.2f}대, 운행 부담 {b08_now['운행']:.3f}")

# ---------------- 군집 4 : 정류장 자체의 점수 후보 ----------------
print("\n[군집 4 정류장 C015 자체]")
# (1) 증분 운영 부담 : 정류장을 넣어 바뀐 몫만 같은 세 항목으로
d_op = b4["운행"] - b08_now["운행"]
ov_d, sec_d, by_d = overlap(detour, c4["H"], c4["center"], near4, exclude=("관악08",))
inc = dict(운행=d_op, 겹침=ov_d, 신규부담=1 / M_STOPS)
inc["운영부담"] = (inc["운행"] + inc["겹침"] + inc["신규부담"]) / 3
dveh = 701.67 / MPM * 7 / 6 / HW
print(f"  (1) 증분 운영 부담 : 추가 차량 {dveh:.2f}대(지금 {b08_now['차량']:.2f} → {b4['차량']:.2f}), 운행 백분위 증가 {d_op:.3f} | 우회 구간 겹침 {ov_d * 100:.1f}% {({k: round(v) for k, v in by_d.items() if v > 0})} | 신규 1/28 = {1 / M_STOPS:.3f} → {inc['운영부담']:.3f}")

# (2) 기존 승객 손실 : 21867→21873 구간 재차 인원 x 추가 시간
h = pd.read_csv(base.HOURLY, encoding="cp949", dtype={"노선번호": str, "버스정류장ARS번호": str})
h = h[h["노선번호"] == "관악08"]
bc = [c for c in h.columns if c.endswith("승차총승객수")]
ac = [c for c in h.columns if c.endswith("하차총승객수")]
on = h.groupby("버스정류장ARS번호")[bc].sum().sum(axis=1) / 30
off = h.groupby("버스정류장ARS번호")[ac].sum().sum(axis=1) / 30
cnt = g08["STTN_NO"].value_counts()
seq = g08["STTN_NO"]
load = np.cumsum([(on.get(s, 0) - off.get(s, 0)) / cnt[s] for s in seq])
load_ab = float(load[iA[0]])
t_team = 2 + 26 / 60
t_ours = 701.67 / MPM + 20 / 60
print(f"  (2) 하루 승차 {on.sum():,.0f}명(노선 기준값 {float(ctx.route.loc[ctx.route['이름'] == '관악08', '하루 승차'].iloc[0]):,.0f}), 21867 → 21873 구간 재차 추정 하루 {load_ab:,.0f}명")
print(f"      기존 승객 손실 : 회당 추가 {t_team:.2f}분(보고서 가정) → 하루 {load_ab * t_team:,.0f}인·분 / 이 분석 속도 {t_ours:.2f}분 → {load_ab * t_ours:,.0f}인·분")
walk_save = 352.21 / (4000 / 60)
print(f"      주민 1회 걷기 절감(보고서 평균 352.21 m, 시속 4 km) {walk_save:.2f}분 → 손실을 갚으려면 주민 하루 {load_ab * t_team / walk_save:,.0f}회 이용(보고서 가정) 필요")

with open(geo.WORK / "eval.pkl", "wb") as f:
    pickle.dump(dict(base_ind={k: {kk: vv for kk, vv in v.items() if kk not in ("H", "t")} for k, v in base_ind.items()}, costs=costs, inc=inc,
                     load_ab=load_ab, t_team=t_team, t_ours=t_ours, walk_save=walk_save, b08_now=b08_now, b4_in=b4_in), f)
print("\n저장 : eval.pkl")
