"""앞선 p2 분석을 고지대 목적에 맞게 가져와 서울 전체로 계산하고, 군집의 지리 특성을 잰다.

A. 고지대 기준 재현(prot2 02) : 생활권 격자(정류장 500 m 안) 높이 상위 25%, 동·구 고지대 비율
B. 동 단위 고지대 분석 : 고지대 비율과 65세 이상, 정류장·노선, 마을버스 300 m 밖, 수요 대비 공급 잔차의 관계
C. 부암동·평창동 수요 대비 공급 잔차 검정(prot2 supply_test와 같은 식), 고지대 동 안의 위치
D. 높이 구간별 주거 건물 : 추정 인구, 65세 이상 추정, 정류장 접근
E. 군집 지리 특성 : 크기·모양, 고도 범위, 사면 방향, 지형 위치, 주변 미개발 비율, 도로, 경계, 이웃 군집
입력은 읽기만 하고 파일을 만들지 않는다. 값만 출력한다.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely
from pyproj import Transformer
from scipy import ndimage, stats
from scipy.spatial import cKDTree
from shapely.geometry import MultiPoint, box

import cluster2728_burden as bu
import cluster2728_demand as dm
import cluster2728_elev_elderly as ee
import cluster2728_vs_seoul as v

WALK = 300


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.minimum(np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p)))), 1)
    out = np.empty(len(p))
    out[o] = adj
    return out


def cells(z, tr, crs, seoul, stop_xy):
    rows, cols = np.nonzero(~np.isnan(z))
    x, y = tr.c + (cols + .5) * tr.a, tr.f + (rows + .5) * tr.e
    mx, my = Transformer.from_crs(crs, v.METRIC, always_xy=True).transform(x, y)
    keep = shapely.contains_xy(seoul, mx, my)
    return rows[keep], cols[keep], np.c_[mx[keep], my[keep]]


def spear(x, y):
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    rho, p = stats.spearmanr(d["x"], d["y"])
    return rho, p, len(d)


def within(x, y, gu):
    d = pd.DataFrame({"x": x, "y": y, "g": gu}).dropna()
    rx, ry = d["x"].rank(), d["y"].rank()
    a = rx - rx.groupby(d["g"]).transform("mean")
    b = ry - ry.groupby(d["g"]).transform("mean")
    return stats.pearsonr(a, b)[0]


def within_perm(x, y, gu, rng, N=9999):
    """구 안에서만 값을 섞는 순열 검정. 구 평균을 뺀 순위 상관의 양측 p를 낸다."""
    t = pd.DataFrame({"x": x, "y": y, "g": gu}).dropna().sort_values("g")
    rx, ry = t["x"].rank().to_numpy(float), t["y"].rank().to_numpy(float)
    g = t["g"].astype("category").cat.codes.to_numpy()
    a = rx - pd.Series(rx).groupby(g).transform("mean").to_numpy()
    b = ry - pd.Series(ry).groupby(g).transform("mean").to_numpy()
    norm = np.sqrt((a ** 2).sum() * (b ** 2).sum())
    obs = float((a * b).sum() / norm)
    idx = np.argsort(g + rng.random((N, len(g))), axis=1)
    perm = (a * b[idx]).sum(axis=1) / norm
    return obs, (int((np.abs(perm) >= abs(obs) - 1e-12).sum()) + 1) / (N + 1), len(t)


def supply_test(d, supply, demand, names):
    t = pd.DataFrame({"s": np.log1p(d[supply]), "x": np.log(d[demand].where(lambda s: s > 0))}).dropna()
    X = np.c_[np.ones(len(t)), t["x"]]
    y = t["s"].to_numpy()
    inv = np.linalg.inv(X.T @ X)
    beta = inv @ X.T @ y
    e = y - X @ beta
    h = np.einsum("ij,jk,ik->i", X, inv, X)
    n = len(y)
    tv = e / (np.sqrt((e @ e - e ** 2 / (1 - h)) / (n - 3)) * np.sqrt(1 - h))
    p = stats.t.cdf(tv, n - 3)
    out = {}
    for name in names:
        i = t.index.get_loc(name)
        out[name] = (np.exp(e[i]), tv[i], p[i], d.loc[name, supply], d.loc[name, demand])
    return out, beta[1], n, pd.Series(e, index=t.index)


def main():
    B = v.read_buildings()
    B["people"] = v.allocate_people(B)
    z, slopes, tr, crs = v.read_dem()
    gy, gx = np.gradient(z, abs(tr.e), abs(tr.a))
    assert tr.e < 0
    B["elev"], B["slope"] = v.sample(B["xy"], z, tr, crs), v.sample(B["xy"], slopes["gradient"], tr, crs)
    s = dm.read_stops()
    xy, routes, village, board = v.read_bus()
    assert np.allclose(xy, s[["x", "y"]].to_numpy())
    stop_tree = cKDTree(xy)
    B["stop_d"], stop_i = stop_tree.query(B["xy"])
    vil_mask = np.array([len(x) > 0 for x in village])
    vil_tree = cKDTree(xy[vil_mask])
    B["vil_d"] = vil_tree.query(B["xy"])[0]
    gu_geo = gpd.read_file(v.GU).to_crs(v.METRIC)
    seoul = shapely.union_all(gu_geo.geometry.to_numpy())

    night_all = ee.night_table()
    B["elderly"], code, geo = ee.attach_elderly(B, night_all)
    print(f"DEM 격자 간격 {abs(tr.a):.1f} m")

    # A. 고지대 기준
    rows, cols, cxy = cells(z, tr, crs, seoul, xy)
    cz = z[rows, cols]
    d_all, d_vil = stop_tree.query(cxy)[0], vil_tree.query(cxy)[0]
    live = d_all <= 500
    thr = float(np.percentile(cz[live], 75))
    print(f"\n=== A. 고지대 기준 재현 === 서울 격자 {len(cz):,}개, 생활권 {live.sum():,}개, 75% 높이 {thr:.1f} m (이전 보고서 60,634 / 50,251 / 48.2 m)")
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(cxy[:, 0], cxy[:, 1]), crs=v.METRIC)
    j = gpd.sjoin(pts, geo[["코드", "자치구", "geometry"]], predicate="within")
    j = j[~j.index.duplicated()]
    cell = pd.DataFrame({"코드": j["코드"].to_numpy(), "구": j["자치구"].to_numpy()}, index=j.index)
    cell["z"], cell["live"], cell["d_all"], cell["d_vil"] = cz[cell.index], live[cell.index], d_all[cell.index], d_vil[cell.index]
    lv = cell[cell["live"]]
    gu_high = (lv["z"] >= thr).groupby(lv["구"]).mean().sort_values(ascending=False)
    print("구 고지대 비율 상위 :", {k: round(float(x) * 100, 1) for k, x in gu_high.head(10).items()})
    print("팀 5개 구 :", {k: round(float(gu_high[k]) * 100, 1) for k in ["관악구", "서대문구", "성북구", "은평구", "종로구"]})

    # B. 동 표
    d = geo.set_index("코드")[["자치구", "동"]].copy()
    d["이름"] = d["자치구"] + " " + d["동"]
    g = lv.groupby("코드")
    d["고지대비율"] = g["z"].apply(lambda x: float((x >= thr).mean()))
    d["생활권높이"] = g["z"].median()
    d["마을300밖"] = g["d_vil"].apply(lambda x: float((x > WALK).mean()))
    d["정류장300밖"] = g["d_all"].apply(lambda x: float((x > WALK).mean()))
    h = np.flatnonzero(B["home"])
    hd = pd.DataFrame({"코드": code.to_numpy(), "stop": B["stop_d"][h], "vil": B["vil_d"][h], "elev": B["elev"][h], "pop": B["people"][h], "old": B["elderly"][h]}).dropna(subset=["코드"])
    hg = hd.groupby("코드")
    d["주거건물"] = hg.size()
    d["주거정류장300밖"] = hg["stop"].apply(lambda x: float((x > WALK).mean()))
    d["주거마을300밖"] = hg["vil"].apply(lambda x: float((x > WALK).mean()))
    d["주거고지대비율"] = hg["elev"].apply(lambda x: float((x >= thr).mean()))

    lp, bands = dm.read_lp()
    night = lp[lp["시간대구분"].isin(range(0, 6))].groupby("행정동코드")[["65세 이상", "총생활인구수"]].mean()
    day = lp[lp["시간대구분"].isin(range(10, 16))].groupby("행정동코드")[["65세 이상", "총생활인구수"]].mean()
    d["밤65"], d["밤인구"], d["낮65"], d["낮인구"] = night["65세 이상"], night["총생활인구수"], day["65세 이상"], day["총생활인구수"]
    d["밤65비율"], d["낮65비율"] = d["밤65"] / d["밤인구"], d["낮65"] / d["낮인구"]

    sp = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=v.METRIC)
    sj = gpd.sjoin(sp, geo[["코드", "geometry"]], predicate="within")
    sj = sj[~sj.index.duplicated()]
    r_all, r_vil, n_stop, n_vil, brd = {}, {}, {}, {}, {}
    for i, c in zip(sj.index, sj["코드"]):
        r_all.setdefault(c, set()).update(routes[i])
        r_vil.setdefault(c, set()).update(village[i])
        n_stop[c] = n_stop.get(c, 0) + 1
        n_vil[c] = n_vil.get(c, 0) + int(vil_mask[i])
        brd[c] = brd.get(c, 0.) + board[i]
    d["정류장수"], d["마을정류장수"] = pd.Series(n_stop), pd.Series(n_vil)
    d["노선수"], d["마을노선수"] = pd.Series({k: len(x) for k, x in r_all.items()}), pd.Series({k: len(x) for k, x in r_vil.items()})
    d["승하차"] = pd.Series(brd)
    d[["정류장수", "마을정류장수", "노선수", "마을노선수", "승하차"]] = d[["정류장수", "마을정류장수", "노선수", "마을노선수", "승하차"]].fillna(0)
    d["1인당승하차"] = d["승하차"] / d["밤인구"]
    d["고지대동"] = d["고지대비율"] > .25
    d["300밖65"] = d["낮65"] * d["마을300밖"]
    d = d.reset_index().set_index("이름")

    print(f"\n=== B. 동 단위 고지대 분석 === 행정동 {len(d)}개, 고지대 비율 있음 {d['고지대비율'].notna().sum()}개, 고지대 동(비율 25% 초과) {int(d['고지대동'].sum())}개")
    res = {}
    for k, (sup, dem_) in {"정류장(밤 인구 대비)": ("정류장수", "밤인구"), "노선(밤 인구 대비)": ("노선수", "밤인구"), "마을 정류장(낮 65세 이상 대비)": ("마을정류장수", "낮65"),
                          "마을 노선(낮 65세 이상 대비)": ("마을노선수", "낮65"), "정류장(낮 인구 대비)": ("정류장수", "낮인구"), "노선(낮 인구 대비)": ("노선수", "낮인구")}.items():
        res[k] = supply_test(d, sup, dem_, ["종로구 부암동", "종로구 평창동"])
        d["잔차 " + k] = res[k][3]
    items = [("밤 65세 이상 비율", "밤65비율"), ("낮 65세 이상 비율", "낮65비율"), ("밤 65세 이상 수", "밤65"), ("낮 65세 이상 수", "낮65"), ("밤 인구", "밤인구"),
             ("정류장 수", "정류장수"), ("마을 정류장 수", "마을정류장수"), ("노선 수", "노선수"), ("마을 노선 수", "마을노선수"), ("승하차 합", "승하차"), ("밤 인구 1인당 승하차", "1인당승하차"),
             ("마을버스 300 m 밖 비율(생활권 격자)", "마을300밖"), ("정류장 300 m 밖 비율(생활권 격자)", "정류장300밖"), ("마을버스 300 m 밖 비율(주거 건물)", "주거마을300밖"), ("정류장 300 m 밖 비율(주거 건물)", "주거정류장300밖"),
             ("마을버스 300 m 밖 낮 65세 이상(추정)", "300밖65")] + [("공급 잔차 : " + k, "잔차 " + k) for k in res]
    ps, rows_out = [], []
    H, L = d[d["고지대동"]], d[~d["고지대동"] & d["고지대비율"].notna()]
    for name, c in items:
        rho, p, n = spear(d["고지대비율"], d[c])
        wg = within(d["고지대비율"], d[c], d["자치구"])
        mw = stats.mannwhitneyu(H[c].dropna(), L[c].dropna()).pvalue
        rows_out.append((name, rho, p, wg, H[c].median(), L[c].median(), mw, n))
        ps += [p, mw]
    q = v.bh(ps)
    print("지표 : Spearman ρ(고지대 비율), p, q / 구 평균 뺀 ρ / 고지대 동 중앙값 vs 나머지 동 중앙값, MW p, q (BH 전체)")
    for i, (name, rho, p, wg, m1, m0, mw, n) in enumerate(rows_out):
        print(f"  {name} : ρ={rho:+.3f}, p={p:.4f}, q={q[2 * i]:.4f} / 구내 ρ={wg:+.3f} / {m1:,.3f} vs {m0:,.3f}, MW p={mw:.4f}, q={q[2 * i + 1]:.4f} (n={n})")

    rng = np.random.default_rng(20220401)
    for name, c in items:
        obs, p_perm, n_perm = within_perm(d["고지대비율"], d[c], d["자치구"], rng)
        print(f"  [구내순열] {name} : ρ={obs:+.3f}, p={p_perm:.4f}, n={n_perm}")

    hl = d[d["고지대비율"].notna()]
    print(f"고지대 동 합계 : 밤 65세 이상 {H['밤65'].sum():,.0f}명({H['밤65'].sum() / hl['밤65'].sum():.1%}), 마을버스 300 m 밖 낮 65세 이상 추정 {H['300밖65'].sum():,.0f}명({H['300밖65'].sum() / hl['300밖65'].sum():.1%}), 동 수 {len(H)}/{len(hl)}")

    print("\n=== C. 부암동·평창동 수요 대비 공급 (실제÷예상, 스튜던트화 잔차, 한쪽 p는 공급이 적은 쪽) ===")
    fam = []
    for k, (o, slope, n, _) in res.items():
        print(f"[{k}] 기울기 {slope:.3f}, 동 {n}개")
        for name, (ratio, t, p, sv, dv) in o.items():
            print(f"  {name} : 공급 {sv:,.0f}, 수요 {dv:,.0f}, 실제÷예상 {ratio:.3f}, t={t:+.2f}, p={p:.4f}")
            fam.append(p)
    print("Holm(12개) :", np.round(holm(fam), 4).tolist())
    for name in ["종로구 부암동", "종로구 평창동"]:
        print(f"\n[{name}] 고지대 비율 {d.loc[name, '고지대비율']:.3f}, 주거 건물 기준 {d.loc[name, '주거고지대비율']:.3f}, 생활권 높이 중앙값 {d.loc[name, '생활권높이']:.1f} m")
        for label, c in [("고지대 비율", "고지대비율"), ("밤 65세 이상 수", "밤65"), ("밤 65세 이상 비율", "밤65비율"), ("낮 65세 이상 수", "낮65"), ("정류장 수", "정류장수"), ("마을 정류장 수", "마을정류장수"), ("노선 수", "노선수"), ("마을 노선 수", "마을노선수"),
                         ("승하차 합", "승하차"), ("밤 인구 1인당 승하차", "1인당승하차"), ("마을버스 300 m 밖(격자)", "마을300밖"), ("정류장 300 m 밖(격자)", "정류장300밖"), ("마을버스 300 m 밖(주거)", "주거마을300밖"), ("정류장 300 m 밖(주거)", "주거정류장300밖"), ("마을버스 300 m 밖 낮 65세 이상", "300밖65")]:
            x = d.loc[name, c]
            others = d.drop(index=name)
            a = v.rank_test(x, others[c].to_numpy())
            b = v.rank_test(x, others[others["고지대동"]][c].to_numpy())
            print(f"  {label} : {x:,.3f} / 서울 중앙값 {a[2]:,.3f}, 백분위 {a[1] * 100:.1f}%(p={a[0]:.3f}) / 고지대 동 중앙값 {b[2]:,.3f}, 백분위 {b[1] * 100:.1f}%(p={b[0]:.3f})")

    # D. 높이 구간
    print("\n=== D. 높이 구간별 주거 건물 ===")
    hb = pd.DataFrame({"z": B["elev"][h], "pop": B["people"][h], "old": B["elderly"][h], "stop": B["stop_d"][h], "vil": B["vil_d"][h]}).dropna(subset=["z"])
    bins = [-np.inf, thr, 100, 150, np.inf]
    labs = [f"{thr:.0f} m 미만", f"{thr:.0f}–100 m", "100–150 m", "150 m 이상"]
    hb["구간"] = pd.cut(hb["z"], bins, labels=labs, right=False)
    for lab, x in hb.groupby("구간", observed=True):
        print(f"  {lab} : 주거 {len(x):,}개, 추정 인구 {x['pop'].sum():,.0f}명, 65세 이상 추정 {x['old'].sum():,.0f}명({x['old'].sum() / x['pop'].sum():.1%}), 정류장 평균 {x['stop'].mean():.0f} m, 정류장 300 m 밖 {(x['stop'] > WALK).mean():.1%}, 마을버스 300 m 밖 {(x['vil'] > WALK).mean():.1%}")

    # E. 지리 특성
    print("\n=== E. 군집 지리 특성 ===")
    valid = ~np.isnan(z)
    z0 = np.where(valid, z, 0.)
    r_cells = int(np.ceil(500 / abs(tr.a)))
    yy, xx = np.ogrid[-r_cells:r_cells + 1, -r_cells:r_cells + 1]
    disk = (xx ** 2 + yy ** 2 <= r_cells ** 2).astype(float)
    n_valid = ndimage.convolve(valid.astype(float), disk, mode="constant")
    mean_z = ndimage.convolve(z0, disk, mode="constant") / np.where(n_valid > 0, n_valid, np.nan)
    tpi = z - mean_z
    to_dem = Transformer.from_crs(v.METRIC, crs, always_xy=True)
    bx, by = to_dem.transform(B["xy"][:, 0], B["xy"][:, 1])
    br, bc = (np.floor((by - tr.f) / tr.e).astype(int), np.floor((bx - tr.c) / tr.a).astype(int))
    inside = (br >= 0) & (br < z.shape[0]) & (bc >= 0) & (bc < z.shape[1])
    count = np.zeros(z.shape)
    np.add.at(count, (br[inside], bc[inside]), 1)
    unbuilt = ndimage.convolve(((count == 0) & valid).astype(float), disk, mode="constant") / np.where(n_valid > 0, n_valid, np.nan)
    B["tpi"], B["unbuilt"] = v.sample(B["xy"], tpi, tr, crs), v.sample(B["xy"], unbuilt, tr, crs)
    aspect = np.degrees(np.arctan2(-gx, gy)) % 360            # 행은 남쪽으로 증가 : 낮아지는 쪽 = (-gx 동, +gy 북)
    names8 = ["북", "북동", "동", "남동", "남", "남서", "서", "북서"]

    mid, seg_len, lanes, node_xy, deg, graph = bu.roads(seoul)
    seg_tree = cKDTree(mid)
    road_d = seg_tree.query(B["xy"])[0]
    m = pd.read_csv(v.MASTER, encoding="cp949")
    m.columns = ["ID", "역", "호선", "위도", "경도"]
    m["위도"], m["경도"] = pd.to_numeric(m["위도"], errors="coerce"), pd.to_numeric(m["경도"], errors="coerce")
    m = m.dropna(subset=["위도", "경도"]).reset_index(drop=True)
    sub_xy = v.lonlat_xy(m["경도"], m["위도"])
    sub_tree = cKDTree(sub_xy)
    sub_z = v.sample(sub_xy, z, tr, crs)
    loc_a = pyogrio.read_dataframe(v.BLD, encoding="cp949", columns=["A4", "A5"], read_geometry=False)
    b_tree = cKDTree(B["xy"])
    home_i = np.flatnonzero(B["home"])
    locs = pd.read_csv(v.TEAM / "all_cluster_locations_202204.csv").set_index("군집번호")
    locs[["x", "y"]] = v.lonlat_xy(locs["경도"], locs["위도"])
    road_all = pyogrio.read_dataframe(bu.ROAD, encoding="cp949", columns=["ROAD_NAME", "LANES", "ROAD_RANK"],
                                      bbox=tuple(gpd.GeoSeries([box(*shapely.Point(locs.loc[27, ["x", "y"]].to_numpy(float)).buffer(4000).bounds)], crs=v.METRIC).to_crs(pyogrio.read_info(bu.ROAD, encoding="cp949")["crs"]).total_bounds)).to_crs(v.METRIC)
    c_all = {}
    for no, path in v.TEAM_LISTS.items():
        t = pd.read_csv(path, encoding="utf-8-sig")
        C = v.lonlat_xy(t["경도"], t["위도"])
        c_all[no] = C
        c0 = C.mean(axis=0)
        lon, lat = Transformer.from_crs(v.METRIC, 4326, always_xy=True).transform(c0[0], c0[1])
        hull = MultiPoint(C).convex_hull
        rect = hull.minimum_rotated_rectangle
        rc = np.array(rect.exterior.coords)
        e1, e2 = rc[1] - rc[0], rc[2] - rc[1]
        L1, L2 = np.hypot(*e1), np.hypot(*e2)
        long_edge = e1 if L1 >= L2 else e2
        az = np.degrees(np.arctan2(long_edge[0], long_edge[1])) % 180
        nn = cKDTree(C).query(C, k=2)[0][:, 1]
        cz_ = t["고도_m"].to_numpy(float)
        sl = t["경사도"].to_numpy(float)
        print(f"\n[군집 {no}] 중심 위도 {lat:.5f}, 경도 {lon:.5f}, 건물 {len(C)}개")
        print(f"  크기 : 동서 {np.ptp(C[:, 0]):.0f} m, 남북 {np.ptp(C[:, 1]):.0f} m, 볼록 껍질 면적 {hull.area / 1e4:.2f} ha, 긴축 {max(L1, L2):.0f} m / 짧은축 {min(L1, L2):.0f} m(방위 {az:.0f}도), 밀도 {len(C) / (hull.area / 1e4):.1f}채/ha, 이웃 건물 거리 평균 {nn.mean():.0f} m(최대 {nn.max():.0f} m)")
        print(f"  고도 : {cz_.min():.1f}–{cz_.max():.1f} m(높이차 {np.ptp(cz_):.1f} m), 경사 평균 {sl.mean():.2f}도, 최대 {sl.max():.2f}도")
        asp = v.sample(C, aspect, tr, crs)
        vx, vy = np.sin(np.radians(asp)), np.cos(np.radians(asp))
        mean_az = np.degrees(np.arctan2(vx.mean(), vy.mean())) % 360
        print(f"  사면 방향 : 평균 {mean_az:.0f}도({names8[int((mean_az + 22.5) // 45) % 8]}향), 일치도 {np.hypot(vx.mean(), vy.mean()):.2f}, 건물 분포 {pd.Series([names8[int((a + 22.5) // 45) % 8] for a in asp]).value_counts().to_dict()}")
        for label, arr, val in [("지형 위치 TPI(반경 500 m 평균 대비, m)", B["tpi"], v.sample(C, tpi, tr, crs)), ("주변 500 m 건물 없는 격자 비율", B["unbuilt"], v.sample(C, unbuilt, tr, crs)), ("표준노드링크까지 거리(m)", road_d, seg_tree.query(C)[0])]:
            a = v.rank_test(float(np.nanmean(val)), arr[home_i])
            print(f"  {label} : 평균 {np.nanmean(val):.3f}, 서울 주거 건물 중앙값 {a[2]:.3f}, 백분위 {a[1] * 100:.1f}%, p={a[0]:.4f}")
        seg = shapely.distance(road_all.geometry.to_numpy()[:, None], shapely.points(C)[None, :])
        near = road_all.iloc[seg.argmin(axis=0)]
        print(f"  가까운 도로 : {near['ROAD_NAME'].fillna('이름 없음').value_counts().head(4).to_dict()}, 차로 {pd.to_numeric(near['LANES'], errors='coerce').value_counts().to_dict()}")
        ids = stop_tree.query(C)[1]
        print(f"  최근접 정류장 : {s.loc[ids, 'STTN_NM'].value_counts().head(4).to_dict()}")
        sd, si = sub_tree.query(c0, k=8)
        seen, out = set(), []
        for a, b in zip(sd, si):
            if m.loc[b, "역"] not in seen:
                seen.add(m.loc[b, "역"])
                out.append(f"{m.loc[b, '역']} {a:.0f} m(고도차 {cz_.mean() - sub_z[b]:.0f} m)")
            if len(out) == 3:
                break
        print("  가까운 지하철역 :", ", ".join(out))
        pts_c = gpd.GeoDataFrame(geometry=gpd.points_from_xy(C[:, 0], C[:, 1]), crs=v.METRIC)
        print("  행정동 :", gpd.sjoin(pts_c, geo[["동", "geometry"]], predicate="within")["동"].value_counts().to_dict())
        dist, ii = b_tree.query(C)
        ok = dist <= 15
        idx = ii[ok]
        print(f"  팀 목록과 15 m 안에서 짝지은 건물 {ok.sum()}개 : 법정동 {loc_a['A4'].iloc[idx].value_counts().head(3).to_dict()}, 용도 {pd.Series(B['use'][idx]).value_counts().to_dict()}, 승인연도 중앙값 {np.nanmedian(B['year'][idx]):.0f}(결측 {np.mean(np.isnan(B['year'][idx])):.0%}), 연면적 중앙값 {np.nanmedian(B['area'][idx]):.0f}㎡")
        gd = {r["SIGUNGU_NM"] if "SIGUNGU_NM" in gu_geo.columns else str(k): float(shapely.distance(r.geometry, shapely.Point(c0))) for k, r in gu_geo.iterrows()}
        print("  가까운 구 경계(m) :", {k: round(x) for k, x in sorted(gd.items(), key=lambda y: y[1])[:4]})
        other = locs.drop(index=no)
        dd = np.hypot(other["x"] - c0[0], other["y"] - c0[1]).sort_values().head(4)
        print("  가까운 팀 군집 :", {f"{i}({locs.loc[i, '군집ID']}, 건물 {locs.loc[i, '취약건물수']}개)": round(float(x)) for i, x in dd.items()})
    print(f"\n군집 27–28 건물 최소 거리 {cKDTree(c_all[27]).query(c_all[28])[0].min():.0f} m, 중심 거리 {np.hypot(*(c_all[27].mean(axis=0) - c_all[28].mean(axis=0))):.0f} m")
    v.log("끝")


if __name__ == "__main__":
    main()
