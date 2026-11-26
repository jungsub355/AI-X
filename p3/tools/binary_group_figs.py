"""판단 변수 묶음 결과 그림 2장(묶음 중요도 보고서 그림 5·6)을 만든다.

사용 : <p3 파이썬> p3\\tools\\binary_group_figs.py   (binary_group_summary.py 다음)
입력 : p3\\tools\\_work\\group_seed\\step1.pkl, binary.pkl, binary_summary.pkl
출력 : p3\\reports\\images\\p3_변수묶음중요도_보고서_v2_2026-11-19\\05·06_*.png (git 추적, 덮어씀)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_binary_figs.py로 만들어 옮김)
"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = Path(__file__).resolve().parent
D = HERE / "_work" / "group_seed"
OUT = HERE.parent / "reports" / "images" / "p3_변수묶음중요도_보고서_v2_2026-11-19"; OUT.mkdir(parents=True, exist_ok=True)
R = pickle.load(open(D / "step1.pkl", "rb")); B = pickle.load(open(D / "binary.pkl", "rb")); S = pickle.load(open(D / "binary_summary.pkl", "rb"))
group = R["group"]
B["6가지 행동"] = dict(GI=R["GI"], GR=R["GR"]); S["6가지 행동"] = S.pop("all(6가지)")
NAME = {51: "Y축 회전 퍼짐", 54: "Z축 몸 가속도 저주파 에너지", 58: "X축 회전 저주파 에너지", 59: "X축 회전 퍼짐",
        66: "X축 회전 변화율 퍼짐", 68: "Y축 가속도 변화율 퍼짐", 69: "가속도 변화율 크기 에너지", 70: "가속도 변화율 총량",
        71: "X축 가속도 변화율 퍼짐", 72: "Z축 회전 변화율 퍼짐", 77: "Y축 몸 가속도 저주파 에너지", 80: "신호 불규칙성(entropy)",
        81: "가속도 크기 평균(Mag)", 87: "Z축 몸 가속도 흔들림", 114: "Z축 중간 주파수 에너지", 132: "가속도 변화율 저주파 에너지(X)",
        133: "몸 가속도 저주파 에너지(X)", 134: "가속도 크기 에너지(Mag)", 135: "움직임 세기", 149: "Y축 중간 주파수 에너지",
        150: "X축 회전 중간 주파수 에너지", 167: "몸 가속도 Y–Z 상관", 169: "Y축 중력 방향", 170: "Y축 중력 에너지",
        171: "Z축 중력 방향", 172: "X축 중력 방향", 173: "Z축 중력 에너지", 188: "Z축 중력 자기회귀", 190: "Y축 중력 자기회귀",
        208: "X축 몸 가속도 주파수 모양", 209: "X축 중력 자기회귀", 222: "가속도 크기 자기회귀"}
TG = ["6가지 행동", "is_dynamic", "is_standing", "is_sitting", "is_laying", "is_walking", "is_walking_up", "is_walking_down"]
lab = lambda g: f"{NAME.get(g, g)} ({int((group == g).sum())})"

# 그림 5 : 묶음 × 정답, 상위 5 진입 비율 + 순위
rows = []
for t in TG:
    for g in S[t]["fixed"] + S[t]["solo"]:
        if g not in rows: rows.append(g)
P = pd.DataFrame({t: (B[t]["GR"][rows] <= 5).mean() * 100 for t in TG}, index=rows)
ann = pd.DataFrame({t: [S[t]["rank"].get(g, "") for g in rows] for t in TG}, index=rows)
ann = ann.apply(lambda c: c.str.replace("공동 ", "=")) + "\n" + P.round(0).astype(int).astype(str) + "%"
ann = ann.where(P > 0, "")
fig, ax = plt.subplots(figsize=(13, 11))
sns.heatmap(P, annot=ann, fmt="", cmap="Blues", vmin=0, vmax=100, linewidths=.5, linecolor="white", ax=ax,
            yticklabels=[lab(g) for g in rows], cbar_kws={"label": "시드 100개 중 상위 5에 든 비율(%)"}, annot_kws={"fontsize": 8})
ax.set_xticklabels(TG, rotation=0, fontsize=9); ax.set_xlabel(""); ax.set_ylabel("")
ax.set_title("판단 변수별 중요 묶음 : 칸 위 숫자 = 순위(=는 공동), 아래 = 상위 5 진입 비율\n(행은 어느 판단 변수에서든 단독 순위를 받은 묶음, 괄호는 변수 수)")
plt.tight_layout(); plt.savefig(OUT / "05_판단변수별_묶음_지도.png", dpi=110); plt.close()

# 그림 6 : 정답별 묶음 중요도(평균 ± 표준편차)
fig, axes = plt.subplots(4, 2, figsize=(16, 20))
for ax, t in zip(axes.ravel(), TG):
    s = S[t]; sel = s["fixed"] + s["solo"] + s["co"]
    GI = B[t]["GI"][sel]; m, sd = GI.mean(), GI.std()
    col = ["#1f4e79" if g in s["fixed"] else "#e07b39" if g in s["solo"] else "#9db4cc" for g in sel]
    y = np.arange(len(sel))[::-1]
    ax.barh(y, m.values, xerr=sd.values, color=col, capsize=2)
    ax.set_yticks(y, [f"{s['rank'][g]}위 · {lab(g)}" for g in sel], fontsize=8.5)
    ax.set_title(t, fontsize=12, fontweight="bold"); ax.grid(axis="x"); ax.set_xlim(0, max(.45, (m + sd).max() * 1.05))
axes[-1, -1].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in ["#1f4e79", "#e07b39", "#9db4cc"]],
                    labels=["확정(100번 모두 상위 5)", "단독 순위(50번 이상)", "공동 순위(1–49번)"], loc="lower right")
fig.supxlabel("묶음 중요도(묶음 안 변수 중요도의 합), 시드 100개 평균 ± 표준편차")
plt.tight_layout(); plt.savefig(OUT / "06_판단변수별_묶음중요도.png", dpi=100); plt.close()
for f in sorted(OUT.glob("0[56]_*.png")): print(f.name, f.stat().st_size)

# 그림 7 : 변수 561개를 거리 1-|r|로 평면에 펼친 지도(MDS). 그림 5의 19묶음만 번호·테두리·색, 나머지는 회색
# (2026-11-19 추가, 묶음 중요도 보고서 v4 3절)
from sklearn.manifold import MDS
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist, squareform
from scipy.stats import spearmanr
import matplotlib.patheffects as pe
OUT4 = HERE.parent / "reports" / "images" / "p3_변수묶음중요도_보고서_v4_2026-11-19"; OUT4.mkdir(parents=True, exist_ok=True)
corr, imp0 = R["corr"], R["imp0"]
Dm = 1 - corr.abs().values; np.fill_diagonal(Dm, 0); Dm = (Dm + Dm.T) / 2
# 시작점을 고전 MDS로 둔다. 무작위 시작(n_init=4)은 X·Y·Z축 중력 묶음 구성원을 평면 양끝으로 찢어 놓았다(2026-11-19 비교)
try:
    mds = MDS(n_components=2, metric="precomputed", metric_mds=True, n_init=1, init="classical_mds", random_state=2022)
except TypeError:  # 옛 scikit-learn(고전 MDS 시작점 없음)
    mds = MDS(n_components=2, dissimilarity="precomputed", n_init=4, random_state=2022)
XY = mds.fit_transform(Dm)
d_orig = squareform(Dm, checks=False); d_2d = pdist(XY)
scale = (d_orig @ d_2d) / (d_2d @ d_2d)                     # 평면 거리를 원래 거리 단위로 맞춤
stress1 = np.sqrt(((d_orig - scale * d_2d) ** 2).sum() / (d_orig ** 2).sum())
rho = spearmanr(d_orig, d_2d).statistic
print(f"MDS 적합도 : Kruskal stress-1 {stress1:.3f}, 원래 거리와 평면 거리의 스피어만 상관 {rho:.3f}")
P2 = pd.DataFrame(XY * scale, index=corr.index, columns=["x", "y"])   # 축 단위 = 원래 거리(1-|r|) 단위
size = lambda v, z: (15 + 900 * v) * (2.2 if z else 1)      # 점 크기 = 6가지 행동 중요도(시드 2022)
cmap = plt.get_cmap("tab20")
GRAV = {172, 169, 171, 170, 173, 209, 188, 190}             # 중력 계열(확대하지 않음)
mov = [g for g in rows if g not in GRAV]
box = P2.loc[group.isin(mov)]
x0, x1, y0, y1 = box.x.min(), box.x.max(), box.y.min(), box.y.max(); mx, my = (x1 - x0) * .06, (y1 - y0) * .06
x0, x1, y0, y1 = x0 - mx, x1 + mx, y0 - my, y1 + my

def draw(ax, zoom):
    ax.scatter(P2.x, P2.y, s=8 * (2 if zoom else 1), color="#c9cfd6", zorder=1)
    for k, g in enumerate(rows):
        if zoom and g in GRAV:
            continue
        mem = group.index[group == g]; pts = P2.loc[mem].values; c = cmap(k % 20)
        ax.scatter(pts[:, 0], pts[:, 1], s=size(imp0[mem].values, zoom), color=c, edgecolor="k", linewidth=.4, zorder=3)
        if len(pts) >= 3:
            try:
                h = ConvexHull(pts); ring = np.vstack([pts[h.vertices], pts[h.vertices[:1]]])
                ax.fill(ring[:, 0], ring[:, 1], color=c, alpha=.12, zorder=2); ax.plot(ring[:, 0], ring[:, 1], color=c, lw=1, zorder=2)
            except Exception:
                pass
        if zoom or g in GRAV:                               # 전체 그림에는 중력 계열 번호만, 확대 그림에는 움직임 계열 번호
            cx, cy = pts.mean(axis=0)
            ax.text(cx, cy, str(k + 1), fontsize=12 if zoom else 11, fontweight="bold", color=c, ha="center", va="center", zorder=5,
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])
    ax.grid(alpha=.3); ax.set_aspect("equal", adjustable="datalim")

fig, axes = plt.subplots(2, 1, figsize=(13, 20))           # 위 = 전체, 아래 = 확대(세로로 쌓아 PDF 쪽에서 크게 보이게)
draw(axes[0], False)
axes[0].add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="k", ls="--", lw=1.2, zorder=6))
axes[0].text(x0, y1, "확대 →", fontsize=10, va="bottom")
axes[0].set_title("전체 : 점선 상자 = 아래에 확대한 움직임 계열", fontsize=12)
axes[0].set_xlabel("MDS 1축 (거리 1-|r| 단위)"); axes[0].set_ylabel("MDS 2축")
draw(axes[1], True); axes[1].set_xlim(x0, x1); axes[1].set_ylim(y0, y1)
axes[1].set_title("확대 : 움직임 계열 묶음", fontsize=12); axes[1].set_xlabel("MDS 1축"); axes[1].set_ylabel("MDS 2축")
handles = [plt.Line2D([], [], marker="o", ls="", color=cmap(k % 20), markeredgecolor="k", markersize=8,
                      label=f"{k + 1}. {lab(g)}") for k, g in enumerate(rows)]
handles.append(plt.Line2D([], [], marker="o", ls="", color="#c9cfd6", markersize=6, label="그 밖의 묶음(226개)"))
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=11, frameon=False, bbox_to_anchor=(.5, 0))
fig.suptitle(f"변수 561개의 평면 지도 : 거리 1-|r|를 MDS로 펼침(가까울수록 상관이 높음, stress-1 {stress1:.2f}, 거리 순위 상관 {rho:.2f})\n"
             "번호·색·테두리 = 정답 8개 중 어디서든 확정·단독 순위를 받은 19묶음, 점 크기 = 6가지 행동 중요도(시드 2022)", fontsize=12)
plt.tight_layout(rect=(0, .1, 1, .97)); plt.savefig(OUT4 / "07_변수_평면지도_MDS.png", dpi=100); plt.close()
print("07_변수_평면지도_MDS.png", (OUT4 / "07_변수_평면지도_MDS.png").stat().st_size)
# 보고서 설명용 : 묶음 중심 사이 평면 거리와 원래 거리(묶음 사이 최소·최대 1-|r|)
cent = {g: P2.loc[group.index[group == g]].mean().values for g in rows}
for a, b in [(135, 71), (172, 169), (172, 171), (135, 172), (70, 71), (59, 169)]:
    dd = 1 - corr.abs().loc[group == a, group == b].values
    print(f"{NAME[a]} – {NAME[b]} : 평면 중심 거리 {np.linalg.norm(cent[a] - cent[b]):.3f}, 원래 1-|r| {dd.min():.3f}–{dd.max():.3f}")
print("묶음 안 최대 평면 거리 :", {NAME[g]: round(pdist(P2.loc[group == g].values).max(), 3) for g in rows if (group == g).sum() > 1})
print("묶음 번호 :", {k + 1: NAME.get(g, g) for k, g in enumerate(rows)})
