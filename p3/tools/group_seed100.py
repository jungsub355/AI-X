"""1단계 : 센서 변수 561개를 상관으로 묶고(|r| >= 0.9, complete 연결), 6가지 행동 분류의 묶음 중요도를 시드 100개로 잰다.

중요도 기준 확인(불순도 감소 vs 분할 빈도)도 함께 출력한다.
사용 : <p2 파이썬> p3\\tools\\group_seed100.py   (약 1분)
입력 : p3\\scheme\\data01_train.csv
출력 : p3\\tools\\_work\\group_seed\\step1.pkl (git 무시)
보고서 : p3_변수묶음중요도_보고서_v1–v3_2026-11-19 (1–5절)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_group_step1.py로 만들어 옮김)
"""
import time, pickle
from pathlib import Path
import numpy as np, pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
from scipy.stats import spearmanr
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "scheme" / "data01_train.csv"
OUT = HERE / "_work" / "group_seed"; OUT.mkdir(parents=True, exist_ok=True)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 200)
data = pd.read_csv(DATA)
x = data.drop(columns=["Activity", "subject"]); y = data["Activity"]; cols = x.columns

# 묶기 : 거리 1-|r|, complete 연결, 거리 0.1에서 자름 -> 묶음 안 모든 쌍 |r| >= 0.9
corr = x.corr(); A = corr.abs()
d = 1 - A.values; np.fill_diagonal(d, 0); d = (d + d.T) / 2
Z = linkage(squareform(d, checks=False), method="complete")
for th in [0.8, 0.9, 0.95]:
    s = pd.Series(fcluster(Z, t=1 - th, criterion="distance")).value_counts()
    print(f"기준 |r|>={th} : 묶음 {s.size}개, 변수 1개짜리 {int((s == 1).sum())}개, 가장 큰 묶음 {s.max()}개")
group = pd.Series(fcluster(Z, t=0.1, criterion="distance"), index=cols)

def fit(seed, target=y):
    xt, xv, yt, yv = train_test_split(x, target, test_size=.3, random_state=seed)
    m = RandomForestClassifier(random_state=seed, n_jobs=-1).fit(xt, yt)
    return m, accuracy_score(yv, m.predict(xv))

# 시드 0–99 : 분할·모델 시드를 함께 바꿈
GI, VR, acc = [], [], []
t = time.time()
for s in range(100):
    m, a = fit(s)
    imp = pd.Series(m.feature_importances_, index=cols)
    GI.append(imp.groupby(group).sum()); VR.append(imp.rank(ascending=False, method="min")); acc.append(a)
GI = pd.DataFrame(GI); VR = pd.DataFrame(VR); acc = pd.Series(acc)
GR = GI.rank(axis=1, ascending=False, method="min")
print(f"시드 100개 {time.time() - t:.0f}s, 정확도 평균 {acc.mean():.4f} ({acc.min():.4f}–{acc.max():.4f})")

# 순위 규칙 : 100번 모두 상위 5 = 확정(평균 순위 순), 50번 이상 = 단독, 1–49번 = 공동
top5_cnt = (GR <= 5).sum().sort_values(ascending=False); top5_cnt = top5_cnt[top5_cnt > 0]
fixed = sorted([g for g in top5_cnt.index if top5_cnt[g] == 100], key=lambda g: GR[g].mean())
rest = [g for g in top5_cnt.index if g not in fixed]
fourth = rest[0]; co5 = rest[1:]; sel = fixed + [fourth] + co5
print("상위 5 진입 횟수 :", top5_cnt.to_dict())
print("확정 :", fixed, "| 4위 :", fourth, "| 공동 5위 :", co5)

m0, a0 = fit(2022); imp0 = pd.Series(m0.feature_importances_, index=cols); g0 = imp0.groupby(group).sum()
tab = pd.DataFrame({
    "변수 수": [int((group == g).sum()) for g in sel],
    "묶음 안 최소 |r|": [A.loc[group == g, group == g].values.min() for g in sel],
    "시드2022 중요도": [g0[g] for g in sel], "시드2022 순위": [int(g0.rank(ascending=False)[g]) for g in sel],
    "평균 중요도": GI[sel].mean().values, "중요도 표준편차": GI[sel].std().values,
    "평균 순위": GR[sel].mean().values, "최고": GR[sel].min().values.astype(int), "최저": GR[sel].max().values.astype(int),
    "상위5 횟수": [int(top5_cnt[g]) for g in sel], "4위 횟수": [int((GR[g] == 4).sum()) for g in sel],
}, index=sel)
print("\n", tab.round(4).to_string())
for g in sel:
    mem = imp0[group == g].sort_values(ascending=False)
    print(f"[{g}] {len(mem)}개 :", ", ".join(mem.index))

# 중요도 기준 확인 : 불순도 감소와 분할 빈도
cnt = np.zeros(len(cols))
for est in m0.estimators_:
    f = est.tree_.feature; cnt += np.bincount(f[f >= 0], minlength=len(cols))
cnt = pd.Series(cnt, index=cols)
print(f"\n[확인] 중요도와 분할 빈도의 스피어만 상관 {spearmanr(imp0, cnt).statistic:.3f}")
print("빈도 상위 5 :", [(v, int(cnt[v])) for v in cnt.sort_values(ascending=False).index[:5]])

(OUT / "step1.pkl").write_bytes(pickle.dumps(dict(group=group, GI=GI, GR=GR, VR=VR, acc=acc, imp0=imp0, g0=g0, fixed=fixed,
                                                  fourth=fourth, co5=co5, sel=sel, tab=tab, Z=Z, corr=corr, top5_cnt=top5_cnt)))
print("저장 :", OUT / "step1.pkl")
