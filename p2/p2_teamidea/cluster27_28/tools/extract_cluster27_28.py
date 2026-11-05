"""군집 27·28의 건물을 찾고, 표준노드링크 도로망과 연결한다.

군집을 새로 만들지 않는다. 폴더 CSV(최신)의 중심 좌표와 건물 수(군집 27 = 9개, 군집 28 = 70개)를
정답으로 놓고, 같은 조건의 건물을 두 중심 주변에서 찾아 대조한다.
조건 : 종로구 주거 건물, 경사도 10도 이상, 최근접 정류장 300m 초과, DBSCAN 반경 200m, 최소 표본 5.
보고서에 적히지 않은 건물 좌표 변환, 정류장 기준 월, 경사도 식, 주거 범위는 소수 경우로 맞춰 본다.

입력은 읽기만 한다. 만드는 파일은 ../outputs/ 의 지도 html, 그림 png 뿐이다.
"""
import itertools
import os
import sys
from pathlib import Path

import folium
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyogrio
import rasterio
from dotenv import load_dotenv
from pyproj import Transformer
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapely.geometry import box
from sklearn.cluster import DBSCAN

if hasattr(sys.stdout, "reconfigure"):      # 노트북 커널의 출력에는 없다
    sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 300)
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "outputs"
SCHEME = HERE.parents[1] / "scheme_team"
DATA = SCHEME / "데이터(공유용)"
BLD = DATA / "buildings_2022" / "AL_11_D010_20221203.shp"
GU = DATA / "boundary_2022" / "bnd_sigungu_11_2022_4Q.shp"
DEM = DATA / "dem" / "seoul_dem_2022.tif"
STOPS = next(DATA.glob("2022년각월1일기준_서울시버스정류소위치정보*.csv"))
TARGET = SCHEME / "all_cluster_locations_202204.csv"
ROAD_ZIP = HERE.parents[2] / "rawfiles" / "[2022-05-11]NODELINKDATA.zip"
ROAD = f"zip://{ROAD_ZIP.as_posix()}!MOCT_LINK.shp"

METRIC = 5179
PAD = 3000                                   # 두 중심 주변 읽을 범위(m)
SLOPE_MIN, DIST_MIN, EPS, MIN_SAMPLES = 10.0, 300.0, 200.0, 5
BASE = ("+proj=tmerc +lat_0=38 +lon_0=127.0028902777778 +k=1 +x_0=200000 "
        "+y_0=500000 +ellps=bessel +units=m +no_defs")
CRS_CASES = {
    "prj그대로": None,
    "datum이동있음": BASE + " +towgs84=-115.80,474.99,674.11,1.16,-2.31,-1.63,6.43",
    "datum이동없음": BASE + " +towgs84=0,0,0,0,0,0,0",
}
COLOR = {27: "#d62728", 28: "#1f77b4"}
USE_COLOR = {"단독주택": "#f2b134", "공동주택": "#e8743b", "제1종근린생활시설": "#19a979", "제2종근린생활시설": "#0b7a5a",
             "교육연구시설": "#945ecf", "노유자시설": "#ed4a7b", "종교시설": "#13a4b4", "문화및집회시설": "#525df4", "업무시설": "#4a6078"}


def read_targets():
    t = pd.read_csv(TARGET, dtype={"정류장ARS": str}).set_index("군집번호").loc[[27, 28]]
    p = gpd.GeoSeries(gpd.points_from_xy(t["경도"], t["위도"]), crs=4326, index=t.index).to_crs(METRIC)
    t["x"], t["y"] = p.x, p.y
    print("=== 정답(폴더 CSV) ===\n", t[["군집ID", "개선순위", "취약건물수", "위도", "경도", "인근정류장"]].to_string())
    return t


def read_buildings(area):
    crs = pyogrio.read_info(BLD, encoding="cp949")["crs"]
    bbox = tuple(gpd.GeoSeries([area], crs=METRIC).to_crs(crs).total_bounds)
    b = pyogrio.read_dataframe(BLD, bbox=bbox, encoding="cp949")
    print(f"\n[건물] 주변 {len(b)}개")
    b["geometry"] = b.geometry.centroid
    # 1차 실행에서 값을 보고 정한 열이다. 이 파일에는 건물명 열이 없다.
    return b.rename(columns={"A4": "법정동", "A5": "지번", "A9": "용도", "A11": "구조", "A13": "사용승인일", "A14": "연면적"})


def to_metric(points, crs_text):
    s = points if crs_text is None else points.set_crs(crs_text, allow_override=True)
    m = s.to_crs(METRIC)
    return np.c_[m.x.to_numpy(), m.y.to_numpy()]


def read_dem():
    with rasterio.open(DEM) as src:
        print("\n[DEM] crs", src.crs, "크기", src.shape, "해상도", src.res, "nodata", src.nodata)
        z = src.read(1, masked=True).astype("float64").filled(np.nan)
        tr, crs = src.transform, src.crs
        lat = src.xy(src.height // 2, src.width // 2)[1]
    dx, dy = abs(tr.a), abs(tr.e)
    if crs.is_geographic:
        dx, dy = dx * 111320 * np.cos(np.radians(lat)), dy * 110574
    print(f"[DEM] 격자 간격 약 {dx:.1f} x {dy:.1f} m")
    gy, gx = np.gradient(z, dy, dx)
    slopes = {"gradient": np.degrees(np.arctan(np.hypot(gx, gy))),
              "horn": np.degrees(np.arctan(np.hypot(ndimage.sobel(z, axis=1) / (8 * dx),
                                                    ndimage.sobel(z, axis=0) / (8 * dy))))}
    return z, slopes, tr, crs


def sample(xy, grid, tr, crs):
    x, y = Transformer.from_crs(METRIC, crs, always_xy=True).transform(xy[:, 0], xy[:, 1])
    r, c = rasterio.transform.rowcol(tr, x, y)
    r, c = np.asarray(r), np.asarray(c)
    ok = (r >= 0) & (r < grid.shape[0]) & (c >= 0) & (c < grid.shape[1])
    out = np.full(len(xy), np.nan)
    out[ok] = grid[r[ok], c[ok]]
    return out


def read_stops():
    s = pd.read_csv(STOPS, encoding="cp949", dtype={"STDR_DE": str, "STTN_NO": str}, index_col=False)
    s = s[(s["CRDNT_X"] > 120) & (s["CRDNT_Y"] > 30)].copy()
    g = gpd.GeoSeries(gpd.points_from_xy(s["CRDNT_X"], s["CRDNT_Y"]), crs=4326, index=s.index).to_crs(METRIC)
    s["x"], s["y"] = g.x, g.y
    return s


def find_clusters(b, targets, jongno, z, slopes, tr, dem_crs, stops):
    """경우별로 후보 건물을 군집화하고 두 정답과 맞는 경우를 고른다."""
    t_xy = targets[["x", "y"]].to_numpy()
    res_cases = {"단독+공동": b["용도"].astype(str).isin(["단독주택", "공동주택"]).to_numpy(),
                 "주택포함": b["용도"].astype(str).str.contains("주택").to_numpy()}
    rows, kept = [], {}
    for (crs_label, crs_text), month, slope_label, res_label in itertools.product(
            CRS_CASES.items(), ["20220401", "20221201"], slopes, res_cases):
        xy = to_metric(b.geometry, crs_text)
        inside = gpd.GeoSeries(gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=METRIC).within(jongno).to_numpy()
        pick = stops[stops["STDR_DE"] == month]
        dist = cKDTree(pick[["x", "y"]].to_numpy()).query(xy)[0]
        slope = sample(xy, slopes[slope_label], tr, dem_crs)
        elev = sample(xy, z, tr, dem_crs)
        sel = np.flatnonzero(inside & res_cases[res_label] & (slope >= SLOPE_MIN) & (dist > DIST_MIN))
        lab = DBSCAN(eps=EPS, min_samples=MIN_SAMPLES).fit_predict(xy[sel]) if len(sel) >= MIN_SAMPLES else np.full(len(sel), -1)
        d = pd.DataFrame({"i": sel, "lab": lab, "x": xy[sel, 0], "y": xy[sel, 1]})
        d = d[d["lab"] >= 0]
        if d.empty:
            continue
        g = d.groupby("lab").agg(n=("i", "size"), x=("x", "mean"), y=("y", "mean"))
        near_d, near_i = cKDTree(g[["x", "y"]].to_numpy()).query(t_xy)
        n = g["n"].to_numpy()[near_i]
        rows.append({"좌표": crs_label, "정류장": month, "경사": slope_label, "주거": res_label,
                     "27건물": int(n[0]), "27중심차이m": round(float(near_d[0]), 1),
                     "28건물": int(n[1]), "28중심차이m": round(float(near_d[1]), 1)})
        kept[len(rows) - 1] = dict(xy=xy, dist=dist, slope=slope, elev=elev, d=d,
                                   labs=g.index.to_numpy()[near_i], crs=crs_label)
    res = pd.DataFrame(rows)
    res["차이"] = (res["27건물"] - 9).abs() + (res["28건물"] - 70).abs() + (res["27중심차이m"] + res["28중심차이m"]) / 1000
    res = res.sort_values("차이")
    print("\n=== 경우별 대조 (정답 : 27 = 9개, 28 = 70개, 중심 차이 0에 가까울수록 좋음) ===")
    print(res.drop(columns="차이").to_string(index=False))
    best = res.index[0]
    print("\n[선택]", res.loc[best].drop("차이").to_dict())
    return kept[best]


def report_cluster(no, b, f, t_row):
    m = f["d"][f["d"]["lab"] == f["labs"][0 if no == 27 else 1]]["i"].to_numpy()
    xy = f["xy"][m]
    lon, lat = Transformer.from_crs(METRIC, 4326, always_xy=True).transform(xy[:, 0], xy[:, 1])
    span = xy.max(axis=0) - xy.min(axis=0)
    print(f"\n=== 군집 {no} ({t_row['군집ID']}) : 건물 {len(m)}개, 동서 {span[0]:.0f} m × 남북 {span[1]:.0f} m ===")
    print("법정동별 :", b.loc[m, "법정동"].value_counts().to_dict())
    print("용도별 :", b.loc[m, "용도"].value_counts().to_dict())
    print(f"중심 위도 {lat.mean():.6f}, 경도 {lon.mean():.6f} / 폴더 CSV {t_row['위도']}, {t_row['경도']}")
    print(f"평균 : 정류장 {f['dist'][m].mean():.2f} m, 경사 {f['slope'][m].mean():.2f} 도, 고도 {np.nanmean(f['elev'][m]):.2f} m")
    return m


def missing_building(m, f, b, t_row):
    """CSV 중심(9개 평균)과 찾은 8개의 평균으로 빠진 1개의 위치를 역산해 주변 건물을 본다."""
    if len(m) != t_row["취약건물수"] - 1:
        print(f"\n[군집 27 빠진 건물] 찾은 건물 {len(m)}개, CSV {t_row['취약건물수']}개라 1개 역산을 하지 않는다")
        return
    implied = t_row["취약건물수"] * np.array([t_row["x"], t_row["y"]]) - f["xy"][m].sum(axis=0)
    d = np.hypot(*(f["xy"] - implied).T)
    home = b["용도"].astype(str).isin(["단독주택", "공동주택"]).to_numpy()
    idx = np.flatnonzero(home & (d <= 150))
    idx = idx[np.argsort(d[idx])][:8]
    gap = cKDTree(f["xy"][m]).query(implied)[0]
    print(f"\n[군집 27 빠진 1개] 역산 위치에서 찾은 건물까지 최단 {gap:.0f} m, 150m 안 주거 건물 {len(idx)}개(가까운 순, 최대 8개)")
    for i in idx:
        print(f"  {b.at[i, '법정동']} {b.at[i, '지번']} / {b.at[i, '용도']} / 역산 위치에서 {d[i]:.0f} m / "
              f"경사 {f['slope'][i]:.2f} / 정류장 {f['dist'][i]:.0f} m")


def describe(label, part):
    """건물 묶음의 성격을 요약한다. 연면적 0은 값이 없는 것으로 본다."""
    area = part["연면적_수"].where(part["연면적_수"] > 0)
    use_n = part["용도"].value_counts(normalize=True).mul(100).round(1).head(8).to_dict()
    use_a = area.groupby(part["용도"]).sum()
    use_a = use_a.div(use_a.sum()).mul(100).round(1).sort_values(ascending=False).head(5).to_dict()
    years = pd.cut(part["승인연도"], [0, 1970, 1990, 2010, 2100], labels=["1970이전", "1971-90", "1991-2010", "2011이후"])
    print(f"[{label}] 건물 {len(part)}개")
    print("  용도(건물 수 %) :", use_n)
    print("  용도(연면적 %) :", use_a)
    print("  구조 % :", part["구조"].value_counts(normalize=True).mul(100).round(1).head(4).to_dict())
    print("  승인연도 % :", years.value_counts(normalize=True).sort_index().mul(100).round(1).to_dict(),
          f"/ 승인일 없음 {part['승인연도'].isna().mean() * 100:.1f}%, 중앙값 {part['승인연도'].median()}")
    print(f"  연면적 중앙값 {area.median():.0f} ㎡, 값 있는 비율 {area.notna().mean() * 100:.0f}%")


def surroundings(no, m, f, b, inside):
    """군집 건물에서 300m, 500m 안의 건물 성격을 본다(군집 건물 포함)."""
    print(f"\n--- 군집 {no} 주변 건물 성격 (2022-12-03판) ---")
    near = cKDTree(f["xy"][m]).query(f["xy"])[0]
    for r in (300, 500):
        part = b[near <= r]
        describe(f"{r}m 안", part)
        print("  법정동 :", part["법정동"].value_counts().head(5).to_dict())
    describe("종로구 전체(비교 기준)", b[inside])
    return near


def read_roads(area):
    crs = pyogrio.read_info(ROAD, encoding="cp949")["crs"]
    bbox = tuple(gpd.GeoSeries([area], crs=METRIC).to_crs(crs).total_bounds)
    r = pyogrio.read_dataframe(ROAD, bbox=bbox, encoding="cp949").to_crs(METRIC).reset_index(drop=True)
    print(f"\n[도로] 주변 링크 {len(r)}개, 필드 {[c for c in r.columns if c != 'geometry']}")
    print("[등급 ROAD_RANK]", r["ROAD_RANK"].value_counts().to_dict())
    print("[차로 LANES]", r["LANES"].value_counts().sort_index().to_dict())
    nodes = pd.Index(pd.concat([r["F_NODE"], r["T_NODE"]]).unique())
    a, c = nodes.get_indexer(r["F_NODE"]), nodes.get_indexer(r["T_NODE"])
    _, comp = connected_components(coo_matrix((np.ones(len(r)), (a, c)), shape=(len(nodes), len(nodes))), directed=False)
    r["망"] = comp[a]
    main = r["망"].value_counts().idxmax()
    r["주연결망"] = r["망"] == main
    print(f"[연결] 묶음 {comp.max() + 1}개, 가장 큰 묶음 링크 {int(r['주연결망'].sum())}개")
    return r


def road_link(no, m, f, roads, b):
    """건물마다 가장 가까운 도로 링크를 찾아, 군집이 도로망에 어떻게 닿는지 본다."""
    xy = f["xy"][m]
    pts = gpd.GeoSeries(gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=METRIC)
    (src, hit), dist = roads.sindex.nearest(pts, return_all=False, return_distance=True)
    near = roads.iloc[hit].reset_index(drop=True)
    near["거리"] = dist
    print(f"\n--- 군집 {no} ↔ 도로망 ---")
    print(f"건물→최근접 링크 거리 : 중앙값 {np.median(dist):.0f} m, 최대 {dist.max():.0f} m, "
          f"100m 넘는 건물 {int((dist > 100).sum())}개 / {len(dist)}개, 주연결망 소속 {float(near['주연결망'].mean()) * 100:.0f}%")
    print(near.groupby(["ROAD_NAME", "ROAD_RANK", "LANES"], dropna=False)["거리"]
          .agg(건물수="size", 평균거리="mean").round(0).sort_values("건물수", ascending=False).to_string())
    around = roads[roads.distance(pts.union_all()) <= 300]
    summary = around.groupby(["ROAD_NAME", "ROAD_RANK", "LANES"], dropna=False).geometry.apply(lambda g: g.length.sum())
    print("건물 300m 안의 도로(이름, 등급, 차로, 링크 길이 합 m) :")
    print(summary.round(0).sort_values(ascending=False).to_string())


def stop_check(targets, stops, roads):
    pick = stops[stops["STDR_DE"] == "20220401"].drop_duplicates("STTN_NO")
    print("\n=== 중심 500m 안 정류장 (2022-04) ===")
    for no, row in targets.iterrows():
        d = np.hypot(pick["x"] - row["x"], pick["y"] - row["y"])
        print(f"군집 {no} : {int((d <= 500).sum())}개", pick[d <= 500]["STTN_NM"].tolist())
    near = pick[(pick["x"].between(*roads.total_bounds[[0, 2]])) & (pick["y"].between(*roads.total_bounds[[1, 3]]))]
    pts = gpd.GeoSeries(gpd.points_from_xy(near["x"], near["y"]), crs=METRIC)
    _, dist = roads.sindex.nearest(pts, return_all=False, return_distance=True)
    print(f"[정합성] 주변 정류장 {len(near)}개 ↔ 도로 거리 : 중앙값 {np.median(dist):.1f} m, 90% {np.percentile(dist, 90):.1f} m")
    return near


def draw(members, f, roads, near_stops, targets, b, nears):
    OUT.mkdir(exist_ok=True)
    to_ll = Transformer.from_crs(METRIC, 4326, always_xy=True)
    clip = box(*(np.r_[f["xy"][np.r_[*members.values()]].min(axis=0) - 700,
                       f["xy"][np.r_[*members.values()]].max(axis=0) + 700]))
    r = roads[roads.intersects(clip)]
    s = near_stops[near_stops["x"].between(clip.bounds[0], clip.bounds[2]) & near_stops["y"].between(clip.bounds[1], clip.bounds[3])]

    fig, ax = plt.subplots(figsize=(11, 11))
    r.plot(ax=ax, color="#888888", linewidth=r["LANES"].astype(float).clip(1, 6) * 0.6)
    ax.scatter(s["x"], s["y"], s=18, c="black", marker="s", label="정류장(2022-04)")
    for no, m in members.items():
        ax.scatter(f["xy"][m, 0], f["xy"][m, 1], s=22, c=COLOR[no], label=f"군집 {no} 건물 {len(m)}개")
        ax.scatter(targets.loc[no, "x"], targets.loc[no, "y"], s=160, marker="*", c=COLOR[no], edgecolors="white")
    ax.set_aspect("equal")
    ax.set_title("군집 27·28 건물과 표준노드링크 도로(선 굵기 = 차로 수)")
    ax.legend()
    fig.savefig(OUT / "cluster27_28_road.png", dpi=150, bbox_inches="tight")

    c_lon, c_lat = to_ll.transform(targets["x"].mean(), targets["y"].mean())
    # 기존 지도 도구(edge_weight_map_linear.py)와 같은 방식이다. HTML 안에 키가 들어가니 공유에 주의한다.
    load_dotenv(HERE.parents[2] / ".env")
    key = (os.environ.get("CARTO_KEY") or os.environ.get("CARTO_KEYS") or "").strip().strip('"').strip("'")
    if not key:
        sys.exit("p2/.env에 CARTO 키가 없다")
    fm = folium.Map(location=[c_lat, c_lon], zoom_start=15, prefer_canvas=True,
                    tiles=f"https://basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={key}",
                    attr="&copy; OpenStreetMap contributors &copy; CARTO")
    road_ll = r.to_crs(4326)
    for _, row in road_ll.iterrows():
        for line in getattr(row.geometry, "geoms", [row.geometry]):
            folium.PolyLine([(y, x) for x, y in line.coords], color="#666666", weight=max(float(row["LANES"]), 1) + 1,
                            tooltip=f"{row['ROAD_NAME']} / 등급 {row['ROAD_RANK']} / {row['LANES']}차로").add_to(fm)
    for _, row in s.iterrows():
        folium.CircleMarker([row["CRDNT_Y"], row["CRDNT_X"]], radius=4, color="black", fill=True,
                            tooltip=f"{row['STTN_NM']} ({row['STTN_NO']})").add_to(fm)

    # 주변 500m 건물 : 용도별 층으로 나눠 켜고 끌 수 있게 한다.
    idx = np.flatnonzero(np.minimum.reduce(list(nears.values())) <= 500)
    lon, lat = to_ll.transform(f["xy"][idx, 0], f["xy"][idx, 1])
    groups = b.loc[idx, "용도"].astype(str).map(lambda u: u if u in USE_COLOR else "기타")
    layers = {u: folium.FeatureGroup(name=f"주변 건물 : {u}").add_to(fm) for u in USE_COLOR | {"기타": ""}}
    for i, a, c, u in zip(idx, lat, lon, groups):
        tip = (f"{b.at[i, '법정동']} {b.at[i, '지번']} / {b.at[i, '용도']} / {b.at[i, '구조']} / "
               f"승인 {b.at[i, '승인연도']} / 연면적 {b.at[i, '연면적_수']}㎡")
        folium.CircleMarker([a, c], radius=2.5, color=USE_COLOR.get(u, "#999999"), weight=0, fill=True,
                            fill_opacity=0.75, tooltip=tip).add_to(layers[u])
    for no, m in members.items():
        layer = folium.FeatureGroup(name=f"군집 {no} 취약 건물 {len(m)}개").add_to(fm)
        lon, lat = to_ll.transform(f["xy"][m, 0], f["xy"][m, 1])
        for i, a, c in zip(m, lat, lon):
            tip = (f"군집 {no} / {b.at[i, '법정동']} {b.at[i, '지번']} / {b.at[i, '용도']} / 승인 {b.at[i, '승인연도']} / "
                   f"정류장 {f['dist'][i]:.0f}m / 경사 {f['slope'][i]:.1f}도 / 고도 {f['elev'][i]:.0f}m")
            folium.CircleMarker([a, c], radius=6, color="white", weight=1, fill=True, fill_color=COLOR[no],
                                fill_opacity=1, tooltip=tip).add_to(layer)
    folium.LayerControl(collapsed=False).add_to(fm)
    fm.save(OUT / "cluster27_28_road.html")
    print("\n[저장]", OUT / "cluster27_28_road.png", "/", OUT / "cluster27_28_road.html")


def main():
    targets = read_targets()
    cx, cy = targets["x"], targets["y"]
    area = box(cx.min() - PAD, cy.min() - PAD, cx.max() + PAD, cy.max() + PAD)
    gu = gpd.read_file(GU).to_crs(METRIC)
    gu_col = max((c for c in gu.columns if c != "geometry"), key=lambda c: int(gu[c].astype(str).str.contains("종로구").sum()))
    jongno = gu[gu[gu_col] == "종로구"].geometry.iloc[0]
    # 종로구 전체와 비교하려고 건물은 구 전체가 들어가게 읽는다.
    b = read_buildings(box(*np.r_[np.minimum(area.bounds[:2], jongno.bounds[:2]), np.maximum(area.bounds[2:], jongno.bounds[2:])]))
    b["연면적_수"] = pd.to_numeric(b["연면적"], errors="coerce")
    b["승인연도"] = pd.to_datetime(b["사용승인일"], errors="coerce").dt.year
    z, slopes, tr, dem_crs = read_dem()
    stops = read_stops()
    f = find_clusters(b, targets, jongno, z, slopes, tr, dem_crs, stops)
    inside = gpd.GeoSeries(gpd.points_from_xy(f["xy"][:, 0], f["xy"][:, 1]), crs=METRIC).within(jongno).to_numpy()
    members = {no: report_cluster(no, b, f, targets.loc[no]) for no in (27, 28)}
    missing_building(members[27], f, b, targets.loc[27])
    nears = {no: surroundings(no, m, f, b, inside) for no, m in members.items()}
    roads = read_roads(area)
    near_stops = stop_check(targets, stops, roads)
    for no, m in members.items():
        road_link(no, m, f, roads, b)
    draw(members, f, roads, near_stops, targets, b, nears)


if __name__ == "__main__":
    main()
