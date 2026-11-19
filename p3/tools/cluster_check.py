"""0.9 묶음(계층 군집) 결과를 확인한다 : 묶음 사이 |r| 0.9 이상 겹침, 실루엣, cophenetic 상관, 방법·기준을 바꿨을 때의 Jaccard, 그림 2장.

사용 : <p2 파이썬> p3\\tools\\cluster_check.py   (group_seed100.py 다음, 수 초)
입력 : p3\\tools\\_work\\group_seed\\step1.pkl
출력 : 화면, p3\\tools\\_work\\cluster_check\\A_움직임계열_확대_상관.png, B_실루엣.png (git 무시)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_cluster_check.py로 만들어 옮김)
"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.cluster.hierarchy import linkage, fcluster, cophenet, leaves_list
from scipy.spatial.distance import squareform
from sklearn.metrics import silhouette_samples

plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = Path(__file__).resolve().parent; OUT = HERE / "_work" / "cluster_check"; OUT.mkdir(exist_ok=True)
R = pickle.load(open(HERE / "_work" / "group_seed" / "step1.pkl", "rb"))
corr, Z, group, imp0 = R["corr"], R["Z"], R["group"], R["imp0"]
cols = corr.index; A = corr.abs().values; n = len(cols)
D = 1 - A; np.fill_diagonal(D, 0); D = (D + D.T) / 2
sensor = pd.Series([c.split("-")[0].split("(")[0] for c in cols], index=cols)
fam = pd.Series(np.where(sensor.isin(["tGravityAcc", "tGravityAccMag", "angle"]), "중력 계열", "움직임 계열"), index=cols)
NAME = {172: "X축 중력 방향", 135: "움직임 세기", 169: "Y축 중력 방향", 71: "X축 Jerk 퍼짐", 70: "Jerk 총량",
        80: "entropy", 171: "Z축 중력 방향", 133: "몸 가속도 저주파 에너지(X)", 132: "Jerk 저주파 에너지(X)",
        188: "Z축 중력 자기회귀", 68: "Y축 Jerk 퍼짐"}
SEL = list(NAME)
g = group.values
print(f"변수 {n}개, 묶음 {group.nunique()}개 / 중력 계열 변수 {int((fam == '중력 계열').sum())}개, 움직임 계열 {int((fam == '움직임 계열').sum())}개")

# 1. 묶음 사이 겹침 : |r| >= 0.9 변수 쌍 중 같은 묶음/다른 묶음
iu = np.triu_indices(n, 1)
hi = A[iu] >= 0.9; same = g[iu[0]] == g[iu[1]]
print(f"\n[1] |r|>=0.9 변수 쌍 {hi.sum():,}개 중 같은 묶음 {(hi & same).sum():,}개, 다른 묶음 {(hi & ~same).sum():,}개({(hi & ~same).sum() / hi.sum():.1%})")
for f in ["중력 계열", "움직임 계열"]:
    m = (fam.values[iu[0]] == f) & (fam.values[iu[1]] == f) & hi
    print(f"    {f} 안 : |r|>=0.9 쌍 {m.sum():,}개 중 다른 묶음 {(m & ~same).sum():,}개({(m & ~same).sum() / max(m.sum(), 1):.1%})")
ug = np.unique(g); gmax = {}
for i, a in enumerate(ug):
    for b in ug[i + 1:]:
        v = A[np.ix_(g == a, g == b)].max()
        if v >= 0.9: gmax[(a, b)] = v
print(f"    묶음 쌍 {len(ug) * (len(ug) - 1) // 2:,}개 중 서로 |r|>=0.9인 변수가 하나라도 있는 쌍 {len(gmax):,}개")
for s in SEL:
    nb = sorted([(b if a == s else a, v) for (a, b), v in gmax.items() if s in (a, b)], key=lambda t: -t[1])
    print(f"    {NAME[s]:22s}: |r|>=0.9로 이어진 다른 묶음 {len(nb)}개" + (f" (최대 {nb[0][1]:.3f})" if nb else ""))

# 2. 실루엣(거리 1-|r|), 변수 1개짜리 묶음은 sklearn에서 0
sil = pd.Series(silhouette_samples(D, g, metric="precomputed"), index=cols)
multi = group.map(group.value_counts()) > 1
print(f"\n[2] 실루엣 평균 : 전체 {sil.mean():.3f}, 2개 이상 묶음의 변수 {sil[multi].mean():.3f}")
for f in ["중력 계열", "움직임 계열"]:
    print(f"    {f} (2개 이상 묶음) : 평균 {sil[multi & (fam == f)].mean():.3f}, 0 미만 비율 {(sil[multi & (fam == f)] < 0).mean():.1%}")
print("    선별 묶음 평균 실루엣 :", {NAME[s]: round(sil[group == s].mean(), 3) for s in SEL})

# 3. cophenetic 상관
for meth in ["complete", "average"]:
    Zm = Z if meth == "complete" else linkage(squareform(D, checks=False), method=meth)
    print(f"\n[3] {meth} 연결 cophenetic 상관 {cophenet(Zm, squareform(D, checks=False))[0]:.3f}")

# 4. 방법·기준을 바꿔도 유지되는가 : 선별 묶음과 가장 많이 겹치는 새 묶음의 Jaccard
Zav = linkage(squareform(D, checks=False), method="average")
ALT = {"complete 0.8": fcluster(Z, 0.2, "distance"), "complete 0.95": fcluster(Z, 0.05, "distance"),
       "average 0.9": fcluster(Zav, 0.1, "distance"), "average 0.8": fcluster(Zav, 0.2, "distance")}
print("\n[4] 선별 묶음이 다른 방법·기준에서 얼마나 그대로인가 (Jaccard = 겹친 수 / 합친 수, 1이면 똑같음)")
rows = []
for name, lab in ALT.items():
    lab = pd.Series(lab, index=cols)
    print(f"  {name} : 묶음 {lab.nunique()}개")
    for s in SEL:
        mem = set(cols[group == s]); best = lab[list(mem)].mode()[0]; new = set(cols[lab == best])
        rows.append((name, NAME[s], len(mem), len(new), round(len(mem & new) / len(mem | new), 3)))
T = pd.DataFrame(rows, columns=["방법", "묶음", "원래 수", "새 묶음 수", "Jaccard"]).pivot(index="묶음", columns="방법", values=["새 묶음 수", "Jaccard"])
pd.set_option("display.width", 250); print(T.loc[[NAME[s] for s in SEL]].to_string())
lab8 = pd.Series(ALT["complete 0.8"], index=cols)
print("  complete 0.8에서 움직임 계열 선별 묶음이 들어간 새 묶음 :", {NAME[s]: int(lab8[cols[group == s]].mode()[0]) for s in SEL if s not in (172, 169, 171, 188)})

# 그림 A : 움직임 계열 구간 확대 상관 지도(군집 순서), 선별 묶음 테두리
order = cols[leaves_list(Z)]; pos = pd.Series(np.arange(n), index=order)
mv = [s for s in SEL if s not in (172, 169, 171, 188)]
p = pos[[c for s in mv for c in cols[group == s]]]
a, b = max(p.min() - 25, 0), min(p.max() + 26, n)
sub = order[a:b]
fig, ax = plt.subplots(figsize=(12, 10.5))
sns.heatmap(corr.abs().loc[sub, sub], cmap="viridis", vmin=0, vmax=1, xticklabels=False, yticklabels=False, ax=ax, cbar_kws={"label": "|상관계수|", "shrink": .8})
gs = group[sub].values; edges = np.r_[0, np.where(gs[1:] != gs[:-1])[0] + 1, len(sub)]
for e0, e1 in zip(edges[:-1], edges[1:]):
    gg = gs[e0]
    if gg in mv:
        ax.add_patch(plt.Rectangle((e0, e0), e1 - e0, e1 - e0, fill=False, ec="red", lw=1.8))
        ax.text(e1 + 1, e0 + (e1 - e0) / 2, NAME[gg], color="red", fontsize=8, va="center")
    elif e1 - e0 > 1:
        ax.add_patch(plt.Rectangle((e0, e0), e1 - e0, e1 - e0, fill=False, ec="white", lw=.6))
ax.set_title(f"움직임 계열 구간 확대 : 군집 순서 {a + 1}–{b}번째 변수 {len(sub)}개의 |상관|\n빨간 사각형 = 선별 묶음, 흰 사각형 = 그 밖의 묶음(변수 2개 이상)")
plt.tight_layout(); plt.savefig(OUT / "A_움직임계열_확대_상관.png", dpi=110); plt.close()

# 그림 B : 실루엣 분포(계열별) + 선별 묶음
fig, axes = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1, 1.4]})
dfs = pd.DataFrame({"실루엣": sil[multi], "계열": fam[multi]})
sns.histplot(data=dfs, x="실루엣", hue="계열", bins=30, element="step", stat="density", common_norm=False, ax=axes[0])
axes[0].axvline(0, color="k", lw=.8); axes[0].set_title("변수별 실루엣 분포(변수 2개 이상 묶음)\n1에 가까울수록 자기 묶음과 닮고 다른 묶음과 다름, 0 미만은 다른 묶음에 더 가까움")
ss = pd.DataFrame({"묶음": [NAME[s] for s in SEL for _ in range((group == s).sum())],
                   "실루엣": np.concatenate([sil[group == s].values for s in SEL])})
sns.boxplot(data=ss, y="묶음", x="실루엣", ax=axes[1], color="#cfe0f5"); axes[1].axvline(0, color="k", lw=.8)
axes[1].set_title("선별 묶음별 실루엣"); axes[1].set_ylabel("")
plt.tight_layout(); plt.savefig(OUT / "B_실루엣.png", dpi=110); plt.close()
print("\n그림 :", *sorted(OUT.glob("*.png")), sep="\n  ")
