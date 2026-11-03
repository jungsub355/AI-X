"""3단계 분석 : 부동산에서 인구 몫 빼기 → 상권 지수 → 변수를 하나씩 더하는 회귀. biz_flow_corr.py가 만든 구별 표를 읽는다.
보고서 p2_bus_prot2/reports/md/p2_업종_유동량_상관_보고서 6–7절의 숫자가 여기서 나온다."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import nnls

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 100)
pd.set_option('display.width', 220)

OUT = Path(__file__).resolve().parents[2] / 'tools' / '_work' / 'biz_flow'
df = pd.read_csv(OUT / 'biz_bus_gu_table.csv', index_col=0, encoding='utf-8-sig')
SHOPS = ['한식 일반', '커피', '주점', '학원', '육류', '부동산']
L = np.log(df[['유동량', '거주인구', '정류장 수'] + SHOPS])
y = L['유동량'].values
n = len(df)
SET4 = ['한식 일반', '커피', '주점', '학원']
SET3 = ['한식 일반', '커피', '주점']


def title(s):
    print(f'\n=== {s} ===')


def ols(X, y):
    """절편을 포함한 X로 최소제곱. 계수, 잔차, 공분산을 돌려준다."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    df_res = len(y) - X.shape[1]
    cov = res @ res / df_res * np.linalg.inv(X.T @ X)
    return beta, res, cov, df_res


def fit_pc1(train):
    """표준화한 로그 업종의 첫 번째 주성분. 한식 일반과 같은 방향으로 맞춘다."""
    m, s = train.mean(), train.std(ddof=1)
    z = (train - m) / s
    _, sv, vt = np.linalg.svd(z.values, full_matrices=False)
    w = vt[0] * np.sign(vt[0][0])
    score = z.values @ w
    return {'m': m, 's': s, 'w': w, 'sd': score.std(ddof=1), 'share': sv[0] ** 2 / (sv ** 2).sum()}


def pc1_score(pc, data):
    return ((data - pc['m']) / pc['s']).values @ pc['w'] / pc['sd']


def design(train, test, spec):
    """모델 설계 행렬. PC1과 잔차는 train으로만 맞춘다(구 하나 빼기 검증에서 정보가 새지 않게)."""
    tr, te, names = [np.ones(len(train))], [np.ones(len(test))], ['절편']
    for v in spec.get('log', []):
        tr.append(train[v].values)
        te.append(test[v].values)
        names.append(f'log {v}')
    if 'idx' in spec:
        pc = fit_pc1(train[spec['idx']])
        tr.append(pc1_score(pc, train[spec['idx']]))
        te.append(pc1_score(pc, test[spec['idx']]))
        names.append('상권 지수')
    for v in spec.get('resid', []):
        Z = np.column_stack([np.ones(len(train)), train['거주인구'].values])
        b = np.linalg.lstsq(Z, train[v].values, rcond=None)[0]
        tr.append(train[v].values - Z @ b)
        te.append(test[v].values - np.column_stack([np.ones(len(test)), test['거주인구'].values]) @ b)
        names.append(f'{v} 잔차')
    return np.column_stack(tr), np.column_stack(te), names


def evaluate(spec):
    X, _, names = design(L, L, spec)
    beta, res, cov, dfr = ols(X, y)
    sst = ((y - y.mean()) ** 2).sum()
    rss = res @ res
    k = X.shape[1]
    r2 = 1 - rss / sst
    press = 0.0
    for i in range(n):
        tr = L.drop(L.index[i])
        Xtr, Xte, _ = design(tr, L.iloc[[i]], spec)
        b, *_ = np.linalg.lstsq(Xtr, tr['유동량'].values, rcond=None)
        press += (y[i] - (Xte @ b)[0]) ** 2
    se = np.sqrt(np.diag(cov))
    t = beta / se
    coef = pd.DataFrame({'계수': beta, '표준오차': se, 't': t, 'p': 2 * stats.t.sf(np.abs(t), dfr)}, index=names)
    return {'R²': r2, '수정 R²': 1 - (1 - r2) * (n - 1) / dfr, 'LOO R²': 1 - press / sst,
            'LOO RMSE': np.sqrt(press / n), 'AICc': n * np.log(rss / n) + 2 * (k + 1) + 2 * (k + 1) * (k + 2) / (n - k - 2),
            '변수 수': k - 1}, coef, res, rss, dfr


# ── 1단계 ─────────────────────────────────────────────────
title('1단계 : 업종을 인구로 설명하면 (로그-로그)')
rows, resid = [], {}
for v in SHOPS:
    Z = np.column_stack([np.ones(n), L['거주인구'].values])
    beta, res, cov, dfr = ols(Z, L[v].values)
    resid[v] = pd.Series(res, index=df.index)
    r_p, p_p = stats.pearsonr(res, y)
    r_s, p_s = stats.spearmanr(res, y)
    rows.append({'업종': v, '탄력성': beta[1], 'R²(인구)': 1 - res @ res / ((L[v] - L[v].mean()) ** 2).sum(),
                 '잔차 vs log 유동량 r': r_p, 'p(r)': p_p, 'ρ': r_s, 'p(ρ)': p_s})
step1 = pd.DataFrame(rows).set_index('업종')
print(step1.round(3).to_string())
print('\n부동산 잔차 상위 :', resid['부동산'].nlargest(4).round(2).to_dict())
print('부동산 잔차 하위 :', resid['부동산'].nsmallest(4).round(2).to_dict())
print('학원 잔차 상위 :', resid['학원'].nlargest(4).round(2).to_dict())
print('학원 잔차 하위 :', resid['학원'].nsmallest(4).round(2).to_dict())

# ── 2단계 ─────────────────────────────────────────────────
title('2단계 : 업종끼리의 Spearman ρ (사업체 수, 학원·부동산 포함)')
print(df[SHOPS].corr(method='spearman').round(3).to_string())

title('2단계 : 상권 지수(PC1)')
pc_rows = []
for name, s in [('4개 업종', SET4), ('3개 업종(학원 제외)', SET3), ('4개+부동산', SET4 + ['부동산'])]:
    pc = fit_pc1(L[s])
    score = pc1_score(pc, L[s])
    pc_rows.append({'지수': name, 'PC1 설명 몫': pc['share'], **{f'가중치 {k}': w for k, w in zip(s, pc['w'])},
                    'r(log 인구)': np.corrcoef(score, L['거주인구'])[0, 1], 'r(log 유동량)': np.corrcoef(score, y)[0, 1]})
print(pd.DataFrame(pc_rows).set_index('지수').round(3).to_string())

# ── 3단계 ─────────────────────────────────────────────────
title('3단계 : 모델 비교 (종속 = log 유동량, n = 25)')
SPECS = {
    '0 절편만': {},
    '1 인구': {'log': ['거주인구']},
    '2 인구+지수4': {'log': ['거주인구'], 'idx': SET4},
    '3 인구+지수4+부동산잔차': {'log': ['거주인구'], 'idx': SET4, 'resid': ['부동산']},
    '2b 인구+지수3': {'log': ['거주인구'], 'idx': SET3},
    '3b 인구+지수3+부동산잔차': {'log': ['거주인구'], 'idx': SET3, 'resid': ['부동산']},
    '4b 인구+지수3+학원잔차': {'log': ['거주인구'], 'idx': SET3, 'resid': ['학원']},
    '5 지수3만': {'idx': SET3},
    '6 인구+지수3+부동산+학원 잔차': {'log': ['거주인구'], 'idx': SET3, 'resid': ['부동산', '학원']},
    'S1 정류장': {'log': ['정류장 수']},
    'S2 인구+정류장': {'log': ['거주인구', '정류장 수']},
    'S3 정류장+지수3': {'log': ['정류장 수'], 'idx': SET3},
    'S4 인구+정류장+지수3': {'log': ['거주인구', '정류장 수'], 'idx': SET3},
}
results = {k: evaluate(v) for k, v in SPECS.items()}
summary = pd.DataFrame({k: r[0] for k, r in results.items()}).T
print(summary.round(3).to_string())

for k in SPECS:
    if k != '0 절편만':
        print(f'\n[{k}]')
        print(results[k][1].round(3).to_string())

title('한 변수를 더했을 때의 F 검정')
for small, big in [('1 인구', '2 인구+지수4'), ('2 인구+지수4', '3 인구+지수4+부동산잔차'), ('1 인구', '2b 인구+지수3'),
                   ('2b 인구+지수3', '3b 인구+지수3+부동산잔차'), ('2b 인구+지수3', '4b 인구+지수3+학원잔차'),
                   ('5 지수3만', '2b 인구+지수3'), ('S1 정류장', 'S3 정류장+지수3'), ('S2 인구+정류장', 'S4 인구+정류장+지수3'),
                   ('S3 정류장+지수3', 'S4 인구+정류장+지수3')]:
    r0, r1 = results[small], results[big]
    q = r0[4] - r1[4]
    f = (r0[3] - r1[3]) / q / (r1[3] / r1[4])
    print(f'  {small:<22} → {big:<28} ΔR² = {r1[0]["R²"] - r0[0]["R²"]:.3f}, F = {f:.2f}, p = {stats.f.sf(f, q, r1[4]):.4f}')

title('구를 뺐을 때 계수 변화 (모델 2b, S3, S4)')
for key in ['2b 인구+지수3', 'S3 정류장+지수3', 'S4 인구+정류장+지수3']:
    spec = SPECS[key]
    drops = [[g] for g in df.index] + [['종로구', '중구'], ['중구', '강남구']]
    rows = []
    for d in drops:
        tr = L.drop(d)
        X, _, names = design(tr, tr, spec)
        b, res, cov, dfr = ols(X, tr['유동량'].values)
        t = b / np.sqrt(np.diag(cov))
        rows.append({'뺀 구': '·'.join(d), **{nm: v for nm, v in zip(names[1:], b[1:])},
                     **{f'p {nm}': 2 * stats.t.sf(abs(v), dfr) for nm, v in zip(names[1:], t[1:])}})
    t = pd.DataFrame(rows).set_index('뺀 구')
    print(f'\n[{key}] 계수 범위(구 1개 뺄 때)')
    print(t.iloc[:25].agg(['min', 'max']).round(3).to_string())
    print(t.iloc[25:].round(3).to_string())

title('모델 2b와 S3의 구별 잔차 (+ = 모델보다 유동량이 많음)')
res_tbl = pd.DataFrame({'2b 잔차': results['2b 인구+지수3'][2], 'S3 잔차': results['S3 정류장+지수3'][2]}, index=df.index)
print(res_tbl.sort_values('2b 잔차', ascending=False).round(3).to_string())

# ── 보조 1 : 더하는 모델 ──────────────────────────────────
title('보조 1 : 더하는 모델 (유동량 = a·인구 + b·3개 업종 사업체 수, 계수 0 이상, 절편 없음)')
A = np.column_stack([df['거주인구'], df[SET3].sum(axis=1)])
F = df['유동량'].values.astype(float)
(a, b), _ = nnls(A, F)
pred = A @ [a, b]
sst = ((F - F.mean()) ** 2).sum()
press = sum((F[i] - A[i] @ nnls(np.delete(A, i, 0), np.delete(F, i))[0]) ** 2 for i in range(n))
print(f'a = 인구 1명당 하루 {a:.3f}회, b = 사업체 1개당 하루 {b:.1f}회, R² = {1 - ((F - pred) ** 2).sum() / sst:.3f}, LOO R² = {1 - press / sst:.3f}')
add = pd.DataFrame({'유동량': F, '거주 몫': a * A[:, 0], '상권 몫': b * A[:, 1], '예측': pred}, index=df.index)
add['상권 비중'] = add['상권 몫'] / add['예측']
add['실제/예측'] = add['유동량'] / add['예측']
print(f"서울 전체 상권 비중 : {add['상권 몫'].sum() / add['예측'].sum():.1%}")
print(add.sort_values('상권 비중', ascending=False).round(2).to_string())

# ── 보조 2 : 1인당 비교의 부풀림 ───────────────────────────
title('보조 2 : 1인당 상관의 부풀림 확인 (사업체 수를 구 사이에 섞어 만든 기준선, 10,000회)')
rng = np.random.default_rng(42)
pop, flow = df['거주인구'].values, df['유동량'].values
rows = []
for name, biz in [('한식 일반', df['한식 일반'].values), ('5개 업종 합', df[SET4 + ['부동산']].sum(axis=1).values),
                  ('3개 업종 합', df[SET3].sum(axis=1).values)]:
    obs_r = stats.pearsonr(biz / pop, flow / pop)[0]
    obs_s = stats.spearmanr(biz / pop, flow / pop)[0]
    null_r, null_s = np.empty(10000), np.empty(10000)
    for i in range(10000):
        p = rng.permutation(biz)
        null_r[i] = np.corrcoef(p / pop, flow / pop)[0, 1]
        null_s[i] = stats.spearmanr(p / pop, flow / pop)[0]
    keep = ~df.index.isin(['종로구', '중구'])
    rows.append({'변수': name, '실제 r': obs_r, '기준선 r 중앙값': np.median(null_r), '기준선 r 95%': np.quantile(null_r, .95), 'p(r)': (null_r >= obs_r).mean(),
                 '실제 ρ': obs_s, '기준선 ρ 중앙값': np.median(null_s), '기준선 ρ 95%': np.quantile(null_s, .95), 'p(ρ)': (null_s >= obs_s).mean(),
                 '종로·중구 뺀 r': stats.pearsonr((biz / pop)[keep], (flow / pop)[keep])[0], '종로·중구 뺀 ρ': stats.spearmanr((biz / pop)[keep], (flow / pop)[keep])[0]})
print(pd.DataFrame(rows).set_index('변수').round(3).to_string())

title('보조 2 : 정류장 1개당 상관의 기준선 (같은 방법, 10,000회)')
stops = df['정류장 수'].values
rows = []
for name in ['한식 일반', '커피', '주점', '학원']:
    biz = df[name].values
    obs = stats.spearmanr(biz / stops, flow / stops)[0]
    null = np.array([stats.spearmanr(rng.permutation(biz) / stops, flow / stops)[0] for _ in range(10000)])
    rows.append({'업종': name, '실제 ρ': obs, '기준선 ρ 중앙값': np.median(null), '기준선 ρ 95%': np.quantile(null, .95), 'p(ρ)': (null >= obs).mean()})
print(pd.DataFrame(rows).set_index('업종').round(3).to_string())

summary.to_csv(OUT / 'biz_model_summary.csv', encoding='utf-8-sig')       # biz_flow_figs.py가 읽는다
res_tbl.to_csv(OUT / 'biz_model_residuals.csv', encoding='utf-8-sig')     # biz_flow_figs.py가 읽는다
print('\n저장 :', OUT)
