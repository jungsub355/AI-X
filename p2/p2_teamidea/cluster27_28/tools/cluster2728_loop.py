"""군집 27과 28을 한 노선으로 묶은 원형 노선 후보를 계산한다. 회차 없이 한 방향으로 돌아 허브로 돌아온다.

후보 : 허브 → 군집 28 통과 지점 → 군집 27 통과 지점 → (이미 지난 길을 피해) → 허브, 그리고 27과 28의 순서를 바꾼 경우
오는 길 : 간 길과 RETRACE_M 안에 있는 도로의 비용을 PENALTY배로 올려 다른 길을 찾는다.
원형 조건 : 경로가 되돌아가는 지점 0곳, 간 길을 다시 달리는 비율 MAX_RETRACE 이하
점수 식, 기준값, 통과 조건, 가중치 검정은 cluster27_route_search.py와 같다. 건물은 두 군집 79개를 함께 센다.

사용 : cluster2728_loop.py [--save]
  --save : p2/tools/_work/cluster2728_route.pkl, cluster2728_stops.pkl에 저장한다.
"""
import argparse
import itertools
import pickle

import numpy as np
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

import cluster27_route_search as rs
import cluster27_stops as stops
import cluster28_route_search as c28

RESULT = rs.RESULT.with_name("cluster2728_route.pkl")
STOPS_RESULT = rs.RESULT.with_name("cluster2728_stops.pkl")
PENALTY = 10.0
RETRACE_M = 25
MAX_RETRACE = .25             # 분석자가 정한 값
TOP_HUBS = 15


def reversals(path, reach=4, close_m=30):
    """같은 길을 되짚어 가는 지점의 수. 방향이 꺾인 점의 앞뒤 점(약 160 m)이 서로 가까우면 되돌림으로 본다. 산길의 급커브는 앞뒤가 벌어져 세지 않는다."""
    a, b = path[1:-1] - path[:-2], path[2:] - path[1:-1]
    cos = (a * b).sum(axis=1) / np.maximum(np.hypot(*a.T) * np.hypot(*b.T), 1e-6)
    count, last = 0, -99
    for i in np.flatnonzero(cos < -.5) + 1:
        if i - reach < 0 or i + reach >= len(path) or i - last <= reach:
            continue
        if np.hypot(*(path[i + reach] - path[i - reach])) <= close_m:
            count += 1
            last = i
    return count


def loops(ctx, via27, groups28):
    forward, xy, hubs = ctx.forward, ctx.xy, ctx.passed.head(TOP_HUBS)
    tree = cKDTree(xy)
    near = {h: np.array(n, dtype=int) for h, n in zip(hubs.index, tree.query_ball_point(hubs[["x", "y"]].to_numpy(), rs.base.ACCESS_M))}
    rev = forward.T.tocsr()
    nodes = sorted(set(via27) | {v for g in groups28 for v in g})
    go = {v: dijkstra(forward, indices=v, return_predecessors=True) for v in nodes}
    back = {v: dijkstra(rev, indices=v, return_predecessors=True) for v in nodes}
    pattern28 = []
    for k in range(1, len(groups28) + 1):
        for order in itertools.permutations(range(len(groups28)), k):
            pattern28 += list(itertools.product(*[groups28[i] for i in order]))
    seqs = [(*s, v) for s in pattern28 for v in via27] + [(v, *s) for s in pattern28 for v in via27]
    print(f"통과 순서 {len(seqs)}가지, 허브 {len(hubs)}곳(허브 점수 상위)")
    out, seen = [], 0
    for h, seq in itertools.product(hubs.index, seqs):
        n = near[h]
        if not len(n):
            continue
        first, last = seq[0], seq[-1]
        node = int(n[np.argmin(back[first][0][n])])
        middle = sum(go[a][0][b] for a, b in zip(seq[:-1], seq[1:]))
        lower = back[first][0][node] + middle + go[last][0][node]
        if not np.isfinite(lower) or lower > ctx.limit:
            continue
        seen += 1
        walk = rs.walk_back(back[first][1], node, first)
        for a, b in zip(seq[:-1], seq[1:]):
            walk += rs.walk_back(go[a][1], b, a)[::-1][1:]
        used = np.unique(np.concatenate([np.array(i, dtype=int) for i in tree.query_ball_point(xy[np.array(walk)], RETRACE_M)]))
        g = forward.copy()
        g.data = g.data.copy()
        g.data[np.isin(g.indices, used)] *= PENALTY
        d, pred = dijkstra(g, indices=last, return_predecessors=True, limit=ctx.limit * PENALTY)
        if not np.isfinite(d[node]):
            continue
        ret = rs.walk_back(pred, node, last)[::-1]
        path = walk + ret[1:]
        arr = xy[np.array(path)]
        back_pts = xy[np.array(ret)]
        seg = np.hypot(*(back_pts[1:] - back_pts[:-1]).T)
        retrace = float(seg[cKDTree(xy[np.array(walk)]).query(back_pts[:-1])[0] <= RETRACE_M].sum() / np.hypot(*(arr[1:] - arr[:-1]).T).sum())
        out.append({"모양": "원형", "허브": (h,), "경로": path, "허브왕복": None, "되돌림": reversals(arr), "재주행": retrace, "순서": "28 → 27" if seq[-1] in via27 else "27 → 28"})
    print(f"최단 길이가 한도 안인 경우 {seen}개 → 경로를 만든 후보 {len(out)}개")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args()
    ctx = rs.prepare(27, also=28)
    rs.demand(ctx)
    ctx.center = ctx.homes.mean(axis=0)
    ctx.limit = float(np.percentile(ctx.route["전체"], 90))
    ctx.spacing = ctx.route.attrs["간격 중앙값"]
    center27 = ctx.homes_of[27].mean(axis=0)
    _, start27 = cKDTree(ctx.xy).query(center27)
    via27, _ = rs.via_nodes(ctx.xy, ctx.forward, ctx.names, start27)
    groups28, reachable = c28.pick_vias(ctx, ctx.homes_of[28])
    ctx.via = [via27[0]] + [g[0] for g in groups28]
    print(f"\n=== 원형 노선 후보 ===\n전체 길이 한도 {ctx.limit:,.0f} m, 군집 27 통과 지점 {len(via27)}개(방향별), 도로 {ctx.names[start27]}")
    raw = loops(ctx, via27, groups28)
    ctx.routes, ctx.route_stops = rs.maeul_paths(ctx.oa, ctx.xy, ctx.undirected, ctx.center)
    coo = ctx.forward.tocoo()
    ctx.weights = dict(zip(zip(coo.row.tolist(), coo.col.tolist()), coo.data.tolist()))
    for c in raw:
        c["길이"] = rs.road_length(ctx.xy, np.array(c["경로"]), ctx.weights)
    if raw:
        lens = np.array([c["길이"] for c in raw])
        print(f"후보 길이 최소 {lens.min():,.0f} m, 중앙값 {np.median(lens):,.0f} m, 한도 안 {int((lens <= ctx.limit).sum())}개")
        print(f"되돌림 0곳 {sum(c['되돌림'] == 0 for c in raw)}개, 재주행 {MAX_RETRACE * 100:.0f}% 이하 {sum(c['재주행'] <= MAX_RETRACE for c in raw)}개")
    circles = [c for c in raw if c["되돌림"] == 0 and c["재주행"] <= MAX_RETRACE]
    print(f"원형 조건을 만족하는 후보 {len(circles)}개, 그중 길이 한도 안 {sum(c['길이'] <= ctx.limit for c in circles)}개")
    if circles:
        best = sorted(circles, key=lambda c: c["길이"])[:5]
        for c in best:
            print(f"  짧은 후보 : {ctx.passed.at[c['허브'][0], '이름']} {c['길이']:,.0f} m, {c['순서']}, 재주행 {c['재주행'] * 100:.0f}%")
    if not any(c["길이"] <= ctx.limit for c in circles):
        # 한도를 넘어도 원형의 모양과 길이를 보이기 위해 가장 짧은 후보들로 계산한다.
        ctx.limit = max(ctx.limit, min((c["길이"] for c in circles), default=ctx.limit) * 1.1)
        print(f"[주의] 한도 안의 원형 후보가 없어 평가 한도를 {ctx.limit:,.0f} m로 넓혀 계산한다")
    c28.score_and_judge(ctx, circles)
    for c in ctx.cands:
        s = c["정류장"]
        for no, homes in ctx.homes_of.items():
            d = np.hypot(homes[:, None, 0] - s[:, 0], homes[:, None, 1] - s[:, 1]).min(axis=1)
            c[f"포함{no}"] = float((d <= rs.STOP_REACH).mean())
    print("\n=== 상위 후보의 군집별 포함 비율과 지나는 허브 ===")
    hubs_all = ctx.passed
    for rank, (_, r) in enumerate(ctx.ok.head(5).iterrows(), 1):
        c = ctx.cands[int(r["번호"])]
        pts = ctx.xy[np.array(c["경로"])]
        d = cKDTree(pts).query(hubs_all[["x", "y"]].to_numpy())[0]
        passed_by = hubs_all[d <= rs.base.ACCESS_M]["이름"].tolist()
        print(f"{rank}. {r['이름']} {r['길이']:,.0f} m, {c['순서']} | 포함 27 {c['포함27'] * 100:.0f}%, 28 {c['포함28'] * 100:.0f}% | 재주행 {c['재주행'] * 100:.0f}%, 되돌림 {c['되돌림']}곳 | 지나는 허브 {passed_by}")
    res = rs.result_of(ctx)
    res["homes_of"], res["reachable"] = ctx.homes_of, reachable
    st = stops.run(res, keys=("본 순위",), circular=True)
    if args.save:
        for path, value in ((RESULT, res), (STOPS_RESULT, st)):
            with open(path, "wb") as f:
                pickle.dump(value, f)
        print("\n[저장]", RESULT, STOPS_RESULT)


if __name__ == "__main__":
    main()
