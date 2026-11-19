"""기준 0.8 묶음의 평면 지도(MDS, 보고서 v4 그림 3과 같은 좌표)와 정답별 순위 지도를 그린다.

사용 : <p2 파이썬> p3\\tools\\threshold08_figs.py   (threshold08_summary.py 다음, 약 1분)
입력 : p3\\tools\\_work\\group_seed\\step1.pkl, g08_summary.pkl
출력 : p3\\tools\\_work\\threshold08_figs\\08_평면지도_기준08.png, 09_순위지도_기준08.png (git 무시, 보고서에 넣지 않음)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_g08_figs.py로 만들어 옮김)
"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import seaborn as sns
from sklearn.manifold import MDS
from scipy.spatial import ConvexHull

plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = Path(__file__).resolve().parent
W = HERE / "_work" / "group_seed"
OUT = HERE / "_work" / "threshold08_figs"; OUT.mkdir(exist_ok=True)
R = pickle.load(open(W / "step1.pkl", "rb")); S = pickle.load(open(W / "g08_summary.pkl", "rb"))
corr, imp0 = R["corr"], R["imp0"]; g8, res, seen = S["g8"], S["res"], S["seen"]
NAME = {133: "X축 중력 방향", 54: "가속도 변화율(Jerk) 계열", 102: "움직임 세기", 131: "Y축 중력 방향",
        62: "불규칙성·움직임 총량(entropy·sma)", 100: "Jerk 저주파 에너지(X)", 132: "Z축 중력 방향", 52: "X축 회전",
        48: "Y축 회전", 101: "몸 가속도 저주파 에너지(X)", 167: "X축 중력 자기회귀", 53: "회전 변화율·Z축 Jerk",
        146: "Z축 중력 자기회귀", 148: "Y축 중력 자기회귀"}
assert set(seen) <= set(NAME), set(seen) - set(NAME)
lab = lambda g: f"{NAME.get(g, g)} ({int((g8 == g).sum())})"
GRAV = {133, 131, 132, 167, 146, 148}

# 평면 좌표 : 0.9 그림(그림 3)과 같은 방법(고전 MDS 시작점)이라 같은 좌표
D = 1 - corr.abs().values; np.fill_diagonal(D, 0); D = (D + D.T) / 2
XY = MDS(n_components=2, metric="precomputed", metric_mds=True, n_init=1, init="classical_mds", random_state=2022).fit_transform(D)
from scipy.spatial.distance import pdist, squareform
d0, d2 = squareform(D, checks=False), pdist(XY); scale = (d0 @ d2) / (d2 @ d2)
P = pd.DataFrame(XY * scale, index=corr.index, columns=["x", "y"])
cmap = plt.get_cmap("tab20"); rows = seen
mov = [g for g in rows if g not in GRAV]; box = P.loc[g8.isin(mov)]
x0, x1, y0, y1 = box.x.min(), box.x.max(), box.y.min(), box.y.max(); mx, my = (x1 - x0) * .05, (y1 - y0) * .05
x0, x1, y0, y1 = x0 - mx, x1 + mx, y0 - my, y1 + my

def draw(ax, zoom):
    ax.scatter(P.x, P.y, s=8 * (2 if zoom else 1), color="#c9cfd6", zorder=1)
    for k, g in enumerate(rows):
        if zoom and g in GRAV: continue
        mem = g8.index[g8 == g]; pts = P.loc[mem].values; c = cmap(k % 20)
        ax.scatter(pts[:, 0], pts[:, 1], s=(15 + 900 * imp0[mem].values) * (2 if zoom else 1), color=c, edgecolor="k", linewidth=.4, zorder=3)
        if len(pts) >= 3:
            h = ConvexHull(pts); ring = np.vstack([pts[h.vertices], pts[h.vertices[:1]]])
            ax.fill(ring[:, 0], ring[:, 1], color=c, alpha=.12, zorder=2); ax.plot(ring[:, 0], ring[:, 1], color=c, lw=1.1, zorder=2)
        if zoom or g in GRAV:
            cx, cy = np.median(pts, axis=0)
            ax.text(cx, cy, str(k + 1), fontsize=13 if zoom else 11, fontweight="bold", color=c, ha="center", va="center", zorder=5,
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])
    ax.grid(alpha=.3); ax.set_aspect("equal", adjustable="datalim")

fig, axes = plt.subplots(2, 1, figsize=(13, 20))
draw(axes[0], False)
axes[0].add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="k", ls="--", lw=1.2, zorder=6))
axes[0].set_title("전체 : 점선 상자 = 아래에 확대한 움직임 계열", fontsize=12); axes[0].set_xlabel("MDS 1축 (거리 1-|r| 단위)"); axes[0].set_ylabel("MDS 2축")
draw(axes[1], True); axes[1].set_xlim(x0, x1); axes[1].set_ylim(y0, y1)
axes[1].set_title("확대 : 움직임 계열 묶음", fontsize=12); axes[1].set_xlabel("MDS 1축"); axes[1].set_ylabel("MDS 2축")
handles = [plt.Line2D([], [], marker="o", ls="", color=cmap(k % 20), markeredgecolor="k", markersize=9, label=f"{k + 1}. {lab(g)}") for k, g in enumerate(rows)]
handles.append(plt.Line2D([], [], marker="o", ls="", color="#c9cfd6", markersize=6, label=f"그 밖의 묶음({g8.nunique() - len(rows)}개)"))
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=11, frameon=False, bbox_to_anchor=(.5, 0))
fig.suptitle("기준 |r| 0.8(complete)로 다시 묶은 변수 561개의 평면 지도 : 197묶음\n"
             "번호·색·테두리 = 정답 8개 중 어디서든 확정·단독 순위를 받은 14묶음, 점 크기 = 6가지 행동 중요도(시드 2022), 좌표는 0.9 그림과 같음", fontsize=12)
plt.tight_layout(rect=(0, .09, 1, .97)); plt.savefig(OUT / "08_평면지도_기준08.png", dpi=100); plt.close()

# 순위 지도 : 묶음 × 정답, 0.8 기준 순위와 상위 5 진입 비율
TG = list(res)
P5 = pd.DataFrame({t: (res[t]["0.8"]["GR"][rows] <= 5).mean() * 100 for t in TG}, index=rows)
ann = pd.DataFrame({t: [res[t]["0.8"]["rank"].get(g, "") for g in rows] for t in TG}, index=rows)
ann = ann.apply(lambda c: c.str.replace("공동 ", "=")) + "\n" + P5.round(0).astype(int).astype(str) + "%"
ann = ann.where(P5 > 0, "")
fig, ax = plt.subplots(figsize=(13, 8.5))
sns.heatmap(P5, annot=ann, fmt="", cmap="Blues", vmin=0, vmax=100, linewidths=.5, linecolor="white", ax=ax,
            yticklabels=[f"{k + 1}. {lab(g)}" for k, g in enumerate(rows)], cbar_kws={"label": "시드 100개 중 상위 5에 든 비율(%)"}, annot_kws={"fontsize": 8.5})
ax.set_xticklabels(TG, rotation=0, fontsize=9); ax.set_xlabel(""); ax.set_ylabel("")
ax.set_title("기준 0.8 묶음의 정답별 순위 : 칸 위 = 순위(=는 공동), 아래 = 상위 5 진입 비율 (행 번호는 평면 지도와 같음)")
plt.tight_layout(); plt.savefig(OUT / "09_순위지도_기준08.png", dpi=110); plt.close()
for f in sorted(OUT.glob("*.png")): print(f, f.stat().st_size)
