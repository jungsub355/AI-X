"""군집 4 정류장 C015 : 기존 노선이 경유할 때의 이득과 손실.

이득
  1. 주민 : 걷는 시간·오르막 감소(Tobler, DEM 90 m). 도로 거리는 보고서 평균(지금 491.56 m, C015 뒤 139.35 m)에 맞춘 비율로 직선 거리를 늘려 쓴다
  2. 범위 : C015 300 m 안 인구, 그중 지금 300 m 안에 정류장이 없는 인구(신규 포함), 취약 건물 300 m 안 수
  3. 수요·수입 : 승차 ÷ 300 m 인구 비율(서울 마을버스 정류장 10/50/90% = 0.021/0.06/0.139, 팀 v5와 같음)과 관악08 자기 정류장의 비율
  4. 노선 : km당 승차 변화, 고령 주민 추정(관악구 65세 이상 비율)
손실
  기존 승객 시간(관악08, 참고로 506), 추가 운행 원가(457,040원/대·일, 팀 v5와 같음)
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
sys.path.insert(1, str(geo.TOOLS27))
import cluster27_baseline_hubs as base  # noqa: E402
import cluster27_route_search as rs  # noqa: E402
import reproduce_clusters as rc  # noqa: E402

E = pickle.load(open(geo.WORK / "eval.pkl", "rb"))
ctx = pickle.load(open(geo.CTX27, "rb"))
C015 = np.array([949120.6, 1941210.4])            # s4_eval.py : 그림 11 맞춤(삼각형 = 21873)
RATIO = {"낮음(10%)": 0.021, "중간(50%)": 0.06, "높음(90%)": 0.139}
FARE, COST_DAY = 900, 457040
V, HW = 14.33, 9.76
MPM = V * 1000 / 60
ELDER_SHARE = 80686 / 500336                      # 관악구 65세 이상 ÷ 인구, 교재 1.3 seoul_people.csv 2022.1/4
out = {}

t, H = geo.homes(4)
z, slopes, tr, dem_crs = rc.load_slope_elev()
st = rc.load_stops()
st = st[st["STDR_DE"] == "20220401"]
sxy_all = st.drop_duplicates("STTN_NO")[["x", "y"]].to_numpy()
stop_xy = st.drop_duplicates("STTN_NO").set_index("STTN_NO")[["x", "y"]]

# ---------- 1. 주민 : 걷는 시간·오르막 ----------
zh = rc.sample(H, z, tr, dem_crs)
s0 = stop_xy.loc[t["최근접정류장ARS"]].to_numpy()
z0 = rc.sample(s0, z, tr, dem_crs)
zc = float(rc.sample(C015[None, :], z, tr, dem_crs)[0])
d0 = t["최근접정류장거리_m"].to_numpy()
d1 = np.hypot(*(H - C015).T)
k0 = 491.56 / d0.mean()
lo, hi = 0.5, 5.0
for _ in range(60):
    k1 = (lo + hi) / 2
    if np.minimum(k0 * d0, k1 * d1).mean() > 139.35:
        hi = k1
    else:
        lo = k1
use_c = k1 * d1 < k0 * d0
w0, w1 = k0 * d0, np.where(use_c, k1 * d1, k0 * d0)
dz0 = zh - z0
dz1 = np.where(use_c, zh - zc, dz0)
t0 = rs.tobler_minutes(w0, dz0)
t1 = rs.tobler_minutes(w1, dz1)
save = t0 - t1
print(f"[주민] 건물 151개, 도로/직선 비율 지금 {k0:.3f}, C015 {k1:.3f} → 평균 도로 거리 {w0.mean():.1f} → {w1.mean():.1f} m (보고서 491.56 → 139.35)")
print(f"  C015가 가장 가까워지는 건물 {use_c.sum()}개, C015 고도 {zc:.1f} m")
print(f"  편도 걷는 시간(Tobler, 오르내림 평균) {t0.mean():.2f} → {t1.mean():.2f}분, 절감 평균 {save.mean():.2f}분(중앙값 {np.median(save):.2f}), 왕복 {2 * save.mean():.2f}분")
print(f"  왕복 오르막 합(|고도 차|) {np.abs(dz0).mean():.2f} → {np.abs(dz1).mean():.2f} m / 집까지 오르막 10 m 넘는 건물 {(dz0 > 10).sum()} → {(dz1 > 10).sum()}개")
out["walk"] = dict(t0=t0.mean(), t1=t1.mean(), save=save.mean(), climb0=np.abs(dz0).mean(), climb1=np.abs(dz1).mean(), n_use=int(use_c.sum()),
                   up10_0=int((dz0 > 10).sum()), up10_1=int((dz1 > 10).sum()), d0=w0.mean(), d1=w1.mean())

# ---------- 2. 범위 ----------
tree, people = ctx.tree, ctx.people
bxy = tree.data
idx = np.array(tree.query_ball_point(C015, 300.0), int)
near_stop = cKDTree(sxy_all).query(bxy[idx])[0]
pop300 = float(people[idx].sum())
new_mask = near_stop > 300
pop_new = float(people[idx[new_mask]].sum())
home_pop = people[tree.query(H)[1]]
print(f"\n[범위] C015 300 m 안 주거 인구 {pop300:,.0f}명, 그중 지금 300 m 안에 정류장이 없는 인구(신규 포함) {pop_new:,.0f}명")
print(f"  취약 건물 151개 : 정류장 300 m 안 0개 → C015 직선 300 m 안 {(d1 <= 300).sum()}개, 보고서 도로 300 m 안 146개 / 취약 건물 추정 주민 {home_pop.sum():,.0f}명")
print(f"  고령 추정(관악구 65세 이상 비율 {ELDER_SHARE * 100:.1f}%) : 300 m 안 {pop300 * ELDER_SHARE:,.0f}명, 신규 포함 {pop_new * ELDER_SHARE:,.0f}명, 취약 건물 {home_pop.sum() * ELDER_SHARE:,.0f}명")
out["cover"] = dict(pop300=pop300, pop_new=pop_new, n300=int((d1 <= 300).sum()), home_pop=float(home_pop.sum()), elder_share=ELDER_SHARE)

# ---------- 3. 수요·수입 ----------
h = pd.read_csv(base.HOURLY, encoding="cp949", dtype={"노선번호": str, "버스정류장ARS번호": str})
bc = [c for c in h.columns if c.endswith("승차총승객수")]
ac = [c for c in h.columns if c.endswith("하차총승객수")]
oa = ctx.oa
g08 = oa[oa["ROUTE_NM"] == "관악08"].sort_values("순번").reset_index(drop=True)
h08 = h[h["노선번호"] == "관악08"]
on08 = h08.groupby("버스정류장ARS번호")[bc].sum().sum(axis=1) / 30
r08 = []
for ars, grp in g08.drop_duplicates("STTN_NO").groupby("STTN_NO"):
    p = people[tree.query_ball_point(grp[["x", "y"]].to_numpy()[0], 300.0)].sum()
    if p > 200:
        r08.append(on08.get(ars, 0) / p)
r08 = np.array(r08)
RATIO["관악08 정류장 중앙값"] = float(np.median(r08))
print(f"\n[수요] 관악08 정류장(300 m 인구 200명 넘는 {len(r08)}곳) 승차 ÷ 인구 10/50/90% : {np.percentile(r08, [10, 50, 90]).round(3)}")
L08 = float(ctx.route.loc[ctx.route["이름"] == "관악08", "전체"].iloc[0])
ride08 = float(ctx.route.loc[ctx.route["이름"] == "관악08", "하루 승차"].iloc[0])
dveh = 701.67 / MPM * 7 / 6 / HW
add_cost = dveh * COST_DAY
print(f"  추가 차량 {dveh:.2f}대 → 추가 원가 하루 {add_cost:,.0f}원, 요금 {FARE}원이면 손익분기 신규 승차 하루 {add_cost / FARE:,.0f}명")
dem = {}
for k, r in RATIO.items():
    b_all, b_new = pop300 * r, pop_new * r
    dem[k] = dict(C015승차=b_all, 신규승차=b_new, 수입=b_new * FARE, 회수율=b_new * FARE / add_cost,
                  km당=(ride08 + b_new) / ((L08 + 701.67) / 1000))
    print(f"  {k} {r:.3f} : C015 하루 승차 {b_all:,.0f}명(신규 {b_new:,.0f}명) → 신규 수입 {b_new * FARE:,.0f}원/일, 추가 원가 회수율 {b_new * FARE / add_cost * 100:.0f}%, km당 승차 {ride08 / (L08 / 1000):.1f} → {dem[k]['km당']:.1f}")
out["demand"] = dict(ratio=RATIO, dem=dem, add_cost=add_cost, dveh=dveh, ride08=ride08, L08=L08, r08=np.percentile(r08, [10, 50, 90]))

# ---------- 4. 손실과 순이득(시간) ----------
loss_team, loss_ours = E["load_ab"] * E["t_team"], E["load_ab"] * E["t_ours"]
print(f"\n[시간 수지] 기존 승객 손실 하루 {loss_team:,.0f}인·분(회당 2.43분) / {loss_ours:,.0f}인·분(회당 {E['t_ours']:.2f}분)")
for k, d in dem.items():
    gain = 2 * d["C015승차"] * save.mean()          # 승차와 하차 모두 C015에서 걷는 거리가 준다
    print(f"  {k} : 주민 이득 하루 {gain:,.0f}인·분 (승차 {d['C015승차']:,.0f}명 x 2 x {save.mean():.2f}분) → 손실 대비 {gain / loss_team:.2f}배 / {gain / loss_ours:.2f}배")
    d["시간이득"] = gain
need = loss_team / (2 * save.mean())
print(f"  손실을 넘으려면 C015 하루 승차 {need:,.0f}명 이상(회당 2.43분) / {loss_ours / (2 * save.mean()):,.0f}명 이상(회당 {E['t_ours']:.2f}분). 필요한 승차 ÷ 300 m 인구 비율 {need / pop300:.3f}")
out["loss"] = dict(team=loss_team, ours=loss_ours, need=need, need_ours=loss_ours / (2 * save.mean()))

# 참고 : 506(간선) 21209 → 21208, +1,046.07 m
g506 = oa[oa["ROUTE_NM"] == "506"].sort_values("순번").reset_index(drop=True)
h506 = h[h["노선번호"] == "506"]
on5 = h506.groupby("버스정류장ARS번호")[bc].sum().sum(axis=1) / 30
off5 = h506.groupby("버스정류장ARS번호")[ac].sum().sum(axis=1) / 30
cnt = g506["STTN_NO"].value_counts()
load5 = np.cumsum([(on5.get(s, 0) - off5.get(s, 0)) / cnt[s] for s in g506["STTN_NO"]])
ia = g506.index[g506["STTN_NO"] == "21209"].tolist()
l5 = float(load5[ia[0]]) if ia else np.nan
t5 = 1046.07 / (20000 / 60) + 20 / 60
print(f"\n[참고 506] 하루 승차 {on5.sum():,.0f}명, 21209 → 21208 재차 추정 {l5:,.0f}명, 회당 +{t5:.2f}분(시속 20 km, 정차 20초) → 손실 하루 {l5 * t5:,.0f}인·분")
out["c506"] = dict(ride=float(on5.sum()), load=l5, t=t5, loss=l5 * t5)
out["E"] = {k: E[k] for k in ("load_ab", "t_team", "t_ours", "inc", "b08_now", "costs")}
pickle.dump(out, open(geo.WORK / "benefit.pkl", "wb"))
print("\n저장 : benefit.pkl")
