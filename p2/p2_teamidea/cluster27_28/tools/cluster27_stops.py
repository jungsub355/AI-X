"""노선 후보가 지나는 모든 정류장을 기존과 신규로 나누고, 불필요한 정류장을 고른다. cluster27_route.pkl의 경로를 쓴다.

정류장 구성
  기존 : 2022-04-01 정류장 중 경로에서 MATCH_M 안에 있고, 우측 통행 기준으로 진행 방향 오른쪽에 있는 곳. 길 건너 정류장은 뺀다.
  신규 : 앞뒤 정류장 간격이 2022 마을버스 90% 값을 넘는 구간에만 중앙값 간격으로 넣는다. 허브 쪽 끝에 정류장이 없으면 허브 지점을 넣는다.
삭제 판단(방향별)
  유지 : 양 끝 정류장, 군집 건물 300 m 안의 정류장
  사람 없음 : 300 m 안 인구 LOW_POP명 이하이고 건물 LOW_BLD개 이하
  겹침 : 빼도 300 m 안 정류장을 잃는 인구가 LOW_POP명 이하이고, 빼고 난 앞뒤 간격이 2022 마을버스 90% 값 이하
  조건이 맞으면 신규를 먼저 뺀다. 삭제 판단의 인구는 용도가 빈 건물까지 나눈 값을 써서 사람이 있는 곳을 잘못 지우지 않게 한다.
  LOW_POP, LOW_BLD와 겹침 조건은 결과를 보기 전에 정했다. 군집 건물 300 m 안 유지와 신규 우선 삭제는 첫 결과를 본 뒤 바꿨다(보행 시간 악화, 기존 정류장 삭제).
점수 비교는 인구를 본 점수와 같은 주거 건물 배분으로 재고, 경로와 C, K는 그대로 둔다.

사용 : cluster27_stops.py [--save]
  --save : p2/tools/_work/cluster27_stops.pkl에 저장한다.
"""
import argparse
import pickle

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
from scipy.spatial import cKDTree
from shapely.geometry import box

import cluster27_baseline_hubs as base
import cluster27_route_search as rs
import extract_cluster27_28 as ex

STOPS_RESULT = rs.RESULT.with_name("cluster27_stops.pkl")
MATCH_M = 30
END_M = 100                   # 경로 끝에서 이 거리 안에 기존 정류장이 없으면 허브 정류장을 넣는다
SIDE_M = 3                    # 도로 중심에서 이만큼도 떨어지지 않은 정류장은 양쪽 방향 모두로 본다
LOW_POP, LOW_BLD = 10, 3
WEAK_POP = 100                # 삭제 기준에는 안 걸리지만 판단이 필요한 약한 정류장(표시만 한다)
TARGET_GAP = 500              # 사용자 지시 : 정류장 간격을 500 m로 넓혀 다시 센다
MIN_GAP = 150                # 간격을 맞출 때 쓰는 기존 정류장은 앞 정류장에서 이 거리 이상 떨어져야 한다(분석자가 정한 값)
REACH = rs.STOP_REACH


def read_people(gu):
    """건물 위치와 인구 배분 2가지(주거만, 주거 + 용도 결측)."""
    crs = pyogrio.read_info(ex.BLD, encoding="cp949")["crs"]
    bbox = tuple(gpd.GeoSeries([box(*gu.buffer(base.READ_PAD_M).total_bounds)], crs=ex.METRIC).to_crs(crs).total_bounds)
    b = pyogrio.read_dataframe(ex.BLD, bbox=bbox, encoding="cp949", columns=["A9", "A14"])
    xy = ex.to_metric(b.geometry.centroid, ex.CRS_CASES["datum이동있음"])
    use = b["A9"].astype("string")
    missing = (use.isna() | (use.str.strip() == "")).to_numpy()
    home = use.isin(["단독주택", "공동주택"]).fillna(False).to_numpy()
    area = pd.to_numeric(b["A14"], errors="coerce").where(lambda s: s > 0)
    pop = pd.read_csv(rs.POP, encoding="utf-8-sig", header=None, names=["연도", "집계구", "항목", "값"], dtype=str)
    pop = pop[pop["항목"] == "to_in_001"].assign(값=lambda d: pd.to_numeric(d["값"], errors="coerce")).set_index("집계구")["값"]
    oa = gpd.read_file(rs.OA)[["TOT_OA_CD", "geometry"]].to_crs(ex.METRIC)

    def allocate(mask):
        pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xy[mask, 0], xy[mask, 1]), crs=ex.METRIC)
        j = gpd.sjoin(pts, oa, predicate="within")
        j = j[~j.index.duplicated()]
        w = area[mask].fillna(area[mask].median()).to_numpy()[j.index]
        code = j["TOT_OA_CD"].to_numpy()
        total = pd.Series(w).groupby(code).transform("sum").to_numpy()
        out = np.zeros(len(xy))
        out[np.flatnonzero(mask)[j.index]] = pd.Series(code).map(pop).fillna(0).to_numpy() * w / total
        return out

    return xy, cKDTree(xy), allocate(home), allocate(home | missing)


def turn_index(path):
    """경로가 되돌아가는 점 가운데 출발 허브에서 가장 먼 점의 번호. 군집 앞 회차 가정은 끊긴 자리도 되돌림으로 본다."""
    a, b = path[1:-1] - path[:-2], path[2:] - path[1:-1]
    cos = (a * b).sum(axis=1) / np.maximum(np.hypot(*a.T) * np.hypot(*b.T), 1e-6)
    turns = np.flatnonzero(cos < -.5) + 1
    if not len(turns):
        return len(path) // 2
    return int(turns[np.argmax(np.hypot(*(path[turns] - path[0]).T))])


def existing_on_route(path, cum, stops):
    """경로 위 기존 정류장을 지나는 차례대로 찾는다. 같은 정류장을 왕복으로 지나면 진행 방향 오른쪽인 쪽에만 둔다."""
    near = cKDTree(path).query_ball_point(stops[["x", "y"]].to_numpy(), MATCH_M)
    rows = []
    for (_, s), idx in zip(stops.iterrows(), near):
        if not idx:
            continue
        idx = np.sort(np.array(idx))
        passes = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
        pt = np.array([s["x"], s["y"]])
        chosen = []
        for p in passes:
            i = int(p[np.argmin(np.hypot(*(path[p] - pt).T))])
            j = min(i, len(path) - 2)
            d = path[j + 1] - path[j]
            v = pt - path[i]
            cross = (d[0] * v[1] - d[1] * v[0]) / max(np.hypot(*d), 1e-6)
            chosen.append((i, cross, float(np.hypot(*v))))
        for i, _, _ in [c for c in chosen if c[1] < 0 or abs(c[1]) < SIDE_M]:
            rows.append({"위치": float(cum[i]), "x": s["x"], "y": s["y"], "이름": s["NODE_NM"], "ID": s["NODE_ID"], "구분": "기존", "노선": s["노선"], "마을": s["마을"]})
    return pd.DataFrame(rows)


def build_plan(path, spacing, max_gap, stops, hub_name, length, circular=False):
    path = np.asarray(path)
    cum = np.r_[0, np.cumsum(np.hypot(*(path[1:] - path[:-1]).T))]
    plan = existing_on_route(path, cum, stops)
    plan = plan.sort_values("위치").drop_duplicates(["ID", "위치"]).reset_index(drop=True) if len(plan) else plan
    at = lambda pos: path[np.clip(np.searchsorted(cum, pos), 0, len(path) - 1)]
    new = []

    def add(pos, name):
        p = at(pos)
        new.append({"위치": float(pos), "x": p[0], "y": p[1], "이름": name, "ID": "", "구분": "신규", "노선": 0, "마을": ""})

    known = plan["위치"].tolist() if len(plan) else []
    if not known or known[0] > END_M:
        add(0.0, f"{hub_name}(허브 지점)")
    if not known or known[-1] < cum[-1] - END_M:
        add(float(cum[-1]), f"{hub_name}(허브 지점)")
    marks = sorted(known + [n["위치"] for n in new])
    for a, b in zip(marks[:-1], marks[1:]):
        if b - a > max_gap:
            n = int(np.ceil((b - a) / spacing))
            for k in range(1, n):
                add(a + (b - a) * k / n, "신규")
    plan = pd.concat([plan, pd.DataFrame(new)], ignore_index=True).sort_values("위치").reset_index(drop=True)
    turn = cum[-1] if circular else cum[turn_index(path)]
    plan["방향"] = "순환" if circular else np.where(plan["위치"] <= turn, "가는 길", "오는 길")
    # 위치는 좌표 거리다. 표시할 때는 노선 길이(그래프 가중치)에 맞춘 값을 쓴다.
    ratio = length / cum[-1]
    plan["km"] = plan["위치"] * ratio / 1000
    start_d = float(np.hypot(*(stops[["x", "y"]].to_numpy() - path[0]).T).min())
    plan.attrs.update(길이=float(length), 회차=float(turn * ratio), 허브_기존정류장=start_d)
    return plan


def judge_plan(plan, homes, max_gap, tree, area_b, people_all):
    """방향별로 정류장을 하나씩 빼 본다. 인구는 용도 결측을 포함한 값이다."""
    plan = plan.copy()
    pts = plan[["x", "y"]].to_numpy()
    catch = tree.query_ball_point(pts, REACH, workers=-1)
    plan["인구"] = [people_all[i].sum() for i in catch]
    plan["건물"] = [len(i) for i in catch]
    plan["판단"] = "유지"
    plan["고유 인구"] = np.nan
    home_cover = np.hypot(homes[:, None, 0] - pts[:, 0], homes[:, None, 1] - pts[:, 1]) <= REACH
    for direction, part in plan.groupby("방향"):
        keep = part.index.tolist()
        ends = {keep[0], keep[-1]}
        covered = np.zeros(len(people_all), dtype=int)
        for n in keep:
            covered[catch[n]] += 1
        while True:
            best = None
            for k, n in enumerate(keep):
                # 군집 건물 300 m 안 정류장은 노선의 목적이므로 자르지 않는다.
                if n in ends or home_cover[:, n].any():
                    continue
                idx = np.array(catch[n], dtype=int)
                unique = float(people_all[idx[covered[idx] == 1]].sum())
                gap = plan.at[keep[k + 1], "위치"] - plan.at[keep[k - 1], "위치"]
                if plan.at[n, "인구"] <= LOW_POP and plan.at[n, "건물"] <= LOW_BLD:
                    why = "삭제 : 사람 없음"
                elif unique <= LOW_POP and gap <= max_gap:
                    why = "삭제 : 겹침"
                else:
                    continue
                key = (0 if why == "삭제 : 사람 없음" else 1, plan.at[n, "구분"] == "기존", unique, plan.at[n, "위치"])
                if best is None or key < best[0]:
                    best = (key, n, why, unique)
            if best is None:
                break
            _, n, why, unique = best
            plan.at[n, "판단"], plan.at[n, "고유 인구"] = why, unique
            keep.remove(n)
            covered[catch[n]] -= 1
    return plan


def rebuild_gap(plan, path, homes, tree, people_all):
    """정류장 간격을 TARGET_GAP으로 넓혀 다시 구성한다. 방향별로 양 끝과 핵심 정류장을 고정하고, 그 사이는 간격에 맞춰 기존 정류장을 먼저 쓴다.

    핵심 : 군집 건물마다 그 방향에서 가장 가까운 정류장
    추가 삭제 후보(표시만 한다) : 핵심과 양 끝을 뺀 정류장 중 300 m 안 인구 WEAK_POP명 이하, 또는 빼도 300 m 안 정류장을 잃는 인구 LOW_POP명 이하
    """
    path = np.asarray(path)
    cum = np.r_[0, np.cumsum(np.hypot(*(path[1:] - path[:-1]).T))]
    ratio = plan.attrs["길이"] / cum[-1]
    rows = []
    for way, part in plan.groupby("방향", sort=False):
        part = part.sort_values("위치").reset_index(drop=True)
        pts = part[["x", "y"]].to_numpy()
        nearest = np.hypot(homes[:, None, 0] - pts[:, 0], homes[:, None, 1] - pts[:, 1]).argmin(axis=1)
        core = set(nearest.tolist())
        ends = {0, len(part) - 1}
        fixed = sorted(core | ends)
        keep = {i: ("핵심" if i in core else "양 끝") for i in fixed}
        added = []
        existing = part[part["구분"] == "기존"]
        for a, b in zip(fixed[:-1], fixed[1:]):
            start, stop = part.at[a, "위치"], part.at[b, "위치"]
            last = start
            while stop - last > TARGET_GAP:
                # 간격 안에 기존 정류장이 있으면 신규를 만들지 않고 가장 먼 기존 정류장을 쓴다. 없으면 남은 거리를 고르게 나눈 자리에 신규를 넣는다.
                pick = existing[(existing["위치"] >= last + MIN_GAP) & (existing["위치"] <= last + TARGET_GAP) & (existing["위치"] < stop)]
                if len(pick):
                    i = int(pick["위치"].idxmax())
                    keep[i] = "기존 유지"
                    last = part.at[i, "위치"]
                else:
                    target = last + (stop - last) / np.ceil((stop - last) / TARGET_GAP)
                    p = path[np.clip(np.searchsorted(cum, target), 0, len(path) - 1)]
                    added.append({"위치": float(target), "x": p[0], "y": p[1], "이름": "신규", "ID": "", "구분": "신규", "노선": 0, "마을": "", "방향": way, "역할": "간격 신규"})
                    last = target
        chosen = part.loc[sorted(keep)].copy()
        chosen["역할"] = [keep[i] for i in sorted(keep)]
        rows.append(chosen[["위치", "x", "y", "이름", "ID", "구분", "노선", "마을", "방향", "역할"]])
        if added:
            rows.append(pd.DataFrame(added))
    out = pd.concat(rows, ignore_index=True).sort_values("위치").reset_index(drop=True)
    out["km"] = out["위치"] * ratio / 1000
    catch = tree.query_ball_point(out[["x", "y"]].to_numpy(), REACH, workers=-1)
    out["인구"] = [people_all[i].sum() for i in catch]
    out["건물"] = [len(i) for i in catch]
    out["판단"] = "유지"
    free = ~out["역할"].isin(["핵심", "양 끝"])
    out.loc[free & (out["인구"] <= WEAK_POP), "판단"] = "추가 삭제 후보 : 인구 적음"
    for way, part in out.groupby("방향"):
        live = part.index[part["판단"] == "유지"].tolist()
        covered = np.zeros(len(people_all), dtype=int)
        for n in live:
            covered[catch[n]] += 1
        while True:
            best = None
            for n in live:
                if out.at[n, "역할"] in ("핵심", "양 끝"):
                    continue
                idx = np.array(catch[n], dtype=int)
                unique = float(people_all[idx[covered[idx] == 1]].sum())
                if unique <= LOW_POP:
                    key = (out.at[n, "구분"] == "기존", unique, out.at[n, "위치"])
                    if best is None or key < best[0]:
                        best = (key, n)
            if best is None:
                break
            n = best[1]
            out.at[n, "판단"] = "추가 삭제 후보 : 겹침"
            live.remove(n)
            covered[catch[n]] -= 1
    out.attrs.update(plan.attrs)
    return out


def gaps_of(plan):
    """방향별 정류장 간격의 중앙값과 최댓값(m)."""
    values = np.concatenate([np.diff(p["위치"].to_numpy()) for _, p in plan.groupby("방향")])
    return float(np.median(values)), float(values.max()) if len(values) else (0.0, 0.0)


def walk_after(stops_xy, homes, z_home, t0, z, tr, dem_crs):
    d = np.hypot(homes[:, None, 0] - stops_xy[:, 0], homes[:, None, 1] - stops_xy[:, 1])
    tn = np.minimum(t0, np.nanmin(rs.tobler_minutes(d, z_home[:, None] - ex.sample(stops_xy, z, tr, dem_crs)), axis=1))
    return float((d.min(axis=1) <= REACH).mean()), float(((t0 - tn) / t0).mean()), float(tn.mean())


def rescore(table, cands, plans, res, ctx):
    t = table.copy()
    cols = {k: [] for k in ["전체 정류장", "기존", "신규", "삭제", "유지 기존", "유지 신규", "약한 유지"]}
    for label in ("전", "후"):
        for k in ("인구", "수요", "포함", "감소", "보행"):
            cols[f"{k} {label}"] = []
    for n in t["번호"].astype(int):
        p = plans[n]
        kept = p[p["판단"] == "유지"]
        for label, part in (("전", p), ("후", kept)):
            mean = float(np.mean([ctx["people_home"][i].sum() for i in ctx["tree"].query_ball_point(part[["x", "y"]].to_numpy(), REACH, workers=-1)]))
            cols[f"인구 {label}"].append(mean)
            cols[f"수요 {label}"].append(float(base.pct(mean, ctx["ref"])))
            cover, relief, after = walk_after(part[["x", "y"]].to_numpy(), res["homes"], ctx["z_home"], res["t_before"], ctx["z"], ctx["tr"], ctx["dem_crs"])
            cols[f"포함 {label}"].append(cover)
            cols[f"감소 {label}"].append(relief)
            cols[f"보행 {label}"].append(after)
        cols["약한 유지"].append(int((kept["인구"] <= WEAK_POP).sum()))
        cols["전체 정류장"].append(len(p))
        cols["기존"].append(int((p["구분"] == "기존").sum()))
        cols["신규"].append(int((p["구분"] == "신규").sum()))
        cols["삭제"].append(int((p["판단"] != "유지").sum()))
        cols["유지 기존"].append(int((kept["구분"] == "기존").sum()))
        cols["유지 신규"].append(int((kept["구분"] == "신규").sum()))
    for k, v in cols.items():
        t[k] = v
    t["E 전"] = (t["포함 전"] + t["수요 전"] + t["감소 전"]) / 3
    t["S 전"] = 100 * np.c_[t["E 전"], t["C"], 1 - t["K"]] @ rs.WEIGHTS
    t["E 후"] = (t["포함 후"] + t["수요 후"] + t["감소 후"]) / 3
    t["S 후"] = 100 * np.c_[t["E 후"], t["C"], 1 - t["K"]] @ rs.WEIGHTS
    w = np.random.default_rng(42).dirichlet([1, 1, 1], rs.N_DRAW)
    t["유지율 후"] = np.bincount((w @ np.c_[t["E 후"], t["C"], 1 - t["K"]].T).argmax(axis=1), minlength=len(t)) / rs.N_DRAW
    return t.sort_values("S 후", ascending=False)


def run(res=None, keys=("본 순위", "회차 가정"), circular=False):
    res = res or pickle.load(open(rs.RESULT, "rb"))
    gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
    seoul = gu.union_all()
    oa = base.read_routes(seoul)
    regular = oa[oa["유형"].isin(["시내", "마을", "심야"])]
    stops = regular.groupby("NODE_ID").agg(NODE_NM=("NODE_NM", "first"), x=("x", "first"), y=("y", "first"), 노선=("ROUTE_ID", "nunique"),
                                           마을=("ROUTE_NM", lambda v: " ".join(sorted({n for n in v if base.route_type(n) == "마을"})))).reset_index()
    xy, tree, people_home, people_all = read_people(gu)
    print(f"[인구] 주거 건물 배분 {people_home.sum():,.0f}명, 주거 + 용도 결측 배분 {people_all.sum():,.0f}명")
    z, _, tr, dem_crs = ex.read_dem()
    s = oa[(oa["유형"] == "마을") & oa["서울"]]
    uniq = s.drop_duplicates("NODE_ID")[["NODE_ID", "x", "y"]].copy()
    uniq["인구"] = [people_home[i].sum() for i in tree.query_ball_point(uniq[["x", "y"]].to_numpy(), REACH, workers=-1)]
    ref = s[["ROUTE_ID", "NODE_ID"]].merge(uniq[["NODE_ID", "인구"]], on="NODE_ID").groupby("ROUTE_ID")["인구"].mean().to_numpy()
    spacing, max_gap = res["spacing"], float(np.percentile(res["route_attrs"]["간격"], 90))
    print(f"정류장 간격 중앙값 {spacing:.0f} m, 90% 값 {max_gap:.0f} m")
    ctx = dict(people_home=people_home, tree=tree, ref=ref, z=z, tr=tr, dem_crs=dem_crs, z_home=ex.sample(res["homes"], z, tr, dem_crs))
    out = {"spacing": spacing, "max_gap": max_gap, "low_pop": LOW_POP, "low_bld": LOW_BLD}
    sources = {"본 순위": (res["ok"], res["cands"]), "회차 가정": (res["turn_ok"], res["turn"])}
    for key in keys:
        table, cands = sources[key]
        plans, wide = {}, {}
        for n in table["번호"].astype(int):
            c = cands[n]
            hub = c["허브이름"].split(" ↔ ")[0].split(".")[0]
            full = build_plan(c["경로"], spacing, max_gap, stops, hub, c["길이"], circular)
            plans[n] = judge_plan(full, res["homes"], max_gap, tree, None, people_all)
            wide[n] = rebuild_gap(full, c["경로"], res["homes"], tree, people_all)
        scored = rescore(table, cands, plans, res, ctx)
        wide_scored = rescore(table, cands, wide, res, ctx)
        wide_rate = wide_scored.groupby("허브키")["유지율 후"].sum().sort_values(ascending=False)
        wide_names = wide_scored.drop_duplicates("허브키").set_index("허브키")["허브이름"]
        rate = (scored.groupby("허브키")["유지율 후"].sum().sort_values(ascending=False))
        names = scored.drop_duplicates("허브키").set_index("허브키")["허브이름"]
        out[key] = dict(plans=plans, scored=scored, rate=rate.set_axis(names[rate.index].to_numpy()),
                        wide=wide, wide_scored=wide_scored, wide_rate=wide_rate.set_axis(wide_names[wide_rate.index].to_numpy()))
        print(f"\n=== {key} : 간격 {TARGET_GAP} m 재구성 ===")
        print("허브 묶음별 1위 유지율(추가 후보 제외) % :", {k: f"{v * 100:.1f}" for k, v in out[key]["wide_rate"][out[key]["wide_rate"] > 0].items()})
        for rank, (_, r) in enumerate(wide_scored.head(3).iterrows(), 1):
            p = wide[int(r["번호"])]
            med, mx = gaps_of(p)
            print(f"{rank}. {r['이름']} {r['길이']:,.0f} m | 정류장 {r['전체 정류장']}개(기존 {r['기존']}, 신규 {r['신규']}, 핵심 {int((p['역할'] == '핵심').sum())}) → 추가 후보 {r['삭제']}개 → {r['유지 기존'] + r['유지 신규']}개 | 간격 중앙값 {med:.0f} m, 최대 {mx:.0f} m | "
                  f"S {r['S 전']:.1f} → {r['S 후']:.1f} | 평균 인구 {r['인구 전']:,.0f} → {r['인구 후']:,.0f}명, 수요 {r['수요 전'] * 100:.1f}% → {r['수요 후'] * 100:.1f}% | 포함 {r['포함 전']:.2f} → {r['포함 후']:.2f}, 보행 {r['보행 전']:.2f} → {r['보행 후']:.2f}분")
        first_wide = wide[int(table.iloc[0]["번호"])]
        print(f"--- {key} 본래 1위 재구성 정류장 차례 ---")
        for i, (_, r) in enumerate(first_wide.iterrows(), 1):
            print(f"{i:3d} {r['방향']} {r['km']:6.2f}km {r['구분']} {r['이름']} | {r['역할']} | 인구 {r['인구']:,.0f}, 건물 {r['건물']} | {r['판단']}")
        print(f"\n=== {key} : 정류장 구성과 정리 후 점수 ===")
        print("허브 묶음별 1위 유지율(정리 후) % :", {k: f"{v * 100:.1f}" for k, v in out[key]["rate"][out[key]["rate"] > 0].items()})
        for rank, (_, r) in enumerate(scored.head(5).iterrows(), 1):
            print(f"{rank}. {r['이름']} {r['길이']:,.0f} m | 정류장 {r['전체 정류장']}개(기존 {r['기존']}, 신규 {r['신규']}) → 삭제 {r['삭제']}개 → {r['유지 기존'] + r['유지 신규']}개(기존 {r['유지 기존']}, 신규 {r['유지 신규']}), 인구 {WEAK_POP}명 이하 유지 {r['약한 유지']}개 | "
                  f"S 기계 배치 {r['S']:.1f} → 정리 전 {r['S 전']:.1f} → 정리 후 {r['S 후']:.1f} | 평균 인구 {r['인구 전']:,.0f} → {r['인구 후']:,.0f}명, 수요 {r['수요 전'] * 100:.1f}% → {r['수요 후'] * 100:.1f}% | 포함 {r['포함 전']:.2f} → {r['포함 후']:.2f}, 보행 {r['보행 전']:.2f} → {r['보행 후']:.2f}분")
        top = plans[int(scored.iloc[0]["번호"])]
        first = plans[int(table.iloc[0]["번호"])]
        for label, p in (("본래 1위", first),) + ((("정리 후 1위", top),) if top is not first else ()):
            print(f"\n--- {key} {label} 정류장 차례 (회차 {p.attrs['회차']:,.0f} m, 전체 {p.attrs['길이']:,.0f} m, 허브 지점에서 가장 가까운 기존 정류장 {p.attrs['허브_기존정류장']:.0f} m) ---")
            for i, (_, r) in enumerate(p.iterrows(), 1):
                print(f"{i:3d} {r['방향']} {r['km']:6.2f}km {r['구분']} {r['이름']} | 시내·마을 노선 {r['노선']}개 {r['마을']} | 인구 {r['인구']:,.0f}, 건물 {r['건물']} | {r['판단']}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args()
    out = run()
    if args.save:
        with open(STOPS_RESULT, "wb") as f:
            pickle.dump(out, f)
        print("\n[저장]", STOPS_RESULT)


if __name__ == "__main__":
    main()
