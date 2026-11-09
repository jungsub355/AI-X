"""군집 27·28 최종 노선 4개 분석.
(1) 군집 건물 주민이 얻는 이득, (2) 근처 기존 노선에 같은 점수식 적용, (3) 신규 정류장을 경유할 수 있는 다른 노선.

입력 : p2/tools/_work/cluster2728_score_cache의 pkl과 p2/rawfiles를 읽기만 한다. 값은 화면과 p2/tools/_work/resident_share.log에만 남긴다.
최종 노선(사용자 결정) : 27 소규모 자하문터널입구 6,230 m / 27 대규모 경복궁역 10,262 m / 28 소규모 사직단 6,385 m / 28 대규모 경복궁역 5,681 m
"""
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

OLD_DEV = Path(__file__).resolve().parent
sys.path.insert(0, str(OLD_DEV))
import hub_split as hs  # noqa: E402
import run_all as ra  # noqa: E402
from common import CACHE, base, ex, load_ctx, rs, stop_table  # noqa: E402
from stopplan import densify  # noqa: E402


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, x):
        for f in self.streams:
            f.write(x)

    def flush(self):
        for f in self.streams:
            f.flush()


LOG = open(CACHE.parent / "resident_share.log", "w", encoding="utf-8")
sys.stdout = Tee(sys.__stdout__, LOG)

ELDER = 0.188                       # 부암동 밤 시간 65세 이상 비율(서울비교 보고서 v2)
BOARD = (0.021, 0.06, 0.139)        # 2022 마을버스 승차 ÷ 300 m 안 인구의 10/50/90% 값(같은 보고서)
NEAR = 1000.0                       # "근처" : 노선 경로가 군집 건물 이 거리 안을 지남
LIM = 3000.0                        # 우회 계산 다익스트라 한도
AW, AQ = 1.507, 1.749               # 보고서의 보행·대기 가중치

with open(CACHE / "map_tops.pkl", "rb") as f:
    DATA = pickle.load(f)
A, C = "군집27 본 순위", "군집28 본 순위"
c53 = [k[0] for k in DATA[C]["tops"] if k[1] == "대규모"][2]
FINAL = [("27 소규모", 27, "소규모", DATA[A]["tops"][(None, "소규모")][0]),
         ("27 대규모", 27, "대규모", DATA[A]["tops"][(None, "대규모")][0]),
         ("28 소규모", 28, "소규모", DATA[C]["tops"][(c53, "소규모")][0]),
         ("28 대규모", 28, "대규모", DATA[C]["tops"][(None, "대규모")][0])]

ctx0 = load_ctx(27)
rates, good = hs.measure(ctx0)
V0, H = float(np.median(good["속도"].to_numpy())), float(good["배차"].median())
MPM = V0 * 1000 / 60
print(f"속도 {V0:.2f} km/h, 배차 {H:.2f}분 (보고서 14.33, 9.76)")


# ---------- 공통 ----------
def walk_to(S, pts):
    """건물 × 정류장 : 직선 거리, 고도차(집 − 정류장), 토블러 보행 시간."""
    pts = np.asarray(pts, float)
    d = np.hypot(S.D.homes[:, None, 0] - pts[:, 0], S.D.homes[:, None, 1] - pts[:, 1])
    dz = S.D.z_home[:, None] - ex.sample(pts, S.ctx.z, S.ctx.tr, S.ctx.dem_crs)[None, :]
    dz = np.where(np.isfinite(dz), dz, 0.0)
    return d, dz, rs.tobler_minutes(d, dz)


def dense_parts(pts, jump=1500.0):
    """노선 추정 경로를 10 m 간격으로 잘게 나눈다. 반경 밖으로 나갔다 들어와 생긴 긴 도약은 끊는다."""
    pts = np.asarray(pts, float)
    if len(pts) < 2:
        return []
    out = []
    for p in np.split(pts, np.flatnonzero(np.hypot(*np.diff(pts, axis=0).T) > jump) + 1):
        if len(p) < 2:
            continue
        q = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 0]]
        if len(q) >= 2:
            out.append(densify(q)[0])
    return out


def direct_hits(parts, pts, heads, match=30.0, cos_min=0.5):
    """노선 경로가 정류장 match m 안을 같은 진행 방향으로 지나면 바로 정차할 수 있다고 본다."""
    hit = set()
    for part in parts:
        if len(part) < 3:
            continue
        for k, idx in enumerate(cKDTree(part).query_ball_point(pts, match)):
            if k in hit or not idx:
                continue
            idx = np.sort(np.array(idx, dtype=int))
            for run in np.split(idx, np.flatnonzero(np.diff(idx) > 2) + 1):
                i = int(run[np.argmin(np.hypot(*(part[run] - pts[k]).T))])
                h = part[min(i + 3, len(part) - 1)] - part[max(i - 3, 0)]
                if float(h @ heads[k]) / max(float(np.hypot(*h) * np.hypot(*heads[k])), 1e-6) >= cos_min:
                    hit.add(k)
                    break
    return hit


def setup(no):
    ctx = ctx0 if no == 27 else load_ctx(28)
    old = ra.OLD[no]
    ctx.via, ctx.routes, ctx.route_stops, ctx.groups = old["via"], old["routes"], old["route_stops"], old["groups"]
    D = hs.Design2(ctx, stop_table(ctx.oa), old["t_before"], old["z_home"])
    D.setup_now()
    id2i = {n: i for i, n in enumerate(D.st["NODE_ID"])}
    D.hub_stops = {h: [id2i[n] for n in part["NODE_ID"] if n in id2i] for h, part in ra.MEM["members"].groupby("허브")}
    big, small, _ = ra.hub_table(ctx)
    lines = hs.line_data(ctx)
    S = SimpleNamespace(no=no, ctx=ctx, D=D, id2i=id2i, lines=lines, nowo=hs.Now(ctx, D, lines, big, small, rates))
    _, S.near_routes = ra.maeul_near(ctx, ctx.routes)
    S.occ = {q: ctx.routes[q] for q in S.near_routes}
    S.ref_veh = ctx.route["전체"].to_numpy() / MPM * 7 / 6 / H
    S.m_stops = float(ctx.route["정류장"].median())
    S.len_by_name = ctx.route.groupby("이름")["전체"].first().to_dict()
    S.ratio = float((ctx.route["전체"] / ctx.route["직선전체"]).median())
    reg = ctx.oa[ctx.oa["유형"].isin(["시내", "마을", "심야"])]
    S.stop_sets = reg.groupby("NODE_ID")["ROUTE_NM"].apply(set).to_dict()
    S.near = np.flatnonzero(np.hypot(*(D.sxy - ctx.center).T) <= 3000.0)
    S.ids = D.st["NODE_ID"].to_numpy()[S.near]
    S.d0, S.dz0, S.w0 = walk_to(S, D.sxy[S.near])
    S.t0 = np.nanmin(S.w0, axis=1)
    S.sel = np.nanargmin(S.w0, axis=1)
    S.t_b = D.t_before
    r_ = np.arange(len(D.homes))
    S.d_b, S.dz_b = S.d0[r_, S.sel], S.dz0[r_, S.sel]
    dist, idx = ctx.tree.query(D.homes)
    S.pp = ctx.people[idx]
    print(f"\n[군집 {no}] 건물 {len(D.homes)}개 | 지금 보행 재계산과 기존 값 차이 최대 {np.abs(S.t0 - S.t_b).max():.3f}분 | 건물-인구 짝 거리 최대 {dist.max():.1f} m | 300 m 안 건물(지금) {(S.d_b <= 300).sum()}개 | 점유 후보 마을버스 {S.near_routes or '없음'}")
    S.by_name = {}
    for rid, r in lines.items():
        e = S.by_name.setdefault(r["name"], dict(kind=r["kind"], stops=set(), dense=[]))
        e["stops"].update(r["nodes"])
        e["dense"] += dense_parts(r["pts"])
    return S


def route_k(S, name, e, extra=0.0, new=0):
    """같은 식의 운영 부담. 길이 : 마을은 기준 표의 값, 시내는 정류장 직선 합 × 마을버스 도로/직선 비의 근사."""
    L, approx = S.len_by_name.get(name), False
    if L is None:
        g = S.ctx.oa[S.ctx.oa["ROUTE_NM"] == name]
        L = float(np.hypot(g["다음x"] - g["x"], g["다음y"] - g["y"]).groupby(g["ROUTE_ID"]).sum().iloc[0]) * S.ratio
        approx = True
    veh = (L + extra) / MPM * 7 / 6 / H
    op = float(base.pct(veh, S.ref_veh))
    over = 0.0
    others = [q for q in S.near_routes if q != name]
    if others and e["dense"]:
        occ = cKDTree(np.vstack([S.occ[q] for q in others]))
        sec, tot = 0.0, 0.0
        for part in e["dense"]:
            seg = np.hypot(*np.diff(part, axis=0).T)
            sect = ((S.D.home_tree.query(part)[0] <= 300.0) | (np.hypot(*(part - S.ctx.center).T) <= ra.OCC_CENTER))[:-1]
            tot += seg[sect].sum()
            sec += seg[sect & (occ.query(part[:-1])[0] <= rs.OVERLAP_M)].sum()
        over = sec / tot if tot > 0 else 0.0
    newb = min(new / S.m_stops, 1.0)
    return dict(L=L, approx=approx, veh=veh, 운행=op, 겹침=over, 신규=newb, K=(op + over + newb) / 3)


# ---------- 1. 주민 이득 ----------
def part1(S):
    print(f"\n========== 1. 군집 {S.no} 주민 이득 ==========")
    n = len(S.D.homes)
    r_ = np.arange(n)
    for label, no, cls, t in FINAL:
        if no != S.no:
            continue
        r, xy, plan = t["row"], t["xy"], t["plan"]
        d, dz, w = walk_to(S, plan[["x", "y"]].to_numpy())
        j = np.nanargmin(w, axis=1)
        t_new, d_new, dz_new = w[r_, j], d[r_, j], dz[r_, j]
        better = t_new < S.t_b
        t_a = np.minimum(S.t_b, t_new)
        d_a, dz_a = np.where(better, d_new, S.d_b), np.where(better, dz_new, S.dz_b)
        sv = S.t_b - t_a
        E = float((sv / S.t_b).mean())
        cov = d.min(axis=1) <= 300.0
        print(f"\n[{label}] {r['허브']} {r['길이']:,.0f} m | 대조(재계산/저장값) 효과 {E:.4f}/{r['효과']:.4f}, 평균보행 {t_a.mean():.3f}/{r['평균보행']:.3f}, 최대 {t_a.max():.3f}/{r['최대보행']:.3f}, 포함 {cov.mean():.4f}/{r['포함']:.4f}, S2 저장 {r['S2']:.2f}")
        print(f"  300 m 안 건물 {(S.d_b <= 300).sum()} → {cov.sum()}개 / {n}개 ({cov.mean() * 100:.0f}%) | 걷는 시간이 줄어드는 건물 {better.sum()}개, 그대로 {(~better).sum()}개")
        print(f"  걷는 시간 평균 {S.t_b.mean():.2f} → {t_a.mean():.2f}분(−{sv.mean():.2f}분, −{E * 100:.1f}%) | 중앙값 {np.median(S.t_b):.2f} → {np.median(t_a):.2f} | 최대 {S.t_b.max():.2f} → {t_a.max():.2f} | 건물별 감소 {sv.min():.2f}–{sv.max():.2f}분" + (f", 줄어드는 건물 평균 −{sv[better].mean():.2f}분" if better.any() else ""))
        print(f"  직선 거리 평균 {S.d_b.mean():.0f} → {d_a.mean():.0f} m | 귀가 오르막 평균 {np.maximum(S.dz_b, 0).mean():.1f} → {np.maximum(dz_a, 0).mean():.1f} m | 왕복 고도차 평균 {np.abs(S.dz_b).mean():.1f} → {np.abs(dz_a).mean():.1f} m")
        way = plan["방향"].to_numpy()
        if (way == "오는 길").any() and (way == "가는 길").any():
            go, back = np.nanmin(w[:, way == "오는 길"], axis=1), np.nanmin(w[:, way == "가는 길"], axis=1)
            print(f"  방향별 걷는 시간 평균 : 허브로 나갈 때 타는 정류장(오는 길) {np.minimum(S.t_b, go).mean():.2f}분, 집으로 올 때 내리는 정류장(가는 길) {np.minimum(S.t_b, back).mean():.2f}분")
        pp = S.pp
        print(f"  추정 주민 {pp.sum():.1f}명(65세 이상 추정 {pp.sum() * ELDER:.1f}명), 300 m 안 건물 주민 {pp[cov].sum():.1f}명 | 인구 가중 걷는 시간 {np.average(S.t_b, weights=pp):.2f} → {np.average(t_a, weights=pp):.2f}분")
        print("  하루 승차 추정(승차÷인구 10/50/90%) " + " / ".join(f"{pp.sum() * b:.1f}회" for b in BOARD) + " → 하루 절감 걷는 시간 " + " / ".join(f"{(pp * sv).sum() * b:.0f}분" for b in BOARD))
        cum = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        pos = plan["위치"].to_numpy() * r["길이"] / cum[-1]
        L = float(r["길이"])
        for aw, aq, tag in ((1.0, 1.0, "가중 없음"), (AW, AQ, "보행·대기 가중")):
            now = S.nowo.time(V0, aw, aq)[cls]
            go, back = (aw * w + (L - pos)[None, :] / MPM).min(axis=1), (aw * w + pos[None, :] / MPM).min(axis=1)
            new = (go + back) / 2 + aq * H / 2
            save = now - np.minimum(now, new)
            print(f"  허브까지 시간({tag}) 지금 평균 {now.mean():.1f} → 새 노선만 {new.mean():.1f}분 | 더 나은 쪽 선택 시 절감 평균 {save.mean():.2f}분, 줄어드는 건물 {(new < now).sum()}/{n}개" + (f" | 대조 저장값 지금 {r['지금']:.1f}, 새 {r['새시간']:.1f}, 절감 {r['절감분']:.2f}" if aw != 1.0 else ""))
        print(f"  새 기다림 평균 {H / 2:.2f}분, 기다림 가중 {AQ * H / 2:.2f}분(새 노선만 쓸 때)")


# ---------- 2. 근처 기존 노선 ----------
def part2(S):
    print(f"\n========== 2. 군집 {S.no} 근처 기존 노선(경로가 건물 {NEAR:.0f} m 안) ==========")
    rows = []
    for name, e in S.by_name.items():
        if not e["dense"]:
            continue
        dp = float(cKDTree(np.vstack(e["dense"])).query(S.ctx.homes)[0].min())
        if dp > NEAR:
            continue
        i = np.array([S.id2i[n] for n in e["stops"] if n in S.id2i], dtype=int)
        if not len(i):
            continue
        d, _, w = walk_to(S, S.D.sxy[i])
        tR = np.nanmin(w, axis=1)
        E = float(((S.t_b - np.minimum(S.t_b, tR)) / S.t_b).mean())
        excl = {n for n in e["stops"] if S.stop_sets.get(n, set()) <= {name}}
        keep = ~np.isin(S.ids, list(excl))
        t_wo = np.nanmin(S.w0[:, keep], axis=1)
        Eloo = float(((t_wo - S.t0) / t_wo).mean())
        k = route_k(S, name, e)
        S2 = 100 * (2 * E + 1 - k["K"]) / 3
        rows.append((tR.mean(), f"{name}[{e['kind']}] 길이 {'약 ' if k['approx'] else ''}{k['L']:,.0f} m, 차량 {k['veh']:.1f}대 | 운행 {k['운행']:.3f} 겹침 {k['겹침']:.3f} 부담 {k['K']:.3f} | 효과 {E:.3f} (그 노선 정류장을 없앨 때 {Eloo:.3f}) | S2 {S2:.2f} | 그 노선 정류장까지 걷기 평균 {tR.mean():.1f}분(지금 {S.t_b.mean():.1f}), 최대 {tR.max():.1f}, 300 m 안 건물 {(d.min(axis=1) <= 300).sum()}/{len(S.D.homes)} | 최근접 정류장 {d.min():.0f} m, 경로 거리 {dp:.0f} m | 시간당 운행 {float(rates.get(name, np.nan)):.1f}회"))
    print(f"노선 {len(rows)}개 (그중 경로 500 m 안 {sum('경로 거리' in x and float(x.split('경로 거리 ')[1].split(' m')[0]) <= 500 for _, x in rows)}개) | 시내 길이는 정류장 직선 합 × {S.ratio:.2f}의 근사")
    for _, x in sorted(rows, key=lambda a: a[0]):
        print("  " + x)
    print("  비교 : " + " / ".join(f"{l} S2 {t['row']['S2']:.2f}(효과 {t['row']['효과']:.3f}, 부담 {t['row']['부담']:.3f})" for l, no, c, t in FINAL if no == S.no))


# ---------- 3. 신규 정류장 경유 ----------
def route_pairs(S):
    out = {}
    for r in S.lines.values():
        if len(r["nodes"]) < 2:
            continue
        g = []
        for n in r["nodes"]:
            i = S.id2i.get(n)
            if i is None:
                g.append(-1)
                continue
            node = S.D.stop_node(i)
            g.append(int(S.D.node_tree.query(S.D.sxy[i])[1]) if node is None else int(node))
        g = np.array(g)
        seg = np.diff(r["cum"])
        ok = (g[:-1] >= 0) & (g[1:] >= 0) & np.isfinite(seg) & (seg > 0)
        if ok.any():
            e = out.setdefault(r["name"], dict(kind=r["kind"], A=[], B=[], seg=[]))
            e["A"].append(g[:-1][ok])
            e["B"].append(g[1:][ok])
            e["seg"].append(seg[ok])
    for e in out.values():
        e["A"], e["B"], e["seg"] = np.concatenate(e["A"]), np.concatenate(e["B"]), np.concatenate(e["seg"])
    return out


def part3(S):
    print(f"\n========== 3. 군집 {S.no} 신규 정류장을 경유할 수 있는 다른 노선 ==========")
    uniq = []
    for label, no, cls, t in FINAL:
        if no != S.no:
            continue
        xy, plan = t["xy"], t["plan"]
        path = S.D.node_tree.query(xy)[1]
        dense, at = densify(xy)
        dcum = np.r_[0, np.cumsum(np.hypot(*np.diff(dense, axis=0).T))]
        at_pos = dcum[at]
        for _, row in plan[plan["구분"] == "신규"].iterrows():
            i = int(np.clip(np.searchsorted(dcum, row["위치"]), 0, len(dense) - 1))
            head = dense[min(i + 3, len(dense) - 1)] - dense[max(i - 3, 0)]
            k = int(np.clip(np.searchsorted(at_pos, row["위치"], side="right") - 1, 0, len(path) - 2))
            while k < len(path) - 2 and path[k] == path[k + 1]:
                k += 1
            a, b = int(path[k]), int(path[k + 1])
            w = float(S.ctx.weights.get((a, b), np.hypot(*(S.ctx.xy[b] - S.ctx.xy[a]))))
            p = np.array([row["x"], row["y"]], float)
            found = next((u for u in uniq if np.hypot(*(u["p"] - p)) <= 30.0 and float(u["head"] @ head) / max(float(np.hypot(*u["head"]) * np.hypot(*head)), 1e-6) > 0.5), None)
            if found is None:
                found = dict(p=p, head=head, a=a, b=b, w=w, labels=set(), roles=set(), way=row["방향"], road=str(S.ctx.names[a]), direct=[], detour={}, others=[], own={})
                uniq.append(found)
            found["own"][label] = p
            found["labels"].add(label)
            found["roles"].add(row["역할"])
    P = np.array([u["p"] for u in uniq])
    heads = np.array([u["head"] for u in uniq])
    d, _, w = walk_to(S, P)
    for j, u in enumerate(uniq):
        u["cover"] = int((d[:, j] <= 300.0).sum())
    for name, e in S.by_name.items():
        for j in direct_hits(e["dense"], P, heads):
            uniq[j]["direct"].append((name, e["kind"]))
    for label, no, cls, t in FINAL:
        for j in direct_hits(dense_parts(t["xy"]), P, heads):
            if label not in uniq[j]["labels"]:
                uniq[j]["others"].append(label)
    pairs = route_pairs(S)
    rev = S.ctx.forward.T.tocsr()
    for u in uniq:
        to_a = dijkstra(rev, indices=u["a"], limit=LIM)
        from_b = dijkstra(S.ctx.forward, indices=u["b"], limit=LIM)
        done = {n for n, _ in u["direct"]}
        for name, e in pairs.items():
            if name in done:
                continue
            x = to_a[e["A"]] + u["w"] + from_b[e["B"]] - e["seg"]
            x = x[np.isfinite(x)]
            if len(x) and max(float(x.min()), 0.0) <= 1000.0:
                u["detour"][name] = (max(float(x.min()), 0.0), e["kind"])
    print(f"신규 정류장 {len(uniq)}곳(최종 노선 사이 같은 자리는 한 곳으로), 그중 군집 건물을 300 m 안에 덮는 곳 {sum(u['cover'] > 0 for u in uniq)}곳")
    for j, u in enumerate(uniq):
        kinds = lambda kd: sorted(n for n, k_ in u["direct"] if k_ == kd)
        near = sorted((v[0], n) for n, v in u["detour"].items() if v[1] == "마을" and v[0] <= 458)
        wide = sorted((v[0], n) for n, v in u["detour"].items() if v[1] == "마을" and 458 < v[0] <= 1000)
        print(f"  {j + 1}. [{'+'.join(sorted(u['labels']))}] {u['way']} {u['road']} ({'/'.join(sorted(u['roles']))}) 건물 {u['cover']}개 덮음 | 바로 정차 시내 {kinds('시내')} 마을 {kinds('마을')} | 우회 458 m 이하 마을 {[f'{n} {v:.0f} m' for v, n in near]} | 459–1,000 m 마을 {[f'{n} {v:.0f} m' for v, n in wide]} | 다른 최종 노선 {sorted(set(u['others']))}")
    for label, no, cls, t in FINAL:
        if no != S.no:
            continue
        mine = [u for u in uniq if label in u["labels"]]
        core = [u for u in mine if u["cover"] > 0]
        reach = lambda us, f: sum(f(u) for u in us)
        any_near = lambda u: bool(u["direct"]) or any(v[1] == "마을" and v[0] <= 458 for v in u["detour"].values())
        print(f"  요약 [{label}] 신규 {len(mine)}곳 : 바로 정차 가능 {reach(mine, lambda u: bool(u['direct']))}곳(시내·마을), 바로 정차 또는 우회 458 m 이하 {reach(mine, any_near)}곳 | 건물 덮는 신규 {len(core)}곳 중 바로 정차 {reach(core, lambda u: bool(u['direct']))}곳, 바로 정차 또는 우회 458 m 이하 {reach(core, any_near)}곳")
    # 신설 정류장의 효과
    n = len(S.t_b)
    after_of = lambda jj: np.minimum(S.t_b, np.nanmin(w[:, list(jj)], axis=1)) if len(jj) else S.t_b.copy()
    print("  --- 신설 정류장의 효과 : 정류장별(지금 상태에 이 정류장 1곳만 더할 때) ---")
    for j, u in enumerate(uniq):
        sv = S.t_b - after_of([j])
        unc = np.array(S.D.unc_tree.query_ball_point(u["p"], 300.0), dtype=int)
        pop = S.ctx.people[S.ctx.tree.query_ball_point(u["p"], 300.0)].sum()
        print(f"    {j + 1}. {u['road']} {u['way']} : 걷는 시간 줄어드는 건물 {(sv > 0).sum()}/{n}개, 건물 평균 −{sv.mean():.2f}분, 효과 {(sv / S.t_b).mean():.3f}, 주민 환산 {(S.pp * sv).sum():.1f}인·분 | 300 m 안 인구 {pop:,.0f}명, 그중 기존 정류장 300 m 밖이던 인구 {S.D.unc_pop[unc].sum():,.0f}명")
    print("  --- 신설 정류장의 효과 : 최종 노선별 ---")
    near_ok = lambda u: bool(u["direct"]) or any(v[1] == "마을" and v[0] <= 458 for v in u["detour"].values())
    wide_ok = lambda u: bool(u["direct"]) or any(v[1] == "마을" for v in u["detour"].values())
    for label, no, cls, t in FINAL:
        if no != S.no:
            continue
        idx = [j for j, u in enumerate(uniq) if label in u["labels"]]
        d_l, _, w_l = walk_to(S, np.array([uniq[j]["own"][label] for j in idx]))     # 이 노선의 실제 좌표
        col = {j: c for c, j in enumerate(idx)}
        a_of = lambda jj: np.minimum(S.t_b, np.nanmin(w_l[:, [col[j] for j in jj]], axis=1)) if len(jj) else S.t_b.copy()
        show = lambda jj: f"{len(jj)}곳, 걷기 {S.t_b.mean():.2f} → {a_of(jj).mean():.2f}분, 효과 {((S.t_b - a_of(jj)) / S.t_b).mean():.3f}, 300 m 안 건물 {(d_l[:, [col[j] for j in jj]].min(axis=1) <= 300).sum() if len(jj) else 0}/{n}"
        ex_plan = t["plan"][t["plan"]["구분"] == "기존"]
        ex_after = np.minimum(S.t_b, np.nanmin(walk_to(S, ex_plan[["x", "y"]].to_numpy())[2], axis=1))
        print(f"    [{label}] 신규 전부 : {show(idx)} | 노선 위 기존 정류장만의 걷는 시간 감소 평균 {(S.t_b - ex_after).mean():.3f}분")
        a_all = a_of(idx)
        lo = [(float((a_of([k for k in idx if k != j]) - a_all).mean()), j + 1) for j in idx]
        print("      빼면 늘어나는 건물 평균 걷는 시간(분) : " + ", ".join(f"{j}번 +{v:.2f}" for v, j in sorted(lo, reverse=True)))
        unc_all = np.unique(np.concatenate([np.array(S.D.unc_tree.query_ball_point(uniq[j]["p"], 300.0), dtype=int) for j in idx]))
        print(f"      신규 정류장이 새로 300 m 안에 넣는 인구(기존 정류장 300 m 밖이던 주거 인구, 군집 포함) {S.D.unc_pop[unc_all].sum():,.0f}명")
        print(f"      새 노선 없이 기존 노선만 서는 경우 : 바로 정차 가능 {show([j for j in idx if uniq[j]['direct']])} | 우회 458 m 이하 포함 {show([j for j in idx if near_ok(uniq[j])])} | 우회 1,000 m 이하 포함 {show([j for j in idx if wide_ok(uniq[j])])}")
    # 건물을 덮는 신규 정류장에 닿는 노선 : 그 정류장을 경유하도록 고칠 때의 같은 점수식
    reachable = {}
    for j, u in enumerate(uniq):
        if u["cover"] == 0:
            continue
        for n, _ in u["direct"]:
            reachable.setdefault(n, {})[j] = 0.0
        for n, v in u["detour"].items():
            if v[1] == "마을" and v[0] <= 458:
                reachable.setdefault(n, {}).setdefault(j, v[0])
    print(f"  건물을 덮는 신규 정류장에 닿는 노선 {len(reachable)}개 : 그 정류장을 경유하도록 고칠 때 같은 점수식")
    for name, mp in sorted(reachable.items()):
        jj = sorted(mp)
        after = np.minimum(S.t_b, np.nanmin(w[:, jj], axis=1))
        E = float(((S.t_b - after) / S.t_b).mean())
        k = route_k(S, name, S.by_name[name], extra=sum(mp.values()), new=len(jj))
        print(f"    {name} : 정류장 {[j + 1 for j in jj]}, 우회 합 {sum(mp.values()):.0f} m, 효과 {E:.3f}, 걷기 {S.t_b.mean():.1f} → {after.mean():.1f}분, 부담 {k['K']:.3f}(운행 {k['운행']:.3f}, 겹침 {k['겹침']:.3f}, 신규 {k['신규']:.3f}) | S2 {100 * (2 * E + 1 - k['K']) / 3:.2f}")


for no in (27, 28):
    S = setup(no)
    part1(S)
    part2(S)
    part3(S)
sys.stdout = sys.__stdout__
LOG.close()
