# %% [markdown]
# 추가 분석1 테스트 스크립트 (성공한 셀만 노트북 [124] 아래에 붙여넣기)
# - [준비] 셀은 노트북에 이미 있는 변수(raw, dirpath, week_order, off_days, holm, two_group)를 재현하는 용도라 노트북에는 붙이지 않습니다.

# %% [준비] 노트북 변수 재현
import re

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# 테스트용 : 그래프를 화면 대신 파일로 저장
import os, itertools
_outdir = os.environ.get('TEST_OUT', '.')
_cnt = itertools.count(1)
plt.show = lambda: (plt.savefig(f'{_outdir}/fig{next(_cnt):02d}.png', dpi=80, bbox_inches='tight'), plt.close('all'))

dirpath = './rawfiles/'
week_order = ['월', '화', '수', '목', '금', '토', '일']
raw = pd.read_csv('./subway_raw.csv', parse_dates=['사용일자'])

seollal = pd.to_datetime(['2019-02-04', '2019-02-05', '2019-02-06'])
holidays = pd.to_datetime(['2019-01-01', '2019-03-01', '2019-05-06', '2019-06-06']).union(seollal)
labor_day = pd.Timestamp('2019-05-01')
off_days = holidays.union([labor_day])


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    adj, running = np.empty(len(p)), 0.0
    for rank, i in enumerate(np.argsort(p)):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(running, 1.0)
    return adj


def two_group(a, b, alternative='two-sided'):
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


# %% [0-1] 동별 20대 비중 (2019.01~06 평균)
pop_raw = pd.read_csv(dirpath + '201901~201906동별연령별인구수데이터(5세단위).csv', encoding='cp949')
pop_raw.columns = ['지역', '연령', '항목', '단위'] + list(pop_raw.columns[4:])
months = [c for c in pop_raw.columns if c.startswith('2019')]
pop_raw = pop_raw[pop_raw['항목'] == '총인구수[명]'].copy()
pop_raw['인구'] = pop_raw[months].apply(pd.to_numeric, errors='coerce').mean(axis=1)

# 동 행에는 구 이름이 없음 → '구' 행 다음에 소속 동이 나오는 순서를 이용해 구를 채움
gu_names = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
            '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
            '관악구', '서초구', '강남구', '송파구', '강동구']
pop_raw['구'] = pop_raw['지역'].where(pop_raw['지역'].isin(gu_names)).ffill()
dong_pop = pop_raw[~pop_raw['지역'].isin(gu_names + ['서울특별시'])]
dong_pop = dong_pop.pivot_table(index=['구', '지역'], columns='연령', values='인구', aggfunc='sum')
pop = pd.DataFrame({'총인구': dong_pop['계'], '20대인구': dong_pop['20 - 24세'] + dong_pop['25 - 29세']})
pop['20대비중'] = pop['20대인구'] / pop['총인구'] * 100
pop = pop.reset_index().rename(columns={'지역': '동'})
print(f'동 {len(pop)}개, 20대 비중 : 평균 {pop["20대비중"].mean():.1f}%, 최소 {pop["20대비중"].min():.1f}%, 최대 {pop["20대비중"].max():.1f}%')
print(pop.sort_values('20대비중', ascending=False).head().round(1).to_string(index=False))

# %% [0-2] 행정동 경계(2019.04.03) 불러오기 + 동 이름 맞추기
import json
from matplotlib.path import Path


def norm_dong(s):
    """동 이름 표기 통일 : '종로1.2.3.4가동' ↔ '종로1·2·3·4가동', '창신제1동' ↔ '창신1동', '홍제제1동' ↔ '홍제1동'"""
    s = re.sub(r'(?<!홍)제(\d[\d.·]*동)$', r'\1', s)       # '홍제1동'의 '제'는 이름의 일부라 남김
    return s.replace('.', '·').replace(' ', '')


# 경계 좌표(위경도)를 km 단위 평면 좌표로 근사 : 위도 1도 ≈ 111km, 경도 1도 ≈ 111km × cos(위도)
KX, KY = 111.0 * np.cos(np.radians(37.55)), 111.0
to_km = lambda lon, lat: np.column_stack([np.asarray(lon) * KX, np.asarray(lat) * KY])

with open(dirpath + 'seoul_hangjeongdong_20190403.geojson', encoding='utf-8') as f:
    features = json.load(f)['features']

bound = []
for ft in features:
    _, gu, dname = ft['properties']['adm_nm'].split()
    geom = ft['geometry']
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    rings = [to_km(*np.asarray(poly[0]).T) for poly in polys]            # 각 다각형의 바깥 테두리
    area = sum(abs(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[1:, 0], r[:-1, 1])) / 2 for r in rings)   # 신발끈 공식
    bound.append({'구': gu, '동키': norm_dong(dname), '경계동명': dname, 'paths': [Path(r) for r in rings],
                  'rings': rings, '면적km2': area})
bound = pd.DataFrame(bound)

pop['동키'] = pop['동'].map(norm_dong)
pop = pop.merge(bound[['구', '동키', '면적km2']], on=['구', '동키'], how='left')
print(f'경계 동 {len(bound)}개 / 인구 동 {len(pop)}개 / 이름이 안 맞는 동 {pop["면적km2"].isna().sum()}개')


def locate(xy):
    """점(km 좌표)들이 들어 있는 동의 번호 (bound 행 번호, 서울 밖이면 -1)"""
    idx = np.full(len(xy), -1)
    for i, paths in enumerate(bound['paths']):
        for pth in paths:
            ext = pth.get_extents()
            box = (xy[:, 0] >= ext.x0) & (xy[:, 0] <= ext.x1) & (xy[:, 1] >= ext.y0) & (xy[:, 1] <= ext.y1)
            cand = np.where(box & (idx < 0))[0]
            if len(cand):
                idx[cand[pth.contains_points(xy[cand])]] = i
    return idx


# %% [0-3] 역 → 행정동 배정 (역 좌표가 어느 동 경계 안에 있는지) + 동별 지하철 이용량
# 역 좌표 : 환승역은 노선별 좌표를 평균해 한 점으로
geo = pd.read_csv(dirpath + '지하철노선위경도정보2.csv')
geo = geo[geo['역지역'] == '수도권'].groupby('역이름')[['위도', '경도']].mean()

# 역 하루 평균 승하차 (역명 기준 = 환승역은 모든 노선 합산, 공휴일·명절·근로자의 날 제외)
st_day2 = (raw[~raw['사용일자'].isin(off_days)]
           .groupby(['사용일자', '역명'], as_index=False)[['승차총승객수', '하차총승객수', '승하자총승객수']].sum())
station = st_day2.groupby('역명')[['승차총승객수', '하차총승객수', '승하자총승객수']].mean()
station['역이름'] = [re.sub(r'\(.*\)', '', s).strip() for s in station.index]
station = station.groupby('역이름').sum()          # 괄호만 다른 같은 역 합치기
station = station.join(geo, how='left')
print('좌표 없는 역 :', station[station['위도'].isna()].index.tolist())
station = station.dropna(subset=['위도'])

station['xy'] = list(to_km(station['경도'], station['위도']))
loc = locate(np.vstack(station['xy']))
station['구'] = bound['구'].to_numpy()[loc]
station['동키'] = bound['동키'].to_numpy()[loc]
print(f"서울 밖 역 {(loc < 0).sum()}개 제외 → 서울 역 {(loc >= 0).sum()}개")
st_dong = station[loc >= 0].copy()

dong_use = st_dong.groupby(['구', '동키']).agg(역수=('승하자총승객수', 'size'),
                                               역목록=('승하자총승객수', lambda s: '·'.join(s.index)),
                                               이용량=('승하자총승객수', 'sum')).reset_index()
dong = pop.merge(dong_use, on=['구', '동키'], how='inner')
dong['1인당이용량'] = dong['이용량'] / dong['총인구']
print(f'역이 있는 동 {len(dong)}개 / 전체 동 {len(pop)}개, 역 수별 동 개수 : {dong["역수"].value_counts().sort_index().to_dict()}')
print(dong.sort_values('이용량', ascending=False).head(8)[['구', '동', '역목록', '이용량', '20대비중']].round(1).to_string(index=False))


# %% [공통] 유의성 별표 + 막대그래프 함수
def stars(p):
    """p값 → 유의성 표시 (*** p<0.001, ** p<0.01, * p<0.05, ns 유의하지 않음)"""
    return '***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else 'ns'


def bar_stars(ax, labels, values, pvals, ylabel, title, colors=None):
    """막대 위(음수면 아래)에 유의성 별표와 p값을 붙인 막대그래프"""
    values = list(values)
    bars = ax.bar(labels, values, color=colors if colors is not None else 'steelblue')
    for b, v, p in zip(bars, values, pvals):
        x = b.get_x() + b.get_width() / 2
        ax.annotate(f'p={p:.3g}', (x, v), xytext=(0, 3 if v >= 0 else -14), textcoords='offset points', ha='center', fontsize=8)
        ax.annotate(stars(p), (x, v), xytext=(0, 13 if v >= 0 else -30), textcoords='offset points', ha='center',
                    fontsize=14, fontweight='bold', color='crimson' if p < 0.05 else 'gray')
    ax.axhline(0, color='gray', lw=0.8)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    lo, hi = min(0, min(values)), max(0, max(values))
    ax.set_ylim(lo - (hi - lo) * 0.25, hi + (hi - lo) * 0.3)


# %% [1] 상관분석 : 20대 비중 ↔ 동 지하철 이용량
corr_rows = []
for label, y in [('이용량 (Spearman)', dong['이용량']), ('1인당 이용량 (Spearman)', dong['1인당이용량'])]:
    r = stats.spearmanr(dong['20대비중'], y)
    corr_rows.append({'분석': label, '상관계수': r.statistic, 'p': r.pvalue})
r = stats.pearsonr(dong['20대비중'], np.log10(dong['이용량']))
corr_rows.append({'분석': 'log10(이용량) (Pearson)', '상관계수': r.statistic, 'p': r.pvalue})
corr1 = pd.DataFrame(corr_rows).set_index('분석')
corr1['Holm p'] = holm(corr1['p'])
print(f'역이 있는 동 {len(dong)}개')
print(corr1.round(4))

fig, axes = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw={'width_ratios': [3, 2]})
ax = axes[0]
sns.regplot(data=dong.assign(log이용량=np.log10(dong['이용량'])), x='20대비중', y='log이용량', ax=ax,
            scatter_kws={'alpha': 0.6}, line_kws={'color': 'red'})
for _, row in pd.concat([dong.nlargest(5, '20대비중'), dong.nlargest(5, '이용량')]).drop_duplicates('동').iterrows():
    ax.annotate(row['동'], (row['20대비중'], np.log10(row['이용량'])), fontsize=8, xytext=(3, 3), textcoords='offset points')
ax.set_ylabel('log10(하루 평균 승하차)')
ax.set_title(f'동별 20대 비중 vs 지하철 이용량 (역이 있는 동 {len(dong)}개)')
ax.grid(alpha=0.3)
bar_stars(axes[1], ['이용량\n(Spearman)', '1인당 이용량\n(Spearman)', 'log 이용량\n(Pearson)'],
          corr1['상관계수'], corr1['Holm p'], '상관계수', '상관계수와 유의성 (Holm 보정 p)')
plt.tight_layout()
plt.show()

# %% [1-1] 비교 : log를 취하지 않은 원래 이용량으로 Pearson 상관
raw_rows = []
for label, y in [('이용량 (Pearson)', dong['이용량']), ('1인당 이용량 (Pearson)', dong['1인당이용량'])]:
    r = stats.pearsonr(dong['20대비중'], y)
    raw_rows.append({'분석': label, '상관계수': r.statistic, 'p': r.pvalue})
# 극단값 영향 확인 : 이용량 상위 5개 동을 뺐을 때
top5 = dong.nlargest(5, '이용량')
rest = dong.drop(top5.index)
r = stats.pearsonr(rest['20대비중'], rest['이용량'])
raw_rows.append({'분석': '이용량 (Pearson, 상위 5개 동 제외)', '상관계수': r.statistic, 'p': r.pvalue})
corr1_raw = pd.DataFrame(raw_rows).set_index('분석')
corr1_raw['Holm p'] = holm(corr1_raw['p'])
print('이용량 상위 5개 동 :', top5['동'].tolist())
print(f"이용량 분포 : 최소 {dong['이용량'].min():,.0f} / 중앙값 {dong['이용량'].median():,.0f} / 평균 {dong['이용량'].mean():,.0f} / 최대 {dong['이용량'].max():,.0f}명")
print(f"왜도 : 원래 값 {stats.skew(dong['이용량']):.2f} / log10 {stats.skew(np.log10(dong['이용량'])):.2f} (0이면 좌우 대칭)")
print(corr1_raw.round(4))

# 원래 값 Pearson과 앞의 log10 Pearson·Spearman 비교 (앞 셀의 corr1 사용)
cmp1 = pd.concat([corr1_raw[['상관계수', 'Holm p']],
                  corr1.loc[['log10(이용량) (Pearson)', '이용량 (Spearman)'], ['상관계수', 'Holm p']]])
print(cmp1.round(4))

fig, axes = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw={'width_ratios': [3, 2]})
ax = axes[0]
sns.regplot(data=dong, x='20대비중', y='이용량', ax=ax, scatter_kws={'alpha': 0.6}, line_kws={'color': 'red'})
for _, row in top5.iterrows():
    ax.annotate(row['동'], (row['20대비중'], row['이용량']), fontsize=8, xytext=(3, 3), textcoords='offset points')
ax.set_ylabel('하루 평균 승하차 (명, log 변환 없음)')
ax.set_title('동별 20대 비중 vs 지하철 이용량 (원래 값)')
ax.grid(alpha=0.3)
bar_stars(axes[1], ['원래 값\n(Pearson)', '1인당 원래 값\n(Pearson)', '원래 값\n상위 5개 동 제외', 'log10\n(Pearson)', '순위\n(Spearman)'],
          cmp1['상관계수'], cmp1['Holm p'], '상관계수', 'log 변환 유무에 따른 상관계수와 유의성',
          colors=['gray', 'gray', 'gray', 'steelblue', 'steelblue'])
plt.tight_layout()
plt.show()

# %% [2-1] 총인구 분포를 정규분포로 근사하고, 중심(평균) ±20% 구간의 동 선택
mu, sd = dong['총인구'].mean(), dong['총인구'].std()
lo, hi = mu * 0.8, mu * 1.2
sw = stats.shapiro(dong['총인구'])
print(f'총인구 평균 {mu:,.0f}명, 표준편차 {sd:,.0f}명 → 비교 구간 {lo:,.0f} ~ {hi:,.0f}명')
print(f'Shapiro-Wilk 정규성 검정 p={sw.pvalue:.3g} (참고 : p<0.05면 정규분포와 차이가 있음)')
similar = dong[dong['총인구'].between(lo, hi)].copy()
print(f'구간 안의 동 {len(similar)}개 (전체의 {len(similar) / len(dong):.0%})')

fig, ax = plt.subplots(figsize=(10, 4))
ax.hist(dong['총인구'], bins=30, density=True, color='lightgray', edgecolor='white', label='동별 총인구')
xs = np.linspace(dong['총인구'].min(), dong['총인구'].max(), 300)
ax.plot(xs, stats.norm.pdf(xs, mu, sd), color='navy', lw=2, label=f'정규분포 근사 (평균 {mu:,.0f}, 표준편차 {sd:,.0f})')
ax.axvspan(lo, hi, color='orange', alpha=0.25, label=f'평균 ±20% ({lo:,.0f} ~ {hi:,.0f}명, {len(similar)}개 동)')
ax.axvline(mu, color='navy', ls='--')
ax.set_xlabel('동 총인구 (명)')
ax.set_title('역이 있는 동의 총인구 분포')
ax.legend()
plt.show()

# %% [2-2] 총인구가 비슷한 동 중 20대 비중 상위 10 vs 하위 10 : 평균 지하철 이용량 비교
top10 = similar.nlargest(10, '20대비중')
bot10 = similar.nsmallest(10, '20대비중')
cols = ['구', '동', '총인구', '20대비중', '역목록', '이용량']
print('[상위 10]\n', top10[cols].round(1).to_string(index=False))
print('[하위 10]\n', bot10[cols].round(1).to_string(index=False))
print(f"총인구 평균 : 상위 {top10['총인구'].mean():,.0f}명 / 하위 {bot10['총인구'].mean():,.0f}명 "
      f"(Mann-Whitney p={stats.mannwhitneyu(top10['총인구'], bot10['총인구']).pvalue:.3f})")

res2 = pd.DataFrame({col: two_group(top10[col], bot10[col]) for col in ['이용량', '1인당이용량']}).T
print(res2.round(4))

fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
for ax, col, unit in zip(axes, ['이용량', '1인당이용량'], ['하루 평균 승하차 (명)', '주민 1명당 하루 승하차']):
    data = [top10[col], bot10[col]]
    means = [d.mean() for d in data]
    ci = [stats.t.ppf(0.975, len(d) - 1) * d.std() / np.sqrt(len(d)) for d in data]
    ax.bar(['20대 비중 상위 10', '20대 비중 하위 10'], means, yerr=ci, capsize=6, color=['tomato', 'steelblue'], alpha=0.8)
    for i, d in enumerate(data):
        ax.scatter(i + np.random.default_rng(i).uniform(-0.15, 0.15, len(d)), d, color='black', s=12, zorder=3)
    p, g = res2.loc[col, 'Mann-Whitney p'], res2.loc[col, "Hedges' g"]
    top = max(max(d.max() for d in data), max(m + c for m, c in zip(means, ci))) * 1.05
    ax.plot([0, 0, 1, 1], [top, top * 1.03, top * 1.03, top], color='black')
    ax.text(0.5, top * 1.09, stars(p), ha='center', fontsize=16, fontweight='bold', color='crimson' if p < 0.05 else 'gray')
    ax.text(0.5, top * 1.05, f"Mann-Whitney p={p:.3g}, Hedges' g={g:.2f}", ha='center', fontsize=9)
    ax.set_ylim(0, top * 1.25)
    ax.set_ylabel(unit)
    ax.set_title(f'{col} 평균 (오차막대 = 95% 신뢰구간, 점 = 각 동)')
plt.tight_layout()
plt.show()

# %% [2-3] 민감도 : 인구 구간 폭(±10/20/30%)과 그룹 크기(10/15개)를 바꿔도 결론이 같은가
sens = []
for w in [0.1, 0.2, 0.3]:
    part = dong[dong['총인구'].between(mu * (1 - w), mu * (1 + w))]
    for k in [10, 15]:
        if len(part) < 2 * k:
            continue
        a, b = part.nlargest(k, '20대비중')['이용량'], part.nsmallest(k, '20대비중')['이용량']
        sens.append({'구간': f'±{w:.0%}', '그룹 크기': k, '구간 동 수': len(part),
                     '상위 평균': a.mean(), '하위 평균': b.mean(), '차이(%)': (a.mean() / b.mean() - 1) * 100,
                     'Mann-Whitney p': stats.mannwhitneyu(a, b).pvalue})
sens = pd.DataFrame(sens)
print(sens.round(3).to_string(index=False))

fig, ax = plt.subplots(figsize=(10, 4))
bar_stars(ax, [f"{r['구간']} / {r['그룹 크기']}개" for _, r in sens.iterrows()], sens['차이(%)'], sens['Mann-Whitney p'],
          '상위 평균 / 하위 평균 - 1 (%)', '민감도 : 20대 비중 상위 그룹의 이용량 차이(%)와 유의성')
plt.show()

# %% [3] 한계 : 동 내 상가 수와 20대 비중, 지하철 이용량의 상관
# 상가 좌표를 2019년 동 경계에 넣어 동별 상가 수를 셈 (2025년 동 이름 대신 위치 사용)
store = pd.read_csv(dirpath + '소상공인시장진흥공단_상가(상권)정보_서울_201903.csv', usecols=['위도', '경도'])
s_loc = locate(to_km(store['경도'], store['위도']))
print(f'상가 {len(store):,}개 중 서울 동 경계 안 {(s_loc >= 0).sum():,}개')
cnt = pd.Series(s_loc[s_loc >= 0]).value_counts()
bound['상가수'] = bound.index.map(cnt).fillna(0).astype(int)
dong = dong.drop(columns=['상가수'], errors='ignore').merge(bound[['구', '동키', '상가수']], on=['구', '동키'])
print(f"역이 있는 동 {len(dong)}개의 상가 수 : 최소 {dong['상가수'].min():,} / 중앙값 {dong['상가수'].median():,.0f} / 최대 {dong['상가수'].max():,}개")
print(dong.nlargest(5, '상가수')[['구', '동', '상가수', '20대비중', '이용량']].round(1).to_string(index=False))

rows = []
for label, y in [('상가 수 ↔ 20대 비중', dong['20대비중']), ('상가 수 ↔ 지하철 이용량', dong['이용량'])]:
    r = stats.spearmanr(dong['상가수'], y)
    rows.append({'분석': label, '상관계수': r.statistic, 'p': r.pvalue})
corr3 = pd.DataFrame(rows).set_index('분석')
corr3['Holm p'] = holm(corr3['p'])
print(corr3.round(4))

fig, axes = plt.subplots(1, 3, figsize=(18, 5), gridspec_kw={'width_ratios': [2, 2, 1.3]})
for ax, col, ylabel in [(axes[0], '20대비중', '20대 비중 (%)'), (axes[1], '이용량', '하루 평균 승하차 (명, log 축)')]:
    sns.regplot(x=np.log10(dong['상가수']), y=dong[col] if col == '20대비중' else np.log10(dong[col]), ax=ax,
                scatter_kws={'alpha': 0.6}, line_kws={'color': 'red'})
    for _, row in dong.nlargest(5, '상가수').iterrows():
        yv = row[col] if col == '20대비중' else np.log10(row[col])
        ax.annotate(row['동'], (np.log10(row['상가수']), yv), fontsize=8, xytext=(3, 3), textcoords='offset points')
    ax.set_xlabel('log10(동 내 상가 수)')
    ax.set_ylabel(ylabel if col == '20대비중' else 'log10(하루 평균 승하차)')
    ax.set_title(f"상가 수 vs {'20대 비중' if col == '20대비중' else '지하철 이용량'} (ρ = {corr3.iloc[0 if col == '20대비중' else 1]['상관계수']:.3f})")
    ax.grid(alpha=0.3)
bar_stars(axes[2], ['상가 수\n↔ 20대 비중', '상가 수\n↔ 지하철 이용량'], corr3['상관계수'], corr3['Holm p'],
          'Spearman 상관계수', '상관계수와 유의성 (Holm 보정 p)', colors=['tomato', 'darkorange'])
plt.tight_layout()
plt.show()

# %% [4] 참고 : 동 경계선에서 100m 안쪽에 있는 역 명단
def seg_dist(pt, ring):
    """점과 다각형 테두리(선분들) 사이의 최단 거리 (km)"""
    a, b = ring[:-1], ring[1:]
    ab = b - a
    t = np.clip(((pt - a) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1)
    return np.hypot(*(a + ab * t[:, None] - pt).T).min()


near_rows = []
for name, r in st_dong.iterrows():
    own = bound.index[(bound['구'] == r['구']) & (bound['동키'] == r['동키'])][0]
    d_own = min(seg_dist(r['xy'], ring) for ring in bound.at[own, 'rings']) * 1000
    if d_own > 100:
        continue
    # 가장 가까운 이웃 동 (경계선 건너편 동)
    d_other = {i: min(seg_dist(r['xy'], ring) for ring in rings) * 1000
               for i, rings in bound['rings'].items() if i != own}
    j = min(d_other, key=d_other.get)
    near_rows.append({'역': name, '구': r['구'], '배정 동': bound.at[own, '경계동명'], '경계까지(m)': round(d_own),
                      '가장 가까운 이웃 동': f"{bound.at[j, '구']} {bound.at[j, '경계동명']}" if d_other[j] - d_own < 20 else '(서울시 경계)',
                      '하루 평균 승하차': round(r['승하자총승객수'])})
near_bd = pd.DataFrame(near_rows).sort_values('경계까지(m)').reset_index(drop=True)
near_bd.index += 1
print(f'동 경계선에서 100m 안쪽 역 : {len(near_bd)}개 / 서울 역 {len(st_dong)}개')
near_bd
