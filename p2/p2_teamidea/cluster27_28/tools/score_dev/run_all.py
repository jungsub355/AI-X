"""기존 점수식 디벨롭 시험 계산. RULES.md를 따른다. 입력은 읽기만 하고 _cache와 로그만 쓴다."""
import pickle
import sys
import time
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

import common
from common import CACHE, base, c28, ex, load_ctx, rs, stop_table, stops
from stopplan import P, Design, densify

t_all = time.time()
SMALL_SINGLE = 7
V, DWELL, TAU, HW = 15.0, 20 / 60, 6.0, 8.6
OCC_CENTER, OCC_HUB, OCC_HOME = 500.0, 150.0, 300.0
OLD = pickle.load(open(CACHE / "old_results.pkl", "rb"))
MEM = pickle.load(open(CACHE / "members.pkl", "rb"))
W = np.random.default_rng(42).dirichlet([1, 1, 1], rs.N_DRAW)


def say(*a):
    print(*a, flush=True)


# ---------- 허브 표 ----------
def hub_table(ctx):
    hub = ctx.hub.copy()
    hub.attrs = {}
    go, back, tree = common.road_from_cluster(ctx)
    near = tree.query_ball_point(hub[["x", "y"]].to_numpy(), base.ACCESS_M)
    hub["가는 거리"] = [go[n].min() if n else np.inf for n in near]
    hub["오는 거리"] = [back[n].min() if n else np.inf for n in near]
    hub["도로 거리"] = (hub["가는 거리"] + hub["오는 거리"]) / 2
    hub["환승"] = (base.pct(hub["노선수"], hub["노선수"]) + base.pct(hub["방향수"], hub["방향수"])) / 2
    sub = base.pct(hub["지하철"].fillna(-1), MEM["stations"]["지하철"].dropna())
    hub["크기"] = np.maximum(sub, base.pct(hub["운행"], hub["운행"]))
    hub["가까움"] = 1 - base.pct(hub["도로 거리"].replace(np.inf, 1e9), ctx.route["편도"])
    hub["H"] = (hub["환승"] + hub["크기"] + hub["가까움"]) / 3
    city = ctx.oa[(ctx.oa["유형"] == "시내") & ctx.oa["서울"]]
    at = city.groupby("NODE_ID")["ROUTE_ID"].nunique()
    m = MEM["members"].assign(n=lambda d: d["NODE_ID"].map(at).fillna(0))
    hub["단일최대"] = m.groupby("허브")["n"].max().reindex(hub.index).fillna(0)
    limit1 = float(np.percentile(ctx.route["편도"], 90))
    in_range = hub[hub["도로 거리"] <= limit1]
    big = in_range[in_range["역"].notna() | (in_range["노선수"] >= ctx.need)]
    small = in_range[in_range["역"].isna() & (in_range["노선수"] < ctx.need) & (in_range["단일최대"] >= SMALL_SINGLE)].sort_values("도로 거리").head(100)
    say(f"허브 : 도로 거리 안 {len(in_range)}개 → 큰 허브 {len(big)}개(기존 통과 {len(ctx.passed)}개, 일치 {set(big.index) == set(ctx.passed.index)}), 소규모 허브 {len(small)}개")
    return big, small, in_range


# ---------- 기준 분포 ----------
def references(ctx, st):
    g = ctx.oa[(ctx.oa["유형"] == "마을") & ctx.oa["서울"]]
    node_ids, sxy = st["NODE_ID"].to_numpy(), st[["x", "y"]].to_numpy()
    id_to = {n: i for i, n in enumerate(node_ids)}
    bld = ctx.tree.data
    all_at = ctx.oa[ctx.oa["유형"].isin(["시내", "마을", "심야"])].groupby("NODE_ID")["ROUTE_ID"].nunique()
    uni = []
    for rid, sset in g.groupby("ROUTE_ID")["NODE_ID"].apply(set).items():
        only = [s for s in sset if all_at.get(s, 0) == 1 and s in id_to]
        if not only:
            uni.append(0.0)
            continue
        i_only = np.array([id_to[s] for s in only])
        near_b = np.unique(np.concatenate([np.array(x, dtype=int) for x in ctx.tree.query_ball_point(sxy[i_only], 300.0, workers=-1)]))
        if not len(near_b):
            uni.append(0.0)
            continue
        others = np.setdiff1d(np.arange(len(node_ids)), i_only)
        d = cKDTree(sxy[others]).query(bld[near_b])[0]
        uni.append(float(ctx.people[near_b[d > 300.0]].sum()))
    r = ctx.route
    veh = (r["전체"] / 1000 / V * 60 + r["정류장"] * DWELL + TAU) / HW
    return dict(unique=np.array(uni), m_pop=float(np.median(ctx.ref_pop)), veh=veh.to_numpy(), m_stops=float(r["정류장"].median()))


def maeul_near(ctx, routes):
    """점유 후보 : 군집 중심 500 m 안을 지나는 2022 마을버스. 군집 28은 건물 중심을 쓴다."""
    tree_of = {q: cKDTree(p) for q, p in routes.items()}
    near = sorted(q for q, t in tree_of.items() if t.query(ctx.center)[0] <= OCC_CENTER)
    return tree_of, near


# ---------- 후보 생성 ----------
def edge_mask(ctx, D):
    served = set()
    f = ctx.forward
    for sid in range(len(D.sxy)):
        p = D.sxy[sid]
        for n in D.node_tree.query_ball_point(p, 50):
            for q in range(f.indptr[n], f.indptr[n + 1]):
                m = int(f.indices[q])
                d = ctx.xy[m] - ctx.xy[n]
                v = p - ctx.xy[n]
                if (d[0] * v[1] - d[1] * v[0]) < 0:
                    link = ctx.edges.get((n, m))
                    if link is not None:
                        served.add(link)
    mask = np.zeros(len(f.data), bool)
    for r in range(f.shape[0]):
        for q in range(f.indptr[r], f.indptr[r + 1]):
            link = ctx.edges.get((r, int(f.indices[q])))
            if link in served:
                mask[q] = True
    say(f"할인 도로 링크 {len(served):,}개, 전체 간선 중 비율 {mask.mean() * 100:.1f}%")
    return mask


def generate(ctx, no, hubs, forward, limit, alt, groups=None):
    rs.N_ALT = alt
    if no == 27:
        raw, turn = rs.candidates(hubs, ctx.xy, forward, ctx.via, limit)
    else:
        c2 = SimpleNamespace(**vars(ctx))
        c2.forward, c2.passed, c2.limit = forward, hubs, limit
        raw = c28.candidates(c2, groups)
        turn = []
    rs.N_ALT = 3
    return raw, turn


def finalize(ctx, raw):
    for c in raw:
        c["길이"] = rs.road_length(ctx.xy, np.array(c["경로"]), ctx.weights)
    return rs.dedupe([c for c in raw if c["길이"] <= ctx.limit], ctx.xy)


# ---------- 평가 ----------
def evaluate(D, ctx, cands, hubs, ref, routes_tree, near_routes, maeul_all, insert, p, tag=""):
    rows = []
    records = []
    hubs_x = hubs[["x", "y"]]
    t0 = time.time()
    for k, c in enumerate(cands):
        keys = c["허브"]
        ha = hubs_x.loc[keys[0]].to_numpy()
        hb = hubs_x.loc[keys[1]].to_numpy() if len(keys) > 1 else None
        r = D.plan(c["경로"], ha, hb, p, insert=insert, hub_key=keys[0])
        path = r["경로"]
        L = rs.road_length(ctx.xy, path, ctx.weights)
        if L > ctx.limit:
            continue
        plan = r["plan"]
        n_new = int((plan["구분"] == "신규").sum()) if len(plan) else 0
        n_exist = int((plan["구분"] == "기존").sum()) if len(plan) else 0
        m = D.metrics(plan[["x", "y"]].to_numpy() if len(plan) else np.empty((0, 2)))
        m.update(D.time_items(plan, L, float(r["dcum"][-1]), ha))
        pts = ctx.xy[path]
        dense = r["dense"]
        dcum = r["dcum"]
        seg = np.diff(dcum)
        d_home = D.home_tree.query(dense)[0]
        d_center = np.hypot(*(dense - ctx.center).T)
        section = ((d_home <= 300.0) | (d_center <= OCC_CENTER))[:-1]
        if near_routes:
            occ_tree = cKDTree(np.vstack([routes_tree[q].data for q in near_routes]))
            hit = occ_tree.query(dense[:-1])[0] <= rs.OVERLAP_M
            over = float(seg[section & hit].sum() / seg[section].sum()) if seg[section].sum() > 0 else 0.0
        else:
            over = 0.0
        all_hit = maeul_all.query(dense[:-1])[0] <= rs.OVERLAP_M
        occ_hub = [q for q in near_routes if any(routes_tree[q].query(hubs_x.loc[h].to_numpy())[0] <= OCC_HUB for h in keys)]
        names = " ↔ ".join(hubs.at[h, "이름"] for h in sorted(keys))
        rows.append(dict(번호=k, 허브키=" ↔ ".join(sorted(keys)), 허브이름=names, 모양=c["모양"], 길이=L, 길이0=c["길이"], 경유추가=r["경유 추가"], 경유수=r["경유 수"], 허브연결=r["허브 연결"], 허브연결수=r["허브 연결 수"], 정류장수=len(plan), 기존=n_exist, 신규=n_new,
                         핵심신규=int((plan["역할"] == "핵심").sum() - ((plan["역할"] == "핵심") & (plan["구분"] == "기존")).sum()) if len(plan) else 0,
                         공백신규=int((plan["역할"] == "공백 신규").sum()) if len(plan) else 0, 허브신규=int((plan["역할"] == "허브 신규").sum()) if len(plan) else 0,
                         **m, 겹침=over, 전체겹침=float(seg[all_hit].sum() / seg.sum()), 환승=float(max(hubs.at[h, "환승"] for h in keys)), 크기=float(max(hubs.at[h, "크기"] for h in keys)),
                         점유=",".join(occ_hub), 부분점유=",".join(q for q in near_routes if q not in occ_hub), 역포함=any(pd.notna(hubs.at[h, "역"]) for h in keys), 소규모=any(h in ctx.small_index for h in keys),
                         F=c.get("F", "F0")))
        records.append(dict(path=path, plan=plan, turn_pos=r["turn_pos"], dcum_end=float(dcum[-1])))
    say(f"  평가 {tag} : 입력 {len(cands)}개, 길이 한도 안 {len(rows)}개 ({time.time() - t0:.0f}s)")
    return pd.DataFrame(rows).reset_index(drop=True), records


def new_axes(t, ref, mode="A"):
    t = t.copy()
    t["대상"] = (t["포함"] + t["감소"]) / 2
    t["신규pct"] = base.pct(t["신규인구"], ref["unique"])
    t["수요hs"] = t["평균인구"] / (t["평균인구"] + ref["m_pop"])
    t["E"] = (t["대상"] + t["신규pct"] + t["수요hs"]) / 3 if mode == "A" else (t["대상"] + t["시간절감"] + t["신규pct"] + t["수요hs"]) / 4
    t["C"] = (t["환승"] + t["크기"]) / 2
    t["차량"] = (t["길이"] / 1000 / V * 60 + t["정류장수"] * DWELL + TAU) / HW
    t["운행pct"] = base.pct(t["차량"], ref["veh"])
    t["신규부담"] = np.minimum(t["신규"] / ref["m_stops"], 1.0)
    t["K"] = (t["운행pct"] + t["겹침"] + t["신규부담"]) / 3
    t["S"] = 100 * (t["E"] + t["C"] + (1 - t["K"])) / 3
    return t


def rate_of(t, s_col="S"):
    t = t.copy()
    v = W @ np.c_[t["E"], t["C"], 1 - t["K"]].T
    t["유지율"] = np.bincount(v.argmax(axis=1), minlength=len(t)) / rs.N_DRAW
    r = t.groupby("허브이름")["유지율"].sum().sort_values(ascending=False)
    return t, r


def influence(t, cols=("E", "C", "K")):
    t = t.dropna(subset=list(cols))
    if len(t) < 2:
        return {}
    a = {"효과": t["E"].to_numpy() / 3, "연결": t["C"].to_numpy() / 3, "비용": (1 - t["K"].to_numpy()) / 3}
    s = sum(a.values())
    var = s.var() if s.var() > 0 else 1.0
    out = {}
    for k, v in a.items():
        out[k] = dict(표준편차=round(float(v.std() * 3), 4), 분산기여=round(float(np.cov(v, s, bias=True)[0, 1] / var), 3))
    return out


def show(t, top=5):
    for rank, (_, r) in enumerate(t.sort_values("S", ascending=False).head(top).iterrows(), 1):
        say(f"  {rank}. {r['허브이름']} {r['길이']:,.0f} m | S {r['S']:.2f} | E {r['E']:.3f} (대상 {r['대상']:.3f}: 포함 {r['포함']:.2f}, 감소 {r['감소']:.3f}, 신규 {r['신규pct']:.3f}[{r['신규인구']:,.0f}명], 수요 {r['수요hs']:.3f}[평균 {r['평균인구']:,.0f}명]) "
            f"| C {r['C']:.3f} (환승 {r['환승']:.3f}, 크기 {r['크기']:.3f}) | K {r['K']:.3f} (운행 {r['운행pct']:.3f}[{r['차량']:.1f}대], 겹침 {r['겹침']:.3f}, 신규부담 {r['신규부담']:.3f}) "
            f"| 정류장 {r['정류장수']}곳(기존 {r['기존']}, 신규 {r['신규']}: 핵심 {r['핵심신규']}, 공백 {r['공백신규']}, 허브 {r['허브신규']}) | 시간 {r['지금시간']:.1f}→{r['새시간']:.1f}분(절감 {r['시간절감'] * 100:.0f}%) | 허브연결 {r['허브연결']:+.0f} m/{r['허브연결수']} | 전체겹침 {r['전체겹침'] * 100:.0f}% | 경유추가 {r['경유추가']:.0f} m/{r['경유수']}곳 | {'소규모' if r['소규모'] else ('역' if r['역포함'] else '큰허브')} | {r['F']}")


def judge_table(t, tag):
    t, r = rate_of(t)
    best = t.sort_values("S", ascending=False)
    a, b = best.iloc[0], (best[best["허브키"] != best.iloc[0]["허브키"]].iloc[0] if (best["허브키"] != best.iloc[0]["허브키"]).any() else None)
    say(f"  허브 유지율 % : {dict((k, round(v * 100, 1)) for k, v in r.head(5).items())}")
    if b is not None:
        de, dc, dk = a["E"] - b["E"], a["C"] - b["C"], (1 - a["K"]) - (1 - b["K"])
        say(f"  1위 {a['허브이름']} vs 다른 허브 최선 {b['허브이름']} {b['길이']:,.0f} m : ΔS {a['S'] - b['S']:+.2f} (ΔE {de:+.3f}, ΔC {dc:+.3f}, Δ(1-K) {dk:+.3f})")
    # 파레토 : 세 축 모두 나쁘거나 같은데 하나라도 나쁜 후보를 뺀다
    arr = np.c_[t["E"], t["C"], 1 - t["K"]]
    dom = np.array([((arr >= arr[i]).all(axis=1) & (arr > arr[i]).any(axis=1)).any() for i in range(len(arr))])
    t["파레토"] = ~dom
    par = t[t["파레토"]].sort_values("S", ascending=False)
    say(f"  파레토 앞선 후보 {len(par)}개 : " + ", ".join(f"{x['허브이름']} {x['길이']:,.0f}m" for _, x in par.head(8).iterrows()))
    # 각 축 가중치 하한 0.2로 제한
    Wc = W[(W >= 0.2).all(axis=1)]
    idx = (Wc @ np.c_[t["E"], t["C"], 1 - t["K"]].T).argmax(axis=1)
    bounded = pd.Series(np.bincount(idx, minlength=len(t)) / len(Wc), index=t.index)
    bh = bounded.groupby(t["허브이름"]).sum().sort_values(ascending=False)
    say(f"  각 축 ≥ 20% 가중치 영역({len(Wc)}개)의 허브 1위 비율 % : {dict((k, round(v * 100, 1)) for k, v in bh.head(5).items())}")
    # 손익분기 : 효과 가중치를 w(나머지 둘은 (1-w)/2)로 움직일 때 1·2위가 바뀌는 w
    if b is not None:
        de, dc, dk = a["E"] - b["E"], a["C"] - b["C"], (1 - a["K"]) - (1 - b["K"])
        # w*de + (1-w)/2*(dc+dk) = 0 → w = -(dc+dk)/2 / (de - (dc+dk)/2)
        denom = de - (dc + dk) / 2
        be = -(dc + dk) / 2 / denom if denom != 0 else float("nan")
        say(f"  손익분기(효과 가중치) : 1위 유지 조건 효과 가중치 w ≥/≤ {be:.3f} (ΔE {'>' if de > 0 else '<'} 0, 현재 w=1/3)")
    return t


# ---------- 세트 하나 실행 ----------
def run_set(no, name, set_cands, turn_flag, ctx, D, ref, routes_tree, near_routes, maeul_all, big, small):
    allh = pd.concat([big, small])
    ctx.small_index = set(small.index)
    old = OLD[no]
    old_table = (old["turn_ok"] if turn_flag else old["ok"]).copy()
    old_cands = old["turn"] if turn_flag else old["cands"]
    say(f"\n########## {name} : 옛 후보 {len(old_cands)}개, 옛 통과 {len(old_table)}개")
    # v0
    v0 = old_table.sort_values("S", ascending=False)
    rate0 = rs.hub_rate(v0.assign(유지율=np.bincount((W @ np.c_[v0["E"], v0["C"], 1 - v0["K"]].T).argmax(axis=1), minlength=len(v0)) / rs.N_DRAW))
    say(f"[v0 지금 식] 1위 {v0.iloc[0]['허브이름']} {v0.iloc[0]['길이']:,.0f} m S {v0.iloc[0]['S']:.2f} | 2위 {v0.iloc[1]['허브이름']} {v0.iloc[1]['길이']:,.0f} m S {v0.iloc[1]['S']:.2f}")
    say(f"  허브 유지율 % : {dict((k, round(v * 100, 1)) for k, v in rate0[0].head(4).rename(index=rate0[1]).items())}")
    inf0 = influence(v0)
    say("  [영향력] 지금 식 : " + str(inf0))
    say(f"  항목 표준편차 : 포함 {v0['포함'].std():.4f}, 감소 {v0['감소율'].std():.4f}, 수요 {v0['수요'].std():.4f}, E {v0['E'].std():.4f}, 환승 {v0['환승'].std():.4f}, 접근 {v0['접근'].std():.4f}, 길이백분위 {v0['길이백분위'].std():.4f}, 중복 {v0['중복'].std():.4f}")

    # 옛 후보 경로로 새 항목 계산
    p0 = P()
    base_new, _ = evaluate(D, ctx, old_cands, allh, ref, routes_tree, near_routes, maeul_all, insert=False, p=p0, tag="옛 후보 실제 정류장")
    tb = old_table.set_index("번호")
    idx = base_new["번호"].to_numpy()
    join = lambda col: tb[col].reindex(idx).to_numpy()
    base_new["길이백분위"] = join("길이백분위")
    base_new["E0"], base_new["K0"], base_new["옛S"], base_new["중복"] = join("E"), join("K"), join("S"), join("중복")
    base_new["옛포함"], base_new["옛감소"], base_new["옛수요"] = join("포함"), join("감소율"), join("수요")
    # 기계 배치 정류장(옛 위치)의 신규 포함·평균 인구
    mech_rows = []
    for k in idx:
        mech_rows.append(D.metrics(np.asarray(old_cands[int(k)]["정류장"])))
    mech = pd.DataFrame(mech_rows)
    base_new["대상mech"] = (mech["포함"].to_numpy() + mech["감소"].to_numpy()) / 2
    base_new["신규pct_mech"] = base.pct(mech["신규인구"].to_numpy(), ref["unique"])
    base_new["수요hs_mech"] = mech["평균인구"].to_numpy() / (mech["평균인구"].to_numpy() + ref["m_pop"])
    base_new["점유fail"] = base_new["점유"].str.len() > 0
    ok_old = base_new[base_new["옛S"].notna()].copy()

    def summarize(t, label, s_col, e_col, c_col, k_col, fail=None):
        d = t.copy()
        d["S판"] = 100 * (d[e_col] + d[c_col] + (1 - d[k_col])) / 3
        if fail is not None:
            d = d[~d[fail]]
        d = d.sort_values("S판", ascending=False)
        if d.empty:
            say(f"[{label}] 후보 없음")
            return d
        a = d.iloc[0]
        b = d.iloc[1] if len(d) > 1 else None
        other = d[d["허브이름"] != a["허브이름"]]
        o = other.iloc[0] if len(other) else None
        w = W @ np.c_[d[e_col], d[c_col], 1 - d[k_col]].T
        share = np.bincount(w.argmax(axis=1), minlength=len(d)) / rs.N_DRAW
        hr = pd.Series(share, index=d.index).groupby(d["허브이름"]).sum().sort_values(ascending=False)
        text = f"[{label}] 후보 {len(d)}개, 1위 {a['허브이름']} {a['길이']:,.0f} m S {a['S판']:.2f}"
        if b is not None:
            text += f" | 2위 {b['허브이름']} {b['길이']:,.0f} m S {b['S판']:.2f}"
        if o is not None:
            text += f" | 다른 허브 최선 {o['허브이름']} {o['길이']:,.0f} m S {o['S판']:.2f}"
        text += f" | 유지율 " + ", ".join(f"{k} {v * 100:.0f}%" for k, v in hr.head(3).items())
        say(text)
        return d

    results = {}
    ok_old["C1"] = (ok_old["환승"] + ok_old["크기"]) / 2
    # v1 : 길이 이중 계산 제거, 옛 탈락 유지
    results["v1"] = summarize(ok_old.assign(fail=ok_old["중복"] >= rs.OCCUPIED), "v1 길이 이중 계산 제거(옛 중복 탈락 유지)", "S판", "E0", "C1", "K0", "fail")
    # v2 : 겹침 분리
    ok_old["K2"] = (ok_old["길이백분위"] + ok_old["겹침"]) / 2
    results["v2"] = summarize(ok_old.assign(fail=ok_old["점유fail"]), "v2 + 겹침 분리(점유 탈락만)", "S판", "E0", "C1", "K2", "fail")
    # v3 : 효과 재정의, 기계 배치 정류장
    ok_old["E3"] = (ok_old["대상mech"] + ok_old["신규pct_mech"] + ok_old["수요hs_mech"]) / 3
    results["v3"] = summarize(ok_old.assign(fail=ok_old["점유fail"]), "v3 + 효과 재정의(기계 배치 정류장)", "S판", "E3", "C1", "K2", "fail")
    # v4 : 실제 정류장
    t4 = new_axes(ok_old, ref)
    results["v4"] = summarize(t4.assign(fail=t4["점유fail"], E4=t4["E"]), "v4 + 실제 정류장", "S판", "E4", "C", "K2", "fail")
    # v5 : 운영 부담
    results["v5"] = summarize(t4.assign(fail=t4["점유fail"]), "v5 + 운영 부담(비용 축)", "S판", "E", "C", "K", "fail")

    # v6, v7 : 새 후보
    return base_new, t4, old_cands, results


def extras(name, ctx, D, ref, ok7, t7, cands7, allh, routes_tree, near_routes, maeul_all, base_new, old_cands, old_table, turn_flag, st):
    say(f"\n---------- 추가 분석 : {name} ----------")
    # 1. 효과 축을 뺐을 때 1위, 곱셈안, 가중치 2:1:1
    d = ok7.copy()
    d["S_noE"] = 100 * (d["C"] + (1 - d["K"])) / 2
    d["S_211"] = 100 * (2 * d["E"] + d["C"] + (1 - d["K"])) / 4
    d["S_mul"] = 100 * d["E"] * (d["C"] + (1 - d["K"])) / 2
    d["S_noK"] = 100 * (d["E"] + d["C"]) / 2
    d["S_noC"] = 100 * (d["E"] + (1 - d["K"])) / 2
    for col, label in (("S", "A안(1:1:1)"), ("S_noE", "효과 축을 뺀 경우"), ("S_211", "효과 2:연결 1:비용 1"), ("S_mul", "곱셈안(효과 x (연결+비용)/2)"), ("S_noC", "연결 축을 뺀 경우"), ("S_noK", "비용 축을 뺀 경우")):
        x = d.sort_values(col, ascending=False).iloc[0]
        say(f"  {label} 1위 : {x['허브이름']} {x['길이']:,.0f} m (값 {x[col]:.2f}) | 효과 범위 {d['E'].min():.3f}–{d['E'].max():.3f}")
    say(f"  효과 축 점수 폭 : 최대-최소 {(d['E'].max() - d['E'].min()) * 100 / 3:.2f}점, 연결 축 {(d['C'].max() - d['C'].min()) * 100 / 3:.2f}점, 비용 축 {(d['K'].max() - d['K'].min()) * 100 / 3:.2f}점")
    say(f"  S와 효과 뺀 점수의 순위 상관 : {d['S'].corr(d['S_noE'], method='spearman'):.3f}")
    # 2. 허브별 최선
    best = d.sort_values("S", ascending=False).drop_duplicates("허브이름").head(14)
    say("  허브별 최선(A안 S순) :")
    for _, x in best.iterrows():
        kind = "소규모" if x["소규모"] else ("역" if x["역포함"] else "큰허브")
        say(f"    {x['허브이름']}[{kind}] {x['길이']:,.0f} m | S {x['S']:.2f} | E {x['E']:.3f} C {x['C']:.3f} K {x['K']:.3f} | 차량 {x['차량']:.1f}대 | 정류장 {x['정류장수']}(신규 {x['신규']}) | 시간 {x['지금시간']:.1f}→{x['새시간']:.1f}분 | 전체겹침 {x['전체겹침'] * 100:.0f}%")
    # 3. 소규모 허브 : 가장 짧은 후보와 경복궁역 최선 비교
    sm = d[d["소규모"]].sort_values("길이")
    if len(sm):
        ref_big = d[d["허브이름"] == "경복궁역"].sort_values("S", ascending=False).head(1)
        rb = ref_big.iloc[0] if len(ref_big) else None
        shown = sm.drop_duplicates("허브이름").sort_values("길이").head(8)
        for _, x in shown.iterrows():
            extra = ""
            if rb is not None:
                extra = f" | 경복궁역 최선 대비 길이 {x['길이'] - rb['길이']:+,.0f} m, ΔC {x['C'] - rb['C']:+.3f}, ΔK {x['K'] - rb['K']:+.3f}, ΔE {x['E'] - rb['E']:+.3f}, ΔS {x['S'] - rb['S']:+.2f}"
            hubrow = allh[allh["이름"] == x["허브이름"]].iloc[0]
            say(f"    소규모 {x['허브이름']}: {x['길이']:,.0f} m, 신규 {x['신규']}곳, C {x['C']:.3f}(노선 {hubrow['노선수']}개, 방향 {hubrow['방향수']:.0f}, 운행 {hubrow['운행']:,.0f}회/일){extra}")
    # 4. 지하철까지 연계 시간(참고) : 역이 아닌 허브는 시내버스로 가장 가까운 역 허브까지
    stations = allh[allh["역"].notna()]
    def to_subway(row):
        h = allh[allh["이름"] == row["허브이름"].split(" ↔ ")[0]].iloc[0]
        if pd.notna(h["역"]):
            return 0.0, ""
        ds = np.hypot(stations["x"] - h["x"], stations["y"] - h["y"])
        j = ds.idxmin()
        minutes = 1.3 * ds.min() / (15 * 1000 / 60) + 60 / max(h["운행"] / 18, 1e-6) / 2
        return minutes, stations.at[j, "이름"]
    tops = d.head(6)
    for _, x in tops.iterrows():
        m, nm = to_subway(x)
        if m > 0:
            say(f"    {x['허브이름']} {x['길이']:,.0f} m : 지하철까지 시내버스 연계 약 {m:.1f}분(가장 가까운 역 허브 {nm}, 대기는 허브 운행 횟수의 절반 배차) → 시간 {x['새시간'] + m:.1f}분")
    # 5. 시내버스 도심 방향 확인 : 소규모 1위 후보
    if len(sm):
        sb = d[d["소규모"]].sort_values("S", ascending=False).iloc[0]
        hub_row = allh[allh["이름"] == sb["허브이름"]].iloc[0]
        city = ctx.oa[(ctx.oa["유형"] == "시내") & ctx.oa["서울"]]
        at_hub = MEM["members"][MEM["members"]["허브"] == hub_row.name]["NODE_ID"].tolist()
        routes = city[city["NODE_ID"].isin(at_hub)]["ROUTE_ID"].unique()
        anchors = allh.loc[[k for k in ["역:광화문", "역:시청", "역:종각", "역:종로3가", "역:서대문", "역:서울"] if k in allh.index], ["x", "y"]].to_numpy()
        reach = 0
        for rid in routes:
            p = city[city["ROUTE_ID"] == rid][["x", "y"]].to_numpy()
            if (np.hypot(p[:, None, 0] - anchors[:, 0], p[:, None, 1] - anchors[:, 1]) <= 500).any():
                reach += 1
        say(f"  소규모 허브 최선 {sb['허브이름']} : 시내 노선 {len(routes)}개 중 도심 역(광화문·시청·종각·종로3가·서대문·서울역) 500 m 안을 지나는 노선 {reach}개, 지하철 직결 아님")
    # 6. 정류장 전후 비교 : 옛 500 m 재구성 대 새 설계(같은 경로)
    if ctx.people_all is not None:
        say("  정류장 전후(같은 옛 경로) : 옛 500 m 재구성 → 새 설계")
        spacing, max_gap = ctx.spacing, float(np.percentile(ctx.route.attrs["간격"], 90))
        cols = st.assign(마을=st["마을"])[["NODE_ID", "NODE_NM", "x", "y", "노선", "마을"]]
        top_old = old_table.sort_values("S", ascending=False).head(6)
        for _, x in top_old.iterrows():
            c = old_cands[int(x["번호"])]
            path_xy = ctx.xy[np.array(c["경로"])]
            hub_short = c["허브이름"].split(" ↔ ")[0].split(".")[0]
            full = stops.build_plan(path_xy, spacing, max_gap, cols, hub_short, c["길이"], False)
            wide = stops.rebuild_gap(full, path_xy, ctx.homes, ctx.tree_all, ctx.people_all)
            kept = wide[wide["판단"] == "유지"]
            row = base_new[base_new["번호"] == int(x["번호"])].iloc[0]
            say(f"    {c['허브이름']} {c['길이']:,.0f} m : 옛 {len(kept)}곳(기존 {int((kept['구분'] == '기존').sum())}, 신규 {int((kept['구분'] == '신규').sum())}) → 새 {row['정류장수']}곳(기존 {row['기존']}, 신규 {row['신규']} [핵심 {row['핵심신규']}, 공백 {row['공백신규']}, 허브 {row['허브신규']}]), 포함 {row['포함'] * 100:.0f}%, 평균 보행 {row['평균보행']:.1f}분, 최대 보행 {row['최대보행']:.1f}분, 허브연결 {row['허브연결']:+.0f} m")
    # 7. 경유·재탐색 통계
    say(f"  후보 {len(t7)}개 중 근처 정류장 경유가 일어난 후보 {int((t7['경유수'] > 0).sum())}개, 평균 추가 {t7.loc[t7['경유수'] > 0, '경유추가'].mean() if (t7['경유수'] > 0).any() else 0:.0f} m, 허브 연결 후보 {int((t7['허브연결수'] > 0).sum())}개, 평균 {t7.loc[t7['허브연결수'] > 0, '허브연결'].mean() if (t7['허브연결수'] > 0).any() else 0:+.0f} m")
    # 8. 설계 민감도(후보 전체, 가중치는 1:1:1, A안)
    variants = {"기준": P(), "NEED 50": P(need=50), "NEED 200": P(need=200), "간격 400": P(target=400), "간격 600": P(target=600), "판정 30 m": P(match=30), "판정 50 m": P(match=50)}
    res = {}
    for label, pv in variants.items():
        tv, _ = evaluate(D, ctx, cands7, allh, ref, routes_tree, near_routes, maeul_all, insert=True, p=pv, tag=label)
        tv = new_axes(tv, ref)
        tv = tv[tv["점유"].str.len() == 0].sort_values("S", ascending=False)
        a = tv.iloc[0]
        other = tv[tv["허브이름"] != a["허브이름"]]
        b = other.iloc[0] if len(other) else None
        res[label] = tv
        say(f"  민감도 {label} : 1위 {a['허브이름']} {a['길이']:,.0f} m S {a['S']:.2f} | 다른 허브 최선 {b['허브이름'] if b is not None else '-'} {b['길이'] if b is not None else 0:,.0f} m S {b['S'] if b is not None else 0:.2f}, 신규 {int(a['신규'])}곳, 정류장 {int(a['정류장수'])}곳")
    base_t = res["기준"].set_index(["허브이름", "번호"])["S"]
    first_hub = res["기준"].iloc[0]["허브이름"]
    print_lines = []
    for label, tv in res.items():
        tv2 = tv.set_index(["허브이름", "번호"])["S"]
        common_idx = base_t.index.intersection(tv2.index)
        diff = (tv2.loc[common_idx] - base_t.loc[common_idx])
        print_lines.append(f"{label} 평균 변화 {diff.mean():+.2f}")
    say("  " + "; ".join(print_lines))
    wins = {}
    for label, tv in res.items():
        wins[label] = tv.iloc[0]["허브이름"]
    say(f"  민감도 1위 허브 일치 : {sum(v == first_hub for v in wins.values())}/{len(wins)} ({wins})")


def main():
    out = {}
    for no in (27, 28):
        ctx = load_ctx(no)
        old = OLD[no]
        ctx.via, ctx.routes, ctx.route_stops, ctx.weights = old["via"], old["routes"], old["route_stops"], ctx.weights
        st = stop_table(ctx.oa)
        D = Design(ctx, st, old["t_before"], old["z_home"])
        ctx.groups = old["groups"]
        D.setup_now()
        id2i = {n: i for i, n in enumerate(D.st["NODE_ID"])}
        D.hub_stops = {h: [id2i[n] for n in part["NODE_ID"] if n in id2i] for h, part in MEM["members"].groupby("허브")}
        ref = references(ctx, st)
        _, ctx.tree_all, _, ctx.people_all = stops.read_people(ctx.gu)
        say(f"\n======================== 군집 {no} ========================")
        say(f"기준 분포 : 유일 포함 인구 0 비율 {(ref['unique'] == 0).mean() * 100:.1f}%, 중앙값 {np.median(ref['unique']):.0f}명 / 평균 인구 중앙값 {ref['m_pop']:,.0f}명 / 필요 차량 10/50/90% {np.percentile(ref['veh'], [10, 50, 90]).round(1)} / 정류장 수 중앙값 {ref['m_stops']:.0f}")
        big, small, in_range = hub_table(ctx)
        ctx.small_index = set(small.index)
        allh = pd.concat([big, small])
        say(f"소규모 허브 목록(도로 거리순, 최대 20) : " + ", ".join(f"{r['이름']}[{r['단일최대']:.0f}/{r['노선수']}개,{r['도로 거리']:,.0f}m]" for _, r in small.head(20).iterrows()))
        routes_tree, near_routes = maeul_near(ctx, ctx.routes)
        maeul_all = cKDTree(np.vstack(list(ctx.routes.values())))
        say(f"점유 후보 노선 : {near_routes or '없음'}")

        # 후보 생성
        mask = edge_mask(ctx, D)
        def discounted(mu):
            f = ctx.forward.copy()
            f.data = f.data.copy()
            f.data[mask] *= mu
            return f

        g0, t0 = generate(ctx, no, small, ctx.forward, ctx.limit, 3, ctx.groups)
        for c in g0 + t0:
            c["F"] = "F0소규모"
        gen_f1 = []
        turn_f1 = []
        for mu in (0.85, 0.7):
            g, t = generate(ctx, no, allh, discounted(mu), ctx.limit / mu, 1, ctx.groups)
            for c in g + t:
                c["F"] = f"F1μ{mu}"
            gen_f1 += g
            turn_f1 += t
        say(f"새 후보 : 소규모 F0 {len(g0)}개(회차 {len(t0)}), F1 {len(gen_f1)}개(회차 {len(turn_f1)})")
        main_old = old["cands"]
        for c in main_old:
            c.setdefault("F", "F0옛")
        pool_small = finalize(ctx, g0)
        pool_f1 = finalize(ctx, gen_f1)
        turn_old = old["turn"] if no == 27 else []
        for c in turn_old:
            c.setdefault("F", "F0옛")
        for c in pool_small + pool_f1:
            pass
        sets = [(f"군집{no} 본 순위", False, pool_small, pool_f1)]
        if no == 27:
            turn_small = finalize(ctx, t0)
            turn_f1_final = finalize(ctx, turn_f1)
            sets.append((f"군집{no} 회차 가정", True, turn_small, turn_f1_final))
        for name, turn_flag, ps, pf in sets:
            base_new, t4, old_cands, results = run_set(no, name, None, turn_flag, ctx, D, ref, routes_tree, near_routes, maeul_all, big, small)
            # v6 : 옛 + 소규모(F0), 옛 경로 그대로 실제 정류장(경유 없음)
            cands6 = old_cands + ps
            cands6 = rs.dedupe([dict(c) for c in cands6], ctx.xy)
            t6, rec6 = evaluate(D, ctx, cands6, allh, ref, routes_tree, near_routes, maeul_all, insert=False, p=P(), tag="v6 후보")
            t6 = new_axes(t6, ref)
            t6["점유fail"] = t6["점유"].str.len() > 0
            ok6 = t6[~t6["점유fail"]].sort_values("S", ascending=False)
            say("\n[v6 + 허브 확장(소규모 허브 후보)] 후보 %d개, 탈락 %d개" % (len(t6), int(t6["점유fail"].sum())))
            show(ok6, top=5)
            judge_table(ok6, "v6")

            # v7 : 재탐색 + 경유
            cands7 = rs.dedupe([dict(c) for c in cands6] + [dict(c) for c in pf], ctx.xy)
            t7, rec7 = evaluate(D, ctx, cands7, allh, ref, routes_tree, near_routes, maeul_all, insert=True, p=P(), tag="v7 후보")
            t7 = new_axes(t7, ref)
            t7["점유fail"] = t7["점유"].str.len() > 0
            ok7 = t7[~t7["점유fail"]].sort_values("S", ascending=False)
            say("\n[v7 + 경로 재탐색·경유(최종)] 후보 %d개(F 구성 %s), 탈락 %d개" % (len(t7), t7["F"].value_counts().to_dict(), int(t7["점유fail"].sum())))
            show(ok7, top=6)
            ok7j = judge_table(ok7, "v7")
            say(f"  시간 절감률 표준편차 {ok7j['시간절감'].std():.4f}, 상관 : 시간 절감률–운행 부담 {ok7j[['시간절감', '운행pct']].corr().iloc[0, 1]:.3f}, 시간 절감률–길이 {ok7j[['시간절감', '길이']].corr().iloc[0, 1]:.3f}, 시간 절감률–대상 {ok7j[['시간절감', '대상']].corr().iloc[0, 1]:.3f}")
            t8 = new_axes(t7, ref, mode="B")
            t8["점유fail"] = t8["점유"].str.len() > 0
            ok8 = t8[~t8["점유fail"]].sort_values("S", ascending=False)
            say("\n[v8 효과에 시간 절감을 더한 안(B안, 사후)] 후보 %d개" % len(ok8))
            show(ok8, top=6)
            ok8j = judge_table(ok8, "v8")
            say("  [영향력] B안 : " + str(influence(ok8j)))
            say(f"  항목 표준편차(B안) : 시간절감 {ok8j['시간절감'].std():.4f}, E {ok8j['E'].std():.4f}, C {ok8j['C'].std():.4f}, K {ok8j['K'].std():.4f}")
            say("  [영향력] 새 식 : " + str(influence(ok7j)))
            say(f"  항목 표준편차 : 대상 {ok7j['대상'].std():.4f}, 신규 {ok7j['신규pct'].std():.4f}, 수요 {ok7j['수요hs'].std():.4f}, E {ok7j['E'].std():.4f}, 환승 {ok7j['환승'].std():.4f}, 크기 {ok7j['크기'].std():.4f}, C {ok7j['C'].std():.4f}, 운행 {ok7j['운행pct'].std():.4f}, 겹침 {ok7j['겹침'].std():.4f}, 신규부담 {ok7j['신규부담'].std():.4f}, K {ok7j['K'].std():.4f}")
            extras(name, ctx, D, ref, ok7j, t7, cands7, allh, routes_tree, near_routes, maeul_all, base_new, old_cands, (OLD[no]["turn_ok"] if turn_flag else OLD[no]["ok"]), turn_flag, st)
            out[name] = dict(no=no, turn=turn_flag, old=base_new, t4=t4, v5=results["v5"], t6=t6, t7=t7, ok7=ok7j, ok8=ok8j, cands6=cands6, cands7=cands7, rec6=rec6, rec7=rec7, ref=ref, big=big, small=small)
        with open(CACHE / f"results_{no}.pkl", "wb") as f:
            pickle.dump({k: v for k, v in out.items() if v["no"] == no}, f, protocol=pickle.HIGHEST_PROTOCOL)
    say(f"\n전체 {time.time() - t_all:.0f}s")
    with open(CACHE / "results_all.pkl", "wb") as f:
        pickle.dump(out, f, protocol=pickle.HIGHEST_PROTOCOL)


if __name__ == "__main__":
    main()
