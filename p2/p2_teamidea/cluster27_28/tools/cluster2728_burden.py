"""군집 27·28의 실제 접근 부담을 서울과 비교한다. 주 가설 6개는 결과를 보기 전에 고정했다.

주 가설 (군집마다 반경 300 m, 서울 전체 참조에서 6개만 BH 보정)
  1 귀가 때 오르는 높이 : 주거 건물 고도 - 최근접 정류장 고도(음수는 0)의 평균
  2 아침 운행 : 주거 건물 최근접 정류장의 07–08시대 하루 운행 횟수 평균
  3 도로 연장 : 표준노드링크(고속·도시고속 제외) 링크 연장 합
  4 생활시설 거리 : 교육연구·노유자·의료·제1종근린 최근접 거리의 평균
  5 주말÷평일 승차 : 주거 건물의 최근접 정류장들 합계 기준
  6 마을버스 거리 : 주거 건물에서 최근접 마을버스 정류장까지 평균 거리
그 밖의 지표는 탐색 결과로 따로 BH 보정한다.
참조는 모양 안 주거 건물이 1개 이상인 격자, 군집 모양과 겹치는 곳은 뺀다.
입력은 읽기만 하고 파일을 만들지 않는다. 값만 출력한다.
"""
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import box

import cluster2728_demand as dm
import cluster2728_vs_seoul as v

TURNS = v.RAW / "tpss_sta_route_hturn_202204.zip"
ROAD = f"zip://{(v.RAW / '[2022-05-11]NODELINKDATA.zip').as_posix()}!MOCT_LINK.shp"
EXPRESSWAY = ["101", "102"]
SEG = 20
FACS = {"교육연구시설": "학교 등", "노유자시설": "복지시설", "의료시설": "병원", "제1종근린생활시설": "의원·약국·상가"}
PRIMARY = ["귀가 오르막 높이(m)", "최근접 정류장 아침 운행 횟수", "도로 연장(m)", "생활시설 4종 평균 거리(m)",
           "주말÷평일 승차", "최근접 마을버스 정류장 거리(m)"]
EXPLORE = ["왕복 보행 시간(분, Tobler)", "최근접 정류장 저녁 운행 횟수", "1차로 초과 링크 연장(m)", "교차로 수", "막다른 노드 수",
           "지하철역 도로 우회율", "학교 등 거리(m)", "복지시설 거리(m)", "병원 거리(m)", "의원·약국·상가 거리(m)", "인구 1인당 승차"]
NAMES = PRIMARY + EXPLORE


def turns(s):
    r = pd.read_csv(v.ROUTE_STOPS, encoding="cp949", dtype=str, usecols=["STDR_DE", "STTN_NO", "NODE_ID"])
    r = r[r["STDR_DE"] == v.DAY].dropna().copy()
    r["STTN_NO"] = r["STTN_NO"].str.zfill(5)
    node = r.drop_duplicates("STTN_NO").set_index("STTN_NO")["NODE_ID"]
    with zipfile.ZipFile(TURNS) as z, z.open(z.infolist()[0]) as f:
        t = pd.read_csv(f, encoding="cp949", dtype={"노선_ID": str, "정류장_ID": str})
    t = t[t["버스운행횟수_일"].notna()]
    am, pm = [f"버스운행횟수_{x:02d}시" for x in (7, 8)], [f"버스운행횟수_{x:02d}시" for x in (17, 18, 19)]
    g = pd.DataFrame({"am": t[am].fillna(0).sum(axis=1), "pm": t[pm].fillna(0).sum(axis=1), "id": t["정류장_ID"]}).groupby("id").sum() / v.N_DAYS
    key = s["STTN_NO"].map(node)
    a, p = key.map(g["am"]).to_numpy(float), key.map(g["pm"]).to_numpy(float)
    print(f"[운행 횟수] 정류장 {len(s):,}곳 중 값 있음 {np.sum(~np.isnan(a)):,}곳")
    return a, p


def boardings(s):
    b = pd.read_csv(v.BOARD, encoding="cp949", dtype=str)
    b = b.set_axis(["일자", "노선번호", "노선명", "ARS", "역명", "승차", "하차", "등록일"], axis=1)
    b = b[b["일자"].str.startswith("202204")].copy()
    b["ARS"], b["승"] = b["ARS"].str.zfill(5), v.num(b["승차"])
    d = pd.to_datetime(b["일자"], format="%Y%m%d")
    b["주말"] = d.dt.dayofweek >= 5
    n_we, n_wk = d[b["주말"]].nunique(), d[~b["주말"]].nunique()
    print(f"[일별 승차] 주말 {n_we}일, 평일 {n_wk}일")
    we = b[b["주말"]].groupby("ARS")["승"].sum() / n_we
    wk = b[~b["주말"]].groupby("ARS")["승"].sum() / n_wk
    all_day = b.groupby("ARS")["승"].sum() / v.N_DAYS
    return [s["STTN_NO"].map(x).fillna(0).to_numpy() for x in (we, wk, all_day)]


def roads(seoul):
    crs = pyogrio.read_info(ROAD, encoding="cp949")["crs"]
    bbox = tuple(gpd.GeoSeries([box(*seoul.bounds).buffer(3000)], crs=v.METRIC).to_crs(crs).total_bounds)
    r = pyogrio.read_dataframe(ROAD, bbox=bbox, encoding="cp949", columns=["F_NODE", "T_NODE", "ROAD_RANK", "LANES"]).to_crs(v.METRIC)
    r = r[~r["ROAD_RANK"].astype(str).isin(EXPRESSWAY)].reset_index(drop=True)
    lines = r.geometry.to_numpy()
    pts, idx = shapely.get_coordinates(shapely.segmentize(lines, SEG), return_index=True)
    same = idx[:-1] == idx[1:]
    mid = (pts[:-1][same] + pts[1:][same]) / 2
    seg_len = np.hypot(*(pts[1:][same] - pts[:-1][same]).T)
    lanes = pd.to_numeric(r["LANES"], errors="coerce").to_numpy()[idx[:-1][same]]

    first = shapely.get_coordinates(shapely.get_point(lines, 0))
    last = shapely.get_coordinates(shapely.get_point(lines, -1))
    ids = {}
    for key in pd.concat([r["F_NODE"], r["T_NODE"]]).astype(str):
        ids.setdefault(key, len(ids))
    u, w = r["F_NODE"].astype(str).map(ids).to_numpy(), r["T_NODE"].astype(str).map(ids).to_numpy()
    node_xy = np.zeros((len(ids), 2))
    node_xy[u], node_xy[w] = first, last
    e = pd.DataFrame({"a": np.minimum(u, w), "b": np.maximum(u, w), "len": shapely.length(lines)})
    e = e[e["a"] != e["b"]].groupby(["a", "b"], as_index=False)["len"].min()
    deg = np.bincount(np.r_[e["a"], e["b"]], minlength=len(ids))
    graph = csr_matrix((e["len"], (e["a"], e["b"])), shape=(len(ids), len(ids)))
    print(f"[도로] 링크 {len(r):,}개, 노드 {len(ids):,}개, 조각 {len(mid):,}개")
    return mid, seg_len, lanes, node_xy, deg, graph


def main():
    B = v.read_buildings()
    B["people"] = v.allocate_people(B)
    z, slopes, tr, crs = v.read_dem()
    B["elev"], B["slope"] = v.sample(B["xy"], z, tr, crs), v.sample(B["xy"], slopes["gradient"], tr, crs)
    s = dm.read_stops()
    xy, _, village, _ = v.read_bus()
    assert len(xy) == len(s) and np.allclose(xy, s[["x", "y"]].to_numpy())
    seoul = shapely.union_all(gpd.read_file(v.GU).to_crs(v.METRIC).geometry.to_numpy())
    am, pm = turns(s)
    we, wk, day = boardings(s)
    mid, seg_len, lanes, node_xy, deg, graph = roads(seoul)

    stop_tree = cKDTree(xy)
    B["stop_d"], stop_i = stop_tree.query(B["xy"])
    stop_z = v.sample(xy, z, tr, crs)
    dz = B["elev"] - stop_z[stop_i]
    rise = np.where(np.isnan(dz), np.nan, np.maximum(dz, 0))
    d = np.maximum(B["stop_d"], 1)
    speed = lambda sl: 6 * np.exp(-3.5 * np.abs(sl + .05)) * 1000 / 60      # Tobler, m/분
    walk = d / speed(dz / d) + d / speed(-dz / d)

    vil_xy = xy[np.array([len(x) > 0 for x in village])]
    vil_d = cKDTree(vil_xy).query(B["xy"])[0]
    print(f"[마을버스 정류장] {len(vil_xy):,}곳")
    fac = np.c_[[cKDTree(B["xy"][B["use"] == k]).query(B["xy"])[0] for k in FACS]].T
    sub_xy = v.read_subway()
    sub_d = np.maximum(cKDTree(sub_xy).query(B["xy"])[0], 50)
    node_tree = cKDTree(node_xy)
    src = np.unique(node_tree.query(sub_xy)[1])
    node_d = dijkstra(graph, directed=False, indices=src, min_only=True)
    near_d, near_i = node_tree.query(B["xy"])
    detour = (near_d + node_d[near_i]) / sub_d
    detour[~np.isfinite(detour)] = np.nan

    vuln = B["home"] & (B["slope"] >= v.SLOPE_MIN) & (B["stop_d"] > v.DIST_MIN)
    b_tree, seg_tree = cKDTree(B["xy"]), cKDTree(mid)

    def mean(a):
        return float(np.nanmean(a)) if np.any(~np.isnan(a)) else np.nan

    def feats(bi, si, ri, ni):
        h = bi[B["home"][bi]]
        st = np.unique(stop_i[h])
        sp = stop_i[h]
        wkd = wk[st].sum()
        ppl = B["people"][h].sum()
        return [mean(rise[h]), mean(am[sp]), float(seg_len[ri].sum()), float(fac[h].mean()),
                we[st].sum() / wkd if wkd > 0 else np.nan, float(vil_d[h].mean()),
                mean(walk[h]), mean(pm[sp]), float(seg_len[ri][lanes[ri] > 1].sum()),
                float((deg[ni] >= 3).sum()), float((deg[ni] == 1).sum()), mean(detour[h]),
                float(fac[h, 0].mean()), float(fac[h, 1].mean()), float(fac[h, 2].mean()), float(fac[h, 3].mean()),
                float(day[si].sum() / ppl) if ppl >= 1 else np.nan]

    x0, y0, x1, y1 = seoul.bounds
    X, Y = np.meshgrid(np.arange(np.floor(x0), x1, v.GRID_STEP), np.arange(np.floor(y0), y1, v.GRID_STEP))
    keep = shapely.contains_xy(seoul, X.ravel(), Y.ravel())
    grid = np.c_[X.ravel()[keep], Y.ravel()[keep]]

    n_p = len(PRIMARY)

    def report(title, v0, ref):
        res = [v.rank_test(v0[j], ref[:, j]) for j in range(len(NAMES))]
        p = np.array([r[0] for r in res])
        q = np.r_[v.bh(p[:n_p]), v.bh(p[n_p:])]
        print(f"\n--- {title} (참조 {len(ref):,}곳) ---")
        for j, name in enumerate(NAMES):
            if j == n_p:
                print("  (탐색)")
            pv, pct, m, n = res[j]
            if np.isnan(pv):
                print(f"  {name} : 값 {v0[j]:.3g}, 계산 불가(참조 값 {n}개)")
                continue
            print(f"  {name} : 값 {v0[j]:,.3f}, 중앙값 {m:,.3f}, 백분위 {pct * 100:.1f}%, p={pv:.4f}, q={q[j]:.4f}{' *유의' if q[j] < v.ALPHA else ''}")
            r = ref[:, j][~np.isnan(ref[:, j])]
            q5, q25, q50, q75, q95 = np.percentile(r, [5, 25, 50, 75, 95])
            print(f"    [분포] {name} : 값 {v0[j]:,.3f} / 5% {q5:,.3f} / 25% {q25:,.3f} / 50% {q50:,.3f} / 75% {q75:,.3f} / 95% {q95:,.3f} / 큰 순서 {(r > v0[j]).sum() + 1:,}위 / {len(r):,}곳")

    for no, path in v.TEAM_LISTS.items():
        t = pd.read_csv(path, encoding="utf-8-sig")
        C = v.lonlat_xy(t["경도"], t["위도"])
        c0 = C.mean(axis=0)
        off = C - c0
        off_tree, c_tree = cKDTree(off), cKDTree(C)
        reach = float(np.hypot(*off.T).max())
        for R in v.RADII:
            def pick(g, pts, tree):
                c = np.array(tree.query_ball_point(g, R + reach + 1), dtype=int)
                return c[np.isfinite(off_tree.query(pts[c] - g, distance_upper_bound=R + 1e-6)[0])] if len(c) else c

            def shape(g):
                return pick(g, B["xy"], b_tree), pick(g, xy, stop_tree), pick(g, mid, seg_tree), pick(g, node_xy, node_tree)

            parts = shape(c0)
            v0 = np.array(feats(*parts), float)
            rows, is_v = [], []
            for g in grid:
                if c_tree.query(off + g)[0].min() <= 2 * R:
                    continue
                pt = shape(g)
                if not B["home"][pt[0]].any():
                    continue
                rows.append(feats(*pt))
                is_v.append(int(vuln[pt[0]].sum()) >= v.MIN_VULN)
            ref, is_v = np.array(rows, float), np.array(is_v, bool)
            tag = "주 가설" if R == 300 else "민감도"
            report(f"군집 {no} / {R} m / 서울 전체 [{tag}]", v0, ref)
            report(f"군집 {no} / {R} m / 취약 지역만 [민감도]", v0, ref[is_v])
            v.log(f"군집 {no} 반경 {R} m 끝")
    v.log("끝")


if __name__ == "__main__":
    main()
