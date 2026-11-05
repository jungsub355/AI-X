"""군집 27 노선 설계 3–5단계 : 노선 후보, 노선 점수, 가중치 검정, 기존 마을버스 점유 확인.

노선 점수 S = 100 x [ wE x E + wC x C + wK x (1 - K) ], wE = wC = wK = 1/3
  E = (포함 비율 + 수요 + 보행 부담 감소율) / 3
  C = (환승 + 접근) / 2, 접근 = 1 - 허브까지 왕복 길이 백분위
  K = (왕복 길이 백분위 + 마을버스 중복 구간 비율) / 2
  수요 = 노선 전체 길이 km당 예측 승차량의 백분위(기준 : 2022 마을버스 노선의 실제 값).
         회귀의 교차 검증 R²가 0.1 미만이면 정류장 300m 안 평균 인구의 백분위로 바꾼다(기준 : 2022 마을버스 노선별 같은 값).
  보행 시간 = 거리 / 속도, 속도(km/h) = 6 x exp(-3.5 x |tan(경사) + 0.05|) (오르막과 내리막의 평균)
통과 조건 : 전체 길이가 2022 마을버스 90% 값 이하, 마을버스 중복 구간 비율 50% 미만
가중치 검정 : Dirichlet(1, 1, 1)에서 10,000번 뽑아 허브 묶음별 1위 유지율을 잰다. 70% 이상이면 결론으로 쓴다.

후보 모양(군집 28은 보류)
  왕복 : 허브 → 군집 27 → 회차 → 허브. 허브마다 방향별로 경로 3개까지 만든다.
  선형 : 허브 A → 군집 27 → 허브 B → 군집 27 → 허브 A. 회차는 양 끝 허브에서 한다.
회차는 반대 방향 링크가 있는 표준노드링크의 노드에서 할 수 있다고 본다. 회전 제한은 적용하지 않고, 실제로 돌 수 있는지는 확인하지 못한다.
군집 앞 회차 후보는 "군집 27 앞에서 돌 수 있다면"을 가정한 민감도 분석이고, 본 순위에 넣지 않는다.

사용 : cluster27_route_search.py [--save]
  --save : 그림과 노트북에 쓸 결과를 p2/tools/_work/cluster27_route.pkl에 저장한다.
입력은 읽기만 한다. 표와 지도를 만들지 않고 값만 출력한다.
"""
import argparse
import itertools
import pickle
from types import SimpleNamespace

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import box
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, cross_val_score

import cluster27_baseline_hubs as base
import extract_cluster27_28 as ex

POP = next(ex.DATA.glob("2022년_인구총괄*.csv"))
OA = next((ex.DATA / "census_boundary_2025").glob("*.shp"))
RESULT = ex.HERE.parents[2] / "tools" / "_work" / "cluster27_route.pkl"

# 사용자와 정한 값
WEIGHTS = np.array([1, 1, 1]) / 3
STOP_REACH = 300
OCCUPIED = 0.5
KEEP_RATE = 0.7
N_DRAW = 10000
# 분석자가 정한 값
OVERLAP_M = 30                # 마을버스 경로에서 이 거리 안이면 같은 도로로 본다
MIN_R2 = 0.1                  # 교차 검증 R²가 이보다 낮으면 수요 항목을 300m 안 인구로 바꾼다
PENALTY = 1.5                 # 대안 경로를 찾을 때 이미 쓴 도로의 비용에 곱한다
N_ALT = 3
SAME = 0.9                    # 같은 허브 후보끼리 지나는 칸이 이만큼 같으면 하나만 남긴다
GRID = 50
TOP = 10
DETAIL = 3
VIA_COS = -0.7                # 통과 지점 2개의 방향 코사인 상한(거의 반대 방향만 인정)
DENSE_STEP = 40               # 도로로 잇지 못한 마을버스 구간을 직선 위에 찍는 간격


def buildings(gu):
    crs = pyogrio.read_info(ex.BLD, encoding="cp949")["crs"]
    pad = shapely.buffer(box(*gu.total_bounds), base.READ_PAD_M)
    bbox = tuple(gpd.GeoSeries([pad], crs=ex.METRIC).to_crs(crs).total_bounds)
    b = pyogrio.read_dataframe(ex.BLD, bbox=bbox, encoding="cp949", columns=["A9", "A14"])
    xy = ex.to_metric(b.geometry.centroid, ex.CRS_CASES["datum이동있음"])
    area = pd.to_numeric(b["A14"], errors="coerce").where(lambda s: s > 0)
    home = b["A9"].astype(str).isin(["단독주택", "공동주택"]).to_numpy()

    pop = pd.read_csv(POP, encoding="utf-8-sig", header=None, names=["연도", "집계구", "항목", "값"], dtype=str)
    pop = pop[pop["항목"] == "to_in_001"].assign(값=lambda d: pd.to_numeric(d["값"], errors="coerce")).set_index("집계구")["값"]
    oa = gpd.read_file(OA)[["TOT_OA_CD", "geometry"]].to_crs(ex.METRIC)
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xy[home, 0], xy[home, 1]), crs=ex.METRIC)
    joined = gpd.sjoin(pts, oa, predicate="within")
    joined = joined[~joined.index.duplicated()]
    weight = area[home].fillna(area[home].median()).to_numpy()[joined.index]
    code = joined["TOT_OA_CD"].to_numpy()
    total = pd.Series(weight).groupby(code).transform("sum").to_numpy()
    people = np.zeros(len(xy))
    people[np.flatnonzero(home)[joined.index]] = pd.Series(code).map(pop).fillna(0).to_numpy() * weight / total
    has_home = pd.Series(code).nunique()
    print(f"\n[건물] 서울 {len(xy):,}개, 주거 {int(home.sum()):,}개")
    print(f"[인구] 2022년 인구 + 2025년 2분기 집계구 경계. 인구 합 {pop.sum():,.0f}명 중 주거 건물에 나눈 인구 {people.sum():,.0f}명 "
          f"({people.sum() / pop.sum() * 100:.1f}%), 인구 코드가 경계에 있는 비율 {pop.index.isin(oa['TOT_OA_CD']).mean() * 100:.1f}%, "
          f"경계 코드가 인구에 있는 비율 {oa['TOT_OA_CD'].isin(pop.index).mean() * 100:.1f}%, 주거 건물이 있는 집계구 {has_home:,}개 / {len(oa):,}개")
    return cKDTree(xy), area.fillna(0).to_numpy(), people


def around(points, tree, area, people):
    idx = tree.query_ball_point(points, STOP_REACH, workers=-1)
    floor = np.array([area[i].sum() for i in idx])
    pop = np.array([people[i].sum() for i in idx])
    return floor, pop


def fit_demand(oa, slope_fn, tree, area, people):
    """노선–정류장 단위 승차를 회귀한다. 후보 노선 1개의 정류장 승차를 합해 실제 노선 1개와 비교하기 위해서다."""
    head = pd.read_csv(base.HOURLY, encoding="cp949", nrows=0).columns
    cols = [c for c in head if c.endswith("승차총승객수")]
    h = pd.read_csv(base.HOURLY, encoding="cp949", dtype={"노선번호": str, "표준버스정류장ID": str}, usecols=["노선번호", "표준버스정류장ID", *cols])
    h = h[h["노선번호"].map(base.route_type) == "마을"]
    day = (h[cols].sum(axis=1).groupby([h["노선번호"], h["표준버스정류장ID"]]).sum() / base.N_DAYS).rename("승차").reset_index()
    s = oa[(oa["유형"] == "마을") & oa["서울"]].drop_duplicates("NODE_ID")[["NODE_ID", "x", "y"]].reset_index(drop=True)
    floor, pop = around(s[["x", "y"]].to_numpy(), tree, area, people)
    s["log연면적"], s["log인구"], s["경사"], s["인구"] = np.log1p(floor), np.log1p(pop), slope_fn(s[["x", "y"]].to_numpy()), pop
    d = day.merge(s, left_on="표준버스정류장ID", right_on="NODE_ID").dropna(subset=["경사"])
    print(f"\n=== 3-1. 수요 회귀 ===\n마을버스 노선–정류장 표본 {len(d):,}개 (정류장 {d['NODE_ID'].nunique():,}곳), 승차 중앙값 {d['승차'].median():.0f}명/일")
    X, y = d[["log연면적", "log인구", "경사"]].to_numpy(), np.log1p(d["승차"].to_numpy())
    # 같은 정류장의 여러 노선이 학습과 평가에 갈리지 않게 정류장 단위로 나눈다.
    r2 = cross_val_score(LinearRegression(), X, y, cv=GroupKFold(5), groups=d["NODE_ID"], scoring="r2")
    model = LinearRegression().fit(X, y)
    smear = float(np.exp(y - model.predict(X)).mean())
    print(f"5겹 교차 검증 R² 평균 {r2.mean():.3f} (최저 {r2.min():.3f}, 최고 {r2.max():.3f}), 전체 적합 R² {model.score(X, y):.3f}")
    print(f"계수 : 절편 {model.intercept_:.3f}, log(1+300m 연면적) {model.coef_[0]:.3f}, log(1+300m 인구) {model.coef_[1]:.3f}, 경사(도당) {model.coef_[2]:.4f}")
    info = {"R2": float(r2.mean()), "R2 최저": float(r2.min()), "R2 최고": float(r2.max()), "적합 R2": float(model.score(X, y)),
            "계수": model.coef_.tolist(), "표본": len(d)}
    # 대체 수요 항목의 기준 : 후보 노선과 같은 단위인 마을버스 노선별 정류장 평균 인구
    stops_of = oa.loc[(oa["유형"] == "마을") & oa["서울"], ["ROUTE_ID", "NODE_ID"]].merge(s[["NODE_ID", "인구"]], on="NODE_ID")
    ref = stops_of.groupby("ROUTE_ID")["인구"].mean().to_numpy()
    print(f"마을버스 노선별 정류장 300m 평균 인구 10/50/90% : {base.q(ref)}명")
    return model, smear, info, ref


def maeul_paths(oa, xy, undirected, center):
    """군집 27 주변 마을버스의 정류장 사이를 도로로 잇는다. 잇지 못한 구간은 직선 위의 점으로 넣어 중복 계산에서 빠지지 않게 한다."""
    g = oa[oa["유형"] == "마을"]
    near = g.loc[np.hypot(g["x"] - center[0], g["y"] - center[1]) <= 12000, "ROUTE_ID"].unique()
    g = g[g["ROUTE_ID"].isin(near)].copy()
    g["a"] = cKDTree(xy).query(g[["x", "y"]].to_numpy())[1]
    g["b"] = g.groupby("ROUTE_ID")["a"].shift(-1)
    g["직선"] = np.hypot(g["다음x"] - g["x"], g["다음y"] - g["y"])
    pairs = g.dropna(subset=["b"]).astype({"b": int})
    seg = {}
    for a, part in pairs[["a", "b", "직선"]].drop_duplicates(["a", "b"]).groupby("a"):
        d, pred = dijkstra(undirected, indices=a, limit=max(3000.0, 6 * part["직선"].max()), return_predecessors=True)
        for b, line in zip(part["b"], part["직선"]):
            short = line < base.SHORT_PAIR_M and d[b] <= base.SHORT_ROAD_M
            if np.isfinite(d[b]) and (short or base.RATIO_OK[0] <= d[b] / max(line, 1) <= base.RATIO_OK[1]):
                path = [b]
                while path[-1] != a:
                    path.append(int(pred[path[-1]]))
                seg[(a, b)] = path
    routes, straight = {}, 0
    for name, part in pairs.groupby("ROUTE_NM"):
        pts = []
        for a, b, x0, y0, x1, y1, line in zip(part["a"], part["b"], part["x"], part["y"], part["다음x"], part["다음y"], part["직선"]):
            if (a, b) in seg:
                pts.append(xy[seg[(a, b)]])
            else:
                straight += 1
                t = np.linspace(0, 1, max(2, int(line // DENSE_STEP) + 1))
                pts.append(np.c_[x0 + (x1 - x0) * t, y0 + (y1 - y0) * t])
        routes[name] = np.vstack(pts)
    print(f"\n[마을버스 경로] 주변 {len(routes)}개 노선, 도로로 잇지 못해 직선으로 넣은 정류장 구간 {straight}개 / {len(pairs):,}개")
    return routes, g.drop_duplicates(["ROUTE_NM", "NODE_ID"])[["ROUTE_NM", "NODE_NM", "x", "y"]]


def via_nodes(xy, forward, names, start):
    """군집 옆 같은 도로에서 거의 반대 방향으로 달리는 도로 점 2개를 고른다. 나가는 간선이 하나뿐인 점(교차점이 아닌 점)만 쓴다."""
    starts = np.array(cKDTree(xy).query_ball_point(xy[start], base.START_M))
    starts = starts[np.argsort(np.hypot(*(xy[starts] - xy[start]).T))]
    plain = [int(n) for n in starts if forward.indptr[n + 1] - forward.indptr[n] == 1 and names[n] == names[start]]
    if not plain:
        raise SystemExit("군집 옆에서 통과 지점을 찾지 못했다")

    def heading(n):
        d = xy[forward.indices[forward.indptr[n]]] - xy[n]
        return d / max(np.hypot(*d), .01)

    via = [plain[0]]
    for n in plain[1:]:
        if np.dot(heading(n), heading(plain[0])) <= VIA_COS:
            via.append(n)
            break
    return via, [int(n) for n in starts]


def walk_back(pred, node, stop):
    seq = [node]
    while seq[-1] != stop:
        seq.append(int(pred[seq[-1]]))
    return seq


def candidates(hubs, xy, forward, via, length_limit):
    tree = cKDTree(xy)
    near = {h: np.array(n, dtype=int) for h, n in zip(hubs.index, tree.query_ball_point(hubs[["x", "y"]].to_numpy(), base.ACCESS_M))}
    trees = {}
    rev = forward.T.tocsr()
    for v in via:
        go, go_p = dijkstra(forward, indices=v, return_predecessors=True)
        back, back_p = dijkstra(rev, indices=v, return_predecessors=True)
        trees[v] = (go, go_p, back, back_p)
    pos = {}
    for row in range(forward.shape[0]):
        for p in range(forward.indptr[row], forward.indptr[row + 1]):
            pos[(row, int(forward.indices[p]))] = p

    out, turn = [], []
    for h, v in itertools.product(hubs.index, via):
        n = near[h]
        if not len(n):
            continue
        go, go_p, back, back_p = trees[v]
        node = int(n[np.argmin(go[n] + back[n])])
        if not np.isfinite(go[node] + back[node]):
            continue
        to_v = walk_back(back_p, node, v)                 # 허브 → 군집
        to_h = walk_back(go_p, node, v)[::-1]             # 군집 → 허브
        g = forward.copy()
        paths = [(to_v, to_h)]
        for _ in range(N_ALT - 1):
            for path in paths[-1]:
                for a, b in zip(path[:-1], path[1:]):
                    g.data[pos[(a, b)]] = forward.data[pos[(a, b)]] * PENALTY
            d1, p1 = dijkstra(g, indices=node, return_predecessors=True, limit=length_limit)
            d2, p2 = dijkstra(g, indices=v, return_predecessors=True, limit=length_limit)
            if not (np.isfinite(d1[v]) and np.isfinite(d2[node])):
                break
            paths.append((walk_back(p1, v, node)[::-1], walk_back(p2, node, v)[::-1]))
        for a, b in paths:
            out.append({"모양": "왕복", "허브": (h,), "경로": a + b[1:], "허브왕복": None})
    # 선형 후보 : A → v1 → B → v2 → A
    if len(via) == 2:
        v1, v2 = via
        go1, gp1, back1, bp1 = trees[v1]
        go2, gp2, back2, bp2 = trees[v2]
        for a, b in itertools.permutations(hubs.index, 2):
            na, nb = near[a], near[b]
            if not (len(na) and len(nb)):
                continue
            node_a = int(na[np.argmin(back1[na] + go2[na])])
            node_b = int(nb[np.argmin(go1[nb] + back2[nb])])
            total = back1[node_a] + go1[node_b] + back2[node_b] + go2[node_a]
            if not np.isfinite(total) or total > length_limit:
                continue
            walk = walk_back(bp1, node_a, v1)
            walk += walk_back(gp1, node_b, v1)[::-1][1:]
            walk += walk_back(bp2, node_b, v2)[1:]
            walk += walk_back(gp2, node_a, v2)[::-1][1:]
            out.append({"모양": "선형", "허브": (a, b), "경로": walk,
                        "허브왕복": min(back1[node_a] + go2[node_a], go1[node_b] + back2[node_b])})
    # 민감도 : 군집 앞에서 돌 수 있다고 가정한 왕복(허브 → v1, 돌기, v2 → 허브). 들어올 때 군집 건물 앞까지 온다.
    if len(via) == 2:
        v1, v2 = via
        go1, gp1, back1, bp1 = trees[v1]
        go2, gp2, back2, bp2 = trees[v2]
        for h in hubs.index:
            n = near[h]
            if not len(n):
                continue
            for x, y, bx, gy in ((v1, v2, (back1, bp1), (go2, gp2)), (v2, v1, (back2, bp2), (go1, gp1))):
                node = int(n[np.argmin(bx[0][n] + gy[0][n])])
                if np.isfinite(bx[0][node] + gy[0][node]):
                    turn.append({"모양": "군집 앞 회차", "허브": (h,), "경로": walk_back(bx[1], node, x) + walk_back(gy[1], node, y)[::-1], "허브왕복": None})
    return out, turn


def steps(xy, path):
    return np.hypot(*(xy[path[1:]] - xy[path[:-1]]).T)


def road_length(xy, path, weights):
    """기준값과 같은 그래프 가중치로 잰 길이. 군집 앞 회차 가정의 돌아서는 자리처럼 도로가 없는 곳은 좌표 거리를 쓴다."""
    gaps = steps(xy, path)
    return float(sum(weights.get((int(a), int(b)), g) for a, b, g in zip(path[:-1], path[1:], gaps)))


def dedupe(cands, xy):
    keep = []
    order = sorted(cands, key=lambda c: (sorted(c["허브"]), c["길이"]))
    for key, group in itertools.groupby(order, key=lambda c: sorted(c["허브"])):
        chosen = []
        for c in group:
            cells = set(map(tuple, (xy[c["경로"]] // GRID).astype(int).tolist()))
            if all(len(cells & o) / len(cells | o) < SAME for o in chosen):
                chosen.append(cells)
                keep.append(c)
    return keep


def tobler_minutes(d, dz):
    d = np.maximum(d, 1.0)
    speed = lambda s: 6 * np.exp(-3.5 * np.abs(s + 0.05)) * 1000 / 60
    return (d / speed(dz / d) + d / speed(-dz / d)) / 2


class Scorer:
    """후보마다 정류장을 놓고 점수 항목을 계산한다. 정류장은 군집 옆 통과 지점에 맞춰 놓아, 간격이 맞아떨어진 정도로 순위가 바뀌지 않게 한다."""

    def __init__(self, ctx):
        self.__dict__.update(ctx)
        self.maeul_tree = cKDTree(np.vstack(list(self.routes.values())))
        ex_xy = self.oa.drop_duplicates("NODE_ID")[["x", "y"]].to_numpy()
        ex_xy = ex_xy[np.hypot(*(ex_xy - self.center).T) <= 3000]
        self.z_home = ex.sample(self.homes, self.z, self.tr, self.dem_crs)
        d0 = np.hypot(self.homes[:, None, 0] - ex_xy[:, 0], self.homes[:, None, 1] - ex_xy[:, 1])
        self.t_before = np.nanmin(tobler_minutes(d0, self.z_home[:, None] - ex.sample(ex_xy, self.z, self.tr, self.dem_crs)), axis=1)

    def place_stops(self, path):
        pts = self.xy[path]
        cum = np.r_[0, np.cumsum(steps(self.xy, path))]
        hit = next((np.flatnonzero(path == v)[0] for v in self.via if (path == v).any()), None)
        anchor = cum[hit] if hit is not None else self.spacing / 2
        at = np.r_[np.arange(anchor, -1, -self.spacing)[::-1], np.arange(anchor + self.spacing, cum[-1], self.spacing)]
        return pts[np.clip(np.searchsorted(cum, at), 0, len(pts) - 1)]

    def fill(self, c):
        path = np.array(c["경로"])
        pts = self.xy[path]
        step = steps(self.xy, path)
        stops = self.place_stops(path)
        floor, pop = around(stops, self.tree, self.area, self.people)
        slope = self.slope_fn(stops)
        slope = np.where(np.isfinite(slope), slope, np.nanmean(slope))
        pred = np.maximum(np.exp(self.model.predict(np.c_[np.log1p(floor), np.log1p(pop), slope])) * self.smear - 1, 0)
        d = np.hypot(self.homes[:, None, 0] - stops[:, 0], self.homes[:, None, 1] - stops[:, 1])
        t_new = np.nanmin(tobler_minutes(d, self.z_home[:, None] - ex.sample(stops, self.z, self.tr, self.dem_crs)), axis=1)
        after = np.minimum(self.t_before, t_new)
        c.update(정류장=stops, 예측승차=float(pred.sum()), 인구=float(pop.mean()), 포함=float((d.min(axis=1) <= STOP_REACH).mean()),
                 보행전=float(self.t_before.mean()), 보행후=float(after.mean()), 감소율=float(((self.t_before - after) / self.t_before).mean()),
                 중복=float(step[self.maeul_tree.query(pts[:-1])[0] <= OVERLAP_M].sum() / step.sum()),
                 종로구=float(step[shapely.contains_xy(self.jongno, pts[:-1, 0], pts[:-1, 1])].sum() / step.sum()),
                 접근길이=c["길이"] if c["허브왕복"] is None else float(c["허브왕복"]),
                 환승=float(max(self.passed.at[h, "환승"] for h in c["허브"])),
                 허브키=" ↔ ".join(sorted(c["허브"])),
                 허브이름=" ↔ ".join(self.passed.at[h, "이름"] for h in sorted(c["허브"])),
                 이름=f"{c['모양']} : " + " ↔ ".join(f"{self.passed.at[h, '이름']}({self.passed.at[h, '구']})" for h in c["허브"]))
        return c

    def table(self, cands):
        rows = pd.DataFrame([{k: c[k] for k in ["이름", "허브키", "허브이름", "모양", "길이", "예측승차", "인구", "포함", "감소율", "중복", "종로구", "접근길이", "환승", "보행전", "보행후"]} for c in cands])
        rows["번호"] = range(len(cands))
        rows["정류장수"] = [len(c["정류장"]) for c in cands]
        rows["수요"] = base.pct(rows["예측승차"] / (rows["길이"] / 1000), self.route["km당 승차"].dropna()) if self.use_model else base.pct(rows["인구"], self.ref_pop)
        rows["접근"] = 1 - base.pct(rows["접근길이"], self.route["전체"])
        rows["길이백분위"] = base.pct(rows["길이"], self.route["전체"])
        rows["E"] = (rows["포함"] + rows["수요"] + rows["감소율"]) / 3
        rows["C"] = (rows["환승"] + rows["접근"]) / 2
        rows["K"] = (rows["길이백분위"] + rows["중복"]) / 2
        rows["S"] = 100 * np.c_[rows["E"], rows["C"], 1 - rows["K"]] @ WEIGHTS
        return rows.sort_values("S", ascending=False)


def hub_rate(table):
    """허브 ID로 유지율을 묶고, 표시할 때만 이름을 쓴다."""
    rate = table.groupby("허브키")["유지율"].sum().sort_values(ascending=False)
    return rate, table.drop_duplicates("허브키").set_index("허브키")["허브이름"]


def line_of(r, cands):
    c = cands[int(r["번호"])]
    return (f"S {r['S']:.1f} | {r['이름']} | 길이 {r['길이']:,.0f} m, 정류장 {len(c['정류장'])}개 | E {r['E']:.2f} (포함 {r['포함']:.2f}, 수요 {r['수요']:.2f}, 감소 {r['감소율']:.2f}) | "
            f"C {r['C']:.2f} (환승 {r['환승']:.2f}, 접근 {r['접근']:.2f}) | K {r['K']:.2f} (길이 {r['길이백분위']:.2f}, 중복 {r['중복']:.2f}) | "
            f"정류장 300m 인구 평균 {r['인구']:,.0f}명 | 보행 {r['보행전']:.1f}→{r['보행후']:.1f}분 | 종로구 안 {r['종로구'] * 100:.0f}%")


def report_route(c, rank, xy, edges, weights, links, routes, route_stops, homes):
    path = np.array(c["경로"])
    step = steps(xy, path)
    # 군집 앞 회차 가정에서 돌아서는 자리는 실제 도로 구간이 아니므로 도로 정보 집계에서 뺀다.
    pairs = [(int(a), int(b)) for a, b in zip(path[:-1], path[1:])]
    road_step = np.array([weights[p] for p in pairs if p in edges])
    li = links.iloc[[edges[p] for p in pairs if p in edges]]
    print(f"\n--- {rank}위 후보 상세 : {c['이름']} ---")
    names = li["ROAD_NAME"].astype(str).str.strip().replace({"": "(이름 없음)", "-": "(이름 없음)", "nan": "(이름 없음)"}).to_numpy()
    seq = [(name, sum(s for _, s in part)) for name, part in itertools.groupby(zip(names, road_step), key=lambda t: t[0])]
    c["도로순서"] = seq
    print("경로(200 m 이상, 차례대로) :", " → ".join(f"{n} {m:,.0f}m" for n, m in seq if m >= 200))
    lanes = pd.Series(road_step).groupby(li["LANES"].to_numpy()).sum()
    c["차로"] = (lanes / lanes.sum() * 100).round(1).to_dict()
    print("차로 수별 길이 비율 % :", c["차로"])
    print("표준노드링크에 폭 항목 없음. 제한 항목(0 아닌 링크 길이 m) : "
          + ", ".join(f"{col} {road_step[pd.to_numeric(li[col], errors='coerce').fillna(0).to_numpy() != 0].sum():,.0f}" for col in ["REST_VEH", "REST_W", "REST_H"]))
    tree = cKDTree(xy[path])
    d_home = cKDTree(homes).query(xy[path[:-1]])[0]
    section = d_home <= STOP_REACH
    c["군집 구간"] = float(step[section].sum())
    for col in ["REST_VEH", "REST_W", "REST_H"]:
        limited = pd.to_numeric(li[col], errors="coerce").fillna(0).to_numpy() != 0
        if limited.any():
            detail = pd.DataFrame({"도로": names[limited], "값": li[col].to_numpy()[limited], "길이": road_step[limited]}).groupby(["도로", "값"])["길이"].sum().round().to_dict()
            print(f"  {col} 위치(도로, 값 : 길이 m) : {detail}")
    print(f"군집 건물 {STOP_REACH} m 안 구간 {step[section].sum():,.0f} m")
    hits = []
    for name, pts in routes.items():
        d = cKDTree(pts).query(xy[path[:-1]])[0] <= OVERLAP_M
        if d.any():
            hits.append((float(step[d].sum()), name, float(step[d & section].sum())))
    hits.sort(reverse=True)
    c["겹침"] = hits
    print("겹치는 2022 마을버스(겹치는 길이, 후보 대비, 군집 구간 겹침) : "
          + (", ".join(f"{n} {m:,.0f}m({m / c['길이'] * 100:.0f}%, 군집 {s:,.0f}m)" for m, n, s in hits[:8]) or "없음"))
    on = route_stops[tree.query(route_stops[["x", "y"]].to_numpy())[0] <= OVERLAP_M]
    c["겹침 정류장"] = (int(on["NODE_NM"].nunique()), sorted(on["ROUTE_NM"].unique()))
    print(f"후보 도로 {OVERLAP_M} m 안 2022 마을버스 정류장 {on['NODE_NM'].nunique()}곳, 노선 {sorted(on['ROUTE_NM'].unique())}")
    in_cluster = route_stops[cKDTree(homes).query(route_stops[["x", "y"]].to_numpy())[0] <= STOP_REACH]
    print(f"군집 건물 {STOP_REACH} m 안 2022 마을버스 정류장 {in_cluster['NODE_NM'].nunique()}곳, 노선 {sorted(in_cluster['ROUTE_NM'].unique())}")


def prepare(no=27, also=None):
    """1–2단계 : 군집 건물, 도로망, 2022 마을버스 기준값, 허브 점수. also를 주면 그 군집의 건물도 합쳐 허브를 고른다."""
    ctx = SimpleNamespace(no=no)
    ctx.targets = ex.read_targets()
    gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
    gu_col = max((c for c in gu.columns if c != "geometry"), key=lambda c: int(gu[c].astype(str).str.contains("종로구").sum()))
    seoul = gu.union_all()
    ctx.gu, ctx.jongno = gu, gu[gu[gu_col] == "종로구"].geometry.iloc[0]
    ctx.homes = base.find_cluster(ctx.targets, gu, gu_col, no)
    ctx.homes_of = {no: ctx.homes}
    if also is not None:
        ctx.homes_of[also] = base.find_cluster(ctx.targets, gu, gu_col, also)
        ctx.homes = np.vstack(list(ctx.homes_of.values()))
    ctx.xy, ctx.names, ctx.forward, ctx.undirected, ctx.edges, ctx.links = base.build_graph(np.r_[np.array(gu.total_bounds[:2]) - 2000, np.array(gu.total_bounds[2:]) + 2000])
    ctx.oa = base.read_routes(seoul)
    ctx.route = base.baseline(ctx.oa, ctx.xy, ctx.undirected)
    stations = base.read_stations(seoul)
    ctx.hub, members = base.make_hubs(ctx.oa, stations, base.read_turns(ctx.oa))
    ctx.need = base.maeul_hub_need(ctx.oa, ctx.hub, members)
    ctx.passed = base.score(ctx.hub, stations, ctx.route, ctx.xy, ctx.forward, ctx.homes, ctx.need, gu, gu_col, ctx.names)
    if ctx.passed.empty:
        raise SystemExit("통과한 허브가 없다")
    return ctx


def demand(ctx):
    """3-1단계 : 인구와 수요 회귀."""
    z, slopes, tr, dem_crs = ex.read_dem()
    ctx.z, ctx.tr, ctx.dem_crs = z, tr, dem_crs
    ctx.slope_fn = lambda p: ex.sample(p, slopes["gradient"], tr, dem_crs)
    ctx.tree, ctx.area, ctx.people = buildings(ctx.gu)
    ctx.model, ctx.smear, ctx.reg, ctx.ref_pop = fit_demand(ctx.oa, ctx.slope_fn, ctx.tree, ctx.area, ctx.people)
    ctx.use_model = ctx.reg["R2"] >= MIN_R2
    print("수요 항목 :", "회귀 예측값 사용" if ctx.use_model else f"R²가 {MIN_R2} 미만이라 300m 안 인구로 대체")


def search(ctx):
    """3-2단계 : 노선 후보를 만들고 점수 항목을 계산한다."""
    ctx.center = ctx.homes.mean(axis=0)
    _, start = cKDTree(ctx.xy).query(ctx.center)
    ctx.via, _ = via_nodes(ctx.xy, ctx.forward, ctx.names, start)
    print(f"\n=== 3-2. 노선 후보 ===\n통과 지점 도로 점 {len(ctx.via)}개(방향별), 도로 {ctx.names[start]}")
    ctx.limit = float(np.percentile(ctx.route["전체"], 90))
    ctx.spacing = ctx.route.attrs["간격 중앙값"]
    print(f"정류장 간격 {ctx.spacing:,.0f} m, 전체 길이 한도 {ctx.limit:,.0f} m, 허브 후보 {len(ctx.passed)}곳")
    raw, ctx.turn_raw = candidates(ctx.passed, ctx.xy, ctx.forward, ctx.via, ctx.limit)
    ctx.routes, ctx.route_stops = maeul_paths(ctx.oa, ctx.xy, ctx.undirected, ctx.center)
    coo = ctx.forward.tocoo()
    ctx.weights = dict(zip(zip(coo.row.tolist(), coo.col.tolist()), coo.data.tolist()))
    for c in raw + ctx.turn_raw:
        c["길이"] = road_length(ctx.xy, np.array(c["경로"]), ctx.weights)
    passing = [c for c in raw if c["길이"] <= ctx.limit]
    ctx.n_raw, ctx.n_line_raw, ctx.n_passing = len(raw), sum(c["모양"] == "선형" for c in raw), len(passing)
    print(f"경로 {len(raw)}개 (왕복 {sum(c['모양'] == '왕복' for c in raw)}, 선형 {ctx.n_line_raw}) → 전체 길이 한도 안 {len(passing)}개")
    ctx.cands = dedupe(passing, ctx.xy)
    print(f"같은 경로를 뺀 후보 {len(ctx.cands)}개 (왕복 {sum(c['모양'] == '왕복' for c in ctx.cands)}, 선형 {sum(c['모양'] == '선형' for c in ctx.cands)})")
    if not ctx.cands:
        raise SystemExit("길이 한도 안의 후보가 없다")
    ctx.scorer = Scorer(dict(oa=ctx.oa, center=ctx.center, homes=ctx.homes, routes=ctx.routes, z=ctx.z, tr=ctx.tr, dem_crs=ctx.dem_crs, xy=ctx.xy, via=ctx.via, spacing=ctx.spacing,
                             tree=ctx.tree, area=ctx.area, people=ctx.people, slope_fn=ctx.slope_fn, model=ctx.model, smear=ctx.smear, jongno=ctx.jongno, passed=ctx.passed,
                             route=ctx.route, use_model=ctx.use_model, ref_pop=ctx.ref_pop))
    print(f"군집 건물의 지금 보행 시간(가장 가까운 정류장, 직선 거리) : 평균 {ctx.scorer.t_before.mean():.1f}분, 최대 {ctx.scorer.t_before.max():.1f}분")
    for c in ctx.cands:
        ctx.scorer.fill(c)
    ctx.table = ctx.scorer.table(ctx.cands)


def judge(ctx):
    """4단계 : 점유 탈락, 노선 점수, 가중치 검정."""
    table = ctx.table
    print("\n=== 4. 노선 점수 ===")
    out = table[table["중복"] >= OCCUPIED]
    ok = table[table["중복"] < OCCUPIED].copy()
    print(f"후보 {len(table)}개 중 이미 점유(마을버스 중복 {OCCUPIED * 100:.0f}% 이상)로 탈락 {len(out)}개, 남은 후보 {len(ok)}개")
    print(f"전체 후보의 중복 비율 10/50/90% : {base.q(table['중복'] * 100)} %")
    for _, r in out.iterrows():
        print(f"  탈락 : {r['이름']} | 길이 {r['길이']:,.0f} m | 중복 {r['중복'] * 100:.0f}%")
    if ok.empty:
        raise SystemExit("통과 조건을 만족하는 후보가 없어 결론을 내지 않는다.")
    for rank, (_, r) in enumerate(ok.head(TOP).iterrows(), 1):
        print(f"{rank:2d}. {line_of(r, ctx.cands)}")
    ctx.w = np.random.default_rng(42).dirichlet([1, 1, 1], N_DRAW)
    ok["유지율"] = np.bincount((ctx.w @ np.c_[ok["E"], ok["C"], 1 - ok["K"]].T).argmax(axis=1), minlength=len(ok)) / N_DRAW
    rates, hub_names = hub_rate(ok)
    ctx.ok = ok
    ctx.by_hub = rates.set_axis(hub_names[rates.index].to_numpy())
    print(f"\n=== 가중치 검정 ({N_DRAW:,}번, 판단선 {KEEP_RATE * 100:.0f}%, 허브 묶음 기준) ===")
    print("허브 묶음별 1위 유지율 % :", {k: f"{v * 100:.1f}" for k, v in ctx.by_hub[ctx.by_hub > 0].items()})
    print("후보별 1위 유지율 % :", {f"{r['이름']} {r['길이']:,.0f}m": f"{r['유지율'] * 100:.1f}" for _, r in ok[ok["유지율"] > 0].sort_values("유지율", ascending=False).head(6).iterrows()})
    rate = float(rates[ok.iloc[0]["허브키"]])
    print(f"점수 1위 허브 {ok.iloc[0]['허브이름']}의 유지율 {rate * 100:.1f}% → " + ("결론으로 씀" if rate >= KEEP_RATE else "판단선 미만, 결론으로 쓰지 않음"))


def occupancy(ctx):
    """5단계 : 상위 후보와 겹치는 2022 마을버스."""
    print("\n=== 5. 기존 마을버스 점유 확인 ===")
    ctx.shown = {}
    for rank, (_, r) in enumerate(ctx.ok.head(DETAIL).iterrows(), 1):
        report_route(ctx.cands[int(r["번호"])], rank, ctx.xy, ctx.edges, ctx.weights, ctx.links, ctx.routes, ctx.route_stops, ctx.homes)
        ctx.shown[rank] = int(r["번호"])


def sensitivity(ctx):
    """민감도 : 군집 앞에서 돌 수 있다고 가정한 후보. 본 순위에 넣지 않는다."""
    print("\n=== 민감도 : 군집 27 앞에서 돌 수 있다고 가정 (본 순위 아님) ===")
    ctx.turn = dedupe([c for c in ctx.turn_raw if c["길이"] <= ctx.limit], ctx.xy)
    ctx.turn_ok, ctx.turn_rate = pd.DataFrame(), pd.Series(dtype=float)
    if not ctx.turn:
        print("군집 앞 회차 후보가 없다. 본 순위 결과는 그대로 저장한다.")
        return
    for c in ctx.turn:
        ctx.scorer.fill(c)
    t_table = ctx.scorer.table(ctx.turn)
    t_ok = t_table[t_table["중복"] < OCCUPIED].copy()
    print(f"후보 {len(t_table)}개, 통과 {len(t_ok)}개")
    if t_ok.empty:
        return
    for rank, (_, r) in enumerate(t_ok.head(5).iterrows(), 1):
        print(f"{rank}. {line_of(r, ctx.turn)}")
    t_ok["유지율"] = np.bincount((ctx.w @ np.c_[t_ok["E"], t_ok["C"], 1 - t_ok["K"]].T).argmax(axis=1), minlength=len(t_ok)) / N_DRAW
    rates, hub_names = hub_rate(t_ok)
    ctx.turn_ok, ctx.turn_rate = t_ok, rates.set_axis(hub_names[rates.index].to_numpy())
    print("허브 묶음별 1위 유지율 % :", {k: f"{v * 100:.1f}" for k, v in ctx.turn_rate[ctx.turn_rate > 0].items()})
    report_route(ctx.turn[int(t_ok.iloc[0]["번호"])], "민감도 1", ctx.xy, ctx.edges, ctx.weights, ctx.links, ctx.routes, ctx.route_stops, ctx.homes)


def result_of(ctx):
    """그림과 보고서에 쓸 값을 묶는다."""
    keep = lambda c: {k: (ctx.xy[np.array(v)] if k == "경로" else v) for k, v in c.items()}
    area_box = box(*(np.r_[ctx.center - 5000, ctx.center + 5000]))
    crs = pyogrio.read_info(ex.ROAD, encoding="cp949")["crs"]
    clip = tuple(gpd.GeoSeries([area_box], crs=ex.METRIC).to_crs(crs).total_bounds)
    roads = pyogrio.read_dataframe(ex.ROAD, bbox=clip, encoding="cp949", columns=["ROAD_RANK", "LANES", "ROAD_NAME"]).to_crs(ex.METRIC)
    hubs = ctx.passed[["이름", "x", "y", "구", "H", "환승", "크기", "가까움", "도로 거리", "노선수", "방향수", "운행", "역", "지하철"]]
    return dict(homes=ctx.homes, center=ctx.center, via=ctx.xy[ctx.via], route=ctx.route, route_attrs=dict(ctx.route.attrs), table=ctx.table, ok=ctx.ok, by_hub=ctx.by_hub,
                cands=[keep(c) for c in ctx.cands], turn=[keep(c) for c in ctx.turn], turn_ok=ctx.turn_ok, turn_rate=ctx.turn_rate, top_ids=ctx.shown, passed=hubs,
                n_hubs=ctx.passed.attrs["전체 허브 수"], n_range=ctx.passed.attrs["거리 안 허브 수"], need=ctx.need, maeul_need=ctx.hub.attrs["마을 연계 노선 수"],
                reg=ctx.reg, use_model=ctx.use_model, limit=ctx.limit, spacing=ctx.spacing, roads=roads, n_raw=ctx.n_raw, n_line_raw=ctx.n_line_raw, n_passing=ctx.n_passing,
                stops=ctx.oa.drop_duplicates("NODE_ID")[["NODE_NM", "x", "y"]], maeul_stops=ctx.route_stops, t_before=ctx.scorer.t_before)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args()
    ctx = prepare()
    demand(ctx)
    search(ctx)
    judge(ctx)
    occupancy(ctx)
    sensitivity(ctx)
    if args.save:
        RESULT.parent.mkdir(exist_ok=True)
        with open(RESULT, "wb") as f:
            pickle.dump(result_of(ctx), f)
        print("\n[저장]", RESULT)


if __name__ == "__main__":
    main()
