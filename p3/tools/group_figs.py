"""2단계 : 6가지 행동 묶음 분석 그림 4장(묶음 중요도 보고서 그림 1–4)과 1–4위 묶음 사이 상관을 만든다.

사용 : <p3 파이썬> p3\\tools\\group_figs.py   (group_seed100.py 다음)
입력 : p3\\tools\\_work\\group_seed\\step1.pkl
출력 : p3\\reports\\images\\p3_변수묶음중요도_보고서_v1_2026-11-19\\01–04_*.png (git 추적, 덮어씀)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_group_step2.py로 만들어 옮김)
"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from scipy.cluster.hierarchy import leaves_list

plt.rcParams["font.family"] = "Malgun Gothic"; plt.rcParams["axes.unicode_minus"] = False
HERE = Path(__file__).resolve().parent
R = pickle.load(open(HERE / "_work" / "group_seed" / "step1.pkl", "rb"))
IMG = HERE.parent / "reports" / "images" / "p3_변수묶음중요도_보고서_v1_2026-11-19"; IMG.mkdir(parents=True, exist_ok=True)
group, GI, GR, VR, imp0, Z, corr = R["group"], R["GI"], R["GR"], R["VR"], R["imp0"], R["Z"], R["corr"]
fixed, fourth, co5, sel, cnt = R["fixed"], R["fourth"], R["co5"], R["sel"], R["top5_cnt"]
NAME = {172: "X축 중력 방향", 135: "움직임 세기(가속도 흔들림·크기)", 169: "Y축 중력 방향",
        71: "X축 가속도 변화율(Jerk) 퍼짐", 70: "가속도 변화율 총량(sma·Mag)", 80: "신호 불규칙성(entropy)",
        171: "Z축 중력 방향", 133: "몸 가속도 저주파 에너지(X)", 132: "가속도 변화율 저주파 에너지(X)",
        188: "Z축 중력 자기회귀 계수", 68: "Y축 가속도 변화율(Jerk) 퍼짐"}  # 묶음 번호는 fcluster 결과(데이터가 같으면 같음)
RANK = {g: str(i + 1) for i, g in enumerate(fixed)}; RANK[fourth] = "4"; RANK.update({g: "공동 5" for g in co5})
COL = {g: "#1f4e79" for g in fixed}; COL[fourth] = "#e07b39"; COL.update({g: "#9db4cc" for g in co5})
lab = lambda g: f"{RANK[g]}위 · {NAME.get(g, g)} ({int((group == g).sum())}개)"

# 그림 1 : 전체 상관(군집 순서) + 선별 묶음 테두리
order = leaves_list(Z); cols = corr.columns[order]; A = corr.abs().loc[cols, cols]
fig, ax = plt.subplots(figsize=(11, 10))
sns.heatmap(A, cmap="viridis", vmin=0, vmax=1, xticklabels=False, yticklabels=False, ax=ax, cbar_kws={"label": "|상관계수|", "shrink": .8})
pos = pd.Series(np.arange(len(cols)), index=cols)
for g in sel:
    p = pos[group.index[group == g]]; a, b = p.min(), p.max() + 1
    assert b - a == (group == g).sum()
    c = "red" if g in fixed + [fourth] else "white"
    ax.add_patch(mpatches.Rectangle((a, a), b - a, b - a, fill=False, ec=c, lw=1.6))
    ax.text(b + 3, a + (b - a) / 2, RANK[g].replace("공동 ", "="), color=c, fontsize=9, va="center", fontweight="bold")
ax.set_title("센서 변수 561개의 |상관|, 군집 순서로 정렬\n밝은 사각형 = 서로 겹치는 변수 덩어리, 빨간 테두리 = 1–4위 묶음, 흰 테두리 = 공동 5위 묶음")
plt.tight_layout(); plt.savefig(IMG / "01_상관_전체_군집순서.png", dpi=110); plt.close()

# 그림 2 : 1–4위 묶음 구성원끼리의 상관
top4 = fixed + [fourth]
mem = [v for g in top4 for v in imp0[group == g].sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(13, 11.5))
sns.heatmap(corr.abs().loc[mem, mem], cmap="viridis", vmin=0, vmax=1, ax=ax, xticklabels=True, yticklabels=True,
            cbar_kws={"label": "|상관계수|", "shrink": .7})
ax.tick_params(labelsize=7)
k = 0
for g in top4:
    n = int((group == g).sum()); ax.add_patch(mpatches.Rectangle((k, k), n, n, fill=False, ec="red", lw=2)); k += n
ax.set_title(f"1–4위 묶음 구성원 {len(mem)}개의 |상관| (빨간 사각형 = 한 묶음, 안쪽은 모든 쌍이 0.9 이상)")
plt.tight_layout(); plt.savefig(IMG / "02_상위4묶음_구성원_상관.png", dpi=110); plt.close()

# 그림 3 : 시드 100개 평균 묶음 중요도 ± 표준편차
m, s = GI[sel].mean(), GI[sel].std()
fig, ax = plt.subplots(figsize=(11, 6.5))
y = np.arange(len(sel))[::-1]
ax.barh(y, m.values, xerr=s.values, color=[COL[g] for g in sel], capsize=3)
ax.set_yticks(y, [lab(g) for g in sel])
for yi, g in zip(y, sel):
    ax.text(m[g] + s[g] + .002, yi, f"상위 5 진입 {int(cnt[g])}회", va="center", fontsize=9)
ax.set_xlabel("묶음 중요도(묶음 안 변수 중요도의 합), 시드 100개 평균 ± 표준편차"); ax.set_xlim(0, .17); ax.grid(axis="x")
ax.set_title("묶음 중요도 : 1–3위와 나머지 사이에 큰 간격, 4위 이하는 서로 비슷함")
plt.tight_layout(); plt.savefig(IMG / "03_묶음중요도_시드100.png", dpi=110); plt.close()

# 그림 4 : 순위 분포(묶음 vs 개별 변수). stripplot의 점 흩뜨림(jitter)이 무작위라 시드를 고정해 다시 그려도 같게 한다
np.random.seed(2022)
fig, axes = plt.subplots(1, 2, figsize=(16, 6.5), gridspec_kw={"width_ratios": [1.15, 1]})
D = GR[sel].set_axis([lab(g) for g in sel], axis=1)
sns.stripplot(data=D, orient="h", ax=axes[0], alpha=.35, jitter=.25, palette=[COL[g] for g in sel])
sns.boxplot(data=D, orient="h", ax=axes[0], showfliers=False, fill=False, color="k", linewidth=1)
axes[0].axvline(5.5, color="red", ls="--", lw=1); axes[0].text(5.7, len(sel) - .7, "5위 경계", color="red", fontsize=9)
axes[0].set_title(f"묶음 순위 (묶음 {GI.shape[1]}개 중, 시드 100개)"); axes[0].set_xlabel("순위"); axes[0].grid(axis="x")
tv = list(imp0.sort_values(ascending=False).index[:10])
V = VR[tv].set_axis([f"{i + 1}. {v}" for i, v in enumerate(tv)], axis=1)
sns.stripplot(data=V, orient="h", ax=axes[1], alpha=.35, jitter=.25)
sns.boxplot(data=V, orient="h", ax=axes[1], showfliers=False, fill=False, color="k", linewidth=1)
axes[1].set_title("비교 : 묶기 전 개별 변수 상위 10개의 순위 (561개 중, 시드 100개)"); axes[1].set_xlabel("순위"); axes[1].grid(axis="x")
plt.tight_layout(); plt.savefig(IMG / "04_순위분포_묶음과_개별변수.png", dpi=110); plt.close()

for f in sorted(IMG.glob("0[1-4]_*.png")): print(f.name, f.stat().st_size)
A = corr.abs()
for i, a in enumerate(top4):
    for b in top4[i + 1:]:
        v = A.loc[group == a, group == b].values.ravel()
        print(f"{NAME[a]} – {NAME[b]} : 최소 {v.min():.3f}, 중앙 {np.median(v):.3f}, 최대 {v.max():.3f}")
