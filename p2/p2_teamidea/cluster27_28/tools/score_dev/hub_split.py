"""대규모·소규모 허브를 나눠 노선을 설계·평가한다(2026-11-10 사용자 지시). 입력은 읽기만 하고 _cache와 로그만 쓴다.

규칙(사용자와 합의)
  1. 정류장 : 노선 위 기존 정류장은 모두 경유한다. 시내버스와 겹치는 구간은 방향별 4곳까지(서울시 조례 제10조 제4항). 신규는 건물을 덮는 데 필요한 곳과 정류장 없는 구역만.
  2. 군집 28은 건물을 많이 덮는 도로 지점을 먼저 고정하고, 앞에서부터 j곳을 반드시 지나는 노선을 허브마다 만든다.
  3. 허브 크기는 점수에 넣지 않는다. 대규모(역 또는 시내 노선 16개 이상)와 소규모(역 아님, 16개 미만, 단일 정류장 7개 이상)를 따로 순위 낸다.
  4. 효과 = 건물별로 지금 가장 빨리 닿는 같은 종류 허브까지의 시간이 몇 % 줄어드는가. 계산은 허브 도착에서 끝난다. 지금 시간은 2022-04-01 실제 노선 경로와 2022년 4월 실측 운행 횟수로 낸다.
  5. 운영 부담 : 모든 후보의 배차를 같게 두고 필요 차량 = 운행시간 x 7/6 / 배차. 길이는 여기에만 들어간다. 속도와 배차는 종로구 마을버스 실측, 휴식은 조례 제10조 제7항.
  6. S1 = 100 x (효과 + (1 - 부담)) / 2, S2 = 100 x (2 x 효과 + (1 - 부담)) / 3
"""
import itertools
import pickle
import re
import time
import zipfile
from collections import defaultdict

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

import common
from common import CACHE, RAW, base, ex, load_ctx, rs, stop_table
from stopplan import P, Design
import run_all as ra

t_all = time.time()
say = ra.say
CAP, MAX_CORE, OVER_M = 4, 6, 30.0
HOOK = None         # map_export.py가 평가 결과를 받아 간다


# ---------- 2022년 4월 실측 ----------
def measure(ctx):
    hours = [f"버스운행횟수_{h:02d}시" for h in range(24)]
    cols = ["기준_날짜", "노선_ID", "노선명", "정류장_ID", "정류장_순서", *hours]
    with zipfile.ZipFile(RAW / "tpss_sta_route_hturn_202204.zip") as z, z.open(z.infolist()[0]) as f:
        t = pd.read_csv(f, encoding="cp949", usecols=cols, dtype={"노선명": str, "기준_날짜": str, "노선_ID": str, "정류장_ID": str})
    t["날짜"] = pd.to_datetime(t["기준_날짜"], format="%Y%m%d", errors="coerce")
    t = t.dropna(subset=["날짜", "노선명"])
    t = t[t["날짜"].dt.dayofweek < 5]
    t["정류장_순서"] = pd.to_numeric(t["정류장_순서"], errors="coerce")
    t = t[t["정류장_순서"] < 900]
    day = hours[9:18]
    rates = t.groupby(["노선명", "날짜"])[day].mean().mean(axis=1).groupby("노선명").median()
    rows = []
    jn = t[t["노선명"].str.match(r"^종로\d+")]
    for (name, rid, d), part in jn.groupby(["노선명", "노선_ID", "날짜"]):
        part = part.sort_values("정류장_순서")
        if len(part) < 5:
            continue
        C = np.nan_to_num(part[hours].to_numpy(float))
        N = C.cumsum(axis=1)
        first, last = N[1], N[-1]
        if first[-1] < 20 or abs(first[-1] - last[-1]) > .15 * first[-1]:
            continue
        rate = C[:, 9:18].mean()
        if rate > 0:
            rows.append((name, (first - last)[9:18].mean(), 60 / rate, len(part)))
    m = pd.DataFrame(rows, columns=["노선", "차량", "배차", "K"]).groupby("노선").median()
    m["길이"] = m.index.map(ctx.route.groupby("이름")["전체"].first())
    m["운행시간"] = m["차량"] * m["배차"] * (m["K"] - 1) / (m["K"] - 2)
    m["속도"] = m["길이"] / 1000 / (m["운행시간"] / 60)
    good = m[(m["차량"] >= 1) & m["속도"].between(5, 40) & m["길이"].notna()]
    return rates, good


# ---------- 2022 노선 경로 ----------
def line_data(ctx, radius=9000.0):
    f = CACHE / f"lines{ctx.no}.pkl"
    if f.exists():
        with open(f, "rb") as h:
            return pickle.load(h)
    g = ctx.oa[ctx.oa["유형"].isin(["시내", "마을"])].copy()
    g["a"] = cKDTree(ctx.xy).query(g[["x", "y"]].to_numpy())[1]
    g["b"] = g.groupby("ROUTE_ID")["a"].shift(-1)
    g["직선"] = np.hypot(g["다음x"] - g["x"], g["다음y"] - g["y"])
    g = g[np.hypot(g["x"] - ctx.center[0], g["y"] - ctx.center[1]) <= radius]
    pairs = g.dropna(subset=["b"]).astype({"b": int})
    seg = {}
    for a, part in pairs[["a", "b", "직선"]].drop_duplicates(["a", "b"]).groupby("a"):
        d, pred = dijkstra(ctx.undirected, indices=a, limit=max(3000.0, 6 * float(part["직선"].max())), return_predecessors=True)
        for b, line in zip(part["b"], part["직선"]):
            short = line < base.SHORT_PAIR_M and d[b] <= base.SHORT_ROAD_M
            if np.isfinite(d[b]) and (short or base.RATIO_OK[0] <= d[b] / max(line, 1) <= base.RATIO_OK[1]):
                path = [int(b)]
                while path[-1] != a:
                    path.append(int(pred[path[-1]]))
                seg[(int(a), int(b))] = (path, float(d[b]))
    out = {}
    for rid, part in g.groupby("ROUTE_ID", sort=False):
        nodes, dist, pts = [], [], []
        for a, b, x0, y0, x1, y1, line, node in zip(part["a"], part["b"], part["x"], part["y"], part["다음x"], part["다음y"], part["직선"], part["NODE_ID"]):
            nodes.append(node)
            if np.isfinite(b) and (int(a), int(b)) in seg:
                p, dd = seg[(int(a), int(b))]
                pts.append(ctx.xy[p])
                dist.append(dd)
            elif np.isfinite(line):
                t = np.linspace(0, 1, max(2, int(line // 20) + 1))
                pts.append(np.c_[x0 + (x1 - x0) * t, y0 + (y1 - y0) * t])
                dist.append(float(line))
            else:
                dist.append(0.0)
        out[rid] = dict(name=part["ROUTE_NM"].iloc[0], kind=part["유형"].iloc[0], nodes=nodes, cum=np.r_[0, np.cumsum(dist[:-1])], pts=np.vstack(pts) if pts else np.empty((0, 2)))
    with open(f, "wb") as h:
        pickle.dump(out, h, protocol=pickle.HIGHEST_PROTOCOL)
    return out


# ---------- 정류장 설계 ----------
class Design2(Design):
    def plan_dir(self, way, a, b, dense, dcum, on, hub_a, hub_b, p):
        idx = np.flatnonzero((dcum >= a) & (dcum <= b))
        if len(idx) < 2:
            return []
        dp, pos = dense[idx], dcum[idx]
        over_path = self.si_tree.query(dp)[0] <= OVER_M
        on_d = sorted([o for o in on if a <= o[1] <= b], key=lambda o: o[1])
        H = self.homes
        chosen = []

        def add(pos_, x, y, name, sid, kind, role, over):
            chosen.append({"위치": float(pos_), "x": float(x), "y": float(y), "이름": name, "ID": sid, "구분": kind, "역할": role, "방향": way, "겹침구간": bool(over)})

        def over_at(x):
            return bool(over_path[min(int(np.searchsorted(pos, x)), len(pos) - 1)])

        def add_stop(o, role, over):
            add(o[1], *self.sxy[o[0]], self.st.at[o[0], "NODE_NM"], self.st.at[o[0], "NODE_ID"], "기존", role, over)

        def hub_end(end_pos, hub, required):
            cand = [o for o in on_d if np.hypot(*(self.sxy[o[0]] - hub)) <= p.end_hub or (hub is hub_a and o[0] in self.cur_hub)]
            if cand:
                o = min(cand, key=lambda o: (abs(o[1] - end_pos), np.hypot(*(self.sxy[o[0]] - hub))))
                add_stop(o, "허브 끝", True)
            elif required:
                i = int(np.argmin(np.abs(pos - end_pos)))
                add(pos[i], dp[i, 0], dp[i, 1], "허브 신규", "", "신규", "허브 신규", True)

        hub_end(a if way == "가는 길" else b, hub_a, True)
        if hub_b is not None:
            hub_end(b if way == "가는 길" else a, hub_b, False)

        # 기존 정류장 : 겹침 구간 밖은 모두, 안은 군집 건물을 덮는 곳 우선, 나머지는 고르게 CAP까지
        used, rest, inside = {c["ID"] for c in chosen if c["ID"] != ""}, [], []
        seen = set()
        for o in on_d:
            sid = self.st.at[o[0], "NODE_ID"]
            if sid in used or sid in seen:
                continue
            seen.add(sid)
            (inside if self.st.at[o[0], "시내"] > 0 or over_at(o[1]) else rest).append(o)
        for o in rest:
            add_stop(o, "경유", False)
        n_over = sum(c["겹침구간"] for c in chosen)
        room = max(CAP - n_over, 0)
        if inside and room:
            hits = np.array([(np.hypot(H[:, 0] - self.sxy[o[0]][0], H[:, 1] - self.sxy[o[0]][1]) <= p.reach).sum() for o in inside])
            first = [i for i in np.argsort(-hits) if hits[i] > 0][:room]
            others = [i for i in range(len(inside)) if i not in first]
            k = room - len(first)
            if k > 0 and others:
                first += [others[int(j)] for j in np.unique(np.linspace(0, len(others) - 1, k).round().astype(int))]
            for i in first:
                add_stop(inside[i], "겹침 경유", True)
        self.skipped += len(inside) - min(len(inside), room)

        # 건물을 덮기 위한 신규
        covered = np.zeros(len(H), bool)
        for c in chosen:
            covered |= np.hypot(H[:, 0] - c["x"], H[:, 1] - c["y"]) <= p.reach
        n_over = sum(c["겹침구간"] for c in chosen)
        step_idx = np.arange(0, len(dp), 4)
        d_h = np.hypot(H[:, None, 0] - dp[step_idx, 0], H[:, None, 1] - dp[step_idx, 1]) <= p.reach
        center = H.mean(axis=0)
        while (~covered).any():
            allowed = ~over_path[step_idx] if n_over >= CAP else np.ones(len(step_idx), bool)
            gain = d_h[~covered].sum(axis=0) * allowed
            if not len(gain) or gain.max() == 0:
                break
            ties = np.flatnonzero(gain == gain.max())
            j = int(ties[np.argmin(np.hypot(*(dp[step_idx[ties]] - center).T))])
            i = step_idx[j]
            covered |= d_h[:, j]
            add(pos[i], dp[i, 0], dp[i, 1], "핵심 신규", "", "신규", "핵심", over_path[i])
            n_over += int(over_path[i])

        # 정류장 없는 구역의 신규
        zone = self.s_tree.query(dp[step_idx])[0] > p.reach
        cand_i = step_idx[zone]
        if len(cand_i):
            lists = [np.array(l, dtype=int) for l in self.unc_tree.query_ball_point(dp[cand_i], p.reach)]
            done = np.zeros(len(self.unc), bool)
            for c in chosen:
                done[self.unc_tree.query_ball_point([c["x"], c["y"]], p.reach)] = True
            while True:
                gain = np.array([self.unc_pop[l[~done[l]]].sum() if len(l) else 0.0 for l in lists])
                if not len(gain) or gain.max() < p.need:
                    break
                taken = np.array([c["위치"] for c in chosen])
                pick = None
                for j in np.argsort(-gain):
                    if gain[j] < p.need:
                        break
                    if over_path[cand_i[j]] and n_over >= CAP:
                        continue
                    if not len(taken) or np.abs(taken - pos[cand_i[j]]).min() >= p.min_gap:
                        pick = j
                        break
                if pick is None:
                    break
                i = cand_i[pick]
                done[lists[pick]] = True
                add(pos[i], dp[i, 0], dp[i, 1], "공백 신규", "", "신규", "공백 신규", over_path[i])
                n_over += int(over_path[i])
        return chosen


# ---------- 핵심 지점과 후보 ----------
def pick_core(ctx, homes):
    xy, forward, names = ctx.xy, ctx.forward, ctx.names
    tree = cKDTree(xy)
    near = np.unique(np.concatenate([np.array(n, dtype=int) for n in tree.query_ball_point(homes, 500.0)]))
    go, back, _ = common.road_from_cluster(ctx)
    keep = (forward.indptr[near + 1] - forward.indptr[near]) == 1
    keep &= np.array([not re.search("터널|지하차도|고가", str(names[n])) for n in near]) & np.isfinite(go[near] + back[near])
    plain = near[keep]
    cover = np.hypot(xy[plain][:, None, 0] - homes[:, 0], xy[plain][:, None, 1] - homes[:, 1]) <= 300.0
    say(f"  덮을 수 있는 건물 {int(cover.any(axis=0).sum())}개 / {len(homes)}개")
    left = np.ones(len(homes), bool)
    spots = []
    while left.any() and len(spots) < MAX_CORE:
        gain = (cover & left).sum(axis=1)
        if gain.max() == 0:
            break
        best = int(np.argmax(gain))
        spots.append(best)
        say(f"  핵심 {len(spots)} : {names[plain[best]]}, 새로 덮는 건물 {int(gain[best])}개")
        left &= ~cover[best]
    say(f"  {len(spots)}곳으로 덮는 건물 {int((~left).sum())}개 / {len(homes)}개, 남은 건물 {int(left.sum())}개")

    def heading(n):
        d = xy[forward.indices[forward.indptr[n]]] - xy[n]
        return d / max(np.hypot(*d), .01)

    groups = []
    for s in spots:
        n = int(plain[s])
        group = [n]
        around = np.array(tree.query_ball_point(xy[n], base.START_M), dtype=int)
        for m in around[np.argsort(np.hypot(*(xy[around] - xy[n]).T))]:
            m = int(m)
            if forward.indptr[m + 1] - forward.indptr[m] == 1 and names[m] == names[n] and np.dot(heading(m), heading(n)) <= rs.VIA_COS:
                group.append(m)
                break
        groups.append(group)
    return groups


def core_candidates(ctx, hubs, groups):
    xy, forward = ctx.xy, ctx.forward
    rev = forward.T.tocsr()
    tree = cKDTree(xy)
    near = {h: np.array(n, dtype=int) for h, n in zip(hubs.index, tree.query_ball_point(hubs[["x", "y"]].to_numpy(), base.ACCESS_M))}
    nodes = sorted({v for g in groups for v in g})
    go = {v: dijkstra(forward, indices=v, return_predecessors=True) for v in nodes}
    back = {v: dijkstra(rev, indices=v, return_predecessors=True) for v in nodes}
    out = []
    for j in range(1, len(groups) + 1):
        best = {}
        for order in itertools.permutations(range(j)):
            for seq in itertools.product(*[groups[i] for i in order]):
                inner = sum(go[a][0][b] for a, b in zip(seq[:-1], seq[1:]))
                if np.isfinite(inner) and inner < best.get((seq[0], seq[-1]), (np.inf,))[0]:
                    best[(seq[0], seq[-1])] = (inner, seq)
        for h in hubs.index:
            n = near[h]
            if not len(n):
                continue
            top = None
            for (f, l), (inner, seq) in best.items():
                s = back[f][0][n] + go[l][0][n]
                k = int(np.argmin(s))
                if np.isfinite(s[k]) and (top is None or s[k] + inner < top[0]):
                    top = (s[k] + inner, seq, int(n[k]))
            if top is None or top[0] > ctx.limit:
                continue
            _, seq, node = top
            walk = rs.walk_back(back[seq[0]][1], node, seq[0])
            for a, b in zip(seq[:-1], seq[1:]):
                walk += rs.walk_back(go[a][1], b, a)[::-1][1:]
            walk += rs.walk_back(go[seq[-1]][1], node, seq[-1])[::-1][1:]
            out.append({"모양": "왕복", "허브": (h,), "경로": walk, "허브왕복": None, "F": f"핵심{j}곳", "핵심수": j})
    return out


# ---------- 지금 시간 ----------
class Now:
    def __init__(self, ctx, D, lines, big, small, rates):
        self.D, self.ctx = D, ctx
        idx = np.flatnonzero(np.hypot(*(D.sxy - ctx.center).T) <= 3000.0)
        self.ids = D.st["NODE_ID"].to_numpy()[idx]
        pts = D.sxy[idx]
        d = np.hypot(D.homes[:, None, 0] - pts[:, 0], D.homes[:, None, 1] - pts[:, 1])
        dz = D.z_home[:, None] - ex.sample(pts, ctx.z, ctx.tr, ctx.dem_crs)[None, :]
        self.walk = rs.tobler_minutes(d, np.where(np.isfinite(dz), dz, 0.0))
        pos = {n: i for i, n in enumerate(self.ids)}
        self.classes = {"대규모": big, "소규모": small}
        self.tab = {}
        for cls, hubs in self.classes.items():
            node_hubs = defaultdict(list)
            for h, row in hubs.iterrows():
                sids = set(D.hub_stops.get(h, [])) | set(D.s_tree.query_ball_point([row["x"], row["y"]], 150.0))
                for s in sids:
                    node_hubs[D.st.at[s, "NODE_ID"]].append(h)
            go, back = defaultdict(dict), defaultdict(dict)
            for rid, r in lines.items():
                rate = float(rates.get(r["name"], 0.0))
                if rate <= 0:
                    continue
                near_i = [(i, pos[n]) for i, n in enumerate(r["nodes"]) if n in pos]
                hub_i = [(j, h) for j, n in enumerate(r["nodes"]) for h in node_hubs.get(n, [])]
                for i, s in near_i:
                    for j, h in hub_i:
                        target = go if j > i else back if j < i else None
                        if target is None:
                            continue
                        dd = abs(float(r["cum"][j] - r["cum"][i]))
                        old = target[(s, h)].get(rid)
                        if old is None or dd < old[0]:
                            target[(s, h)][rid] = (dd, rate)
            w_hub = np.hypot(D.homes[:, None, 0] - hubs["x"].to_numpy()[:, None].T, D.homes[:, None, 1] - hubs["y"].to_numpy()[:, None].T)
            dzh = D.z_home[:, None] - ex.sample(hubs[["x", "y"]].to_numpy(), ctx.z, ctx.tr, ctx.dem_crs)[None, :]
            self.tab[cls] = (go, back, np.nanmin(rs.tobler_minutes(w_hub, np.where(np.isfinite(dzh), dzh, 0.0)), axis=1))

    def time(self, v, aw=1.0, aq=1.0):
        mpm = v * 1000 / 60
        out = {}
        for cls, (go, back, walk_hub) in self.tab.items():
            def best(table):
                t = np.full(len(self.ids), np.inf)
                for (s, h), rs_ in table.items():
                    arr = np.array(list(rs_.values()))
                    tot = arr[:, 1].sum()
                    val = aq * 60 / (2 * tot) + float((arr[:, 0] * arr[:, 1]).sum() / tot) / mpm
                    t[s] = min(t[s], val)
                return np.minimum(np.nanmin(aw * self.walk + t[None, :], axis=1), aw * walk_hub)
            out[cls] = (best(go) + best(back)) / 2
        return out


# ---------- 평가 ----------
def evaluate(D, ctx, cands, hubs, big_idx, small_idx, routes_tree, near_routes, maeul_all, p):
    rows, rec = [], []
    for c in cands:
        keys = c["허브"]
        cls = "대규모" if all(h in big_idx for h in keys) else "소규모" if all(h in small_idx for h in keys) else None
        if cls is None:
            continue
        ha = hubs.loc[keys[0], ["x", "y"]].to_numpy(float)
        hb = hubs.loc[keys[1], ["x", "y"]].to_numpy(float) if len(keys) > 1 else None
        D.skipped = 0
        r = D.plan(c["경로"], ha, hb, p, insert=True, hub_key=keys[0])
        L = rs.road_length(ctx.xy, r["경로"], ctx.weights)
        plan = r["plan"]
        if L > ctx.limit or not len(plan):
            continue
        sp = plan[["x", "y"]].to_numpy()
        pos = plan["위치"].to_numpy() * L / float(r["dcum"][-1])
        d = np.hypot(D.homes[:, None, 0] - sp[:, 0], D.homes[:, None, 1] - sp[:, 1])
        dz = D.z_home[:, None] - ex.sample(sp, ctx.z, ctx.tr, ctx.dem_crs)[None, :]
        walk = rs.tobler_minutes(d, np.where(np.isfinite(dz), dz, 0.0))
        m = D.metrics(sp)
        dense, dcum = r["dense"], r["dcum"]
        seg = np.diff(dcum)
        section = ((D.home_tree.query(dense)[0] <= 300.0) | (np.hypot(*(dense - ctx.center).T) <= ra.OCC_CENTER))[:-1]
        over = 0.0
        if near_routes:
            hit = cKDTree(np.vstack([routes_tree[q].data for q in near_routes])).query(dense[:-1])[0] <= rs.OVERLAP_M
            over = float(seg[section & hit].sum() / seg[section].sum()) if seg[section].sum() > 0 else 0.0
        occ = [q for q in near_routes if any(routes_tree[q].query(hubs.loc[h, ["x", "y"]].to_numpy(float))[0] <= ra.OCC_HUB for h in keys)]
        by = plan.groupby("방향")["겹침구간"].sum()
        rows.append(dict(종류=cls, 허브키=" ↔ ".join(sorted(keys)), 허브=" ↔ ".join(hubs.at[h, "이름"] for h in sorted(keys)), 모양=c["모양"], F=c.get("F", "F0"), 길이=L, 정류장=len(plan), 기존=int((plan["구분"] == "기존").sum()), 신규=int((plan["구분"] == "신규").sum()),
                         포함=m["포함"], 최대보행=m["최대보행"], 평균보행=m["평균보행"], 감소=m["감소"], 보행전=float(D.t_before.mean()), 겹침=over, 전체겹침=float(seg[maeul_all.query(dense[:-1])[0] <= rs.OVERLAP_M].sum() / seg.sum()), 점유=",".join(occ), 중복정류소=int(by.max()), 겹침초과=int(D.skipped), 노선수=int(max(hubs.at[h, "노선수"] for h in keys)), 역=any(pd.notna(hubs.at[h, "역"]) for h in keys), 핵심수=c.get("핵심수", 0)))
        rec.append(dict(walk=walk.astype(np.float32), pos=pos, L=L, path=r["경로"], plan=plan))
    return pd.DataFrame(rows), rec


def compute(t, rec, v, H, now, ref, aw=1.0, aq=1.0):
    t = t.copy()
    mpm = v * 1000 / 60
    e, sv, tb, tn = [], [], [], []
    for cls, r in zip(t["종류"], rec):
        go = (aw * r["walk"] + (r["L"] - r["pos"])[None, :] / mpm).min(axis=1)
        back = (aw * r["walk"] + r["pos"][None, :] / mpm).min(axis=1)
        new = (go + back) / 2 + aq * H / 2
        b0 = now[cls]
        save = b0 - np.minimum(b0, new)
        e.append(float((save / b0).mean()))
        sv.append(float(save.mean()))
        tb.append(float(b0.mean()))
        tn.append(float(new.mean()))
    t["시간효과"], t["절감분"], t["지금"], t["새시간"] = e, sv, tb, tn
    t["효과"] = t["감소"]          # 2026-11-10 사용자 결정 : 효과 = 건물별 걷는 시간 감소율의 평균. 허브까지 시간은 참고 값
    t["차량"] = t["길이"] / mpm * 7 / 6 / H
    t["운행"] = base.pct(t["차량"], ref["길이"] / mpm * 7 / 6 / H)
    t["신규부담"] = np.minimum(t["신규"] / ref["m_stops"], 1.0)
    t["부담"] = (t["운행"] + t["겹침"] + t["신규부담"]) / 3
    t["S1"] = 100 * (t["효과"] + 1 - t["부담"]) / 2
    t["S2"] = 100 * (2 * t["효과"] + 1 - t["부담"]) / 3
    return t


def line(r):
    return (f"{r['허브']} {r['길이']:,.0f} m [{r['F']}] | S1 {r['S1']:.2f} S2 {r['S2']:.2f} | 효과 {r['효과']:.3f}(걷기 {r['보행전']:.1f}→{r['평균보행']:.1f}분) | 참고 허브까지 {r['지금']:.1f}→{r['새시간']:.1f}분 | 부담 {r['부담']:.3f}(차량 {r['차량']:.1f}대, 겹침 {r['겹침'] * 100:.0f}%, 신규 {r['신규']}) "
            f"| 정류장 {r['정류장']}(기존 {r['기존']}, km당 {r['정류장'] / (r['길이'] / 1000):.1f}) | 포함 {r['포함'] * 100:.0f}%, 평균보행 {r['평균보행']:.1f}분, 최대보행 {r['최대보행']:.1f}분 | 시내겹침 정류소 방향별 최대 {r['중복정류소']}, 생략 {r['겹침초과']} | 역 {'O' if r['역'] else 'X'}, 시내 노선 {r['노선수']}")


def not_dominated(t):
    a = np.c_[t["효과"], -t["차량"], -t["신규"], -t["겹침"], t["포함"]]
    return ~np.array([((a >= x).all(axis=1) & (a > x).any(axis=1)).any() for x in a])


def report(name, t, rec, Vs, H, nowo, ref, ctx, aw=1.0, aq=1.0):
    v0 = float(np.median(Vs))
    now0 = nowo.time(v0, aw, aq)
    say(f"\n########## {name} (보행 가중 {aw}, 대기 가중 {aq}) : 후보 {len(t)}개 (대규모 {(t['종류'] == '대규모').sum()}, 소규모 {(t['종류'] == '소규모').sum()}), 점유 탈락 {(t['점유'].str.len() > 0).sum()}개")
    say(f"지금 시간 건물 평균 : 대규모 허브까지 {now0['대규모'].mean():.1f}분, 소규모 허브까지 {now0['소규모'].mean():.1f}분")
    s = compute(t, rec, v0, H, now0, ref, aw, aq)
    s = s[s["점유"].str.len() == 0]
    res = {}
    rq = ctx.route.copy()
    rq["밴드"] = pd.qcut(rq["전체"], 4, labels=False)
    bands = rq.assign(km당=rq["정류장"] / (rq["전체"] / 1000)).groupby("밴드").agg(상한=("전체", "max"), 중앙=("km당", "median"))
    for cls in ("대규모", "소규모"):
        p = s[s["종류"] == cls].sort_values("S2", ascending=False)
        if p.empty:
            say(f"[{cls}] 후보 없음")
            continue
        res[cls] = p.iloc[0]
        say(f"\n[{cls}] S2 상위")
        for i, (_, r) in enumerate(p.head(3).iterrows(), 1):
            say(f"  {i}. {line(r)}")
        p1 = p.sort_values("S1", ascending=False).iloc[0]
        say(f"  S1 1위 : {p1['허브']} {p1['길이']:,.0f} m (S1 {p1['S1']:.2f}) {'= S2 1위와 같음' if p1['허브키'] == p.iloc[0]['허브키'] and abs(p1['길이'] - p.iloc[0]['길이']) < 1 else ''}")
        hub_best = p.groupby("허브", sort=False).head(1)
        say("  허브별 최선 : " + " / ".join(f"{r['허브']} {r['길이']:,.0f} m S2 {r['S2']:.2f}" for _, r in hub_best.head(6).iterrows()))
        if len(hub_best) > 1:
            a, b = hub_best.iloc[0], hub_best.iloc[1]
            dE, dK = a["효과"] - b["효과"], (1 - a["부담"]) - (1 - b["부담"])
            say(f"  1위와 다른 허브 최선의 차 : 효과 {dE:+.3f}, 1-부담 {dK:+.3f}" + (f", 효과 비중 w가 {-dK / dE:.2f}일 때 뒤집힘" if dE * dK < 0 else ", 어떤 비중에서도 1위 유지"))
        nd = not_dominated(p)
        say(f"  모든 항목에서 뒤지지 않는 후보 {int(nd.sum())}개 / {len(p)}개, S2 1위 포함 {bool(nd[0])}")
        say(f"  상관 : S2–시내 노선 수 {p['S2'].corr(p['노선수']):.2f}, 효과–운행 부담 {p['효과'].corr(p['운행']):.2f}, 효과–길이 {p['효과'].corr(p['길이']):.2f} | 표준편차 효과 {p['효과'].std():.3f}, 1-부담 {p['부담'].std():.3f}")
        top = []
        for v in (float(Vs.min()), float(Vs.max())):
            q = compute(t, rec, v, H, nowo.time(v, aw, aq), ref, aw, aq)
            q = q[(q["점유"].str.len() == 0) & (q["종류"] == cls)].sort_values("S2", ascending=False).iloc[0]
            top.append(f"시속 {v:.1f}: {q['허브']} {q['길이']:,.0f} m")
        say("  속도를 바꾼 1위 : " + " / ".join(top))
        r = res[cls]
        band = bands[bands["상한"] >= r["길이"]].iloc[0] if (bands["상한"] >= r["길이"]).any() else bands.iloc[-1]
        say(f"  같은 길이대(사분위) 2022 마을버스 km당 정류장 중앙값 {band['중앙']:.1f}곳 → 1위 노선 {r['정류장'] / (r['길이'] / 1000):.1f}곳")
    return res, s


def main():
    out = {}
    OLD, MEM = ra.OLD, ra.MEM
    ctx0 = load_ctx(27)
    rates, good = measure(ctx0)
    Vs, H = good["속도"].to_numpy(), float(good["배차"].median())
    say(f"종로구 실측 노선 {list(good.index)} : 속도 {np.round(Vs, 2)}, 평일 낮 배차 {np.round(good['배차'].to_numpy(), 1)} → 속도 중앙값 {np.median(Vs):.2f}, 배차 중앙값 {H:.2f}분, 운행 횟수 자료 노선 {len(rates)}개")
    for no in (27, 28):
        ctx = ctx0 if no == 27 else load_ctx(28)
        old = OLD[no]
        ctx.via, ctx.routes, ctx.route_stops, ctx.groups = old["via"], old["routes"], old["route_stops"], old["groups"]
        st = stop_table(ctx.oa)
        D = Design2(ctx, st, old["t_before"], old["z_home"])
        D.setup_now()
        id2i = {n: i for i, n in enumerate(D.st["NODE_ID"])}
        D.hub_stops = {h: [id2i[n] for n in part["NODE_ID"] if n in id2i] for h, part in MEM["members"].groupby("허브")}
        say(f"\n======================== 군집 {no} : 건물 {len(ctx.homes)}개 ========================")
        big, small, _ = ra.hub_table(ctx)
        ctx.small_index = set(small.index)
        allh = pd.concat([big, small])
        t0 = time.time()
        lines = line_data(ctx)
        si = [r["pts"] for r in lines.values() if r["kind"] == "시내" and len(r["pts"])]
        D.si_tree = cKDTree(np.vstack(si))
        say(f"노선 경로 {len(lines)}개 준비 {time.time() - t0:.0f}s")
        nowo = Now(ctx, D, lines, big, small, rates)
        routes_tree, near_routes = ra.maeul_near(ctx, ctx.routes)
        maeul_all = cKDTree(np.vstack(list(ctx.routes.values())))
        ref = dict(길이=ctx.route["전체"].to_numpy(), m_stops=float(ctx.route["정류장"].median()))
        say("효과가 큰 도로 지점(건물을 많이 덮는 순) :")
        core = pick_core(ctx, ctx.homes)
        mask = ra.edge_mask(ctx, D)

        def discounted(mu):
            f = ctx.forward.copy()
            f.data = f.data.copy()
            f.data[mask] *= mu
            return f

        g0, tr0 = ra.generate(ctx, no, small, ctx.forward, ctx.limit, 3, ctx.groups)
        f1, tr1 = [], []
        for mu in (0.85, 0.7):
            g, t_ = ra.generate(ctx, no, allh, discounted(mu), ctx.limit / mu, 1, ctx.groups)
            for c in g + t_:
                c["F"] = f"재탐색{mu}"
            f1 += g
            tr1 += t_
        for c in g0 + tr0:
            c["F"] = "소규모"
        sets = [(f"군집{no} 본 순위", [dict(c, F=c.get("F", "기존")) for c in old["cands"]] + ra.finalize(ctx, g0) + ra.finalize(ctx, f1))]
        if no == 28:
            cc = core_candidates(ctx, allh, core)
            say(f"핵심 지점을 고정한 후보 {len(cc)}개")
            sets = [(sets[0][0], sets[0][1] + ra.finalize(ctx, cc))]
        else:
            sets.append((f"군집{no} 회차 가정", [dict(c, F=c.get("F", "기존")) for c in old["turn"]] + ra.finalize(ctx, tr0) + ra.finalize(ctx, tr1)))
        for name, cands in sets:
            cands = rs.dedupe([dict(c) for c in cands], ctx.xy)
            t1 = time.time()
            t, rec = evaluate(D, ctx, cands, allh, set(big.index), set(small.index), routes_tree, near_routes, maeul_all, P())
            say(f"\n평가 {name} : 입력 {len(cands)}개, 평가 {len(t)}개, {time.time() - t1:.0f}s | 지금 가장 가까운 정류장까지 보행 건물 평균 {old['t_before'].mean():.1f}분")
            if HOOK is not None:
                HOOK(dict(no=no, name=name, t=t, rec=rec, ctx=ctx, allh=allh, Vs=Vs, H=H, nowo=nowo, ref=ref))
                continue
            levels = [None]
            if no == 28:
                lv = np.sort(t["포함"].round(6).unique())[::-1]
                levels += [float(lv[1]), float(lv[0])]
            for cover in levels:
                keep = np.ones(len(t), bool) if cover is None else (t["포함"].round(6) >= cover).to_numpy()
                tt, rr = t[keep].reset_index(drop=True), [r for r, k in zip(rec, keep) if k]
                label = "포함 조건 없음" if cover is None else f"포함 {cover * 100:.1f}% 이상({cover * len(ctx.homes):.0f}개 / {len(ctx.homes)}개)"
                say(f"\n===== {label} 후보 {len(tt)}개")
                res, s = report(f"{name} {label}", tt, rr, Vs, H, nowo, ref, ctx, 1.507, 1.749)
                out[f"{name} {label}"] = dict(table=s, top=res)
    with open(CACHE / "hub_split.pkl", "wb") as f:
        pickle.dump(out, f, protocol=pickle.HIGHEST_PROTOCOL)
    say(f"\n전체 {time.time() - t_all:.0f}s")


if __name__ == "__main__":
    main()
