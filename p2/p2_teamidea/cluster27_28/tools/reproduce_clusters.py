"""팀 고지대 군집 28개를 발표자료(2조 중간발표 8–18쪽) 조건으로 재현한다.

고정 조건(발표자료 10쪽) : 주거 건물, 경사도 10도 이상, 최근접 정류장 직선거리 300m 초과,
상위 5개 구, DBSCAN 반경 200m, 최소 표본 5.
발표자료에 없어 여러 경우로 시험하는 조건 : 건물 좌표 변환, 정류장 기준 월, 주거 용도 범위,
경사도 계산식, DBSCAN을 구별로 돌렸는지.
정답 대조 : all_cluster_locations_202204.csv의 건물 수와 중심 좌표, 발표자료 14쪽 건물 수.
팀 폴더의 파일은 읽기만 하고, 파일을 만들지 않는다. 결과는 화면으로만 출력한다.
"""
import itertools
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import rasterio
from pyproj import Transformer
from scipy import ndimage
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 200)

HERE = Path(__file__).resolve().parent
SCHEME = HERE.parents[1] / "scheme_team"
DATA = SCHEME / "데이터(공유용)"
BLD = DATA / "buildings_2022" / "AL_11_D010_20221203.shp"
GU = DATA / "boundary_2022" / "bnd_sigungu_11_2022_4Q.shp"
DEM = DATA / "dem" / "seoul_dem_2022.tif"
STOPS = next(DATA.glob("2022년각월1일기준_서울시버스정류소위치정보*.csv"))
TARGET = SCHEME / "all_cluster_locations_202204.csv"

GUS = ["관악구", "서대문구", "성북구", "은평구", "종로구"]
METRIC = 5179
SLOPE_MIN, DIST_MIN, EPS, MIN_SAMPLES = 10.0, 300.0, 200.0, 5

# 건물 파일 .prj 는 Korean 1985 중부원점(가산 적용)이다. 변환 방식에 따라 위치가 달라지는지 본다.
BASE = ("+proj=tmerc +lat_0=38 +lon_0=127.0028902777778 +k=1 +x_0=200000 "
        "+y_0=500000 +ellps=bessel +units=m +no_defs")
CRS_CASES = {
    "prj그대로": None,
    "datum이동있음": BASE + " +towgs84=-115.80,474.99,674.11,1.16,-2.31,-1.63,6.43",
    "datum이동없음": BASE + " +towgs84=0,0,0,0,0,0,0",
}
STOP_CASES = ["20220401", "20221201", "전체월"]
SLOPE_CASES = ["gradient", "horn"]
SCOPE_CASES = ["구별", "5개구전체"]


def detect_columns():
    """필드 이름을 확인하고, 값으로 용도·법정동·지번·건물명 열을 찾는다."""
    info = pyogrio.read_info(BLD, encoding="cp949")
    print("[건물 파일]", info["features"], "개,", "필드", list(info["fields"]))
    s = pyogrio.read_dataframe(BLD, read_geometry=False, encoding="cp949",
                               skip_features=200000, max_features=30000)
    print(s.head(2).T.to_string())
    text = {c: s[c].astype(str) for c in s.columns if s[c].dtype.kind in "OUS" or str(s[c].dtype) == "str"}
    use = max(text, key=lambda c: text[c].isin(["단독주택", "공동주택"]).sum())
    dong = max(text, key=lambda c: text[c].str.startswith("서울특별시").sum())
    lot = max(text, key=lambda c: text[c].str.fullmatch(r"(산\s*)?\d+(-\d+)?").sum() if c != use else -1)
    name = max((c for c in text if c not in (use, dong, lot)),
               key=lambda c: text[c].str.contains("아파트|빌라|주민센터|교회|학교").sum())
    print(f"[찾은 열] 용도={use} 법정동={dong} 지번={lot} 건물명={name}")
    print("[용도 값 상위]\n", text[use].value_counts().head(20).to_string())
    return use, dong, lot, name


def load_buildings(cols):
    b = gpd.read_file(BLD, engine="pyogrio", columns=list(cols), encoding="cp949")
    b["geometry"] = b.geometry.centroid
    return b.reset_index(drop=True)


def to_metric(points, crs_text):
    series = points if crs_text is None else gpd.GeoSeries(points.values, crs=crs_text)
    m = series.to_crs(METRIC)
    return np.c_[m.x.to_numpy(), m.y.to_numpy()]


def load_slope_elev():
    with rasterio.open(DEM) as src:
        print("[DEM] crs", src.crs, "크기", src.shape, "해상도", src.res, "nodata", src.nodata)
        z = src.read(1, masked=True).astype("float64").filled(np.nan)
        tr, crs = src.transform, src.crs
        lat = src.xy(src.height // 2, src.width // 2)[1]
    dx, dy = abs(tr.a), abs(tr.e)
    if crs.is_geographic:
        dx, dy = dx * 111320 * np.cos(np.radians(lat)), dy * 110574
    print(f"[DEM] 격자 간격 약 {dx:.1f} x {dy:.1f} m, 고도 범위 {np.nanmin(z):.1f}–{np.nanmax(z):.1f}")
    gy, gx = np.gradient(z, dy, dx)
    sx = ndimage.sobel(z, axis=1) / (8 * dx)
    sy = ndimage.sobel(z, axis=0) / (8 * dy)
    slopes = {"gradient": np.degrees(np.arctan(np.hypot(gx, gy))),
              "horn": np.degrees(np.arctan(np.hypot(sx, sy)))}
    return z, slopes, tr, crs


def sample(xy, grid, tr, crs):
    to_dem = Transformer.from_crs(METRIC, crs, always_xy=True)
    x, y = to_dem.transform(xy[:, 0], xy[:, 1])
    rows, cols = rasterio.transform.rowcol(tr, x, y)
    rows, cols = np.asarray(rows), np.asarray(cols)
    ok = (rows >= 0) & (rows < grid.shape[0]) & (cols >= 0) & (cols < grid.shape[1])
    out = np.full(len(xy), np.nan)
    out[ok] = grid[rows[ok], cols[ok]]
    return out


def load_stops():
    s = pd.read_csv(STOPS, encoding="cp949", dtype={"STDR_DE": str, "STTN_NO": str}, index_col=False)
    print("[정류장] 기준일", s["STDR_DE"].value_counts().sort_index().to_dict())
    s = s[(s["CRDNT_X"] > 120) & (s["CRDNT_Y"] > 30)].copy()
    g = gpd.GeoSeries(gpd.points_from_xy(s["CRDNT_X"], s["CRDNT_Y"]), crs=4326).to_crs(METRIC)
    s["x"], s["y"] = g.x.to_numpy(), g.y.to_numpy()
    return s


def landmark_check(b, name_col, stops):
    """이름이 같은 주민센터 건물과 정류장의 거리로 건물 좌표 변환을 검증한다."""
    print("\n=== 좌표 검증 : 같은 이름의 주민센터 건물 ↔ 정류장 거리 ===")
    pick = stops[stops["STDR_DE"] == "20221201"]
    keys = pick["STTN_NM"].str.extract(r"([가-힣0-9]+동[0-9]*주민센터)")[0].dropna()
    names = b[name_col].astype(str)
    for label, crs_text in CRS_CASES.items():
        xy = to_metric(b.geometry, crs_text)
        d = []
        for idx, key in keys.items():
            hit = names.str.contains(key, regex=False).to_numpy()
            if hit.any():
                stop = pick.loc[idx, ["x", "y"]].to_numpy(dtype=float)
                d.append(np.hypot(*(xy[hit] - stop).T).min())
        d = np.array(d)
        if len(d):
            print(f"{label:10s} 짝 {len(d):3d}개, 거리 중앙값 {np.median(d):7.1f} m, 90% {np.percentile(d, 90):7.1f} m")
        else:
            print(f"{label:10s} 이름이 맞는 짝 없음")


def cluster(xy, gu, scope):
    labels = np.full(len(xy), "", dtype=object)
    groups = GUS if scope == "구별" else [None]
    for g in groups:
        mask = (gu == g) if g else np.ones(len(xy), bool)
        if mask.sum() < MIN_SAMPLES:
            continue
        lab = DBSCAN(eps=EPS, min_samples=MIN_SAMPLES).fit_predict(xy[mask])
        tag = g if g else "전체"
        labels[mask] = [f"{tag}_{k}" if k >= 0 else "" for k in lab]
    return labels


def main():
    use, dong, lot, name = detect_columns()
    b = load_buildings((use, dong, lot, name))
    guarea = gpd.read_file(GU).to_crs(METRIC)
    gu_col = max((c for c in guarea.columns if c != "geometry"),
                 key=lambda c: guarea[c].astype(str).str.contains("종로구").sum())
    guarea = guarea[guarea[gu_col].isin(GUS)][[gu_col, "geometry"]].rename(columns={gu_col: "gu"})
    print("[구 경계]", guarea["gu"].tolist())

    z, slopes, tr, dem_crs = load_slope_elev()
    stops = load_stops()
    landmark_check(b, name, stops)

    use_values = b[use].astype(str)
    res_cases = {"단독+공동": use_values.isin(["단독주택", "공동주택"]).to_numpy(),
                 "주택포함": use_values.str.contains("주택").to_numpy()}
    print("\n[주거 건물 수]", {k: int(v.sum()) for k, v in res_cases.items()})

    target = pd.read_csv(TARGET, dtype={"정류장ARS": str})
    pts = gpd.GeoSeries(gpd.points_from_xy(target["경도"], target["위도"]), crs=4326).to_crs(METRIC)
    t_xy = np.c_[pts.x.to_numpy(), pts.y.to_numpy()]
    t_n = target["취약건물수"].to_numpy()
    pdf_n = t_n.copy()                      # 발표자료 14쪽 그림과 폴더 CSV가 다른 곳은 군집 9, 10뿐이다
    pdf_n[8], pdf_n[9] = 63, 21

    rows, keep = [], {}
    for crs_label, crs_text in CRS_CASES.items():
        xy = to_metric(b.geometry, crs_text)
        pg = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=METRIC)
        joined = gpd.sjoin(pg, guarea, predicate="within", how="left")
        gu = joined[~joined.index.duplicated()]["gu"].to_numpy(dtype=object)
        elev = sample(xy, z, tr, dem_crs)
        for stop_label, slope_label, res_label, scope in itertools.product(
                STOP_CASES, SLOPE_CASES, res_cases, SCOPE_CASES):
            pick = stops if stop_label == "전체월" else stops[stops["STDR_DE"] == stop_label]
            tree = cKDTree(pick[["x", "y"]].to_numpy())
            mask = pd.notna(gu) & res_cases[res_label]
            idx = np.flatnonzero(mask)
            dist = tree.query(xy[idx])[0]
            slope = sample(xy[idx], slopes[slope_label], tr, dem_crs)
            sel = idx[(slope >= SLOPE_MIN) & (dist > DIST_MIN)]
            dmap = pd.Series(dist, index=idx)
            smap = pd.Series(slope, index=idx)
            labels = cluster(xy[sel], gu[sel], scope)
            d = pd.DataFrame({"i": sel, "lab": labels, "x": xy[sel, 0], "y": xy[sel, 1]})
            d = d[d["lab"] != ""]
            g = d.groupby("lab").agg(n=("i", "size"), x=("x", "mean"), y=("y", "mean")).reset_index()
            if g.empty:
                continue
            nearest, near_i = cKDTree(g[["x", "y"]].to_numpy()).query(t_xy)
            n_near = g["n"].to_numpy()[near_i]
            rows.append({
                "좌표": crs_label, "정류장": stop_label, "경사": slope_label, "주거": res_label, "범위": scope,
                "후보건물": len(sel), "군집수": len(g), "군집건물": int(g["n"].sum()),
                "CSV일치": int(((n_near == t_n) & (nearest < 15)).sum()),
                "PDF일치": int(((n_near == pdf_n) & (nearest < 15)).sum()),
                "27건물": int(n_near[26]), "27거리m": round(float(nearest[26]), 1),
                "28건물": int(n_near[27]), "28거리m": round(float(nearest[27]), 1),
            })
            key = len(rows) - 1
            keep[key] = (d, g, near_i, nearest, dmap, smap, elev, xy)

    res = pd.DataFrame(rows)
    res["점수"] = res["CSV일치"] + res["PDF일치"]
    order = res.sort_values(["점수", "군집수"], ascending=False)
    print("\n=== 재현 경우 상위 15개 (정답 : 28개, 군집 건물 CSV 964 / PDF 967–968) ===")
    print(order.head(15).drop(columns="점수").to_string(index=False))

    best = order.index[0]
    print("\n=== 가장 잘 맞은 경우 ===\n", res.loc[best].to_string())
    d, g, near_i, nearest, dmap, smap, elev, xy = keep[best]
    cmp = target[["군집번호", "개선순위", "군집ID", "취약건물수"]].copy()
    cmp["재현건물"] = g["n"].to_numpy()[near_i]
    cmp["재현군집"] = g["lab"].to_numpy()[near_i]
    cmp["중심차이m"] = np.round(nearest, 1)
    print("\n=== 28개 군집 대조 ===\n", cmp.to_string(index=False))

    print("\n=== 평균값 대조 (발표자료 15쪽 : 27 거리 706.47m / 28 경사 14.52도, 고도 160.88m / 군집 4 거리 380.21m) ===")
    for no in (4, 27, 28):
        lab = g["lab"].to_numpy()[near_i[no - 1]]
        m = d[d["lab"] == lab]["i"].to_numpy()
        print(f"군집 {no} : 건물 {len(m)}개, 평균 거리 {dmap.loc[m].mean():.2f} m, "
              f"평균 경사 {smap.loc[m].mean():.2f} 도, 평균 고도 {np.nanmean(elev[m]):.2f} m")

    to_ll = Transformer.from_crs(METRIC, 4326, always_xy=True)
    for no in (27, 28):
        lab = g["lab"].to_numpy()[near_i[no - 1]]
        m = d[d["lab"] == lab]["i"].to_numpy()
        lon, lat = to_ll.transform(xy[m, 0], xy[m, 1])
        out = pd.DataFrame({
            "법정동": b.loc[m, dong].to_numpy(), "지번": b.loc[m, lot].to_numpy(),
            "용도": b.loc[m, use].to_numpy(), "건물명": b.loc[m, name].to_numpy(),
            "위도": np.round(lat, 6), "경도": np.round(lon, 6),
            "거리m": dmap.loc[m].round(1).to_numpy(), "경사": smap.loc[m].round(1).to_numpy(),
            "고도": np.round(elev[m], 1),
        })
        span = xy[m].max(axis=0) - xy[m].min(axis=0)
        print(f"\n=== 군집 {no} ({lab}) 건물 {len(m)}개, 범위 동서 {span[0]:.0f} m × 남북 {span[1]:.0f} m ===")
        print("법정동별 :", out["법정동"].value_counts().to_dict())
        print("중심 :", round(float(lat.mean()), 6), round(float(lon.mean()), 6))
        print("범위 : 위도", round(float(lat.min()), 6), "–", round(float(lat.max()), 6),
              "/ 경도", round(float(lon.min()), 6), "–", round(float(lon.max()), 6))
        print(out.sort_values(["법정동", "지번"]).to_string(index=False))


if __name__ == "__main__":
    main()
