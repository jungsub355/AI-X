"""노트북 '과제시작' 아래 질문들에 넣을 추가 통계검정 코드 검증용
- '# ===== 셀 ... =====' 구역의 코드는 노트북 셀에 그대로 들어갑니다.
- 그 위의 '준비' 구역은 노트북 앞쪽 셀에서 이미 만든 변수(raw, daily, st_day, h1, h2 등)를 다시 만드는 부분입니다.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('MPLCONFIGDIR', os.path.join(HERE, '.mplconfig'))   # matplotlib 캐시를 프로젝트 안에 둠

import matplotlib
matplotlib.use('Agg')   # 창을 띄우지 않음 (plt.show()는 아무 일도 안 함)
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy import stats

pd.set_option('display.width', 200)
pd.set_option('display.max_columns', 20)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# ===== 준비 : 노트북 앞쪽 셀에서 만든 변수 =====
week_order = ['월', '화', '수', '목', '금', '토', '일']
raw = pd.read_csv(os.path.join(HERE, 'subway_raw.csv'), parse_dates=['사용일자'])   # 노선명 보정 후 저장본

daily = raw.groupby(['사용일자', '요일'], as_index=False)['승하자총승객수'].sum()
daily = daily.sort_values('승하자총승객수', ascending=False)

st_day = raw.groupby(['사용일자', '요일', '역명'], as_index=False)['승하자총승객수'].sum()
total_day = st_day.groupby('사용일자')['승하자총승객수'].sum()


def share_index(stations, period, base):
    grp = st_day[st_day['역명'].isin(stations)].groupby('사용일자')['승하자총승객수'].sum()
    df = pd.DataFrame({'대상승하차': grp, '전체승하차': total_day})
    df['요일'] = df.index.dayofweek.map(dict(enumerate(week_order)))
    df['비중'] = df['대상승하차'] / df['전체승하차'] * 100
    df['구분'] = '그 외'
    df.loc[base(df.index), '구분'] = '평소'
    df.loc[period(df.index), '구분'] = '기간'
    base_share = df[df['구분'] == '평소'].groupby('요일')['비중'].mean()
    df['지수'] = df['비중'] / df['요일'].map(base_share)
    return df


def station_change(stations, period, base):
    b = st_day[base(st_day['사용일자'])].groupby(['역명', '요일'])['승하자총승객수'].mean().rename('기대')
    p = st_day[period(st_day['사용일자'])].join(b, on=['역명', '요일']).dropna(subset=['기대'])
    r = p.groupby('역명')[['승하자총승객수', '기대']].sum()
    r['변화율'] = r['승하자총승객수'] / r['기대']
    r['전체역중_백분위'] = r['변화율'].rank(pct=True) * 100
    print(f'전체 {len(r)}개 역 변화율 중앙값 : {r["변화율"].median():.3f}')
    return r.loc[stations, ['승하자총승객수', '기대', '변화율', '전체역중_백분위']].round(3)


terminal = ['고속터미널', '남부터미널', '강변']
seol = lambda d: (d >= '2019-02-02') & (d <= '2019-02-06')
seol_base = lambda d: (((d >= '2019-01-12') & (d <= '2019-01-31'))
                       | ((d >= '2019-02-09') & (d <= '2019-02-28')))
h1 = share_index(terminal, seol, seol_base)

spots = {
    '여의도 봄꽃축제': (['여의나루', '국회의사당'], ('2019-04-05', '2019-04-11')),
    '석촌호수 벚꽃축제': (['잠실', '석촌', '송파나루'], ('2019-04-05', '2019-04-12')),
}
spring_base = lambda d: (((d >= '2019-03-16') & (d <= '2019-03-31'))
                         | ((d >= '2019-04-20') & (d <= '2019-05-05')))
h2 = {}
for name, (sts, (s, e)) in spots.items():
    fest = lambda d, s=s, e=e: (d >= s) & (d <= e)
    h2[name] = share_index(sts, fest, spring_base)


# ===== 셀 A : 추가 통계검정 공통 =====
# 추가 통계검정 공통 : 공휴일 구분, 다중비교 보정, 두 집단 비교 함수
import numpy as np
from scipy import stats

# 2019년 상반기 평일 공휴일 (5/5 어린이날, 5/12 부처님오신날은 일요일이라 제외)
seollal = pd.to_datetime(['2019-02-04', '2019-02-05', '2019-02-06'])                  # 설 연휴 (평일)
holidays = pd.to_datetime(['2019-01-01', '2019-03-01', '2019-05-06', '2019-06-06']).union(seollal)
labor_day = pd.Timestamp('2019-05-01')                                                  # 근로자의 날 (공휴일 아님)
off_days = holidays.union([labor_day])

# 날짜별 전체 승하차 + 날의 종류
day_total = raw.groupby(['사용일자', '요일', '연월'], as_index=False)['승하자총승객수'].sum()
day_total['날종류'] = np.select(
    [day_total['사용일자'].isin(seollal), day_total['사용일자'].isin(holidays), day_total['사용일자'] == labor_day],
    ['명절', '공휴일', '근로자의날'], default='평상')
day_total['주말'] = day_total['요일'].isin(['토', '일'])
normal = day_total[day_total['날종류'] == '평상']   # 공휴일·근로자의 날을 뺀 날


def holm(pvals):
    """Holm 보정 : 검정을 여러 번 하면 우연히 유의하게 나올 확률이 커지므로 p값을 보정 (Bonferroni보다 덜 보수적)"""
    p = np.asarray(pvals, dtype=float)
    adj, running = np.empty(len(p)), 0.0
    for rank, i in enumerate(np.argsort(p)):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(running, 1.0)
    return adj


def two_group(a, b, alternative='two-sided'):
    """독립인 두 집단 비교 : Welch t-검정, Mann-Whitney U 검정, 순열검정의 p값과 효과크기 Hedges' g
    - 순열검정 : 두 집단 라벨을 무작위로 9,999번 섞어서, 지금만큼 큰 차이가 우연히 나올 비율을 셈 (분포 가정 없음)
    - Hedges' g : 평균 차이를 표준편차 단위로 나타낸 값 (0.2 작음, 0.5 중간, 0.8 큼)
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    welch = stats.ttest_ind(a, b, equal_var=False, alternative=alternative).pvalue
    mw = stats.mannwhitneyu(a, b, alternative=alternative).pvalue
    perm = stats.permutation_test((a, b), lambda x, y, axis: x.mean(axis=axis) - y.mean(axis=axis),
                                  vectorized=True, alternative=alternative, n_resamples=9999,
                                  rng=np.random.default_rng(0)).pvalue
    sp = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    g = (a.mean() - b.mean()) / sp * (1 - 3 / (4 * (len(a) + len(b)) - 9))
    return {'n1': len(a), 'n2': len(b), '평균1': a.mean(), '평균2': b.mean(),
            'Welch p': welch, 'Mann-Whitney p': mw, '순열검정 p': perm, "Hedges' g": g}


def paired_compare(df, a, b):
    """날짜별로 짝지은 두 역 비교 (공휴일·근로자의 날 제외) : 전체/평일/주말 각각
    - 평균 차이와 95% 신뢰구간(부트스트랩), a가 더 많은 날의 비율, Wilcoxon 부호순위 검정 p값(양측)
    """
    df = df[~df['사용일자'].isin(off_days)]
    wkend = df['요일'].isin(['토', '일'])
    rows = []
    for label, part in [('전체', df), ('평일', df[~wkend]), ('주말', df[wkend])]:
        diff = (part[a] - part[b]).to_numpy(dtype=float)
        ci = stats.bootstrap((diff,), np.mean, n_resamples=9999, rng=np.random.default_rng(0)).confidence_interval
        rows.append({'구분': label, '일수': len(part), f'{a}-{b} 평균차': diff.mean(),
                     '95%CI 하한': ci.low, '95%CI 상한': ci.high,
                     f'{a}가 많은 날': (diff > 0).mean(), 'Wilcoxon p': stats.wilcoxon(diff).pvalue})
    return pd.DataFrame(rows).set_index('구분')


print(day_total['날종류'].value_counts())


# ===== 셀 1 : 가장 많이 이용한 날 =====
print('\n' + '=' * 30, '셀 1', '=' * 30)
# [추가 검정 1-1] 상위 10일 중 금요일이 9일 : 우연히 이럴 확률 (초기하분포)
n_days, n_fri = len(day_total), (day_total['요일'] == '금').sum()
top10_fri = (daily.head(10)['요일'] == '금').sum()
p_hyper = stats.hypergeom.sf(top10_fri - 1, n_days, n_fri, 10)
print(f'전체 {n_days}일 중 금요일 {n_fri}일, 상위 10일 중 금요일 {top10_fri}일 → 무작위로 뽑아 이렇게 될 확률 p={p_hyper:.1e}')

# [추가 검정 1-2] '쉬는 날 전날'은 평소보다 많을까?
# 요일·계절 효과를 빼려고, 같은 달 같은 요일 평상일(자기 자신 제외) 평균 대비 비율(지수)로 비교
wk = normal[~normal['주말']].copy()
g = wk.groupby(['연월', '요일'])['승하자총승객수']
wk['기대'] = (g.transform('sum') - wk['승하자총승객수']) / (g.transform('count') - 1)
wk['지수'] = wk['승하자총승객수'] / wk['기대']

one, three = pd.Timedelta(days=1), pd.Timedelta(days=3)
wk['쉬는날전날'] = wk['사용일자'].apply(
    lambda d: (d + one in off_days) or (d.dayofweek == 4 and d + three in off_days))   # 다음 날이 쉬는 날 / 금요일인데 월요일이 쉬는 날
print(wk.loc[wk['쉬는날전날'], ['사용일자', '요일', '승하자총승객수', '지수']].round({'지수': 3}).to_string(index=False))
res1 = two_group(wk.loc[wk['쉬는날전날'], '지수'], wk.loc[~wk['쉬는날전날'], '지수'], alternative='greater')
print('쉬는 날 전날 vs 다른 평일 (H1 : 전날이 더 많다) :', {k: round(v, 4) for k, v in res1.items()})

# [추가 검정 1-3] 5/3은 금요일 중에서도 튀는 날인가? (로버스트 z : 중앙값과 MAD 사용, |z|>3.5면 이상치)
fri = wk[wk['요일'] == '금'].set_index('사용일자')['승하자총승객수']
robust_z = (fri - fri.median()) / (1.4826 * stats.median_abs_deviation(fri))
print('금요일 로버스트 z 상위 5 :\n', robust_z.sort_values(ascending=False).head().round(2))


# ===== 셀 2 : 5월이 가장 많은가 =====
print('\n' + '=' * 30, '셀 2', '=' * 30)
# [추가 검정 2] 요일 구성·공휴일 효과를 뺀 뒤에도 월별 차이가 있을까?
# 평상일만 쓰고, 평일과 주말을 나누어 월별 하루 이용량을 비교 (Kruskal-Wallis + 5월 대 다른 달 사후검정)
rows = []
for label, part in [('평일', normal[~normal['주말']]), ('주말', normal[normal['주말']])]:
    groups = {m: gr['승하자총승객수'].to_numpy() for m, gr in part.groupby('연월')}
    h = stats.kruskal(*groups.values())
    eps2 = h.statistic / (len(part) - 1)   # 효과크기 epsilon² (0.01 작음, 0.08 중간, 0.26 이상 큼)
    print(f'[{label}] Kruskal-Wallis H={h.statistic:.2f}, p={h.pvalue:.2e}, epsilon²={eps2:.3f}')
    others = [m for m in groups if m != '2019-05']
    p_raw = [stats.mannwhitneyu(groups['2019-05'], groups[m]).pvalue for m in others]
    for m, p, pa in zip(others, p_raw, holm(p_raw)):
        rows.append({'구분': label, '비교': f'5월 vs {m[-2:]}월',
                     '5월 평균': groups['2019-05'].mean(), '상대 평균': groups[m].mean(),
                     '차이(%)': (groups['2019-05'].mean() / groups[m].mean() - 1) * 100,
                     'p': p, 'Holm 보정 p': pa})
month_test = pd.DataFrame(rows).set_index(['구분', '비교'])
print(month_test.round(4))
print(normal.groupby(['주말', '연월'])['승하자총승객수'].agg(['mean', 'count']).round(0))

fig, axes = plt.subplots(1, 2, figsize=(14, 4))
for ax, (label, part) in zip(axes, [('평일', normal[~normal['주말']]), ('주말', normal[normal['주말']])]):
    sns.boxplot(data=part, x='연월', y='승하자총승객수', ax=ax)
    ax.set_title(f'월별 하루 승하자총승객수 ({label}, 공휴일 제외)')
plt.tight_layout()
plt.show()


# ===== 셀 3 : 목요일이 가장 많은가 =====
print('\n' + '=' * 30, '셀 3', '=' * 30)
# [추가 검정 3] 같은 주 안에서 요일끼리 비교 (주 = 블록)
# 명절 주·봄 주처럼 주마다 전체 수준이 달라서, 같은 주 안에서 짝지어 비교해야 요일 효과만 볼 수 있음
# 공휴일·근로자의 날이 낀 주와 월~일이 다 갖춰지지 않은 주는 뺌
day_total['주'] = day_total['사용일자'].dt.to_period('W')   # 월요일 ~ 일요일
bad_weeks = day_total.loc[day_total['날종류'] != '평상', '주'].unique()
wk_tbl = (day_total[~day_total['주'].isin(bad_weeks)]
          .pivot_table(index='주', columns='요일', values='승하자총승객수')[week_order].dropna())

fr7 = stats.friedmanchisquare(*[wk_tbl[d] for d in week_order])
fr5 = stats.friedmanchisquare(*[wk_tbl[d] for d in week_order[:5]])
n_wk = len(wk_tbl)
print(f'완전한 주 {n_wk}개')
print(f'Friedman (7요일) : chi2={fr7.statistic:.1f}, p={fr7.pvalue:.1e}, Kendall W={fr7.statistic / (n_wk * 6):.3f}')
print(f'Friedman (평일 5요일) : chi2={fr5.statistic:.1f}, p={fr5.pvalue:.1e}, Kendall W={fr5.statistic / (n_wk * 4):.3f}')

# 주마다 평일 5일에 순위를 매김 (5 = 그 주에서 가장 많음)
ranks = wk_tbl[week_order[:5]].rank(axis=1)
print('평일 평균 순위 :', ranks.mean().round(2).to_dict())
print('그 주 평일 1위 횟수 :', wk_tbl[week_order[:5]].idxmax(axis=1).value_counts().to_dict())

# 사후검정 : 평일 10쌍 Wilcoxon 부호순위 (양측) + Holm 보정
pairs = [(a, b) for i, a in enumerate(week_order[:5]) for b in week_order[i + 1:5]]
p_raw = [stats.wilcoxon(wk_tbl[b] - wk_tbl[a]).pvalue for a, b in pairs]
dow_test = pd.DataFrame({
    '비교': [f'{b} vs {a}' for a, b in pairs],
    '평균차(%)': [((wk_tbl[b] / wk_tbl[a]) - 1).mean() * 100 for a, b in pairs],
    '뒤 요일이 많은 주': [f"{(wk_tbl[b] > wk_tbl[a]).sum()}/{n_wk}" for a, b in pairs],
    'p': p_raw, 'Holm 보정 p': holm(p_raw)}).set_index('비교')
print(dow_test.round(4))

fig, ax = plt.subplots(figsize=(8, 4))
(wk_tbl.div(wk_tbl[week_order[:5]].mean(axis=1), axis=0)).T.plot(ax=ax, color='gray', alpha=0.3, legend=False)
ax.plot(week_order, wk_tbl.div(wk_tbl[week_order[:5]].mean(axis=1), axis=0).mean(), color='red', marker='o', lw=2)
ax.set_title('주별 요일 패턴 (그 주 평일 평균 = 1, 회색 = 각 주, 빨강 = 평균)')
ax.grid(alpha=0.3)
plt.show()


# ===== 셀 4 : 일자별 그래프 =====
print('\n' + '=' * 30, '셀 4', '=' * 30)
# [추가 검정 4-1] 7일 주기 : 자기상관 (k일 전 값과의 상관계수)
s = day_total.set_index('사용일자')['승하자총승객수']
acf = pd.Series({k: s.autocorr(k) for k in range(1, 15)}, name='자기상관')
print(acf.round(3).to_dict())

# [추가 검정 4-2] 일별 이용량을 어떤 요인으로 얼마나 설명할 수 있나 (선형회귀 R², 요인 추가의 F-검정)
y = day_total['승하자총승객수'].to_numpy(dtype=float)
def fit(cols):
    X = pd.get_dummies(day_total[cols], drop_first=True, dtype=float)
    X.insert(0, '상수', 1.0)
    beta, *_ = np.linalg.lstsq(X.to_numpy(), y, rcond=None)
    return ((y - X.to_numpy() @ beta) ** 2).sum(), X.shape[1]

sst, n = ((y - y.mean()) ** 2).sum(), len(y)
models = [['요일'], ['요일', '날종류'], ['요일', '날종류', '연월']]
fits = [fit(cols) for cols in models]
rows = []
for i, (cols, (sse, k)) in enumerate(zip(models, fits)):
    row = {'모델': ' + '.join(cols), 'R²': 1 - sse / sst, '수정 R²': 1 - (sse / (n - k)) / (sst / (n - 1))}
    if i > 0:   # 앞 모델에 요인을 하나 더했을 때 설명력이 유의하게 늘었는지 (부분 F-검정)
        sse0, k0 = fits[i - 1]
        f = ((sse0 - sse) / (k - k0)) / (sse / (n - k))
        row.update({'추가 요인 F': f, '추가 요인 p': stats.f.sf(f, k - k0, n - k)})
    rows.append(row)
print(pd.DataFrame(rows).set_index('모델').round(4))

# [추가 검정 4-3] 쉬는 날의 이용량 = 같은 달 같은 요일 평상일 평균의 몇 배?
expect = normal.groupby(['연월', '요일'])['승하자총승객수'].mean().rename('평소평균')
off_tbl = day_total[day_total['날종류'] != '평상'].join(expect, on=['연월', '요일'])
off_tbl['평소대비'] = off_tbl['승하자총승객수'] / off_tbl['평소평균']
print(off_tbl[['사용일자', '요일', '날종류', '승하자총승객수', '평소대비']].round({'평소대비': 3}).to_string(index=False))
wkday_mean = normal[~normal['주말']].groupby('연월')['승하자총승객수'].mean()
for d in ['토', '일']:
    r = (normal[normal['요일'] == d].groupby('연월')['승하자총승객수'].mean() / wkday_mean).mean()
    print(f'참고) 평상 {d}요일 = 같은 달 평일의 {r:.3f}배')


# ===== 셀 5 : 가장 많이 타는 역 =====
print('\n' + '=' * 30, '셀 5', '=' * 30)
# [추가 검정 5] 역 기준 1위 잠실 vs 2위 강남 : 같은 날끼리 짝지어 비교
st_on = raw.groupby(['사용일자', '요일', '역명'], as_index=False)['승차총승객수'].sum()
st_on_wide = st_on.pivot_table(index=['사용일자', '요일'], columns='역명', values='승차총승객수').reset_index()
print(paired_compare(st_on_wide, '잠실', '강남').round(4))

# 날마다 승차 1위 역 (공휴일 제외, 평일/주말)
top_each = st_on[~st_on['사용일자'].isin(off_days)]
top_each = top_each.loc[top_each.groupby('사용일자')['승차총승객수'].idxmax()]
print(pd.crosstab(top_each['역명'], top_each['요일'].isin(['토', '일']).map({False: '평일', True: '주말'})))


# ===== 셀 6 : 노선별 역/요일 heatmap =====
print('\n' + '=' * 30, '셀 6', '=' * 30)
# [추가 검정 6] 역 단위 주말/평일 비율로 노선별 차이 검정
lines = [f'{i}호선' for i in range(1, 10)]
ln = raw[raw['노선명'].isin(lines) & ~raw['사용일자'].isin(off_days)]
ln = ln.groupby(['노선명', '역명', '사용일자', '요일'], as_index=False)['승차총승객수'].sum()
ln['주말'] = ln['요일'].isin(['토', '일'])
st_ratio = ln.pivot_table(index=['노선명', '역명'], columns='주말', values='승차총승객수', aggfunc='mean').dropna()
st_ratio.columns = ['평일', '주말']
st_ratio['주말비율'] = st_ratio['주말'] / st_ratio['평일']

print(st_ratio.groupby('노선명')['주말비율'].describe()[['count', '25%', '50%', '75%']].round(3))
h6 = stats.kruskal(*[gr['주말비율'] for _, gr in st_ratio.groupby('노선명')])
print(f'노선별 주말비율 Kruskal-Wallis : H={h6.statistic:.2f}, p={h6.pvalue:.2e}, epsilon²={h6.statistic / (len(st_ratio) - 1):.3f}')
grp_a = st_ratio.loc[['5호선', '7호선', '8호선'], '주말비율']
grp_b = st_ratio.loc[['1호선', '4호선'], '주말비율']
u6 = stats.mannwhitneyu(grp_a, grp_b)
print(f'5·7·8호선 역(n={len(grp_a)}, 중앙값 {grp_a.median():.3f}) vs 1·4호선 역(n={len(grp_b)}, 중앙값 {grp_b.median():.3f}) : Mann-Whitney p={u6.pvalue:.2e}')
rho = stats.spearmanr(st_ratio['평일'], st_ratio['주말비율'])
print(f'역 규모(평일 승차)와 주말비율의 Spearman 상관 : rho={rho.statistic:.3f}, p={rho.pvalue:.2e}')

# 역마다 평일 중 승차가 가장 많은 요일이 금요일인가? (무작위라면 1/5)
wd = ln[~ln['주말']].groupby(['노선명', '역명', '요일'])['승차총승객수'].mean().unstack()[week_order[:5]].dropna()
peak = wd.idxmax(axis=1)
bt = stats.binomtest((peak == '금').sum(), len(peak), 1 / 5, alternative='greater')
print('역별 평일 최대 요일 :', peak.value_counts().to_dict(), f'→ 금요일 비율 {bt.statistic:.1%}, 이항검정 p={bt.pvalue:.1e}')
print('금요일이 최대가 아닌 역 :', peak[peak != '금'].to_dict())

fig, ax = plt.subplots(figsize=(10, 4))
sns.boxplot(data=st_ratio.reset_index(), x='노선명', y='주말비율', order=lines, ax=ax)
ax.set_yscale('log')
ax.axhline(1, color='gray', ls='--')
ax.set_title('노선별 역 주말/평일 승차 비율 (로그 축, 공휴일 제외)')
plt.show()


# ===== 셀 7 : 1호선 하차 1위 =====
print('\n' + '=' * 30, '셀 7', '=' * 30)
# [추가 검정 7] 1호선 하차 1위 영등포 vs 2위 수원 : 같은 날끼리 짝지어 비교
l1 = raw[raw['노선명'] == '1호선'].groupby(['사용일자', '요일', '역명'], as_index=False)['하차총승객수'].sum()
l1_wide = l1.pivot_table(index=['사용일자', '요일'], columns='역명', values='하차총승객수').reset_index()
print(paired_compare(l1_wide, '영등포', '수원').round(4))

l1n = l1_wide[~l1_wide['사용일자'].isin(off_days)]
top_l1 = l1n.set_index(['사용일자', '요일']).idxmax(axis=1).reset_index(name='1위역')
print(pd.crosstab(top_l1['1위역'], top_l1['요일'].isin(['토', '일']).map({False: '평일', True: '주말'})))

# [추가 검정 7-2] 민감도 : 서울역은 노선명 보정이 날마다 다르게 됨
# 서울역에서 승차가 가장 큰 행(하루 약 5~7만 명)이 어떤 날은 1호선, 어떤 날은 4호선으로 붙어 있음
seoul = raw[raw['역명'] == '서울역']
big = seoul.loc[seoul.groupby('사용일자')['승차총승객수'].idxmax()].set_index('사용일자')
print('서울역에서 승차가 가장 큰 행의 노선명 :', big['노선명'].value_counts().to_dict())
print('서울역 행 수(하루) :', seoul.groupby('사용일자').size().value_counts().to_dict())

# 가정 : 서울역에서 가장 큰 행 = 1호선 서울역 (1호선 서울역은 KTX·광역 환승 거점)
l1_alt = l1_wide.set_index('사용일자').copy()
l1_alt['서울역'] = big['하차총승객수'].reindex(l1_alt.index)
alt_total = l1_alt.drop(columns='요일').sum().sort_values(ascending=False)
print('[가정 적용] 1호선 하차 상위 5 :\n', alt_total.head().round(0))
print(paired_compare(l1_alt.reset_index(), '서울역', '영등포').round(4))


# ===== 셀 8 : 2호선 승차 1위 =====
print('\n' + '=' * 30, '셀 8', '=' * 30)
# [추가 검정 8] 2호선 강남 vs 잠실 : 짝지어 비교 + '강남은 평일, 잠실은 주말' 이 맞는지 (상호작용 검정)
l2 = raw[raw['노선명'] == '2호선'].groupby(['사용일자', '요일', '역명'], as_index=False)['승차총승객수'].sum()
l2_wide = l2.pivot_table(index=['사용일자', '요일'], columns='역명', values='승차총승객수').reset_index()
print(paired_compare(l2_wide, '강남', '잠실').round(4))

l2n = l2_wide[~l2_wide['사용일자'].isin(off_days)]
wkend = l2n['요일'].isin(['토', '일'])
gap = l2n['강남'] - l2n['잠실']
u8 = stats.mannwhitneyu(gap[~wkend], gap[wkend], alternative='greater')
print(f'강남-잠실 차이 : 평일 평균 {gap[~wkend].mean():,.0f}명, 주말 평균 {gap[wkend].mean():,.0f}명 → Mann-Whitney(평일 > 주말) p={u8.pvalue:.1e}')
for st in ['강남', '잠실']:
    print(f'{st} 주말/평일 비율 : {l2n.loc[wkend, st].mean() / l2n.loc[~wkend, st].mean():.3f}')

top_l2 = l2n.set_index(['사용일자', '요일']).idxmax(axis=1).reset_index(name='1위역')
print(pd.crosstab(top_l2['1위역'], top_l2['요일'].isin(['토', '일']).map({False: '평일', True: '주말'})))


# ===== 셀 9 : 가설검정 1·2 보강 =====
print('\n' + '=' * 30, '셀 9', '=' * 30)
# [추가 검정 9] 가설검정 1·2 보강 : 순열검정·효과크기, 다중비교 보정, '평소' 기간을 바꿔도 결론이 같은지(민감도)
tests = {'설 연휴 - 터미널 3역': h1, **{f'{k} - {"·".join(v[0])}': h2[k] for k, v in spots.items()}}
rows = []
for name, df in tests.items():
    r = two_group(df.loc[df['구분'] == '기간', '지수'], df.loc[df['구분'] == '평소', '지수'], alternative='greater')
    rows.append({'검정': name, **r})
robust = pd.DataFrame(rows).set_index('검정')
robust['Mann-Whitney Holm p'] = holm(robust['Mann-Whitney p'])
print(robust.round(4))

# 민감도 : '평소'를 기간 앞쪽만 / 뒤쪽만 쓴 경우
windows = {
    '설 연휴 - 터미널 3역': (terminal, seol, {'원래(앞+뒤)': seol_base,
                                         '앞만(1/12~1/31)': lambda d: (d >= '2019-01-12') & (d <= '2019-01-31'),
                                         '뒤만(2/9~2/28)': lambda d: (d >= '2019-02-09') & (d <= '2019-02-28')}),
}
for k, (sts, (s, e)) in spots.items():
    windows[f'{k} - {"·".join(sts)}'] = (sts, lambda d, s=s, e=e: (d >= s) & (d <= e),
                                         {'원래(앞+뒤)': spring_base,
                                          '앞만(3/16~3/31)': lambda d: (d >= '2019-03-16') & (d <= '2019-03-31'),
                                          '뒤만(4/20~5/5)': lambda d: (d >= '2019-04-20') & (d <= '2019-05-05')})
rows = []
for name, (sts, period, bases) in windows.items():
    for bname, base in bases.items():
        df = share_index(sts, period, base)
        a, b = df.loc[df['구분'] == '기간', '지수'], df.loc[df['구분'] == '평소', '지수']
        rows.append({'검정': name, '평소 기간': bname, '기간 지수 평균': a.mean(),
                     'Mann-Whitney p': stats.mannwhitneyu(a, b, alternative='greater').pvalue})
print(pd.DataFrame(rows).set_index(['검정', '평소 기간']).round(4))


# ===== 셀 10 : 최종 가설 (경복궁) =====
print('\n' + '=' * 30, '셀 10', '=' * 30)
# 최종 가설 : 문화가 있는 날(매달 마지막 수요일, 4대궁·종묘 무료 개방)에 경복궁역 유동인구는 평소 수요일과 다르다
# - H0 : 차이 없음 / H1 : 차이 있음 (양측, 유의수준 0.05)
# - 비교 대상 : 공휴일·근로자의 날을 뺀 나머지 수요일 → 요일 효과가 저절로 통제됨
# - 지표 : 가설검정 공통의 비중 지수(전체 대비 비중 / 평소 수요일 평균 비중)와 실제 승하차 인원
wed_days = day_total.loc[(day_total['요일'] == '수') & (day_total['날종류'] == '평상'), '사용일자']
last_wed = wed_days[(wed_days + pd.Timedelta(days=7)).dt.month != wed_days.dt.month]
print('문화가 있는 날 :', last_wed.dt.strftime('%m-%d').tolist(), f'/ 나머지 수요일 {len(wed_days) - len(last_wed)}일')
culture = lambda d: d.isin(last_wed)
other_wed = lambda d: d.isin(wed_days) & ~d.isin(last_wed)

# 고궁 인근 역 : 경복궁(경복궁), 안국(창덕궁·창경궁), 시청(덕수궁), 종로3가(종묘)
palace = {'경복궁': ['경복궁'], '안국': ['안국'], '시청': ['시청'], '종로3가': ['종로3가']}
rows, h_final = [], {}
for name, sts in palace.items():
    df = share_index(sts, culture, other_wed)
    h_final[name] = df
    r_idx = two_group(df.loc[df['구분'] == '기간', '지수'], df.loc[df['구분'] == '평소', '지수'])
    r_cnt = two_group(df.loc[df['구분'] == '기간', '대상승하차'], df.loc[df['구분'] == '평소', '대상승하차'])
    rows.append({'역': name, '문화의날 지수': r_idx['평균1'], '문화의날 인원': r_cnt['평균1'],
                 '평소 수요일 인원': r_cnt['평균2'], '인원 Welch p': r_cnt['Welch p'],
                 '지수 Welch p': r_idx['Welch p'], '지수 Mann-Whitney p': r_idx['Mann-Whitney p'],
                 '지수 순열검정 p': r_idx['순열검정 p'], "지수 Hedges' g": r_idx["Hedges' g"]})
final = pd.DataFrame(rows).set_index('역')
final['지수 순열검정 Holm p'] = holm(final['지수 순열검정 p'])
print(final.round(4))

print('\n[역별 실제 승하차 변화율 (문화가 있는 날 / 평소 수요일)]')
print(station_change(list(palace), culture, other_wed))

# 계절 효과 통제 : 문화가 있는 날을 '같은 달의 다른 수요일' 평균과 비교 (6쌍, Wilcoxon 부호순위)
gb_w = st_day[(st_day['역명'] == '경복궁') & st_day['사용일자'].isin(wed_days)].copy()
gb_w['문화의날'] = gb_w['사용일자'].isin(last_wed)
gb_w['연월'] = gb_w['사용일자'].dt.strftime('%Y-%m')
same_month = gb_w[~gb_w['문화의날']].groupby('연월')['승하자총승객수'].mean()
culture_day = gb_w[gb_w['문화의날']].set_index('연월')['승하자총승객수']
month_ratio = (culture_day / same_month).rename('같은 달 다른 수요일 대비')
print('\n', month_ratio.round(3).to_dict())
print(f'평균 {month_ratio.mean():.3f}배, Wilcoxon p={stats.wilcoxon(np.log(month_ratio)).pvalue:.3f}')

gb = h_final['경복궁']
gb_wed = gb[gb['구분'] != '그 외'].copy()
print(gb_wed[['구분', '대상승하차', '지수']].round(3).to_string())
fig, ax = plt.subplots(figsize=(12, 4))
ax.bar(gb_wed.index.strftime('%m-%d'), gb_wed['지수'],
       color=np.where(gb_wed['구분'] == '기간', 'tomato', 'lightgray'))
ax.axhline(1, color='gray', ls='--')
ax.set_title('경복궁역 수요일별 비중 지수 (빨강 = 문화가 있는 날, 평소 수요일 평균 = 1)')
ax.tick_params(axis='x', rotation=45)
plt.show()
