"""군집 27 주변 도로가 마을버스가 다닐 수 있는 도로인지 2022년 자료로 확인한다.

  1. 군집 27 건물 300m 안 북악산로 링크의 등급, 차로, 제한, 용도 항목과 되돌아오는 링크 유무
  2. 2022-04-01 마을버스 정류장이 놓인 도로의 등급과 차로 수(북악산로와 비교할 기준)
  3. 북악산로 위의 정류장과, 군집 27에서 가까운 정류장의 노선

입력은 읽기만 하고 파일을 만들지 않는다. 표와 지도도 만들지 않고 값만 출력한다.
건물을 찾는 조건은 extract_cluster27_28.py가 고른 경우(datum 이동 있음, gradient, 단독+공동)와 같다.
"""
import re

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely.geometry import box
from sklearn.cluster import DBSCAN

import extract_cluster27_28 as ex

ROUTE_STOPS = ex.HERE.parents[2] / "rawfiles" / "2022년각월1일기준_서울시노선별정류소정보.csv"
DAY = "20220401"
TARGET_ROAD = "북악산로"
NEAR_BUILDING_M = 300
MATCH_M = 30                  # 정류장이 이 거리 안의 링크에 놓였다고 본다(분석자가 정한 값)
NEAR_STOPS = 12
EXPRESSWAY = ["101", "102"]   # 고속도로, 도시고속도로. 일반 정류장이 놓이지 않으므로 매칭에서 뺀다
ATTRS = ["ROAD_RANK", "ROAD_TYPE", "ROAD_USE", "LANES", "MULTI_LINK", "CONNECT", "MAX_SPD", "REST_VEH", "REST_W", "REST_H", "되돌아오는 링크"]


def route_type(no):
    """p2_bus_prot2/tools/build_nb02.py와 같은 번호 규칙이다(한글 + 숫자 = 마을)."""
    return "마을" if re.match(r"^[가-힣]+\d+", no) else "그 외"


def find_cluster27(targets, gu):
    jongno = gu[gu[max((c for c in gu.columns if c != "geometry"),
                       key=lambda c: int(gu[c].astype(str).str.contains("종로구").sum()))] == "종로구"].geometry.iloc[0]
    b = ex.read_buildings(box(*jongno.bounds))
    xy = ex.to_metric(b.geometry, ex.CRS_CASES["datum이동있음"])
    inside = gpd.GeoSeries(gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=ex.METRIC).within(jongno).to_numpy()
    z, slopes, tr, dem_crs = ex.read_dem()
    stops = ex.read_stops()
    pick = stops[stops["STDR_DE"] == DAY]
    dist = cKDTree(pick[["x", "y"]].to_numpy()).query(xy)[0]
    slope = ex.sample(xy, slopes["gradient"], tr, dem_crs)
    home = b["용도"].astype(str).isin(["단독주택", "공동주택"]).to_numpy()
    sel = np.flatnonzero(inside & home & (slope >= ex.SLOPE_MIN) & (dist > ex.DIST_MIN))
    lab = DBSCAN(eps=ex.EPS, min_samples=ex.MIN_SAMPLES).fit_predict(xy[sel])
    keep = lab >= 0
    d = pd.DataFrame({"i": sel[keep], "lab": lab[keep], "x": xy[sel[keep], 0], "y": xy[sel[keep], 1]})
    g = d.groupby("lab")[["x", "y"]].mean()
    near = g.index[np.argmin(np.hypot(g["x"] - targets.at[27, "x"], g["y"] - targets.at[27, "y"]))]
    m = d.loc[d["lab"] == near, "i"].to_numpy()
    print(f"\n[군집 27] 건물 {len(m)}개, 평균 경사 {slope[m].mean():.2f}도, 평균 정류장 거리 {dist[m].mean():.2f} m")
    return xy[m]


def values(part):
    for col in ATTRS:
        print(f"  {col} :", part[col].astype(str).value_counts().head(8).to_dict())


def read_route_stops(seoul):
    oa = pd.read_csv(ROUTE_STOPS, encoding="cp949", dtype=str,
                     usecols=["STDR_DE", "ROUTE_NM", "NODE_ID", "STTN_NO", "NODE_NM", "CRDNT_X", "CRDNT_Y"])
    oa = oa[oa["STDR_DE"] == DAY].copy()
    oa["경도"], oa["위도"] = pd.to_numeric(oa["CRDNT_X"], errors="coerce"), pd.to_numeric(oa["CRDNT_Y"], errors="coerce")
    oa = oa[(oa["경도"] > 120) & (oa["위도"] > 30)]
    p = gpd.GeoSeries(gpd.points_from_xy(oa["경도"], oa["위도"]), crs=4326, index=oa.index).to_crs(ex.METRIC)
    oa["x"], oa["y"] = p.x, p.y
    oa = oa[p.within(seoul)]
    oa["유형"] = oa["ROUTE_NM"].map(route_type)
    s = oa.groupby("NODE_ID").agg(정류장=("NODE_NM", "first"), ARS=("STTN_NO", "first"), x=("x", "first"), y=("y", "first"),
                                  마을=("유형", lambda v: (v == "마을").any()),
                                  노선=("ROUTE_NM", lambda v: " ".join(sorted(set(v))))).reset_index()
    print(f"\n[정류장 {DAY}] 서울 안 {len(s):,}개, 마을버스 정류장 {int(s['마을'].sum()):,}개, 마을버스 노선 {oa.loc[oa['유형'] == '마을', 'ROUTE_NM'].nunique()}개")
    return s


def match_stops(s, roads):
    usable = roads[~roads["ROAD_RANK"].isin(EXPRESSWAY)].reset_index(drop=True)
    pts = gpd.GeoSeries(gpd.points_from_xy(s["x"], s["y"]), crs=ex.METRIC)
    (src, hit), dist = usable.sindex.nearest(pts, return_all=False, return_distance=True)
    m = s.iloc[src].reset_index(drop=True)
    m["링크 거리"] = dist
    for col in ["ROAD_NAME", "ROAD_RANK", "LANES"]:
        m[col] = usable[col].to_numpy()[hit]
    return m


def road_of_maeul(m):
    print(f"\n=== 2022 마을버스 정류장이 놓인 도로 (링크 {MATCH_M} m 안 기준) ===")
    for label, part in (("마을버스 정류장", m[m["마을"]]), ("그 외 정류장", m[~m["마을"]])):
        on = part[part["링크 거리"] <= MATCH_M]
        print(f"[{label}] {len(part):,}개, 링크까지 중앙값 {part['링크 거리'].median():.1f} m, "
              f"{MATCH_M} m 안 {len(on) / len(part) * 100:.1f}%, 100 m 밖 {(part['링크 거리'] > 100).mean() * 100:.1f}%")
        print("  등급 % :", on["ROAD_RANK"].value_counts(normalize=True).mul(100).round(1).to_dict())
        print("  차로 % :", on["LANES"].astype(str).value_counts(normalize=True).mul(100).round(1).to_dict())
        same = (on["ROAD_RANK"] == "104") & (on["LANES"].astype(float) == 1)
        print(f"  북악산로와 같은 등급 104·1차로 : {same.mean() * 100:.1f}% ({int(same.sum()):,}개)")


def main():
    targets = ex.read_targets()
    gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
    seoul = gu.union_all()
    homes = find_cluster27(targets, gu)
    roads = ex.read_roads(box(*gu.total_bounds))
    pairs = set(zip(roads["F_NODE"], roads["T_NODE"]))
    roads["되돌아오는 링크"] = [(t, f) in pairs for f, t in zip(roads["F_NODE"], roads["T_NODE"])]
    roads["ROAD_RANK"] = roads["ROAD_RANK"].astype(str)

    named = roads[roads["ROAD_NAME"] == TARGET_ROAD]
    home_pts = gpd.GeoSeries(gpd.points_from_xy(homes[:, 0], homes[:, 1]), crs=ex.METRIC).union_all()
    near = named[named.distance(home_pts) <= NEAR_BUILDING_M]
    print(f"\n=== {TARGET_ROAD} : 서울 범위 링크 {len(named)}개, 길이 합 {named.length.sum():,.0f} m ===")
    values(named)
    print(f"--- 군집 27 건물 {NEAR_BUILDING_M} m 안 링크 {len(near)}개, 길이 합 {near.length.sum():,.0f} m ---")
    values(near)
    print("  REMARK :", near["REMARK"].astype(str).value_counts().head(5).to_dict())

    stops = read_route_stops(seoul)
    matched = match_stops(stops, roads)
    road_of_maeul(matched)

    on_road = matched[(matched["ROAD_NAME"] == TARGET_ROAD) & (matched["링크 거리"] <= MATCH_M)]
    print(f"\n=== {TARGET_ROAD} 링크 {MATCH_M} m 안 정류장 : {len(on_road)}개 ===")
    for _, r in on_road.iterrows():
        print(f"  {r['정류장']} ({r['ARS']}) / 링크 {r['링크 거리']:.0f} m / 마을 {r['마을']} / 노선 {r['노선']}")

    tree = cKDTree(homes)
    matched["건물 거리"] = tree.query(matched[["x", "y"]].to_numpy())[0]
    print(f"\n=== 군집 27 건물에서 가까운 정류장 {NEAR_STOPS}개 (직선) ===")
    for _, r in matched.nsmallest(NEAR_STOPS, "건물 거리").iterrows():
        print(f"  {r['건물 거리']:.0f} m : {r['정류장']} ({r['ARS']}) / 도로 {r['ROAD_NAME']} / 노선 {r['노선']}")


if __name__ == "__main__":
    main()
