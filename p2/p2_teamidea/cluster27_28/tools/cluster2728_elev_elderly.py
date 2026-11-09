"""주거 건물이 있는 곳만 놓고 군집 27·28의 고도와 65세 이상 인구를 서울과 비교한다.

고도는 건물 단위 선정 조건(주거, 경사, 정류장 거리)이 아니므로 이번에는 판정에 넣는다.
1) 건물 단위 : 군집 건물의 평균 고도가 다른 지역 주거 건물의 고도 분포에서 어디에 있는가
2) 지점 단위 : 군집 모양(300/500 m)을 서울 격자로 옮기되, 모양 안에 주거 건물이 1개 이상인 곳만 참조
   65세 이상 추정 = 건물별 추정 인구 × 그 행정동의 밤 시간 65세 이상 비율
3) 행정동 단위 : 주거 건물이 있는 행정동끼리 평균 고도와 65세 이상 생활인구(실측)를 비교
입력은 읽기만 하고 파일을 만들지 않는다. 값만 출력한다.
"""
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree

import cluster2728_vs_seoul as v

ELEV, OLD_NAME = "평균 고도(m)", "65세 이상 추정 인구"
OLD = ["남자65세부터69세생활인구수", "남자70세이상생활인구수", "여자65세부터69세생활인구수", "여자70세이상생활인구수"]


def night_table():
    with zipfile.ZipFile(v.LP_ZIP) as z, z.open("LOCAL_PEOPLE_DONG_202204.csv") as f:
        lp = pd.read_csv(f, encoding="utf-8-sig", usecols=["시간대구분", "행정동코드", "총생활인구수"] + OLD,
                         dtype={"행정동코드": str}, index_col=False)
    lp["고령"] = lp[OLD].sum(axis=1)
    return lp[lp["시간대구분"].isin(range(0, 6))].groupby("행정동코드")[["고령", "총생활인구수"]].mean()


def attach_elderly(B, night):
    geo = gpd.read_file(v.DONG_GEO).to_crs(v.METRIC)
    geo["코드"] = geo["adm_cd2"].astype(str).str[:8]
    parts = geo["adm_nm"].str.split(" ", expand=True)
    geo["자치구"], geo["동"] = parts[1], parts[2]
    h = np.flatnonzero(B["home"])
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(B["xy"][h, 0], B["xy"][h, 1]), crs=v.METRIC)
    j = gpd.sjoin(pts, geo[["코드", "geometry"]], predicate="within")
    j = j[~j.index.duplicated()]
    code = pd.Series(index=np.arange(len(h)), dtype=object)
    code.loc[j.index] = j["코드"].to_numpy()

    dong_share = night["고령"] / night["총생활인구수"]
    gu = night.groupby(night.index.str[:5]).sum()
    gu_share = gu["고령"] / gu["총생활인구수"]
    seoul_share = night["고령"].sum() / night["총생활인구수"].sum()
    share = code.map(dong_share)
    n_dong = int(share.notna().sum())
    share = share.fillna(code.str[:5].map(gu_share))
    n_gu = int(share.notna().sum()) - n_dong
    share = share.fillna(seoul_share)
    print(f"주거 건물 {len(h):,}개 : 행정동 비율 {n_dong:,}개, 구 비율로 대체 {n_gu:,}개, 서울 비율로 대체 {len(h) - n_dong - n_gu:,}개")
    elderly = np.zeros(len(B["xy"]))
    elderly[h] = B["people"][h] * share.to_numpy()
    print(f"서울 65세 이상 추정 합 {elderly.sum():,.0f}명 (배분 인구 {B['people'].sum():,.0f}명의 {elderly.sum() / B['people'].sum():.1%})")
    return elderly, code, geo


def bh_two(a, b):
    return v.bh([a, b])


def building_level(B):
    print("\n=== 1. 건물 단위 고도 : 주거 건물만 ===")
    home = np.flatnonzero(B["home"] & ~np.isnan(B["elev"]))
    for no, path in v.TEAM_LISTS.items():
        t = pd.read_csv(path, encoding="utf-8-sig")
        C = v.lonlat_xy(t["경도"], t["위도"])
        near = cKDTree(C).query(B["xy"][home])[0] <= 300     # 군집 주변 300 m는 '다른 지역'에서 뺀다
        ref = B["elev"][home][~near]
        cl = t["고도_m"].to_numpy(float)
        p, pct, med, n = v.rank_test(cl.mean(), ref)
        print(f"[군집 {no}] 건물 {len(cl)}개 평균 {cl.mean():.1f} m (범위 {cl.min():.1f}–{cl.max():.1f}), 참조 주거 건물 {n:,}개 중앙값 {med:.1f} m, "
              f"상위 {100 - pct * 100:.2f}%, 양측 p={p:.4f}")
        print(f"   참조 분위 90/95/99% = {np.round(np.percentile(ref, [90, 95, 99]), 1)}, 군집 평균보다 높은 주거 건물 {(ref > cl.mean()).sum():,}개")


def dong_level(B, code, geo, night):
    print("\n=== 3. 행정동 단위 : 주거 건물이 있는 행정동 ===")
    h = np.flatnonzero(B["home"])
    s = pd.DataFrame({"코드": code.to_numpy(), "고도": B["elev"][h]}).dropna(subset=["코드"])
    g = s.groupby("코드")["고도"].agg(["mean", "size"])
    d = geo.set_index("코드")[["자치구", "동"]].join(g).join(night)
    d = d[d["size"].fillna(0) > 0]
    names = ["주거 건물 평균 고도(m)", "65세 이상 생활인구(밤, 명)"]
    print(f"주거 건물이 있는 행정동 {len(d)}개, 생활인구까지 있는 행정동 {d['고령'].notna().sum()}개")
    for name in v.DONGS:
        m = (d["자치구"] == "종로구") & (d["동"] == name)
        a = v.rank_test(float(d.loc[m, "mean"].iloc[0]), d.loc[~m, "mean"].to_numpy())
        b = v.rank_test(float(d.loc[m, "고령"].iloc[0]), d.loc[~m, "고령"].to_numpy())
        q = v.bh([a[0], b[0]])
        for label, val, r, qv in zip(names, [d.loc[m, "mean"].iloc[0], d.loc[m, "고령"].iloc[0]], [a, b], q):
            print(f"{name} {label} : 값 {val:,.1f}, 중앙값 {r[2]:,.1f}, 백분위 {r[1] * 100:.1f}%, p={r[0]:.4f}, 두 항목 BH q={qv:.4f} (참조 {r[3]}곳)")


def patch():
    old_feats, old_report = v.feats, v.report

    def feats(bi, si, B, S):
        h = bi[B["home"][bi]]
        return old_feats(bi, si, B, S) + [float(B["elderly"][h].sum())]

    def report(title, names, select, v0, ref):
        hits = old_report(title, names, select, v0, ref)
        for k, n in enumerate(names):
            r = ref[:, k][~np.isnan(ref[:, k])]
            if len(r) and not np.isnan(v0[k]):
                q5, q25, q50, q75, q95 = np.percentile(r, [5, 25, 50, 75, 95])
                print(f"    [분포] {n} : 값 {v0[k]:,.3f} / 5% {q5:,.3f} / 25% {q25:,.3f} / 50% {q50:,.3f} / 75% {q75:,.3f} / 95% {q95:,.3f} / 큰 순서 {(r > v0[k]).sum() + 1:,}위 / {len(r):,}곳")
        i, j = names.index(ELEV), names.index(OLD_NAME)
        a, b = v.rank_test(v0[i], ref[:, i]), v.rank_test(v0[j], ref[:, j])
        q = v.bh([a[0], b[0]])
        print(f"  [요청 2개] 고도 {v0[i]:.1f} m (중앙값 {a[2]:.1f}, 백분위 {a[1] * 100:.1f}%, p={a[0]:.4f}, q={q[0]:.4f}) / "
              f"65세 이상 {v0[j]:,.0f}명 (중앙값 {b[2]:,.0f}, 백분위 {b[1] * 100:.1f}%, p={b[0]:.4f}, q={q[1]:.4f})")
        return hits

    v.feats, v.report = feats, report
    v.MIN_HOMES = 1
    v.FEATURES[0] = (ELEV, False)        # 고도는 건물 선정 조건이 아니다
    v.FEATURES.append((OLD_NAME, False))


def main():
    B = v.read_buildings()
    B["people"] = v.allocate_people(B)
    z, slopes, tr, crs = v.read_dem()
    B["elev"], B["slope"] = v.sample(B["xy"], z, tr, crs), v.sample(B["xy"], slopes["gradient"], tr, crs)
    xy, routes, village, board = v.read_bus()
    S = {"xy": xy, "routes": routes, "village": village, "board": board}
    B["stop_d"] = cKDTree(xy).query(B["xy"])[0]
    B["sub_d"] = cKDTree(v.read_subway()).query(B["xy"])[0]

    night = night_table()
    B["elderly"], code, geo = attach_elderly(B, night)
    building_level(B)
    print("\n=== 2. 지점 단위 : 모양 안 주거 건물 1개 이상 ===")
    patch()
    seoul = shapely.union_all(gpd.read_file(v.GU).to_crs(v.METRIC).geometry.to_numpy())
    v.site_analysis(B, S, seoul)
    dong_level(B, code, geo, night)
    v.log("끝")


if __name__ == "__main__":
    main()
