"""군집 27 노선 설계의 보고서 그림을 그린다. cluster27_route_search.py의 결과만 쓰고 새로 계산하지 않는다.

제목과 범례의 허브 이름, 수치는 결과에서 만든다. 입력이 바뀌어 순위가 달라져도 틀린 라벨이 붙지 않게 하기 위해서다.
사용 : cluster27_figs.py <그림 폴더>
입력 : p2/tools/_work/cluster27_route.pkl (cluster27_route_search.py --save로 만든다)
"""
import pickle
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
RESULT = HERE.parents[2] / "tools" / "_work" / "cluster27_route.pkl"

plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a8984", "xtick.color": "#52514e", "ytick.color": "#52514e",
                     "axes.labelcolor": "#52514e", "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"     # 범주색 1–3번(세 색은 모든 쌍에서 검증된 팔레트 순서)
INK, MUTED, GRID, ROAD = "#0b0b0b", "#52514e", "#e6e5e0", "#c9c8c2"
THRESHOLD = 70
TARGET_ROAD = "북악산로"


def load():
    with open(RESULT, "rb") as f:
        return pickle.load(f)


def _save(fig, folder, name):
    if folder is not None:
        fig.savefig(Path(folder) / name, dpi=170, bbox_inches="tight")


def _short(name):
    return " ↔ ".join(n.split(".")[0].replace("서울역버스환승센터", "서울역").replace("역사거리", "역") for n in name.split(" ↔ "))


def _hub_colors(res):
    """색은 순위가 아니라 허브를 따른다. 본 순위 1위 허브 = 파랑, 다음 허브 = 주황."""
    names = list(dict.fromkeys(res["ok"]["허브이름"]))
    return {name: color for name, color in zip(names, (BLUE, ORANGE))}


def _main_candidates(res):
    """본 순위 1위와, 1위와 다른 허브의 가장 높은 후보."""
    ok = res["ok"]
    first = ok.iloc[0]
    other = ok[ok["허브이름"] != first["허브이름"]]
    return first, (other.iloc[0] if len(other) else None)


def _turn_candidates(res):
    ok = res["turn_ok"]
    if not len(ok):
        return None, None
    first = ok.iloc[0]
    other = ok[ok["허브이름"] != first["허브이름"]]
    return first, (other.iloc[0] if len(other) else None)


def fig_baseline(res, folder=None):
    """2022 마을버스 노선 길이와 정류장 간격의 분포."""
    r = res["route"]
    gaps = res["route_attrs"]["간격"]
    first, _ = _main_candidates(res)
    turn, _ = _turn_candidates(res)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    ax = axes[0]
    ax.hist(r["전체"] / 1000, bins=np.arange(0, np.ceil(r["전체"].max() / 1000) + 1, 1), color=BLUE, edgecolor="#fcfcfb", linewidth=1.5)
    lines = [(np.median(r["전체"]) / 1000, "중앙값", MUTED, "--"), (res["limit"] / 1000, "90% 값 = 길이 한도", MUTED, ":"), (first["길이"] / 1000, "1위 후보", INK, "-")]
    if turn is not None:
        lines.append((turn["길이"] / 1000, "군집 앞 회차 가정 1위", INK, "-."))
    for val, label, color, style in lines:
        ax.axvline(val, color=color, linewidth=1.4, linestyle=style, label=f"{label} {val:.1f} km")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    ax.set_title("노선 전체 길이(왕복)", loc="left")
    ax.set_xlabel("km")
    ax.set_ylabel("노선 수")
    ax = axes[1]
    ax.hist(gaps[gaps <= 1000], bins=np.arange(0, 1001, 50), color=BLUE, edgecolor="#fcfcfb", linewidth=1.5)
    med = float(np.median(gaps))
    ax.axvline(med, color=MUTED, linewidth=1.2, linestyle="--")
    ax.text(med + 15, ax.get_ylim()[1] * .97, f"중앙값 {med:.0f} m = 새 정류장 간격", va="top", color=INK, fontsize=9)
    ax.set_title("정류장 간격", loc="left")
    ax.set_xlabel("m (1,000 m 이하만 표시)")
    ax.set_ylabel("정류장 구간 수")
    for a in axes:
        a.grid(axis="y", color=GRID, linewidth=.7)
        a.set_axisbelow(True)
    fig.suptitle(f"2022년 서울 마을버스 {len(r)}개 노선의 기준값", x=.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, .95))
    _save(fig, folder, "fig1_baseline.png")
    return fig


def fig_hubs(res, folder=None):
    """허브 점수 상위 15곳."""
    p = res["passed"].head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    left = np.zeros(len(p))
    for name, color in (("환승", BLUE), ("크기", ORANGE), ("가까움", AQUA)):
        val = p[name].to_numpy() / 3
        ax.barh(range(len(p)), val, left=left, color=color, edgecolor="#fcfcfb", linewidth=2, height=.68, label=f"{name} ÷ 3")
        left += val
    for i, (h, d) in enumerate(zip(p["H"], p["도로 거리"])):
        ax.text(h + .008, i, f"{h:.3f}  |  도로 {d / 1000:.1f} km", va="center", fontsize=9, color=INK)
    ax.set_yticks(range(len(p)), [f"{_short(n)} ({g})" for n, g in zip(p["이름"], p["구"])], color=INK)
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("허브 점수 H")
    ax.grid(axis="x", color=GRID, linewidth=.7)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), frameon=False, ncols=3, fontsize=9)
    ax.set_title("허브 점수 상위 15곳과 항목별 구성", loc="left")
    fig.tight_layout()
    _save(fig, folder, "fig2_hubs.png")
    return fig


def _base_map(ax, res, frame):
    x0, y0, x1, y1 = frame
    roads = res["roads"].cx[x0:x1, y0:y1]
    roads.plot(ax=ax, color=ROAD, linewidth=roads["LANES"].astype(float).clip(1, 4) * .4, zorder=1)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    bar = 1000 if (x1 - x0) > 3000 else 200
    ax.plot([x0 + (x1 - x0) * .04, x0 + (x1 - x0) * .04 + bar], [y0 + (y1 - y0) * .04] * 2, color=INK, linewidth=2, zorder=8)
    ax.text(x0 + (x1 - x0) * .04 + bar / 2, y0 + (y1 - y0) * .055, f"{bar:,} m", ha="center", fontsize=8.5, color=INK, zorder=8)


def _homes(ax, res, size=46):
    n = len(res["homes"])
    label = {9: "군집 27", 70: "군집 28", 79: "군집 27·28"}[n]
    ax.scatter(*res["homes"].T, s=size, color=INK, edgecolor="#fcfcfb", linewidth=1, zorder=7, label=f"{label} 건물 {n}개")


def _hub_mark(ax, res, cand, color, dx=120, dy=0, ha="left"):
    for h in cand["허브"]:
        r = res["passed"].loc[h]
        ax.scatter(r["x"], r["y"], s=150, marker="*", color=color, edgecolor=INK, linewidth=.8, zorder=9)
        ax.text(r["x"] + dx, r["y"] + dy, _short(r["이름"]), ha=ha, va="center", fontsize=10, fontweight="bold", color=INK, zorder=9,
                bbox=dict(facecolor="#fcfcfb", edgecolor="none", alpha=.8, pad=1.5))


def _hub_marks(ax, res, marks):
    """허브 이름이 경로를 가리지 않게 서쪽 허브는 왼쪽, 동쪽 허브는 오른쪽에 쓴다. marks = [(후보, 색), ...]"""
    west = min(res["passed"].at[c["허브"][0], "x"] for c, _ in marks)
    for cand, color in marks:
        left = len(marks) > 1 and res["passed"].at[cand["허브"][0], "x"] == west
        _hub_mark(ax, res, cand, color, dx=-130 if left else 130, ha="right" if left else "left")


def _legend_below(ax, ncols):
    """지도 밖 아래에 범례를 두고 1위를 맨 앞에 쓴다."""
    handles, labels = ax.get_legend_handles_labels()
    order = sorted(range(len(labels)), key=lambda i: not labels[i].startswith("1위"))
    ax.legend([handles[i] for i in order], [labels[i] for i in order], loc="upper center", bbox_to_anchor=(.5, 0), frameon=False, ncols=ncols, fontsize=9.5)


def _frame(paths, pad):
    pts = np.vstack(paths)
    lo, hi = pts.min(axis=0) - pad, pts.max(axis=0) + pad
    return (lo[0], lo[1], hi[0], hi[1])


def _turn_point(path, res, cand):
    """경로가 되돌아가는 점 가운데 허브에서 가장 먼 점. 경로 점 번호의 가운데와 같다는 보장이 없어 직접 찾는다."""
    a, b = path[1:-1] - path[:-2], path[2:] - path[1:-1]
    cos = (a * b).sum(axis=1) / np.maximum(np.hypot(*a.T) * np.hypot(*b.T), 1e-6)
    turns = np.flatnonzero(cos < -.9) + 1
    if not len(turns):
        return None
    hub = res["passed"].loc[cand["허브"][0], ["x", "y"]].to_numpy(float)
    return path[turns[np.argmax(np.hypot(*(path[turns] - hub).T))]]


def _label(rank, r):
    return f"{rank} {_short(r['허브이름'])} {r['길이'] / 1000:.1f} km, 점수 {r['S']:.1f}"


def fig_routes(res, folder=None):
    """본 순위 1위와, 1위와 다른 허브의 가장 높은 후보."""
    colors = _hub_colors(res)
    first_row, other_row = _main_candidates(res)
    first = res["cands"][int(first_row["번호"])]
    other = res["cands"][int(other_row["번호"])] if other_row is not None else None
    fig, ax = plt.subplots(figsize=(10, 9))
    _base_map(ax, res, _frame([first["경로"]] + ([other["경로"]] if other else []), 350))
    if other:
        rank = int((res["ok"]["S"] > other_row["S"]).sum()) + 1
        ax.plot(*other["경로"].T, color=colors[other_row["허브이름"]], linewidth=2.6, zorder=4, label=_label(f"{rank}위", other_row))
    ax.plot(*first["경로"].T, color=colors[first_row["허브이름"]], linewidth=2.0, zorder=5, label=_label("1위", first_row))
    _homes(ax, res)
    _hub_marks(ax, res, [(first, colors[first_row["허브이름"]])] + ([(other, colors[other_row["허브이름"]])] if other else []))
    far = _turn_point(first["경로"], res, first)
    if far is not None:
        ax.scatter(*far, s=70, marker="X", color=INK, zorder=8, label="1위 노선의 회차 노드")
    _legend_below(ax, 2)
    road = sum(m for n, m in first.get("도로순서", []) if n == TARGET_ROAD)
    title = f"{TARGET_ROAD}를 왕복 {road / 1000:.1f} km 달려 되돌아오는 구조라 노선이 길어진다\n(회차 노드에서 실제로 돌 수 있는지는 미확인)" if road else "본 순위 상위 노선"
    ax.set_title(title, loc="left")
    fig.tight_layout()
    _save(fig, folder, "fig3_routes.png")
    return fig


def fig_cluster(res, folder=None):
    """군집 27 앞 구간 확대."""
    first_row, _ = _main_candidates(res)
    first = res["cands"][int(first_row["번호"])]
    center = res["center"]
    frame = (center[0] - 750, center[1] - 600, center[0] + 750, center[1] + 600)
    fig, ax = plt.subplots(figsize=(9.5, 7.6))
    _base_map(ax, res, frame)
    x0, y0, x1, y1 = frame
    stops = first["정류장"]
    inside = (stops[:, 0] > x0) & (stops[:, 0] < x1) & (stops[:, 1] > y0) & (stops[:, 1] < y1)
    for s in stops[inside]:
        ax.add_patch(plt.Circle(s, 300, facecolor=BLUE, alpha=.035, edgecolor="none", zorder=2))
    ax.plot(*first["경로"].T, color=BLUE, linewidth=2, zorder=4, label="1위 후보 경로")
    ax.scatter(*stops[inside].T, s=48, color=BLUE, edgecolor="#fcfcfb", linewidth=1.2, zorder=6, label=f"새 정류장 (간격 {res['spacing']:.0f} m, 옅은 원 = 300 m)")
    ex = res["stops"]
    ex = ex[ex["x"].between(x0, x1) & ex["y"].between(y0, y1)]
    ax.scatter(ex["x"], ex["y"], s=40, marker="s", color=ORANGE, edgecolor=INK, linewidth=.6, zorder=6, label=f"2022년 기존 정류장 {len(ex)}개")
    _homes(ax, res, 60)
    ax.legend(loc="upper right", frameon=True, facecolor="#fcfcfb", edgecolor="none", fontsize=9.5)
    n = len(res["homes"])
    ax.set_title(f"군집 27 주변 : 건물 {round(first_row['포함'] * n)}개 / {n}개가 새 정류장 300 m 안에 든다", loc="left")
    fig.tight_layout()
    _save(fig, folder, "fig4_cluster.png")
    return fig


def fig_score(res, folder=None):
    """노선 점수 상위 후보의 구성."""
    ok = res["ok"].head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    left = np.zeros(len(ok))
    for key, val, color in (("효과 E", ok["E"], BLUE), ("연결 C", ok["C"], ORANGE), ("비용 여유 (1 - K)", 1 - ok["K"], AQUA)):
        v = val.to_numpy() * 100 / 3
        ax.barh(range(len(ok)), v, left=left, color=color, edgecolor="#fcfcfb", linewidth=2, height=.68, label=f"{key} ÷ 3")
        left += v
    for i, (s, l, o) in enumerate(zip(ok["S"], ok["길이"], ok["중복"])):
        ax.text(s + .7, i, f"{s:.1f}  |  {l / 1000:.1f} km, 중복 {o * 100:.0f}%", va="center", fontsize=9, color=INK)
    ax.set_yticks(range(len(ok)), [f"{len(ok) - i}위 {_short(n)}" for i, n in enumerate(ok["허브이름"])], color=INK)
    ax.set_xlim(0, 82)
    ax.set_xlabel("노선 점수 S")
    ax.grid(axis="x", color=GRID, linewidth=.7)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), frameon=False, ncols=3, fontsize=9)
    ax.set_title("노선 점수 상위 후보의 구성", loc="left")
    fig.tight_layout()
    _save(fig, folder, "fig5_score.png")
    return fig


def fig_turn(res, folder=None):
    """군집 앞에서 돌 수 있다고 가정한 후보. 후보가 없으면 그리지 않는다."""
    first_row, other_row = _turn_candidates(res)
    if first_row is None:
        return None
    colors = _hub_colors(res)
    first = res["turn"][int(first_row["번호"])]
    other = res["turn"][int(other_row["번호"])] if other_row is not None else None
    color_of = lambda name: colors.get(name, AQUA)
    fig, ax = plt.subplots(figsize=(10, 8))
    _base_map(ax, res, _frame([first["경로"]] + ([other["경로"]] if other else []), 350))
    if other:
        ax.plot(*other["경로"].T, color=color_of(other_row["허브이름"]), linewidth=2.0, zorder=5, label=_label("2위", other_row))
    ax.plot(*first["경로"].T, color=color_of(first_row["허브이름"]), linewidth=2.6, zorder=4, label=_label("1위", first_row))
    _homes(ax, res)
    _hub_marks(ax, res, [(first, color_of(first_row["허브이름"]))] + ([(other, color_of(other_row["허브이름"]))] if other else []))
    _legend_below(ax, 3)
    main_first, _ = _main_candidates(res)
    changed = first_row["허브이름"] != main_first["허브이름"]
    verdict = f"{_short(first_row['허브이름'])}이 1위로 바뀐다" if changed else f"{_short(first_row['허브이름'])}이 그대로 1위다"
    ax.set_title(f"군집 앞에서 돌 수 있다면 : {verdict}\n(가정, 본 순위 아님)", loc="left")
    fig.tight_layout()
    _save(fig, folder, "fig6_turn.png")
    return fig


def fig_stability(res, folder=None):
    """허브 묶음별 1위 유지율 : 본 순위와 군집 앞 회차 가정."""
    colors = _hub_colors(res)
    panels = [(res["by_hub"], "본 순위 (표준노드링크 노드에서 회차)")]
    if len(res["turn_rate"]):
        panels.append((res["turn_rate"], "군집 앞 회차 가정 (본 순위 아님)"))
    fig, axes = plt.subplots(1, len(panels), figsize=(5 * len(panels), 3.2), sharex=True, squeeze=False)
    for ax, (rate, title) in zip(axes[0], panels):
        r = (rate[rate > 0] * 100).head(4).iloc[::-1]
        ax.barh(range(len(r)), r.to_numpy(), color=[colors.get(n, MUTED) for n in r.index], edgecolor="#fcfcfb", linewidth=2, height=.62)
        for i, v in enumerate(r):
            ax.text(v + 1.5, i, f"{v:.1f}%", va="center", fontsize=9.5, color=INK)
        ax.set_yticks(range(len(r)), [_short(n) for n in r.index], color=INK)
        ax.axvline(THRESHOLD, color=MUTED, linestyle="--", linewidth=1.1)
        ax.text(THRESHOLD - 1.5, 0, "판단선 70%", ha="right", va="center", fontsize=8.5, color=MUTED)
        ax.set_xlim(0, 112)
        ax.set_xlabel("1위 유지율 (%)")
        ax.set_title(title, loc="left")
    fig.suptitle("가중치를 10,000번 바꿨을 때 허브 묶음별 1위 유지율", x=.01, ha="left", fontweight="bold", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .93))
    _save(fig, folder, "fig7_stability.png")
    return fig


RED = "#e34948"
STOP_FILES = {"본 순위": "1", "회차 가정": "2"}


def _plan_of(res, st, key, plans="plans", rank=0):
    """본 순위 또는 회차 가정의 후보 경로와 정류장 표. plans = "plans"(전체 구성) 또는 "wide"(500 m 재구성)."""
    table, cands = (res["ok"], res["cands"]) if key == "본 순위" else (res["turn_ok"], res["turn"])
    row = table.iloc[rank]
    n = int(row["번호"])
    return row, cands[n], st[key][plans][n]


def _stop_marks(ax, xs, ys, plan, size=34):
    """기존 = 네모, 신규 = 동그라미. 삭제 후보는 같은 모양의 빨간 테두리다."""
    core = plan["역할"].eq("핵심").to_numpy() if "역할" in plan else np.zeros(len(plan), bool)
    for kind, marker, color in (("기존", "s", ORANGE), ("신규", "o", BLUE)):
        keep = (plan["구분"] == kind).to_numpy() & (plan["판단"] == "유지").to_numpy()
        drop = (plan["구분"] == kind).to_numpy() & (plan["판단"] != "유지").to_numpy()
        ax.scatter(xs[keep & ~core], ys[keep & ~core], s=size, marker=marker, color=color, edgecolor=INK, linewidth=.5, zorder=8, label=f"{kind} 정류장 {int((keep & ~core).sum())}곳")
        if (keep & core).any():
            ax.scatter(xs[keep & core], ys[keep & core], s=size * 1.7, marker=marker, color=color, edgecolor=INK, linewidth=1.8, zorder=9, label=f"핵심 {kind} {int((keep & core).sum())}곳")
        if drop.any():
            ax.scatter(xs[drop], ys[drop], s=size, marker=marker, facecolor="#fcfcfb", edgecolor=RED, linewidth=1.4, zorder=8, label=f"삭제 후보({kind}) {int(drop.sum())}곳")


def fig_stop_map(res, st, key, folder=None, plans="plans", name=None, rank=0):
    """노선이 지나는 모든 정류장의 지도. 번호는 보고서의 정류장 표와 같다."""
    row, cand, plan = _plan_of(res, st, key, plans, rank)
    path = cand["경로"]
    cum = np.r_[0, np.cumsum(np.hypot(*(path[1:] - path[:-1]).T))]
    # 왕복 정류장이 겹치지 않게 진행 방향 오른쪽으로 조금 밀어 그린다.
    at = np.clip(np.searchsorted(cum, plan["위치"].to_numpy()), 1, len(path) - 1)
    d = path[at] - path[at - 1]
    unit = d / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    right = np.c_[unit[:, 1], -unit[:, 0]]
    pts = plan[["x", "y"]].to_numpy()
    marks, labels = path[at] + right * 26, path[at] + right * 60
    fig, ax = plt.subplots(figsize=(11, 13.5))
    _base_map(ax, res, _frame([path], 420))
    ax.plot(*path.T, color="#7f7e79", linewidth=1.3, zorder=4, label="노선 경로")
    _homes(ax, res, 40)
    _stop_marks(ax, marks[:, 0], marks[:, 1], plan)
    for i, ((x, y), r) in enumerate(zip(labels, plan.itertuples()), 1):
        ax.text(x, y, str(i), ha="center", va="center", fontsize=6.5, color=RED if r.판단 != "유지" else INK, zorder=9)
    # 이름은 정류장, 번호, 이미 놓은 이름에서 가장 먼 자리에 놓아 서로 가리지 않게 한다.
    taken = np.vstack([marks, labels, path[::4]])
    for i, r in enumerate(plan.itertuples()):
        if r.구분 == "기존":
            stop_name = r.이름.split(".")[0]
            half = len(stop_name) * 11.0   # 글자 폭의 절반(지도 m), 이름 양 끝도 겹침을 본다
            options = [marks[i] + np.array([sx * (half + 45), sy]) for sx in (1, -1) for sy in (0, 45, -45, 90, -90, 140, -140)]
            ends = lambda c: np.array([c + [-half, 0], c, c + [half, 0]])
            clear = lambda c: np.hypot(ends(c)[:, None, 0] - taken[:, 0], ends(c)[:, None, 1] - taken[:, 1]).min()
            spot = max(options, key=clear)
            ax.plot([marks[i, 0], spot[0]], [marks[i, 1], spot[1]], color="#b9b8b2", linewidth=.6, zorder=6)
            ax.text(*spot, stop_name, ha="center", va="center", fontsize=7.5, fontweight="bold", color=INK, zorder=9, bbox=dict(facecolor="#fcfcfb", edgecolor="none", alpha=.85, pad=.6))
            taken = np.vstack([taken, ends(spot)])
    for h in cand["허브"]:
        p = res["passed"].loc[h]
        # 허브 별은 정류장과 번호 아래에 둔다.
        ax.scatter(p["x"], p["y"], s=240, marker="*", color=AQUA, edgecolor=INK, linewidth=.6, alpha=.75, zorder=5, label=f"허브 {_short(p['이름'])}")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 0), frameon=False, ncols=4, fontsize=9.5)
    keep = int((plan["판단"] == "유지").sum())
    head = f"{'원형 후보' if (plan['방향'] == '순환').all() else key} {rank + 1}위 {_short(row['허브이름'])} 노선 {row['길이'] / 1000:.1f} km"
    tail = "간격 500 m 재구성" if plans == "wide" else "모든 정류장"
    ax.set_title(f"{head} {tail} : {len(plan)}곳, 삭제 후보를 빼면 {keep}곳\n(번호는 정류장 표와 같다. 신규 위치는 계산으로 놓은 값이다)", loc="left")
    fig.tight_layout()
    _save(fig, folder, name or f"fig{7 + int(STOP_FILES[key])}_stops_map.png")
    return fig


def fig_stop_strip(res, st, key, folder=None, plans="plans", name=None, rank=0):
    """허브에서 떨어진 거리로 펼친 정류장 띠. 구간별로 정류장과 주변 인구를 함께 본다."""
    row, cand, plan = _plan_of(res, st, key, plans, rank)
    length = row["길이"] / 1000
    path = cand["경로"]
    cum = np.r_[0, np.cumsum(np.hypot(*(path[1:] - path[:-1]).T))]
    near = np.hypot(path[:, None, 0] - res["homes"][:, 0], path[:, None, 1] - res["homes"][:, 1]).min(axis=1) <= 300
    ways = [w for w in ("가는 길", "오는 길", "순환") if (plan["방향"] == w).any()]
    fig, axes = plt.subplots(len(ways), 1, figsize=(12, 3.1 * len(ways) + .4), sharex=True, gridspec_kw={"hspace": .32}, squeeze=False)
    axes = axes[:, 0]
    for ax, way in zip(axes, ways):
        idx = np.flatnonzero((plan["방향"] == way).to_numpy())
        part = plan.iloc[idx]
        x = length - part["km"].to_numpy() if way == "오는 길" else part["km"].to_numpy()
        turn_km = plan.attrs["회차"] / 1000
        mask = (cum / cum[-1] * length > turn_km) if way == "오는 길" else (cum / cum[-1] * length <= turn_km)
        at = cum[mask & near] / cum[-1] * length
        if len(at):
            # 군집 구간이 끊겨 있으면 구간마다 칠한다(원형 노선은 두 군집이 떨어져 있다).
            pieces = np.split(at, np.flatnonzero(np.diff(at) > .3) + 1)
            for j, piece in enumerate(pieces):
                span = (length - piece.max(), length - piece.min()) if way == "오는 길" else (piece.min(), piece.max())
                ax.axvspan(*span, color=AQUA, alpha=.14, zorder=0, label="군집 건물 300 m 안 구간" if j == 0 else None)
        ax.vlines(x, 0, part["인구"].to_numpy(), color="#b9b8b2", linewidth=2, zorder=1)
        _stop_marks(ax, x, part["인구"].to_numpy(), part, size=36)
        named = []
        for j, (xx, r) in enumerate(zip(x, part.itertuples())):
            ax.text(xx, r.인구 + 150, str(idx[j] + 1), ha="center", fontsize=6.5, color=RED if r.판단 != "유지" else MUTED)
            if r.구분 == "기존":
                # 가까운 정류장 이름이 겹치지 않게 높이를 올린다.
                lift = 420 + 620 * sum(abs(xx - other) < length * .03 for other in named)
                named.append(xx)
                ax.text(xx, r.인구 + lift, r.이름.split(".")[0], ha="left", va="bottom", rotation=35, fontsize=7.5, color=INK)
        ax.set_ylim(0, max(4800, plan["인구"].max() + 1500))
        ax.set_ylabel("정류장 300 m 안 인구(명)")
        ax.set_title(way + {"가는 길": " (허브 → 회차)", "오는 길": " (회차 → 허브, 거리는 허브 기준)", "순환": " (허브 출발, 한 방향으로 돌아 허브 도착)"}[way], loc="left", fontsize=10.5)
        ax.grid(axis="y", color=GRID, linewidth=.7)
        ax.set_axisbelow(True)
    axes[-1].set_xlabel("허브에서 떨어진 거리(km)")
    # 정류장 수는 방향별 값이라 범례에서는 종류만 보여 준다.
    pairs = {}
    for ax in axes:
        for h, n in zip(*ax.get_legend_handles_labels()):
            if "삭제" in n:
                pairs.setdefault(n.split(" ")[1], h)
            elif n.startswith("핵심"):
                pairs.setdefault(" ".join(n.split(" ")[:2]), h)
            else:
                pairs.setdefault(n.split(" 정류장")[0].split(" ")[0], h)
    label_of = {"기존": "기존 정류장", "신규": "신규 정류장", "후보(기존)": "삭제 후보(기존)", "후보(신규)": "삭제 후보(신규)", "군집": "군집 건물 300 m 안 구간"}
    fig.legend(list(pairs.values()), [label_of.get(k, k) for k in pairs], loc="lower center", ncols=6, frameon=False, fontsize=9.5)
    fig.suptitle(f"{'원형 후보' if (plan['방향'] == '순환').all() else key} {rank + 1}위 {_short(row['허브이름'])} 노선의 정류장과 주변 인구" + (" (간격 500 m 재구성)" if plans == "wide" else ""), x=.06, ha="left", fontweight="bold", fontsize=12.5)
    fig.subplots_adjust(top=1 - .55 / fig.get_figheight(), bottom=.85 / fig.get_figheight(), left=.07, right=.98)
    _save(fig, folder, name or f"fig{9 + int(STOP_FILES[key])}_stops_strip.png")
    return fig


def fig_coverage(res, plan, title, folder=None, name="coverage.png"):
    """군집 건물 가운데 새 정류장 300 m 안에 드는 건물과 못 드는 건물."""
    homes = res["homes"]
    keep = plan[plan["판단"] == "유지"][["x", "y"]].to_numpy()
    covered = np.hypot(homes[:, None, 0] - keep[:, 0], homes[:, None, 1] - keep[:, 1]).min(axis=1) <= 300
    fig, ax = plt.subplots(figsize=(9.5, 8))
    _base_map(ax, res, _frame([homes], 450))
    x0, x1, y0, y1 = *ax.get_xlim(), *ax.get_ylim()
    near = keep[(keep[:, 0] > x0 - 300) & (keep[:, 0] < x1 + 300) & (keep[:, 1] > y0 - 300) & (keep[:, 1] < y1 + 300)]
    for s in near:
        ax.add_patch(plt.Circle(s, 300, facecolor=BLUE, alpha=.06, edgecolor="none", zorder=2))
    ax.scatter(*near.T, s=46, color=BLUE, edgecolor=INK, linewidth=.5, zorder=6, label="정류장(옅은 원 = 300 m)")
    ax.scatter(*homes[covered].T, s=30, color=INK, edgecolor="#fcfcfb", linewidth=.7, zorder=7, label=f"300 m 안 건물 {int(covered.sum())}개")
    ax.scatter(*homes[~covered].T, s=34, facecolor="#fcfcfb", edgecolor=RED, linewidth=1.4, zorder=7, label=f"300 m 밖 건물 {int((~covered).sum())}개")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 0), frameon=False, ncols=3, fontsize=9.5)
    ax.set_title(title, loc="left")
    fig.tight_layout()
    _save(fig, folder, name)
    return fig


def fig_loop(res, folder=None, name="loop.png"):
    """원형 노선 상위 후보와 진행 방향."""
    ok = res["ok"]
    colors = (BLUE, ORANGE)
    picks = [ok.iloc[0]] + [r for _, r in ok.iloc[1:].iterrows() if r["허브이름"] != ok.iloc[0]["허브이름"]][:1]
    cands = [res["cands"][int(r["번호"])] for r in picks]
    fig, ax = plt.subplots(figsize=(11, 10.5))
    _base_map(ax, res, _frame([c["경로"] for c in cands], 350))
    for k, (r, c) in reversed(list(enumerate(zip(picks, cands)))):
        path = c["경로"]
        ax.plot(*path.T, color=colors[k], linewidth=2.6 - k * .5 + (.6 if k else 0), zorder=4 + (1 - k), label=_label(f"{int((ok['S'] > r['S']).sum()) + 1}위", r))
        cum = np.r_[0, np.cumsum(np.hypot(*(path[1:] - path[:-1]).T))]
        for pos in np.arange(.08, 1, .14):
            i = int(np.searchsorted(cum, cum[-1] * pos))
            if i + 2 < len(path):
                ax.annotate("", xy=path[i + 2], xytext=path[i], arrowprops=dict(arrowstyle="-|>", color=colors[k], lw=1.6, mutation_scale=13), zorder=6)
        hub = res["passed"].loc[c["허브"][0]]
        ax.scatter(hub["x"], hub["y"], s=170, marker="*", color=colors[k], edgecolor=INK, linewidth=.8, zorder=9)
        ax.annotate(_short(hub["이름"]), (hub["x"], hub["y"]), xytext=(10, -14 if k == 0 else 9), textcoords="offset points", fontsize=10, fontweight="bold", color=INK, zorder=9, bbox=dict(facecolor="#fcfcfb", edgecolor="none", alpha=.85, pad=1))
    for no, marker, label_color in ((27, "o", INK), (28, "^", MUTED)):
        homes = res["homes_of"][no]
        ax.scatter(*homes.T, s=26, marker=marker, color=label_color, edgecolor="#fcfcfb", linewidth=.5, zorder=7, label=f"군집 {no} 건물 {len(homes)}개")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 0), frameon=False, ncols=4, fontsize=9.5)
    ax.set_title("군집 27·28을 한 방향으로 도는 원형 노선 (화살표 = 진행 방향)", loc="left")
    fig.tight_layout()
    _save(fig, folder, name)
    return fig


ALL = [fig_baseline, fig_hubs, fig_routes, fig_cluster, fig_score, fig_turn, fig_stability]


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    res = load()
    for f in ALL:
        f(res, folder)
        plt.close("all")
    stops_file = RESULT.with_name("cluster27_stops.pkl")
    if stops_file.exists():
        with open(stops_file, "rb") as fh:
            st = pickle.load(fh)
        for key in STOP_FILES:
            fig_stop_map(res, st, key, folder)
            fig_stop_strip(res, st, key, folder)
            plt.close("all")
    print("그림 저장 :", folder)


if __name__ == "__main__":
    main()
