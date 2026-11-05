"""군집 27 노선 설계 1–2단계 : 2022년 마을버스 기준값과 허브 점수.

  1. 기준값 : 2022-04-01 마을버스 노선의 길이, 정류장 간격, 2022년 4월 승차량
  2. 허브 : 군집 27에서 2022년 마을버스 편도 길이 90% 값 안에 있는 지하철역과 주요 정류장의 허브 점수

허브 점수 H = (환승 + 크기 + 가까움) / 3
  환승 = (노선 수 백분위 + 방향 수 백분위) / 2
  크기 = max(지하철 승하차량 백분위, 버스 운행 횟수 백분위)
  가까움 = 1 - 도로 거리 백분위(기준 : 마을버스 편도 길이)
  백분위(x) = 기준 집단에서 x 이하인 값의 수 / 기준 집단의 수

입력은 읽기만 하고 파일을 만들지 않는다. 표와 지도도 만들지 않고 값만 출력한다.
군집 27의 건물은 팀원이 보낸 scheme_team/군집27 취약건물.csv를 쓴다.
"""
import re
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
from sklearn.cluster import AgglomerativeClustering, DBSCAN

import extract_cluster27_28 as ex

RAW = ex.HERE.parents[2] / "rawfiles"
ROUTE_STOPS = RAW / "2022년각월1일기준_서울시노선별정류소정보.csv"
HOURLY = RAW / "2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv"
TURNS = RAW / "tpss_sta_route_hturn_202204.zip"
CARD = RAW / "CARD_SUBWAY_MONTH_2022.csv"
MASTER = RAW / "서울시 역사마스터 정보.csv"
TEAM_LISTS = {27: ex.SCHEME / "군집27 취약건물.csv", 28: ex.SCHEME / "군집28 취약건물.csv"}
DAY, N_DAYS = "20220401", 30
EXPRESSWAY = ["101", "102"]   # 고속도로, 도시고속도로. 마을버스 경로에서 뺀다

# 분석자가 정한 값
DENSE_M = 40                  # 도로를 이 간격의 점으로 나눠 정류장과 잇는다(기존 도로 매칭과 같음)
RATIO_OK = (0.7, 2.0)         # 도로 길이 ÷ 직선 길이가 이 범위 밖이면 직선 길이를 쓴다(기존 도로 매칭과 같음)
GROUP_M = 150                 # 묶음 안 정류장끼리의 최대 거리. 줄줄이 이어 붙지 않게 완전 연결로 묶는다
STATION_M = 300               # 묶음 중심에서 이 거리 안의 지하철역을 그 허브의 역으로 본다
ACCESS_M = 150                # 허브 중심에서 이 거리 안의 도로 점까지를 도로 거리로 잰다
READ_PAD_M = 1000             # 건물을 읽을 때 경계 밖으로 더 읽는 폭
SAME_NAME_M = 500             # 이름이 같은 역이라도 이보다 멀면 다른 역으로 본다
SHORT_PAIR_M = 50             # 직선이 이보다 짧은 정류장 구간은 도로 비율 대신 아래 길이로 판단한다
SHORT_ROAD_M = 200            # 짧은 정류장 구간의 도로 길이 상한
START_M = 60                  # 출발점에서 이 거리 안의 도로 점을 모두 출발 후보로 둔다(상행·하행 링크 둘 다 잡기 위함)
TOP = 15


def route_type(no):
    """p2_bus_prot2/tools/build_nb02.py와 같은 번호 규칙이다."""
    if no.startswith("N"):
        return "심야"
    if no.startswith("TOUR"):     # 시티투어. 환승 노선으로 세지 않는다
        return "관광"
    return "마을" if re.match(r"^[가-힣]+\d+", no) else "시내"


def pct(x, ref):
    return np.searchsorted(np.sort(np.asarray(ref, float)), np.asarray(x, float), side="right") / len(ref)


def q(s, ps=(10, 50, 90)):
    return " / ".join(f"{v:,.0f}" for v in np.nanpercentile(s, ps))


def find_cluster(targets, gu, gu_col, no=27):
    """팀원이 보낸 취약 건물 목록을 군집의 기준 건물로 쓰고, 주변 건물 성격을 출력한다."""
    t = pd.read_csv(TEAM_LISTS[no], encoding="utf-8-sig", dtype={"최근접정류장ARS": str})
    row = targets.loc[no]
    if set(t["군집ID"]) != {row["군집ID"]} or len(t) != row["취약건물수"]:
        raise SystemExit(f"팀 건물 목록이 군집 {no}와 다르다 : {t['군집ID'].unique().tolist()}, {len(t)}개 (기대 {row['군집ID']}, {row['취약건물수']}개)")
    p = gpd.GeoSeries(gpd.points_from_xy(t["경도"], t["위도"]), crs=4326).to_crs(ex.METRIC)
    homes = np.c_[p.x, p.y]
    span = homes.max(axis=0) - homes.min(axis=0)
    print(f"\n[군집 {no}] 팀 목록 건물 {len(homes)}개, 동서 {span[0]:.0f} m × 남북 {span[1]:.0f} m")
    print(f"평균 : 정류장 {t['최근접정류장거리_m'].mean():.2f} m, 경사 {t['경사도'].mean():.2f} 도, 고도 {t['고도_m'].mean():.2f} m")

    jongno = gu[gu[gu_col] == "종로구"].geometry.iloc[0]
    # 파일 좌표계와 분석 좌표계가 어긋나도 경계의 건물이 빠지지 않게 여유를 두고 읽는다.
    b = ex.read_buildings(box(*jongno.buffer(READ_PAD_M).bounds))
    b["연면적_수"] = pd.to_numeric(b["연면적"], errors="coerce")
    b["승인연도"] = pd.to_datetime(b["사용승인일"], errors="coerce").dt.year
    xy = ex.to_metric(b.geometry, ex.CRS_CASES["datum이동있음"])
    near = cKDTree(homes).query(xy)[0]
    print(f"\n--- 군집 {no} 주변 건물 성격 (2022-12-03판, 군집 건물 포함) ---")
    for r in (300, 500):
        part = b[near <= r]
        ex.describe(f"{r}m 안", part)
        print("  법정동 :", part["법정동"].value_counts().head(5).to_dict())
    inside = gpd.GeoSeries(gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=ex.METRIC).within(jongno).to_numpy()
    ex.describe("종로구 전체(비교 기준)", b[inside])
    return homes


def build_graph(bounds):
    """표준노드링크를 DENSE_M 간격의 점으로 나눈 방향 그래프를 만든다. 고속도로, 도시고속도로는 뺀다."""
    crs = pyogrio.read_info(ex.ROAD, encoding="cp949")["crs"]
    bbox = tuple(gpd.GeoSeries([box(*bounds)], crs=ex.METRIC).to_crs(crs).total_bounds)
    r = pyogrio.read_dataframe(ex.ROAD, bbox=bbox, encoding="cp949",
                               columns=["F_NODE", "T_NODE", "ROAD_RANK", "ROAD_NAME", "LANES", "REST_VEH", "REST_W", "REST_H"]).to_crs(ex.METRIC)
    r = r[~r["ROAD_RANK"].astype(str).isin(EXPRESSWAY)].reset_index(drop=True)
    ids, xs, ys, link_of, u, v, w, edge_link = {}, [], [], [], [], [], [], []

    def node(key, x, y, li):
        if key not in ids:
            ids[key] = len(xs)
            xs.append(x)
            ys.append(y)
            link_of.append(li)
        return ids[key]

    for li, (f, t, geom) in enumerate(zip(r["F_NODE"], r["T_NODE"], r.geometry)):
        pts = shapely.get_coordinates(geom)
        prev = node(f, *pts[0], li)
        for i in range(len(pts) - 1):
            seg = float(np.hypot(*(pts[i + 1] - pts[i])))
            n = max(1, int(np.ceil(seg / DENSE_M)))
            for k in range(1, n + 1):
                at = pts[i] + (pts[i + 1] - pts[i]) * k / n
                cur = node(t, *at, li) if (i == len(pts) - 2 and k == n) else node((li, i, k), *at, li)
                u.append(prev)
                v.append(cur)
                w.append(max(seg / n, .01))
                edge_link.append(li)
                prev = cur
    xy = np.c_[xs, ys]
    e = pd.DataFrame({"u": u, "v": v, "w": w, "link": edge_link}).sort_values("w").drop_duplicates(["u", "v"])
    size = len(xy)
    forward = csr_matrix((e["w"], (e["u"], e["v"])), shape=(size, size))
    both = pd.concat([e, e.rename(columns={"u": "v", "v": "u"})]).sort_values("w").drop_duplicates(["u", "v"])
    undirected = csr_matrix((both["w"], (both["u"], both["v"])), shape=(size, size))
    print(f"\n[도로] 링크 {len(r):,}개, 점 {size:,}개")
    link_of = np.array(link_of)
    # 교차점의 이름은 그 점을 먼저 만든 링크의 것이다. 경로의 도로 이름과 차로는 edges(간선 단위)로 본다.
    edges = dict(zip(zip(e["u"].tolist(), e["v"].tolist()), e["link"].tolist()))
    return xy, r["ROAD_NAME"].to_numpy(dtype=object)[link_of], forward, undirected, edges, r


def read_routes(seoul):
    oa = pd.read_csv(ROUTE_STOPS, encoding="cp949", dtype=str,
                     usecols=["STDR_DE", "ROUTE_ID", "ROUTE_NM", "STTN_SN", "NODE_ID", "STTN_NO", "NODE_NM", "CRDNT_X", "CRDNT_Y"])
    oa = oa[(oa["STDR_DE"] == DAY) & (oa["STTN_NO"].fillna("") != "~")].copy()
    oa["경도"], oa["위도"] = pd.to_numeric(oa["CRDNT_X"], errors="coerce"), pd.to_numeric(oa["CRDNT_Y"], errors="coerce")
    oa = oa[(oa["경도"] > 120) & (oa["위도"] > 30)]
    p = gpd.GeoSeries(gpd.points_from_xy(oa["경도"], oa["위도"]), crs=4326, index=oa.index).to_crs(ex.METRIC)
    oa["x"], oa["y"], oa["서울"] = p.x, p.y, p.within(seoul)
    oa["순번"] = oa["STTN_SN"].astype(int)
    oa["유형"] = oa["ROUTE_NM"].map(route_type)
    oa = oa.sort_values(["ROUTE_ID", "순번"]).reset_index(drop=True)
    by = oa.groupby("ROUTE_ID")
    oa["다음x"], oa["다음y"] = by["x"].shift(-1), by["y"].shift(-1)
    print(f"\n[노선 {DAY}] " + str(oa.groupby("유형")["ROUTE_ID"].nunique().to_dict()))
    return oa


def baseline(oa, xy, undirected):
    """마을버스 정류장 사이를 도로로 이어 노선 길이와 간격을 잰다."""
    g = oa[oa["유형"] == "마을"].copy()
    tree = cKDTree(xy)
    snap, g["a"] = tree.query(g[["x", "y"]].to_numpy())
    g["b"] = g.groupby("ROUTE_ID")["a"].shift(-1)
    g["직선"] = np.hypot(g["다음x"] - g["x"], g["다음y"] - g["y"])
    pairs = g.dropna(subset=["b"]).astype({"b": int})
    road = {}
    for a, part in pairs[["a", "b", "직선"]].drop_duplicates(["a", "b"]).groupby("a"):
        d = dijkstra(undirected, indices=a, limit=max(3000.0, 6 * part["직선"].max()))
        road.update({(a, b): d[b] for b in part["b"]})
    pairs = pairs.assign(도로=[road[k] for k in zip(pairs["a"], pairs["b"])])
    ratio = pairs["도로"] / pairs["직선"].clip(lower=1)
    finite = np.isfinite(pairs["도로"])
    ok = finite & (ratio.between(*RATIO_OK) | ((pairs["직선"] < SHORT_PAIR_M) & (pairs["도로"] <= SHORT_ROAD_M)))
    pairs["간격"] = pairs["도로"].where(ok, pairs["직선"])
    print(f"정류장 구간 {len(pairs):,}개, 도로 거리가 없는 구간 {int((~finite).sum())}개, 간격 0 구간 {int((pairs['간격'] <= 0).sum())}개")
    print("\n=== 1. 2022 마을버스 기준값 (10% / 50% / 90%) ===")
    print(f"정류장 ↔ 도로 거리 중앙값 {np.median(snap):.1f} m, 100 m 밖 {(snap > 100).mean() * 100:.1f}%")
    print(f"도로 길이를 쓴 정류장 구간 {ok.mean() * 100:.1f}%, 나머지는 표준노드링크에 길이 없거나 돌아가서 직선 길이를 씀")
    route = pairs.groupby("ROUTE_ID").agg(이름=("ROUTE_NM", "first"), 전체=("간격", "sum"), 직선전체=("직선", "sum"))
    route["정류장"] = g.groupby("ROUTE_ID").size()
    route["편도"] = route["전체"] / 2
    print(f"노선 {len(route)}개, 정류장 수 {q(route['정류장'])}개")
    print(f"노선 전체 길이 {q(route['전체'])} m (직선 합 {q(route['직선전체'])} m)")
    print(f"편도 길이(전체 ÷ 2) {q(route['편도'])} m")
    print(f"정류장 간격 {q(pairs['간격'])} m")
    route.attrs["간격 중앙값"] = float(pairs["간격"].median())
    route.attrs["간격"] = pairs["간격"].to_numpy()

    head = pd.read_csv(HOURLY, encoding="cp949", nrows=0).columns
    board_cols = [c for c in head if c.endswith("승차총승객수")]
    h = pd.read_csv(HOURLY, encoding="cp949", dtype={"노선번호": str}, usecols=["노선번호", *board_cols])
    day = h[board_cols].sum(axis=1).groupby(h["노선번호"]).sum() / N_DAYS
    route["하루 승차"] = route["이름"].map(day)
    route["km당 승차"] = route["하루 승차"] / (route["전체"] / 1000)
    print(f"승하차 자료와 이름이 맞는 노선 {route['하루 승차'].notna().sum()}개 / {len(route)}개")
    print(f"노선 하루 승차 {q(route['하루 승차'])}명, 전체 길이 km당 {q(route['km당 승차'])}명")
    return route


def read_turns(oa):
    with zipfile.ZipFile(TURNS) as z, z.open(z.infolist()[0]) as f:
        t = pd.read_csv(f, encoding="cp949", dtype={"노선_ID": str, "정류장_ID": str},
                        usecols=["노선_ID", "정류장_ID", "버스운행횟수_일"])
    city = set(oa.loc[oa["유형"] == "시내", "ROUTE_ID"])
    t = t[t["노선_ID"].isin(city)]
    day = t.groupby("정류장_ID")["버스운행횟수_일"].sum() / N_DAYS
    nodes = set(oa.loc[oa["유형"] == "시내", "NODE_ID"])
    print(f"\n[운행 횟수] 시내버스 정류장 {len(nodes):,}개 중 값이 있는 곳 {len(nodes & set(day.index)):,}개")
    return day


def read_stations(seoul):
    m = pd.read_csv(MASTER, encoding="cp949")
    m.columns = ["ID", "역", "호선", "위도", "경도"]
    norm = lambda s: re.sub(r"역$", "", re.sub(r"\(.*?\)", "", str(s)).strip())
    m["키"] = m["역"].map(norm)
    m["위도"], m["경도"] = pd.to_numeric(m["위도"], errors="coerce"), pd.to_numeric(m["경도"], errors="coerce")
    m = m.dropna(subset=["위도", "경도"]).reset_index(drop=True)
    p = gpd.GeoSeries(gpd.points_from_xy(m["경도"], m["위도"]), crs=4326).to_crs(ex.METRIC)
    m["x"], m["y"] = p.x, p.y
    # 이름이 같아도 멀리 떨어진 역(예 : 5호선 양평과 중앙선 양평)은 나눈다.
    m["자리"] = 0
    for _, part in m.groupby("키"):
        if len(part) > 1:
            m.loc[part.index, "자리"] = DBSCAN(eps=SAME_NAME_M, min_samples=1).fit_predict(part[["x", "y"]].to_numpy())
    st = m.groupby(["키", "자리"]).agg(x=("x", "mean"), y=("y", "mean"), 호선=("호선", lambda v: " ".join(sorted(set(map(str, v)))))).reset_index()
    st["같은 이름 자리"] = st.groupby("키")["자리"].transform("nunique")
    card = pd.read_csv(CARD, encoding="cp949", usecols=range(6), dtype={"사용일자": str})
    card = card[card["사용일자"].str.startswith("202204")]
    day = (card["승차총승객수"] + card["하차총승객수"]).groupby(card["역명"].map(norm)).sum() / N_DAYS
    # 카드 자료의 역명으로는 자리를 나눌 수 없어, 같은 이름이 여러 자리면 승하차를 똑같이 나눈다.
    st["지하철"] = st["키"].map(day) / st["같은 이름 자리"]
    split = st.loc[st["같은 이름 자리"] > 1, "키"].unique().tolist()
    st["역"] = st["키"].where(st["자리"] == 0, st["키"] + "#" + st["자리"].astype(str))
    inside = gpd.GeoSeries(gpd.points_from_xy(st["x"], st["y"]), crs=ex.METRIC).within(seoul).to_numpy()
    st = st[inside].reset_index(drop=True)
    print(f"[지하철] 서울 안 역 {len(st)}개, 2022년 4월 승하차와 맞는 역 {st['지하철'].notna().sum()}개, 같은 이름이 여러 자리인 역 {split}")
    return st


def make_hubs(oa, stations, turns):
    """시내버스 정류장을 묶고, 같은 지하철역에 붙는 묶음은 하나로 합친다."""
    city = oa[(oa["유형"] == "시내") & oa["서울"]].copy()
    s = city.drop_duplicates("NODE_ID")[["NODE_ID", "x", "y"]].reset_index(drop=True)
    s["묶음"] = AgglomerativeClustering(n_clusters=None, distance_threshold=GROUP_M, linkage="complete").fit_predict(s[["x", "y"]].to_numpy())
    c = s.groupby("묶음")[["x", "y"]].mean()
    dist, idx = cKDTree(stations[["x", "y"]].to_numpy()).query(c.to_numpy(), distance_upper_bound=STATION_M)
    # 빈 값이 NaN으로 바뀌면 참으로 판정되므로, 열에 넣기 전의 거리로 나눈다.
    c["허브"] = [f"역:{stations.at[i, '역']}" if d <= STATION_M else f"묶음:{g}" for g, d, i in zip(c.index, dist, idx)]
    s["허브"] = s["묶음"].map(c["허브"])
    city = city.merge(s[["NODE_ID", "허브"]], on="NODE_ID")
    city["방위"] = np.floor((np.degrees(np.arctan2(city["다음x"] - city["x"], city["다음y"] - city["y"])) % 360) / 45)
    hub = city.groupby("허브").agg(이름=("NODE_NM", lambda v: v.value_counts().index[0]), 노선수=("ROUTE_ID", "nunique"),
                                 방향수=("방위", "nunique"))
    hub[["x", "y"]] = s.groupby("허브")[["x", "y"]].mean()
    hub["운행"] = s.assign(운행=s["NODE_ID"].map(turns).fillna(0)).groupby("허브")["운행"].sum()
    hub["역"] = [h[2:] if h.startswith("역:") else None for h in hub.index]
    hub["지하철"] = hub["역"].map(stations.set_index("역")["지하철"])
    print(f"\n[허브 묶음] 시내버스 정류장 {len(s):,}개 → 허브 {len(hub):,}개, 묶음당 정류장 {q(s['허브'].value_counts())}개, 역 허브 {hub['역'].notna().sum()}개")
    return hub, s


def maeul_hub_need(oa, hub, members):
    """마을버스 노선마다 가장 큰 연계 허브의 시내버스 노선 수를 재서, 통과 조건의 노선 수를 정한다."""
    tree = cKDTree(members[["x", "y"]].to_numpy())
    routes, is_station = members["허브"].map(hub["노선수"]).to_numpy(), members["허브"].map(hub["역"]).notna().to_numpy()
    g = oa[(oa["유형"] == "마을") & oa["서울"]].copy()
    near = tree.query_ball_point(g[["x", "y"]].to_numpy(), GROUP_M)      # 가장 가까운 곳이 아니라 150 m 안의 모든 정류장을 본다
    g["노선수"] = [routes[n].max() if n else 0 for n in near]
    g["역"] = [bool(is_station[n].any()) if n else False for n in near]
    per = g.groupby("ROUTE_ID").agg(최대=("노선수", "max"), 역=("역", "any"))
    hub.attrs["마을 연계 노선 수"] = per["최대"].to_numpy()
    need = int(per["최대"].median())
    print("\n=== 2. 허브 통과 조건 ===")
    print(f"마을버스 {len(per)}개 노선의 가장 큰 연계 허브 : 시내버스 노선 수 {q(per['최대'])}개, 지하철역 연계 {per['역'].mean() * 100:.1f}%")
    print(f"통과 조건 : 지하철역이거나 시내버스 노선 {need}개 이상(마을버스 노선별 값의 중앙값)")
    return need


def score(hub, stations, route, xy, forward, homes, need, gu, gu_col, names):
    tree = cKDTree(xy)
    center = homes.mean(axis=0)
    snap, start = tree.query(center)
    starts = tree.query_ball_point(xy[start], START_M)
    print(f"\n[출발점] 군집 건물 중심에서 {snap:.0f} m 떨어진 도로 점, 도로 이름 {names[start]}, 출발 후보 점 {len(starts)}개")
    go = dijkstra(forward, indices=starts, min_only=True)
    back = dijkstra(forward.T.tocsr(), indices=starts, min_only=True)
    limit = float(np.percentile(route["편도"], 90))

    hub = hub.copy()
    near = tree.query_ball_point(hub[["x", "y"]].to_numpy(), ACCESS_M)
    hub["가는 거리"] = [go[n].min() if n else np.inf for n in near]
    hub["오는 거리"] = [back[n].min() if n else np.inf for n in near]
    hub["도로 거리"] = (hub["가는 거리"] + hub["오는 거리"]) / 2
    hub["환승"] = (pct(hub["노선수"], hub["노선수"]) + pct(hub["방향수"], hub["방향수"])) / 2
    sub = pct(hub["지하철"].fillna(-1), stations["지하철"].dropna())
    hub["크기"] = np.maximum(sub, pct(hub["운행"], hub["운행"]))
    hub["가까움"] = 1 - pct(hub["도로 거리"].replace(np.inf, 1e9), route["편도"])
    hub["H"] = (hub["환승"] + hub["크기"] + hub["가까움"]) / 3

    points = gpd.GeoDataFrame(hub[[]], geometry=gpd.points_from_xy(hub["x"], hub["y"]), crs=ex.METRIC)
    hub["구"] = gpd.sjoin(points, gu[[gu_col, "geometry"]], how="left", predicate="within")[gu_col].groupby(level=0).first()

    in_range = hub[hub["도로 거리"] <= limit]
    passed = in_range[in_range["역"].notna() | (in_range["노선수"] >= need)].sort_values("H", ascending=False)
    passed.attrs["전체 허브 수"], passed.attrs["거리 안 허브 수"] = len(hub), len(in_range)
    print(f"거리 한도 : 2022 마을버스 편도 길이 90% 값 {limit:,.0f} m")
    print(f"서울 허브 묶음 {len(hub):,}개 → 거리 안 {len(in_range)}개 → 통과 {len(passed)}개")
    print(f"\n=== 허브 점수 상위 {TOP}개 (도로 거리는 가는 길과 오는 길의 평균) ===")
    for rank, (_, r) in enumerate(passed.head(TOP).iterrows(), 1):
        subway = f"역 {r['역']}, 하루 승하차 {r['지하철']:,.0f}명" if pd.notna(r["역"]) else "역 없음"
        print(f"{rank:2d}. H {r['H']:.3f} | {r['이름']} ({r['구']}) | 도로 {r['도로 거리']:,.0f} m (가는 {r['가는 거리']:,.0f}, 오는 {r['오는 거리']:,.0f}) | "
              f"노선 {r['노선수']}개, 방향 {r['방향수']:.0f}개, 운행 {r['운행']:,.0f}회/일 | {subway} | 환승 {r['환승']:.2f} 크기 {r['크기']:.2f} 가까움 {r['가까움']:.2f}")
    if len(passed):
        c = passed.sort_values("도로 거리").iloc[0]
        print(f"\n[가장 가까운 허브] {c['이름']} ({c['구']}), 도로 {c['도로 거리']:,.0f} m, H {c['H']:.3f}, H 순위 {int((passed['H'] > c['H']).sum()) + 1}위")
    return passed


def main():
    targets = ex.read_targets()
    gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
    gu_col = max((c for c in gu.columns if c != "geometry"), key=lambda c: int(gu[c].astype(str).str.contains("종로구").sum()))
    seoul = gu.union_all()
    homes = find_cluster(targets, gu, gu_col)
    xy, names, forward, undirected, _, _ = build_graph(np.r_[np.array(gu.total_bounds[:2]) - 2000, np.array(gu.total_bounds[2:]) + 2000])
    oa = read_routes(seoul)
    route = baseline(oa, xy, undirected)
    stations = read_stations(seoul)
    hub, members = make_hubs(oa, stations, read_turns(oa))
    need = maeul_hub_need(oa, hub, members)
    score(hub, stations, route, xy, forward, homes, need, gu, gu_col, names)


if __name__ == "__main__":
    main()
