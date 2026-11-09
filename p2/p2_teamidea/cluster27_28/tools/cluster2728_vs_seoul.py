"""군집 27·28 주변이 서울의 다른 지역과 통계적으로 다른지 계산한다.

[지점 비교] 군집 건물의 반경 R(300 m 기본, 500 m 민감도) 합집합 모양을 서울 전역 250 m 격자로 평행 이동해
같은 특성을 계산하고, 군집의 값이 그 분포에서 어디에 있는지 양측 순위 검정(경험적 p)으로 본다.
  참조군 1 : 서울 전체(모양 안 주거 건물 5개 이상인 격자, 군집 모양과 겹치는 곳 제외)
  참조군 2 : 그중 모양 안에 취약 건물(주거, 경사 10도 이상, 정류장 300 m 초과)이 5개 이상인 곳
다중 비교 : 군집, 반경, 참조군마다 Benjamini-Hochberg q.
고도, 경사, 정류장 거리는 군집을 고른 조건이라 순환 논리가 된다. [선정조건]으로 따로 찍고 BH에 넣지 않는다.

[행정동 비교] 부암동, 평창동을 서울 행정동 분포에서 같은 방식으로 본다(생활인구 2022년 4월, 교재 업종 자료).

입력은 읽기만 하고 파일을 만들지 않는다. 표와 지도도 만들지 않고 값만 출력한다.
"""
import sys
import time
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import rasterio
import shapely
from pyproj import Transformer
from scipy import ndimage
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parents[4]
P2 = REPO / "p2"
RAW = P2 / "rawfiles"
SCHEME = P2 / "scheme"
TEAM = P2 / "p2_teamidea" / "scheme_team"
DATA = TEAM / "데이터(공유용)"
BLD = DATA / "buildings_2022" / "AL_11_D010_20221203.shp"
GU = DATA / "boundary_2022" / "bnd_sigungu_11_2022_4Q.shp"
OA = DATA / "census_boundary_2025" / "bnd_oa_11_2025_2Q.shp"
DEM = DATA / "dem" / "seoul_dem_2022.tif"
POP = next(DATA.glob("2022년_인구총괄*.csv"))
STOPS = RAW / "2022년각월1일기준_서울시버스정류소위치정보.csv"
ROUTE_STOPS = RAW / "2022년각월1일기준_서울시노선별정류소정보.csv"
BOARD = SCHEME / "1.1 BUS_STATION_BOARDING_MONTH_202204.csv"
MASTER = RAW / "서울시 역사마스터 정보.csv"
LP_ZIP = RAW / "LOCAL_PEOPLE_DONG_2022_상반기.zip"
BIZ = SCHEME / "1.4 business_type.csv"
DONG_GEO = REPO / "p1" / "rawfiles" / "seoul_hangjeongdong_20190403.geojson"
TEAM_LISTS = {27: TEAM / "군집27 취약건물.csv", 28: TEAM / "군집28 취약건물.csv"}

METRIC = 5179
BLD_CRS = ("+proj=tmerc +lat_0=38 +lon_0=127.0028902777778 +k=1 +x_0=200000 +y_0=500000 +ellps=bessel "
           "+units=m +no_defs +towgs84=-115.80,474.99,674.11,1.16,-2.31,-1.63,6.43")   # 기존 도구의 datum이동있음
DAY, N_DAYS = "20220401", 30
SLOPE_MIN, DIST_MIN = 10.0, 300.0
GRID_STEP, MIN_HOMES, MIN_VULN, MIN_N = 250, 5, 5, 5
RADII = (300, 500)
ALPHA = 0.05
DONGS = ("부암동", "평창동")
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False), errors="coerce")


def lonlat_xy(lon, lat):
    p = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=4326).to_crs(METRIC)
    return np.c_[p.x.to_numpy(), p.y.to_numpy()]


def sample(xy, grid, tr, crs):
    x, y = Transformer.from_crs(METRIC, crs, always_xy=True).transform(xy[:, 0], xy[:, 1])
    r, c = rasterio.transform.rowcol(tr, x, y)
    r, c = np.asarray(r), np.asarray(c)
    ok = (r >= 0) & (r < grid.shape[0]) & (c >= 0) & (c < grid.shape[1])
    out = np.full(len(xy), np.nan)
    out[ok] = grid[r[ok], c[ok]]
    return out


def read_dem():
    with rasterio.open(DEM) as src:
        z = src.read(1, masked=True).astype("float64").filled(np.nan)
        tr, crs = src.transform, src.crs
        lat = src.xy(src.height // 2, src.width // 2)[1]
    dx, dy = abs(tr.a), abs(tr.e)
    if crs.is_geographic:
        dx, dy = dx * 111320 * np.cos(np.radians(lat)), dy * 110574
    gy, gx = np.gradient(z, dy, dx)
    slopes = {"gradient": np.degrees(np.arctan(np.hypot(gx, gy))),
              "horn": np.degrees(np.arctan(np.hypot(ndimage.sobel(z, axis=1) / (8 * dx),
                                                    ndimage.sobel(z, axis=0) / (8 * dy))))}
    return z, slopes, tr, crs


def route_kind(no):
    if no.startswith("N") or no.startswith("TOUR"):
        return "제외"
    return "마을" if pd.Series([no]).str.match(r"^[가-힣]+\d+").iloc[0] else "시내"


def read_bus():
    s = pd.read_csv(STOPS, encoding="cp949", dtype={"STDR_DE": str, "STTN_NO": str}, index_col=False)
    s = s[(s["STDR_DE"] == DAY) & (s["CRDNT_X"] > 120) & (s["CRDNT_Y"] > 30)]
    s = s[s["STTN_NO"].fillna("~") != "~"].copy()
    s["STTN_NO"] = s["STTN_NO"].str.zfill(5)      # 정류장 파일은 앞자리 0이 없고 승하차 파일은 있다
    s = s.drop_duplicates("STTN_NO").reset_index(drop=True)
    xy = lonlat_xy(s["CRDNT_X"], s["CRDNT_Y"])

    r = pd.read_csv(ROUTE_STOPS, encoding="cp949", dtype=str, usecols=["STDR_DE", "ROUTE_NM", "STTN_NO"])
    r = r[r["STDR_DE"] == DAY].dropna(subset=["ROUTE_NM", "STTN_NO"]).copy()
    r["STTN_NO"] = r["STTN_NO"].str.zfill(5)
    r = r.drop_duplicates(["ROUTE_NM", "STTN_NO"])
    kind = {n: route_kind(n) for n in r["ROUTE_NM"].unique()}
    r = r[r["ROUTE_NM"].map(kind) != "제외"]
    by_stop = r.groupby("STTN_NO")["ROUTE_NM"].agg(set)
    routes = [by_stop.get(k, set()) for k in s["STTN_NO"]]
    village = [{n for n in x if kind[n] == "마을"} for x in routes]

    b = pd.read_csv(BOARD, encoding="cp949", dtype=str)
    b = b.set_axis(["일자", "노선번호", "노선명", "ARS", "역명", "승차", "하차", "등록일"], axis=1)
    b = b[b["일자"].str.startswith("202204")]
    day = (num(b["승차"]) + num(b["하차"])).groupby(b["ARS"].str.zfill(5)).sum() / N_DAYS
    board = s["STTN_NO"].map(day).fillna(0).to_numpy()
    log(f"정류장 {len(s):,}개, 시내·마을 노선 {r['ROUTE_NM'].nunique():,}개, 승하차가 있는 정류장 {(board > 0).sum():,}개")
    return xy, routes, village, board


def read_subway():
    m = pd.read_csv(MASTER, encoding="cp949")
    m.columns = ["ID", "역", "호선", "위도", "경도"]
    m["위도"], m["경도"] = pd.to_numeric(m["위도"], errors="coerce"), pd.to_numeric(m["경도"], errors="coerce")
    m = m.dropna(subset=["위도", "경도"])
    return lonlat_xy(m["경도"], m["위도"])


def read_buildings():
    b = pyogrio.read_dataframe(BLD, encoding="cp949", columns=["A9", "A11", "A13", "A14"])
    xy = b.geometry.centroid.set_crs(BLD_CRS, allow_override=True).to_crs(METRIC)
    out = {"xy": np.c_[xy.x.to_numpy(), xy.y.to_numpy()]}
    use = b["A9"].fillna("").astype(str).str.strip()
    struct = b["A11"].fillna("").astype(str).str.strip()
    out["use"] = use.to_numpy(dtype=object)
    out["use_ok"] = (use != "").to_numpy()
    out["home"] = use.isin(["단독주택", "공동주택"]).to_numpy()
    out["struct_ok"] = (struct != "").to_numpy()
    out["brick"] = struct.str.contains("벽돌|조적", regex=True).to_numpy()
    year = pd.to_datetime(b["A13"], errors="coerce").dt.year.astype(float)
    out["year"] = year.where(year.between(1900, 2022)).to_numpy()
    out["area"] = num(b["A14"]).where(lambda v: v > 0).to_numpy()
    log(f"건물 {len(b):,}개, 주거 {int(out['home'].sum()):,}개, 용도 값 있음 {out['use_ok'].mean():.1%}, "
        f"승인연도 있음 {np.mean(~np.isnan(out['year'])):.1%}")
    return out


def allocate_people(B):
    """기존 군집 도구와 같다 : 2022년 집계구 인구를 2025년 2분기 경계의 주거 건물에 연면적 비례로 나눈다."""
    pop = pd.read_csv(POP, encoding="utf-8-sig", header=None, names=["연도", "집계구", "항목", "값"], dtype=str)
    pop = pop[pop["항목"] == "to_in_001"].assign(값=lambda d: pd.to_numeric(d["값"], errors="coerce")).set_index("집계구")["값"]
    oa = gpd.read_file(OA)[["TOT_OA_CD", "geometry"]].to_crs(METRIC)
    h = np.flatnonzero(B["home"])
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(B["xy"][h, 0], B["xy"][h, 1]), crs=METRIC)
    j = gpd.sjoin(pts, oa, predicate="within")
    j = j[~j.index.duplicated()]
    area = pd.Series(B["area"][h])
    w = area.fillna(area.median()).to_numpy()[j.index]
    code = j["TOT_OA_CD"].to_numpy()
    total = pd.Series(w).groupby(code).transform("sum").to_numpy()
    people = np.zeros(len(B["xy"]))
    people[h[j.index]] = pd.Series(code).map(pop).fillna(0).to_numpy() * w / total
    log(f"인구 합 {pop.sum():,.0f}명 중 주거 건물에 나눈 인구 {people.sum():,.0f}명 ({people.sum() / pop.sum():.1%})")
    return people


# (이름, 선정조건 여부)
FEATURES = [("평균 고도(m)", True), ("평균 경사(도)", True), ("최근접 정류장 평균 거리(m)", True),
            ("정류장 수", False), ("시내·마을 고유 노선 수", False), ("마을버스 고유 노선 수", False),
            ("하루 승하차 합", False), ("최근접 지하철역 평균 거리(m)", False),
            ("추정 인구", False), ("주거 건물 수", False), ("단독주택 비율", False), ("공동주택 비율", False),
            ("주거 연면적 중앙값(㎡)", False), ("주거 승인연도 중앙값", False), ("1980년 이전 주거 비율", False),
            ("주거 승인일 결측 비율", False), ("주거 벽돌·조적 비율", False), ("용도 결측 비율", False),
            ("근린생활시설 비율", False), ("근린생활시설 연면적 합(㎡)", False), ("교육연구시설 수", False),
            ("노유자시설 수", False), ("의료시설 수", False), ("종교시설 수", False), ("문화및집회시설 수", False)]


def share(n, base):
    return n / base if base >= MIN_N else np.nan


def med(a):
    a = a[~np.isnan(a)]
    return float(np.median(a)) if len(a) >= MIN_N else np.nan


def feats(bi, si, B, S):
    h = bi[B["home"][bi]]
    u = B["use"][bi]
    ok = B["use_ok"][bi]
    n_ok = int(ok.sum())
    is_det = B["use"][h] == "단독주택"
    is_apt = B["use"][h] == "공동주택"
    nbr = np.isin(u, ["제1종근린생활시설", "제2종근린생활시설"])
    yr = B["year"][h]
    yk = yr[~np.isnan(yr)]
    st_ok = B["struct_ok"][h]
    r_all = set().union(*[S["routes"][i] for i in si]) if len(si) else set()
    r_vil = set().union(*[S["village"][i] for i in si]) if len(si) else set()
    count = lambda name: int((u == name).sum())
    return [np.nanmean(B["elev"][h]) if np.any(~np.isnan(B["elev"][h])) else np.nan,
            np.nanmean(B["slope"][h]) if np.any(~np.isnan(B["slope"][h])) else np.nan,
            B["stop_d"][h].mean(), float(len(si)), float(len(r_all)), float(len(r_vil)),
            float(S["board"][si].sum()), B["sub_d"][h].mean(), float(B["people"][h].sum()), float(len(h)),
            share(int(is_det.sum()), n_ok), share(int(is_apt.sum()), n_ok),
            med(B["area"][h]), float(np.median(yk)) if len(yk) >= MIN_N else np.nan,
            share(int((yk < 1980).sum()), len(yk)), share(int(np.isnan(yr).sum()), len(h)),
            share(int(B["brick"][h][st_ok].sum()), int(st_ok.sum())), share(len(bi) - n_ok, len(bi)),
            share(int(nbr.sum()), n_ok), float(np.nansum(B["area"][bi][nbr])),
            float(count("교육연구시설")), float(count("노유자시설")), float(count("의료시설")),
            float(count("종교시설")), float(count("문화및집회시설"))]


def rank_test(v, ref):
    ref = ref[~np.isnan(ref)]
    if np.isnan(v) or len(ref) < 50:
        return np.nan, np.nan, np.nan, len(ref)
    low, high = (1 + (ref <= v).sum()) / (len(ref) + 1), (1 + (ref >= v).sum()) / (len(ref) + 1)
    pct = ((ref < v).sum() + .5 * (ref == v).sum()) / len(ref)
    return min(1.0, 2 * min(low, high)), pct, float(np.median(ref)), len(ref)


def bh(p):
    p = np.asarray(p, float)
    q = np.full(len(p), np.nan)
    idx = np.flatnonzero(~np.isnan(p))
    if len(idx) == 0:
        return q
    order = idx[np.argsort(p[idx])]
    adj = np.minimum.accumulate((p[order] * len(idx) / np.arange(1, len(idx) + 1))[::-1])[::-1]
    q[order] = np.minimum(adj, 1)
    return q


def report(title, names, select, v0, ref):
    res = [rank_test(v0[j], ref[:, j]) for j in range(len(names))]
    p = np.array([r[0] for r in res])
    fam = p.copy()
    fam[np.array(select, bool)] = np.nan
    q = bh(fam)
    print(f"\n--- {title} (참조 지역 {len(ref):,}곳) ---")
    hits = []
    for j, name in enumerate(names):
        pv, pct, m, n = res[j]
        if np.isnan(pv):
            print(f"  {name} : 값 {v0[j]:.3g}, 계산 불가(참조 값 {n}개)")
            continue
        tag = " [선정조건]" if select[j] else (" *유의" if q[j] < ALPHA else "")
        qt = "" if select[j] else f", q={q[j]:.4f}"
        print(f"  {name} : 값 {v0[j]:,.3f}, 참조 중앙값 {m:,.3f}, 백분위 {pct * 100:.1f}%, p={pv:.4f}{qt}{tag}")
        if not select[j] and q[j] < ALPHA:
            hits.append(f"{name}({'높음' if pct > .5 else '낮음'})")
    print("  → 유의 :", ", ".join(hits) if hits else "없음")
    return hits


def site_analysis(B, S, seoul):
    tree = cKDTree(B["xy"])
    st_tree = cKDTree(S["xy"])
    vuln = B["home"] & (B["slope"] >= SLOPE_MIN) & (B["stop_d"] > DIST_MIN)
    log(f"서울 취약 조건 건물 {int(vuln.sum()):,}개")
    x0, y0, x1, y1 = seoul.bounds
    X, Y = np.meshgrid(np.arange(np.floor(x0), x1, GRID_STEP), np.arange(np.floor(y0), y1, GRID_STEP))
    keep = shapely.contains_xy(seoul, X.ravel(), Y.ravel())
    grid = np.c_[X.ravel()[keep], Y.ravel()[keep]]
    log(f"서울 안 격자 {len(grid):,}개")

    names, select = [f[0] for f in FEATURES], [f[1] for f in FEATURES]
    summary = {}
    for no, path in TEAM_LISTS.items():
        t = pd.read_csv(path, encoding="utf-8-sig")
        C = lonlat_xy(t["경도"], t["위도"])
        c0 = C.mean(axis=0)
        off = C - c0
        off_tree, c_tree = cKDTree(off), cKDTree(C)
        reach = float(np.hypot(*off.T).max())
        for R in RADII:
            def shape(g):
                b_c = np.array(tree.query_ball_point(g, R + reach + 1), dtype=int)
                s_c = np.array(st_tree.query_ball_point(g, R + reach + 1), dtype=int)
                bi = b_c[np.isfinite(off_tree.query(B["xy"][b_c] - g, distance_upper_bound=R + 1e-6)[0])] if len(b_c) else b_c
                si = s_c[np.isfinite(off_tree.query(S["xy"][s_c] - g, distance_upper_bound=R + 1e-6)[0])] if len(s_c) else s_c
                return bi, si

            bi0, si0 = shape(c0)
            v0 = np.array(feats(bi0, si0, B, S), float)
            print(f"\n[군집 {no}, 반경 {R} m] 모양 안 건물 {len(bi0):,}개, 주거 {int(B['home'][bi0].sum()):,}개, 정류장 {len(si0)}개, "
                  f"취약 조건 건물 {int(vuln[bi0].sum())}개")
            rows, is_v = [], []
            for g in grid:
                if c_tree.query(off + g)[0].min() <= 2 * R:      # 군집 모양과 겹치는 곳은 '다른 지역'이 아니다
                    continue
                bi, si = shape(g)
                if int(B["home"][bi].sum()) < MIN_HOMES:
                    continue
                rows.append(feats(bi, si, B, S))
                is_v.append(int(vuln[bi].sum()) >= MIN_VULN)
            ref, is_v = np.array(rows, float), np.array(is_v, bool)
            log(f"군집 {no} 반경 {R} m 참조 계산 끝")
            summary[(no, R, "서울 전체")] = report(f"군집 {no} / {R} m / 서울 전체", names, select, v0, ref)
            summary[(no, R, "취약 지역")] = report(f"군집 {no} / {R} m / 취약 지역만", names, select, v0, ref[is_v])
    print("\n=== 유의한 특성 요약 (q < 0.05, 선정조건 제외) ===")
    for k, v in summary.items():
        print(f"군집 {k[0]} / {k[1]} m / {k[2]} : {', '.join(v) if v else '없음'}")


def dong_analysis():
    OLD = ["남자65세부터69세생활인구수", "남자70세이상생활인구수", "여자65세부터69세생활인구수", "여자70세이상생활인구수"]
    with zipfile.ZipFile(LP_ZIP) as z, z.open("LOCAL_PEOPLE_DONG_202204.csv") as f:
        lp = pd.read_csv(f, encoding="utf-8-sig", usecols=["기준일ID", "시간대구분", "행정동코드", "총생활인구수"] + OLD,
                         dtype={"행정동코드": str}, index_col=False)
    lp["고령"] = lp[OLD].sum(axis=1)
    agg = lambda hours: lp[lp["시간대구분"].isin(hours)].groupby("행정동코드")[["고령", "총생활인구수"]].mean()
    night, day = agg(range(0, 6)), agg(range(10, 16))

    geo = gpd.read_file(DONG_GEO).to_crs(METRIC)
    geo["코드"] = geo["adm_cd2"].astype(str).str[:8]
    parts = geo["adm_nm"].str.split(" ", expand=True)
    geo["자치구"], geo["동"] = parts[1], parts[2]
    d = geo.set_index("코드")[["자치구", "동"]].copy()
    d["면적"] = geo.set_index("코드").area / 1e6
    d["밤고령"], d["밤인구"] = night["고령"], night["총생활인구수"]
    d["낮고령"], d["낮인구"] = day["고령"], day["총생활인구수"]

    raw = pd.read_csv(BIZ, encoding="utf-8-sig", header=None, dtype=str)
    biz = raw.iloc[3:].set_axis(["자치구", "동"] + [f"{u}_{k}" for u, k in zip(raw.iloc[1, 2:], raw.iloc[2, 2:])], axis=1)
    cols = list(biz.columns[2:])
    biz[cols] = biz[cols].replace("-", "0").apply(num)
    biz = biz[(biz["자치구"] != "합계") & (biz["동"] != "소계")].set_index(["자치구", "동"])
    firm = [c for c in cols if c.endswith("사업체수")]
    d = d.join(biz[firm].sum(axis=1).rename("사업체"), on=["자치구", "동"])
    d = d.join(biz["커피전문점_사업체수"].rename("커피"), on=["자치구", "동"])
    d = d.join(biz["한식 일반 음식점업_사업체수"].rename("한식"), on=["자치구", "동"])
    d = d.join(biz["부동산 중개 및 대리업_사업체수"].rename("부동산"), on=["자치구", "동"])
    log(f"행정동 {len(d)}개, 생활인구 있음 {d['밤인구'].notna().sum()}개, 업종 있음 {d['사업체'].notna().sum()}개")

    per = 1000 / d["밤인구"]
    v = pd.DataFrame({"밤 시간 65세 이상 비율": d["밤고령"] / d["밤인구"], "낮 시간 65세 이상 비율": d["낮고령"] / d["낮인구"],
                      "낮÷밤 생활인구": d["낮인구"] / d["밤인구"], "밤 인구 밀도(명/㎢)": d["밤인구"] / d["면적"],
                      "상위 10업종 사업체 수(밤 인구 천 명당)": d["사업체"] * per, "커피전문점 수(천 명당)": d["커피"] * per,
                      "한식 음식점 수(천 명당)": d["한식"] * per, "부동산 중개 수(천 명당)": d["부동산"] * per})
    names = list(v.columns)
    for name in DONGS:
        mask = (d["자치구"] == "종로구") & (d["동"] == name)
        report(f"행정동 {name} / 서울 행정동 전체", names, [False] * len(names), v[mask].to_numpy()[0], v[~mask].to_numpy())


def main():
    B = read_buildings()
    B["people"] = allocate_people(B)
    z, slopes, tr, crs = read_dem()

    team = pd.concat([pd.read_csv(p, encoding="utf-8-sig") for p in TEAM_LISTS.values()])
    t_xy = lonlat_xy(team["경도"], team["위도"])
    err = {k: float(np.nanmean(np.abs(sample(t_xy, g, tr, crs) - team["경사도"].to_numpy()))) for k, g in slopes.items()}
    label = min(err, key=err.get)
    print(f"[경사 식 대조] 팀 목록과의 평균 차이 {err} → {label} 사용")

    B["elev"], B["slope"] = sample(B["xy"], z, tr, crs), sample(B["xy"], slopes[label], tr, crs)
    xy, routes, village, board = read_bus()
    S = {"xy": xy, "routes": routes, "village": village, "board": board}
    B["stop_d"] = cKDTree(xy).query(B["xy"])[0]
    B["sub_d"] = cKDTree(read_subway()).query(B["xy"])[0]

    team_d = cKDTree(xy).query(t_xy)[0]
    print(f"[정류장 대조] 팀 목록 거리와의 평균 차이 {np.mean(np.abs(team_d - team['최근접정류장거리_m'].to_numpy())):.2f} m")

    seoul = shapely.union_all(gpd.read_file(GU).to_crs(METRIC).geometry.to_numpy())
    site_analysis(B, S, seoul)
    dong_analysis()
    log("끝")


if __name__ == "__main__":
    main()
