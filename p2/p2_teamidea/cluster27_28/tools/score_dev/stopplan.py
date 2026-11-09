"""정류장 설계(RULES.md 2·3절). 방향별로 허브 끝, 핵심, 공백 신규, 간격 채우기, 근처 정류장 경유."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from common import ex, rs, stops


@dataclass
class P:
    need: float = 100.0
    target: float = 500.0
    match: float = 40.0
    min_gap: float = 150.0
    reach: float = 300.0
    side: float = 3.0
    end_hub: float = 150.0
    detour_each: float = 232.0
    detour_total: float = 458.0
    off_max: float = 150.0
    dijkstra_limit: float = 900.0


def densify(pts, step=10.0):
    seg = np.hypot(*np.diff(pts, axis=0).T)
    k = np.maximum(1, np.ceil(seg / step).astype(int))
    out = [pts[:1]]
    for a, b, n in zip(pts[:-1], pts[1:], k):
        t = np.arange(1, n + 1) / n
        out.append(np.c_[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
    dense = np.vstack(out)
    at = np.r_[0, np.cumsum(k)]
    return dense, at


class Design:
    """실제 정류장 구성으로 후보를 설계하고 항목을 잰다."""

    def __init__(self, ctx, st, t_before, z_home):
        self.ctx, self.st = ctx, st.reset_index(drop=True)
        self.xy, self.forward, self.homes = ctx.xy, ctx.forward, ctx.homes
        self.rev = ctx.forward.T.tocsr()
        self.sxy = self.st[["x", "y"]].to_numpy()
        self.s_tree = cKDTree(self.sxy)
        self.node_tree = cKDTree(ctx.xy)
        self.home_tree = cKDTree(ctx.homes)
        self.t_before, self.z_home = t_before, z_home
        bld = ctx.tree.data
        d0 = self.s_tree.query(bld)[0]
        self.unc = np.flatnonzero(d0 > 300.0)
        self.unc_tree = cKDTree(bld[self.unc])
        self.unc_pop = ctx.people[self.unc]
        self.snode, self.cache = {}, {}

    # ---------- 기존 정류장의 진행 방향 도로 점 ----------
    def stop_node(self, sid, side=3.0):
        if sid in self.snode:
            return self.snode[sid]
        p = self.sxy[sid]
        best, bd = None, 1e9
        f = self.forward
        for n in self.node_tree.query_ball_point(p, 50):
            for q in range(f.indptr[n], f.indptr[n + 1]):
                d = self.xy[f.indices[q]] - self.xy[n]
                v = p - self.xy[n]
                cross = (d[0] * v[1] - d[1] * v[0]) / max(np.hypot(*d), .01)
                if cross < 0 or abs(cross) < side:
                    dist = float(np.hypot(*v))
                    if dist < bd:
                        best, bd = n, dist
        self.snode[sid] = best
        return best

    def reach(self, node, limit):
        if node not in self.cache:
            def compact(graph):
                d, pred = dijkstra(graph, indices=node, limit=limit, return_predecessors=True)
                idx = np.flatnonzero(np.isfinite(d))
                return idx, d[idx], pred[idx]
            self.cache[node] = (compact(self.rev), compact(self.forward))
        return self.cache[node]

    # ---------- 경유 판정 ----------
    def on_path(self, dense, dcum, p):
        tree = cKDTree(dense)
        d, _ = tree.query(self.sxy, distance_upper_bound=p.match + 1)
        rows = []
        for sid in np.flatnonzero(np.isfinite(d)):
            s = self.sxy[sid]
            idx = np.sort(np.array(tree.query_ball_point(s, p.match), dtype=int))
            if not len(idx):
                continue
            for part in np.split(idx, np.flatnonzero(np.diff(idx) > 2) + 1):
                i = int(part[np.argmin(np.hypot(*(dense[part] - s).T))])
                a, b = max(i - 1, 0), min(i + 1, len(dense) - 1)
                h = dense[b] - dense[a]
                v = s - dense[i]
                cross = (h[0] * v[1] - h[1] * v[0]) / max(float(np.hypot(*h)), 1e-6)
                if cross < 0 or abs(cross) < p.side:
                    rows.append((int(sid), float(dcum[i]), float(np.hypot(*v))))
        return rows

    # ---------- 방향별 설계 ----------
    def plan_dir(self, way, a, b, dense, dcum, on, hub_a, hub_b, p):
        mask = (dcum >= a) & (dcum <= b)
        idx = np.flatnonzero(mask)
        if len(idx) < 2:
            return []
        dp, pos = dense[idx], dcum[idx]
        on_d = sorted([o for o in on if a <= o[1] <= b], key=lambda o: o[1])
        chosen = []

        def add(pos_, x, y, name, sid, kind, role):
            chosen.append({"위치": float(pos_), "x": float(x), "y": float(y), "이름": name, "ID": sid, "구분": kind, "역할": role, "방향": way})

        # 1. 허브 끝(방향의 끝 = 허브 A, 선형은 회차 쪽 = 허브 B)
        def hub_end(end_pos, hub, required):
            cand = [o for o in on_d if np.hypot(*(self.sxy[o[0]] - hub)) <= p.end_hub or (hub is hub_a and o[0] in self.cur_hub)]
            if cand:
                o = min(cand, key=lambda o: (abs(o[1] - end_pos), np.hypot(*(self.sxy[o[0]] - hub))))
                add(o[1], *self.sxy[o[0]], self.st.at[o[0], "NODE_NM"], self.st.at[o[0], "NODE_ID"], "기존", "허브 끝")
            elif required:
                i = int(np.argmin(np.abs(pos - end_pos)))
                add(pos[i], dp[i, 0], dp[i, 1], "허브 신규", "", "신규", "허브 신규")

        ends = (a if way == "가는 길" else b)
        hub_end(ends, hub_a, True)
        if hub_b is not None:
            hub_end((b if way == "가는 길" else a), hub_b, False)

        # 2. 핵심 : 군집 건물을 덮는 정류장, 기존 우선 탐욕
        H = self.homes
        covered = np.zeros(len(H), bool)
        for c in chosen:
            covered |= np.hypot(H[:, 0] - c["x"], H[:, 1] - c["y"]) <= p.reach
        d_h = np.hypot(H[:, None, 0] - dp[:, 0], H[:, None, 1] - dp[:, 1])
        step_idx = np.arange(0, len(dp), 4)
        new_mask = (d_h[:, step_idx] <= p.reach)
        new_ok = new_mask.any(axis=0)
        new_idx = step_idx[new_ok]
        cover_new = d_h[:, new_idx] <= p.reach
        exist = [o for o in on_d if (np.hypot(H[:, 0] - self.sxy[o[0]][0], H[:, 1] - self.sxy[o[0]][1]) <= p.reach).any()]
        cover_ex = np.array([np.hypot(H[:, 0] - self.sxy[o[0]][0], H[:, 1] - self.sxy[o[0]][1]) <= p.reach for o in exist]).T if exist else np.zeros((len(H), 0), bool)
        center = H.mean(axis=0)
        while True:
            left = ~covered
            if not left.any():
                break
            ge = cover_ex[left].sum(axis=0) if cover_ex.shape[1] else np.array([0])
            gn = cover_new[left].sum(axis=0) if cover_new.shape[1] else np.array([0])
            me, mn = int(ge.max()) if len(ge) else 0, int(gn.max()) if len(gn) else 0
            if max(me, mn) == 0:
                break
            if me >= mn:
                j = int(np.argmax(ge))
                o = exist[j]
                covered |= cover_ex[:, j]
                add(o[1], *self.sxy[o[0]], self.st.at[o[0], "NODE_NM"], self.st.at[o[0], "NODE_ID"], "기존", "핵심")
            else:
                ties = np.flatnonzero(gn == mn)
                j = int(ties[np.argmin(np.hypot(*(dp[new_idx[ties]] - center).T))])
                i = new_idx[j]
                covered |= cover_new[:, j]
                add(pos[i], dp[i, 0], dp[i, 1], "핵심 신규", "", "신규", "핵심")

        # 3. 공백 신규 : 정류장 없는 구역에서 새로 덮는 인구가 NEED 이상인 곳만
        zone = self.s_tree.query(dp[step_idx])[0] > p.reach
        cand_i = step_idx[zone]
        if len(cand_i):
            lists = self.unc_tree.query_ball_point(dp[cand_i], p.reach)
            lists = [np.array(l, dtype=int) for l in lists]
            done = np.zeros(len(self.unc), bool)
            for c in chosen:
                done[self.unc_tree.query_ball_point([c["x"], c["y"]], p.reach)] = True
            while True:
                gain = np.array([self.unc_pop[l[~done[l]]].sum() if len(l) else 0.0 for l in lists])
                if not len(gain) or gain.max() < p.need:
                    break
                order = np.argsort(-gain)
                pick = None
                taken = np.array([c["위치"] for c in chosen])
                for j in order:
                    if gain[j] < p.need:
                        break
                    if not len(taken) or np.abs(taken - pos[cand_i[j]]).min() >= p.min_gap:
                        pick = j
                        break
                if pick is None:
                    break
                i = cand_i[pick]
                done[lists[pick]] = True
                add(pos[i], dp[i, 0], dp[i, 1], "공백 신규", "", "신규", "공백 신규")

        # 4. 간격 채우기 : 고정 정류장 사이 target 초과 구간을 기존 경유 정류장으로만
        fixed = sorted(c["위치"] for c in chosen)
        marks = [a] + fixed + [b]
        used = {c["ID"] for c in chosen if c["ID"]}
        for x0, x1 in zip(marks[:-1], marks[1:]):
            last = x0
            while x1 - last > p.target:
                pick = [o for o in on_d if last + p.min_gap <= o[1] <= last + p.target and o[1] <= x1 - p.min_gap and self.st.at[o[0], "NODE_ID"] not in used]
                if not pick:
                    break
                o = max(pick, key=lambda o: o[1])
                add(o[1], *self.sxy[o[0]], self.st.at[o[0], "NODE_NM"], self.st.at[o[0], "NODE_ID"], "기존", "간격 기존")
                used.add(self.st.at[o[0], "NODE_ID"])
                last = o[1]
        return chosen

    def plan_once(self, path, hub_a, hub_b, p):
        pts = self.xy[path]
        dense, at = densify(pts)
        dcum = np.r_[0, np.cumsum(np.hypot(*np.diff(dense, axis=0).T))]
        # 회차점 : 허브(경로 시작)에서 직선으로 가장 먼 점. stops.turn_index는 회차 가정·군집 28에서 되돌림이 없는 곳을 집는다(사후 변경 3).
        near = np.flatnonzero(self.home_tree.query(pts)[0] <= p.reach)
        if len(near) and (np.diff(near) > 1).any():
            # 군집 구간을 두 번 이상 지나면(왕복) 첫 구간과 마지막 구간 사이에서 나눈다(사후 변경 4)
            runs = np.split(near, np.flatnonzero(np.diff(near) > 1) + 1)
            turn_i = int((runs[0][-1] + runs[-1][0]) // 2)
        else:
            # 한 번만 지나면(순환형, 군집 앞 회차) 군집 중심에 가장 가까운 점에서 나눈다
            turn_i = int(np.argmin(np.hypot(*(pts - self.homes.mean(axis=0)).T)))
        turn_pos = float(dcum[at[turn_i]])
        on = self.on_path(dense, dcum, p)
        rows = self.plan_dir("가는 길", 0.0, turn_pos, dense, dcum, on, hub_a, hub_b, p) + self.plan_dir("오는 길", turn_pos, float(dcum[-1]), dense, dcum, on, hub_a, hub_b, p)
        rows = self.merge_same_spot(rows, dense, dcum)
        plan = pd.DataFrame(rows).sort_values("위치").reset_index(drop=True) if rows else pd.DataFrame(columns=["위치", "x", "y", "이름", "ID", "구분", "역할", "방향"])
        return dict(plan=plan, dense=dense, dcum=dcum, at=at, on=on, turn_pos=turn_pos)

    def merge_same_spot(self, rows, dense, dcum):
        """방향 경계에서 생긴 같은 자리의 신규 정류장 중복을 합친다. 진행 방향이 같으면(되돌림이 아닌 연속 통과) 한 곳으로 센다. 길 건너 쌍(진행 방향이 반대)은 그대로 둔다."""
        if len(rows) < 2:
            return rows
        heading = lambda pos: (lambda i: dense[min(i + 3, len(dense) - 1)] - dense[max(i - 3, 0)])(int(np.searchsorted(dcum, pos)))
        keep = [True] * len(rows)
        for i, a in enumerate(rows):
            if a["구분"] != "신규" or a["방향"] != "가는 길":
                continue
            for j, b in enumerate(rows):
                if not keep[j] or b["구분"] != "신규" or b["방향"] != "오는 길":
                    continue
                if np.hypot(a["x"] - b["x"], a["y"] - b["y"]) <= 60.0:
                    ha, hb = heading(a["위치"]), heading(b["위치"])
                    if float(ha @ hb) / max(float(np.hypot(*ha) * np.hypot(*hb)), 1e-6) > 0.5:
                        keep[j] = False
        return [r for r, k in zip(rows, keep) if k]

    # ---------- 근처 정류장 경유(경로 변경) ----------
    def try_insert(self, path, r, p, used):
        dense, dcum, at, on, plan = r["dense"], r["dcum"], r["at"], r["on"], r["plan"]
        tree = cKDTree(dense)
        d_all, near_i = tree.query(self.sxy, distance_upper_bound=p.off_max + 1)
        on_sids = {o[0] for o in on}
        at_pos = dcum[at]
        moves = []
        spent = used
        for way, part in plan.groupby("방향"):
            sub = part.sort_values("위치")
            lo, hi = (0.0, r["turn_pos"]) if way == "가는 길" else (r["turn_pos"], float(dcum[-1]))
            marks = [lo] + sub["위치"].tolist() + [hi]
            taken = set(sub["ID"].tolist())
            for x0, x1 in zip(marks[:-1], marks[1:]):
                if x1 - x0 <= p.target:
                    continue
                cand = [sid for sid in np.flatnonzero(np.isfinite(d_all)) if d_all[sid] > p.match and sid not in on_sids and self.st.at[sid, "NODE_ID"] not in taken]
                best = None
                for sid in cand:
                    pos_ = dcum[int(near_i[sid])]
                    if not (x0 + 100 <= pos_ <= x1 - 100 and lo <= pos_ <= hi):
                        continue
                    node = self.stop_node(int(sid))
                    if node is None:
                        continue
                    (ti, td, tp), (fi, fd, fp) = self.reach(node, p.dijkstra_limit)
                    us = np.flatnonzero((at_pos >= max(pos_ - 400, lo)) & (at_pos <= pos_))
                    vs = np.flatnonzero((at_pos >= pos_) & (at_pos <= min(pos_ + 400, hi)))
                    if not len(us) or not len(vs):
                        continue
                    u_nodes, v_nodes = np.asarray(path)[us], np.asarray(path)[vs]
                    ku = np.searchsorted(ti, u_nodes)
                    kv = np.searchsorted(fi, v_nodes)
                    ku[ku >= len(ti)] = len(ti) - 1
                    kv[kv >= len(fi)] = len(fi) - 1
                    du = np.where(ti[ku] == u_nodes, td[ku], np.inf)
                    dv = np.where(fi[kv] == v_nodes, fd[kv], np.inf)
                    mat = du[:, None] + dv[None, :] - (at_pos[vs][None, :] - at_pos[us][:, None])
                    if not np.isfinite(mat).any():
                        continue
                    iu, iv = np.unravel_index(np.nanargmin(np.where(np.isfinite(mat), mat, np.inf)), mat.shape)
                    extra = max(float(mat[iu, iv]), 0.0)
                    if extra <= p.detour_each and spent + extra <= p.detour_total and (best is None or extra < best[0]):
                        best = (extra, int(us[iu]), int(vs[iv]), int(node), int(sid))
                if best is not None:
                    moves.append(best)
                    spent += best[0]
        if not moves:
            return path, 0.0, 0
        moves.sort(key=lambda m: -m[1])
        new = list(path)
        added = 0.0
        last_u = len(new) + 1
        for extra, u_i, v_i, node, sid in moves:
            if v_i >= last_u:
                continue
            (ti, td, tp), (fi, fd, fp) = self.reach(node, p.dijkstra_limit)

            def prev_of(idx, pred, n):
                k = np.searchsorted(idx, n)
                return int(pred[k])

            u, v = new[u_i], new[v_i]
            seq, n = [u], u
            guard = 0
            while n != node and guard < 2000:
                n = prev_of(ti, tp, n)
                seq.append(n)
                guard += 1
            back = [v]
            n = v
            guard = 0
            while n != node and guard < 2000:
                n = prev_of(fi, fp, n)
                back.append(n)
                guard += 1
            if seq[-1] != node or back[-1] != node:
                continue
            new = new[:u_i] + seq + back[::-1][1:] + new[v_i + 1:]
            added += extra
            last_u = u_i
        return np.array(new, dtype=int), added, len(moves)

    # ---------- 허브 끝을 실제 허브 정류장에 연결 ----------
    def connect_hub(self, path, hub_key, hub_xy, p):
        ids = list(self.hub_stops.get(hub_key, []))
        sids = sorted(set(ids) | set(self.s_tree.query_ball_point(np.asarray(hub_xy, float), p.end_hub)))
        path = np.asarray(path, dtype=int)
        if not sids:
            return path, 0.0, 0
        pts = self.xy[path]
        dense, at = densify(pts)
        dcum = np.r_[0, np.cumsum(np.hypot(*np.diff(dense, axis=0).T))]
        on = self.on_path(dense, dcum, p)
        sid_set = set(sids)
        hub_pos = [o[1] for o in on if o[0] in sid_set]
        at_pos = dcum[at]
        end = float(dcum[-1])
        total, n = 0.0, 0
        path = path.copy()
        # 끝 쪽 먼저(앞쪽 인덱스가 변하지 않게)
        if not any(x >= end - 300.0 for x in hub_pos):
            ls = np.flatnonzero(at_pos >= end - 600.0)
            best = None
            for sid in sids:
                node = self.stop_node(int(sid))
                if node is None:
                    continue
                (ti, td, tp), _ = self.reach(node, p.dijkstra_limit)
                if not len(ti):
                    continue
                u = path[ls]
                k = np.minimum(np.searchsorted(ti, u), len(ti) - 1)
                d = np.where(ti[k] == u, td[k], np.inf)
                delta = d - (end - at_pos[ls])
                j = int(np.argmin(delta))
                if np.isfinite(delta[j]) and (best is None or delta[j] < best[0]):
                    best = (float(delta[j]), int(ls[j]), int(node))
            if best is not None and best[0] <= p.detour_total:
                extra, l_i, node = best
                (ti, td, tp), _ = self.reach(node, p.dijkstra_limit)
                seq, x = [int(path[l_i])], int(path[l_i])
                guard = 0
                while x != node and guard < 2000:
                    x = int(tp[np.searchsorted(ti, x)])
                    seq.append(x)
                    guard += 1
                if seq[-1] == node:
                    path = np.r_[path[:l_i], np.array(seq, dtype=int)]
                    total += extra
                    n += 1
        if not any(x <= 300.0 for x in hub_pos):
            pts2 = self.xy[path]
            cum2 = np.r_[0, np.cumsum(np.hypot(*np.diff(pts2, axis=0).T))]
            ks = np.flatnonzero(cum2 <= 600.0)
            best = None
            for sid in sids:
                node = self.stop_node(int(sid))
                if node is None:
                    continue
                _, (fi, fd, fp) = self.reach(node, p.dijkstra_limit)
                if not len(fi):
                    continue
                v = path[ks]
                k = np.minimum(np.searchsorted(fi, v), len(fi) - 1)
                d = np.where(fi[k] == v, fd[k], np.inf)
                delta = d - cum2[ks]
                j = int(np.argmin(delta))
                if np.isfinite(delta[j]) and (best is None or delta[j] < best[0]):
                    best = (float(delta[j]), int(ks[j]), int(node))
            if best is not None and best[0] <= p.detour_total:
                extra, k_i, node = best
                _, (fi, fd, fp) = self.reach(node, p.dijkstra_limit)
                seq, x = [int(path[k_i])], int(path[k_i])
                guard = 0
                while x != node and guard < 2000:
                    x = int(fp[np.searchsorted(fi, x)])
                    seq.append(x)
                    guard += 1
                if seq[-1] == node:
                    path = np.r_[np.array(seq[::-1], dtype=int), path[k_i + 1:]]
                    total += extra
                    n += 1
        return path, total, n

    # ---------- 시간(시간 기준 노트북과 같은 가정) ----------
    def setup_now(self):
        ctx = self.ctx
        c = self.homes.mean(axis=0)
        ex_xy = self.sxy[np.hypot(*(self.sxy - c).T) <= 3000]
        d0 = np.hypot(self.homes[:, None, 0] - ex_xy[:, 0], self.homes[:, None, 1] - ex_xy[:, 1])
        dz = self.z_home[:, None] - ex.sample(ex_xy, ctx.z, ctx.tr, ctx.dem_crs)[None, :]
        t = rs.tobler_minutes(d0, np.where(np.isfinite(dz), dz, 0.0))
        self.near_now = ex_xy[np.nanargmin(t, axis=1)]

    def time_items(self, plan, L, end, hub_xy, v=15.0, tau=6.0, N=4.0, hw_now=8.6):
        ctx = self.ctx
        if not len(plan):
            return dict(시간절감=0.0, 지금시간=np.nan, 새시간=np.nan, 더빠른건물=0.0)
        pts = plan[["x", "y"]].to_numpy()
        ratio = L / end
        pos = plan["위치"].to_numpy() * ratio
        d = np.hypot(self.homes[:, None, 0] - pts[:, 0], self.homes[:, None, 1] - pts[:, 1])
        dz = self.z_home[:, None] - ex.sample(pts, ctx.z, ctx.tr, ctx.dem_crs)[None, :]
        walk = rs.tobler_minutes(d, np.where(np.isfinite(dz), dz, 0.0))
        mpm = v * 1000 / 60
        way = plan["방향"].to_numpy()
        ins, outs = way == "오는 길", way == "가는 길"

        # 시간 기준 노트북과 같이 방향을 나누지 않고 정류장 중 최솟값을 쓴다
        go = (walk + (L - pos)[None, :] / mpm).min(axis=1)      # 집 → 허브
        back = (walk + pos[None, :] / mpm).min(axis=1)          # 허브 → 집
        cycle = L / mpm + tau
        t_new = (go + back) / 2 + (cycle / N) / 2
        ride_now = 1.3 * np.hypot(*(self.near_now - np.asarray(hub_xy, float)).T) / mpm
        t_now = self.t_before + hw_now / 2 + ride_now
        save = (t_now - np.minimum(t_now, t_new)) / t_now
        return dict(시간절감=float(save.mean()), 지금시간=float(t_now.mean()), 새시간=float(t_new.mean()), 더빠른건물=float((t_new < t_now).mean()))

    def plan(self, path, hub_a, hub_b, p, insert=True, hub_key=None):
        path = np.asarray(path, dtype=int)
        total, ins = 0.0, 0
        hub_ext, hub_n = 0.0, 0
        self.cur_hub = set(self.hub_stops.get(hub_key, [])) if hub_key is not None else set()
        if hub_key is not None:
            path, hub_ext, hub_n = self.connect_hub(path, hub_key, hub_a, p)
        r = self.plan_once(path, hub_a, hub_b, p)
        if insert:
            for _ in range(2):
                new, added, n = self.try_insert(path, r, p, total)
                if n == 0:
                    break
                path = new
                total += added
                ins += n
                r = self.plan_once(path, hub_a, hub_b, p)
        r["경로"], r["경유 추가"], r["경유 수"], r["허브 연결"], r["허브 연결 수"] = path, total, ins, hub_ext, hub_n
        return r

    # ---------- 정류장 구성으로 항목 계산 ----------
    def metrics(self, stops_xy, reach=300.0):
        ctx = self.ctx
        stops_xy = np.asarray(stops_xy, float)
        if not len(stops_xy):
            return dict(포함=0.0, 감소=0.0, 신규인구=0.0, 평균인구=0.0, 최대보행=float(self.t_before.max()), 평균보행=float(self.t_before.mean()))
        d = np.hypot(self.homes[:, None, 0] - stops_xy[:, 0], self.homes[:, None, 1] - stops_xy[:, 1])
        dz = self.z_home[:, None] - ex.sample(stops_xy, ctx.z, ctx.tr, ctx.dem_crs)[None, :]
        t_new = np.nanmin(rs.tobler_minutes(d, np.where(np.isfinite(dz), dz, 0.0)), axis=1)
        after = np.minimum(self.t_before, t_new)
        idx = np.unique(np.concatenate([np.array(l, dtype=int) for l in self.unc_tree.query_ball_point(stops_xy, reach)] + [np.array([], dtype=int)]))
        lists = ctx.tree.query_ball_point(stops_xy, reach)
        return dict(포함=float((d.min(axis=1) <= reach).mean()), 감소=float(((self.t_before - after) / self.t_before).mean()),
                    신규인구=float(self.unc_pop[idx].sum()), 평균인구=float(np.mean([ctx.people[l].sum() for l in lists])),
                    최대보행=float(after.max()), 평균보행=float(after.mean()))
