"""교재 데이터 상관 분석 9개. 결과는 화면에만 출력하고 파일을 만들지 않는다.
보고서 p2_bus_prot2/reports/md/p2_교재데이터_상관분석_보고서의 숫자가 여기서 나온다. 그림은 scheme_corr9_figs.py.
입력 : p2/scheme 1.1(승하차), 1.3, 1.4, p2/tools/_work/prot2_mv_cache.pkl(1.2 집계 캐시, 읽기만. 없으면 mv_cache.py)
정의는 prot2 노트북(cells_code.py)과 같게 맞췄다 : STAR=1.5, 10대, 출퇴근 지수, 노선 유형."""
import pickle
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 200)
pd.set_option('display.width', 220)

P2 = Path(__file__).resolve().parents[2]
SCHEME = P2 / 'scheme'
RNG = np.random.default_rng(20261105)
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
GU_CODE = {11000 + 10 * (i + 1): g for i, g in enumerate(GU)}
N_DAYS, N_WEEKDAYS, STAR = 30, 21, 1.5
WEEK = ['월', '화', '수', '목', '금', '토', '일']
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))


def title(s):
    print(f'\n=== {s} ===')


def route_type(no):
    if no.startswith('N'):
        return '심야'
    if re.match(r'^[가-힣]+\d+', no):
        return '마을'
    if re.fullmatch(r'\d{3}[A-Z]?', no):
        return '간선'
    if re.fullmatch(r'9\d{3}[A-Z]?', no):
        return '광역'
    if re.fullmatch(r'\d{4}[A-Z]?', no):
        return '지선'
    return '기타'


def bh(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = p[order] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1].clip(max=1)
    out = np.empty(len(p))
    out[order] = q
    return out


def partial_spearman(x, y, controls):
    rx, ry = stats.rankdata(x), stats.rankdata(y)
    Z = np.column_stack([np.ones(len(x))] + [stats.rankdata(c) for c in controls])
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    r = np.corrcoef(res(rx), res(ry))[0, 1]
    df = len(x) - 2 - len(controls)
    return r, 2 * stats.t.sf(abs(r * np.sqrt(df / (1 - r ** 2))), df)


def gu_row(name, x, y, control=None):
    """구 25개 상관 한 줄 : Pearson, Spearman, 구 1개씩 뺀 범위, 중구·강남 뺀 값, 인구 통제 편상관."""
    r, pr = stats.pearsonr(x, y)
    rho, ps = stats.spearmanr(x, y)
    loo = pd.Series({g: stats.spearmanr(x.drop(g), y.drop(g))[0] for g in GU})
    keep = ~x.index.isin(['중구', '강남구'])
    row = {'후보': name, 'r': r, 'p(r)': pr, 'ρ': rho, 'p(ρ)': ps, '1개 뺀 ρ 최소': loo.min(), '최소 때 뺀 구': loo.idxmin(),
           '1개 뺀 ρ 최대': loo.max(), '중구·강남 뺀 ρ': stats.spearmanr(x[keep], y[keep])[0]}
    if control is not None:
        row['인구 통제 ρ'], row['p(통제)'] = partial_spearman(x, y, [control])
    return row


# ── 자료 ──────────────────────────────────────────────────
raw = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  dtype={'버스정류장ARS번호': str, '노선번호': str})
raw = raw[raw['버스정류장ARS번호'] != '~'].copy()
raw['앞두자리'] = pd.to_numeric(raw['버스정류장ARS번호'].str[:2], errors='coerce')
raw['유형'] = raw['노선번호'].map(route_type)
raw['요일'] = pd.to_datetime(raw['사용일자'].astype(str)).dt.dayofweek.map(dict(enumerate(WEEK)))
bus = raw[raw['앞두자리'].between(1, 25)].copy()
bus['자치구'] = bus['앞두자리'].astype(int).map(lambda i: GU[i - 1])
days_by_wd = raw.drop_duplicates('사용일자')['요일'].value_counts().reindex(WEEK)
print('요일별 날짜 수 :', days_by_wd.to_dict())

gu_tbl = pd.DataFrame({'승차': bus.groupby('자치구')['승차총승객수'].sum() / N_DAYS,
                       '하차': bus.groupby('자치구')['하차총승객수'].sum() / N_DAYS}).reindex(GU)

ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
print('주민등록 기간 :', ppl['기간'].iloc[0])
ppl = ppl[ppl['자치구'].isin(GU)].set_index('자치구').reindex(GU)
gu_tbl['인구'] = num(ppl['계'])
gu_tbl['고령 비율'] = num(ppl['65세이상고령자']) / gu_tbl['인구']

b_raw = pd.read_csv(SCHEME / '1.4 business_type.csv', encoding='utf-8-sig', header=None, dtype=str)
biz = b_raw.iloc[3:].set_axis(['자치구', '동'] + [f'{u}_{k}' for u, k in zip(b_raw.iloc[1, 2:], b_raw.iloc[2, 2:])],
                              axis=1).reset_index(drop=True)
BIZ_COLS = list(biz.columns[2:])
biz[BIZ_COLS] = biz[BIZ_COLS].replace('-', '0').apply(num)
biz_gu = biz[biz['동'] == '소계'].set_index('자치구')[BIZ_COLS].reindex(GU)
JOB = [c for c in BIZ_COLS if c.endswith('종사자수')]
JOB_NO_TRANS = [c for c in JOB if not c.startswith(('택시', '용달'))]
print('업종 종사자 열 :', len(JOB), '/ 택시·용달 뺀 열 :', len(JOB_NO_TRANS))

cache = pickle.load(open(P2 / 'tools' / '_work' / 'prot2_mv_cache.pkl', 'rb'))
arr, od = cache['arr'], cache['od']
for df in (arr, od):
    df['인원'] = df['값'] + STAR * df['별']
    df['시간합'] = df['시간값'] + STAR * df['시간별']
    df['평일'] = df['요일'].isin(WEEK[:5])
arr['자치구'] = arr['도착'].map(GU_CODE)
print('나이 값 :', [int(a) for a in sorted(arr['나이'].unique())], '/ 이동유형 :', sorted(arr['이동유형'].unique()))
print(f"서울 도착 '*' 인원 몫 : {STAR * arr['별'].sum() / arr['인원'].sum():.2%}, 하루 평균 도착 {arr['인원'].sum() / N_DAYS:,.0f}명")


def arrivals(mask=None, days=N_DAYS):
    d = arr if mask is None else arr[mask]
    return d.groupby('자치구')['인원'].sum().reindex(GU, fill_value=0) / days


main = []  # 9개 후보의 대표 값(BH 보정용)

# ── 1. 구×요일 ────────────────────────────────────────────
title('1. 구×요일 (175) : 도착 유동 → 승차')
wd_total = arr.groupby('요일')['인원'].sum().reindex(WEEK)
print('요일별 도착 합 ÷ 날짜 수 (합계 자료인지 확인, 금·토만 5일) :')
print((wd_total / days_by_wd).round(0).astype(int).to_dict())
flow = (arr.groupby(['자치구', '요일'])['인원'].sum().unstack().reindex(GU)[WEEK] / days_by_wd)
board = (bus.groupby(['자치구', '요일'])['승차총승객수'].sum().unstack().reindex(GU)[WEEK] / days_by_wd)
lf, lb = np.log(flow), np.log(board)
two_way = lambda m: m.sub(m.mean(axis=1), axis=0).sub(m.mean(axis=0), axis=1).add(m.values.mean())
wf1, wb1 = lf.sub(lf.mean(axis=1), axis=0), lb.sub(lb.mean(axis=1), axis=0)
wf2, wb2 = two_way(lf), two_way(lb)
pool_r, _ = stats.pearsonr(lf.values.ravel(), lb.values.ravel())
pool_rho, _ = stats.spearmanr(flow.values.ravel(), board.values.ravel())
r1 = np.corrcoef(wf1.values.ravel(), wb1.values.ravel())[0, 1]
r2 = np.corrcoef(wf2.values.ravel(), wb2.values.ravel())[0, 1]


def within_perm(wx, wy, n=10000):
    """구마다 요일 값을 섞어 구 안 상관의 기준선을 만든다."""
    x, y = wx.values, wy.values
    obs = np.corrcoef(x.ravel(), y.ravel())[0, 1]
    perm = np.empty(n)
    for i in range(n):
        idx = np.argsort(RNG.random(x.shape), axis=1)
        perm[i] = np.corrcoef(np.take_along_axis(x, idx, axis=1).ravel(), y.ravel())[0, 1]
    return obs, (np.sum(np.abs(perm) >= abs(obs)) + 1) / (n + 1), np.percentile(perm, [2.5, 97.5])


obs1, p1, band1 = within_perm(wf1, wb1)
obs2, p2, band2 = within_perm(wf2, wb2)
per_gu = pd.Series({g: np.corrcoef(lf.loc[g], lb.loc[g])[0, 1] for g in GU})
weekday_only = [d for d in WEEK[:5]]
wd_lf, wd_lb = lf[weekday_only], lb[weekday_only]
r_wd = np.corrcoef(wd_lf.sub(wd_lf.mean(axis=1), axis=0).values.ravel(),
                   wd_lb.sub(wd_lb.mean(axis=1), axis=0).values.ravel())[0, 1]
print(f'합친 상관(구 차이 포함) : log r = {pool_r:.3f}, ρ = {pool_rho:.3f}')
print(f'구 평균 뺀 r = {r1:.3f} (순열 p = {p1:.4f}, 기준선 95% {band1[0]:.3f}–{band1[1]:.3f})')
print(f'구·요일 평균 뺀 r = {r2:.3f} (순열 p = {p2:.4f}, 기준선 95% {band2[0]:.3f}–{band2[1]:.3f})')
print(f'평일 5일만, 구 평균 뺀 r = {r_wd:.3f}')
print(f'구별 r(7개 점) 중앙값 {per_gu.median():.3f}, 최소 {per_gu.min():.3f}({per_gu.idxmin()}), 최대 {per_gu.max():.3f}({per_gu.idxmax()})')
wk_ratio = pd.DataFrame({'유동 주말÷평일': flow[['토', '일']].mean(axis=1) / flow[WEEK[:5]].mean(axis=1),
                         '승차 주말÷평일': board[['토', '일']].mean(axis=1) / board[WEEK[:5]].mean(axis=1)})
print('서울 요일별 유동·승차(월요일 = 1) :')
print(pd.DataFrame({'유동': flow.sum() / flow.sum()['월'], '승차': board.sum() / board.sum()['월']}).round(3).T.to_string())
rho_wk, p_wk = stats.spearmanr(wk_ratio['유동 주말÷평일'], wk_ratio['승차 주말÷평일'])
print(f'구별 주말÷평일 비율끼리 ρ = {rho_wk:.3f} (p = {p_wk:.4f})')
print(wk_ratio.sort_values('승차 주말÷평일').round(3).iloc[[0, 1, 2, -3, -2, -1]].to_string())
main.append({'후보': '1 구×요일 유동→승차', '값': r2, '값 종류': '구·요일 평균 뺀 r', 'p': p2})

# ── 2–7. 구 단위 ──────────────────────────────────────────
pop = gu_tbl['인구']
rows = []
TEEN_VALUES = [a for a in sorted(arr['나이'].unique()) if 10 <= a < 20]
print('\n10대로 쓴 나이 값 :', TEEN_VALUES)

y2 = arrivals(arr['이동유형'].str.endswith('W') & arr['평일'] & arr['도착시간'].between(7, 9), N_WEEKDAYS)
x2 = biz_gu[JOB].sum(axis=1)
x2b = biz_gu[JOB_NO_TRANS].sum(axis=1)
rows.append(gu_row('2 업종 종사자(10개) → 평일 7–9시 W 도착', x2, y2, pop))
rows.append(gu_row('2-보조 택시·용달 뺀 종사자(8개) → 같은 Y', x2b, y2, pop))

y3 = arrivals(arr['나이'].isin(TEEN_VALUES) & arr['평일'] & arr['도착시간'].between(16, 22)
              & arr['이동유형'].str.endswith('E'), N_WEEKDAYS)
x3 = biz_gu['일반 교과 학원_사업체수']
rows.append(gu_row('3 학원 수 → 10대 평일 16–22시 E 도착', x3, y3, pop))
rows.append(gu_row('3-보조 학원 종사자 → 같은 Y', biz_gu['일반 교과 학원_종사자수'], y3, pop))

NIGHT = [23, 0, 1, 2, 3, 4]
y4 = arrivals(arr['도착시간'].isin(NIGHT))
x4 = biz_gu['기타주점업_사업체수']
rows.append(gu_row('4 주점 수 → 23–4시 도착', x4, y4, pop))
y4b = arrivals(arr['도착시간'].isin(NIGHT) & arr['요일'].isin(['금', '토']), int(days_by_wd[['금', '토']].sum()))
rows.append(gu_row('4-보조 주점 수 → 금·토 23–4시 도착', x4, y4b, pop))
y4c = y4 / arrivals()
rows.append(gu_row('4-보조 주점 수 → 23–4시 몫(야간÷전체)', x4, y4c, pop))

rows.append(gu_row('5 거주 인구 → 승차', pop, gu_tbl['승차']))

maeul = bus[bus['유형'] == '마을'].groupby('자치구')['승차총승객수'].sum().reindex(GU, fill_value=0)
y6 = maeul / bus.groupby('자치구')['승차총승객수'].sum().reindex(GU)
rows.append(gu_row('6 65세 이상 비율 → 마을버스 승차 비율', gu_tbl['고령 비율'], y6, pop))

am, pm = arrivals(arr['도착시간'].between(7, 9)), arrivals(arr['도착시간'].between(17, 19))
x7 = (am - pm) / (am + pm)
y7 = gu_tbl['승차'] / gu_tbl['하차']
rows.append(gu_row('7 출퇴근 지수 → 승차÷하차', x7, y7, pop))

t = pd.DataFrame(rows).set_index('후보')
title('2–7. 구 25개 상관')
print(t.round(3).to_string())

for name, key in [('2 업종 종사자→출근 도착', '2 업종 종사자(10개) → 평일 7–9시 W 도착'), ('3 학원→10대 저녁 도착', '3 학원 수 → 10대 평일 16–22시 E 도착'),
                  ('4 주점→심야 도착', '4 주점 수 → 23–4시 도착'), ('5 인구→승차', '5 거주 인구 → 승차'),
                  ('6 고령 비율→마을 승차 비율', '6 65세 이상 비율 → 마을버스 승차 비율'), ('7 출퇴근 지수→승차÷하차', '7 출퇴근 지수 → 승차÷하차')]:
    main.append({'후보': name, '값': t.loc[key, 'ρ'], '값 종류': 'Spearman ρ', 'p': t.loc[key, 'p(ρ)']})

title('4 추가 : 23–4시 도착을 도착지(H 집, W 직장·학교, E 기타)로 나눔. 결과를 보고 더한 탐색 검정')
night = arr[arr['도착시간'].isin(NIGHT)].assign(도착지=lambda d: d['이동유형'].str[-1])
print('도착지 구성 :', (night.groupby('도착지')['인원'].sum() / night['인원'].sum()).round(3).to_dict())
night_rows = []
for name, mask in [('집(H)', night['도착지'] == 'H'), ('직장·학교(W)', night['도착지'] == 'W'), ('기타(E)', night['도착지'] == 'E'),
                   ('집 뺀(W+E)', night['도착지'] != 'H')]:
    night_rows.append(gu_row(name, x4, night[mask].groupby('자치구')['인원'].sum().reindex(GU) / N_DAYS, pop))
print(pd.DataFrame(night_rows).set_index('후보').round(3).to_string())
y4d = night[night['도착지'] != 'H'].groupby('자치구')['인원'].sum().reindex(GU) / N_DAYS / arrivals()
rho4d, p4d = stats.spearmanr(x4, y4d)
print(f'주점 수 vs 집 뺀 심야 도착 ÷ 전체 도착 : ρ = {rho4d:.3f} (p = {p4d:.4f})')

title('2–7. 구별 값 상하위')
show = pd.DataFrame({'종사자': x2, 'W출근도착': y2, '학원': x3, '10대E도착': y3, '주점': x4, '심야도착': y4, '심야몫': y4c,
                     '인구': pop, '승차': gu_tbl['승차'], '고령비율': gu_tbl['고령 비율'], '마을비율': y6, '출퇴근지수': x7, '승차÷하차': y7})
print(show.round({'종사자': 0, 'W출근도착': 0, '10대E도착': 0, '심야도착': 0, '심야몫': 4, '승차': 0, '고령비율': 3, '마을비율': 3,
                  '출퇴근지수': 3, '승차÷하차': 3}).to_string())

# ── 8. 구 쌍 ──────────────────────────────────────────────
title('8. 구 쌍 : 평균 이동 시간 → 이동 인구')
s_od = od[(od['출발'] > 0) & (od['도착'] > 0) & (od['출발'] != od['도착'])]
g = s_od.groupby(['출발', '도착'])[['인원', '시간합']].sum()
g['평균 시간'] = g['시간합'] / g['인원']
g['하루 인원'] = g['인원'] / N_DAYS
print(f'구 쌍 수 {len(g)}, 평균 시간 범위 {g["평균 시간"].min():.1f}–{g["평균 시간"].max():.1f}분, 하루 인원 중앙값 {g["하루 인원"].median():,.0f}')
rho8, p8_asym = stats.spearmanr(g['평균 시간'], g['하루 인원'])
r8, _ = stats.pearsonr(np.log(g['평균 시간']), np.log(g['하루 인원']))
slope8 = np.polyfit(np.log(g['평균 시간']), np.log(g['하루 인원']), 1)[0]

codes = sorted(GU_CODE)
idx = {c: i for i, c in enumerate(codes)}
T = np.full((25, 25), np.nan)
V = np.full((25, 25), np.nan)
for (o, d), row in g.iterrows():
    T[idx[o], idx[d]] = row['평균 시간']
    V[idx[o], idx[d]] = row['하루 인원']
off = ~np.eye(25, dtype=bool)
rank_v = stats.rankdata(V[off])


def qap(n=5000):
    obs = stats.spearmanr(T[off], V[off])[0]
    perm = np.empty(n)
    for i in range(n):
        pi = RNG.permutation(25)
        perm[i] = np.corrcoef(stats.rankdata(T[np.ix_(pi, pi)][off]), rank_v)[0, 1]
    return obs, (np.sum(np.abs(perm) >= abs(obs)) + 1) / (n + 1)


obs8, p8 = qap()
# 구 크기를 뺀 값 : 출발 구·도착 구 고정 효과
dd = g.reset_index()
X = pd.get_dummies(dd['출발'].astype(str), prefix='o', drop_first=True, dtype=float).join(
    pd.get_dummies(dd['도착'].astype(str), prefix='d', drop_first=True, dtype=float))
X.insert(0, 'logt', np.log(dd['평균 시간']))
X.insert(0, 'c', 1.0)
ylog = np.log(dd['하루 인원'])
beta, *_ = np.linalg.lstsq(X.values, ylog.values, rcond=None)
res = ylog.values - X.values @ beta
r2_fe = 1 - (res ** 2).sum() / ((ylog - ylog.mean()) ** 2).sum()
print(f'ρ = {obs8:.3f} (QAP 순열 p = {p8:.4f}, 일반 p = {p8_asym:.2e}), log–log r = {r8:.3f}, 기울기 {slope8:.2f}')
print(f'출발·도착 구 고정 효과 넣은 기울기 {beta[1]:.2f}, R² = {r2_fe:.3f}')
print(f'이동 시간이 10% 길 때 인원 차이 : 단순 {1.1 ** slope8 - 1:+.1%}, 고정 효과 {1.1 ** beta[1] - 1:+.1%}')
bins = pd.cut(g['평균 시간'], [0, 30, 40, 50, 60, 200])
print(g.groupby(bins, observed=True)['하루 인원'].agg(['size', 'median', 'sum']).round(0).astype(int).to_string())
main.append({'후보': '8 구 쌍 이동 시간→이동 인구', '값': obs8, '값 종류': 'Spearman ρ, QAP', 'p': p8})

# ── 9. 노선 ───────────────────────────────────────────────
title('9. 노선 : 정류장 수 → 정류장당 승차')
rt = raw.groupby('노선번호').agg(정류장수=('버스정류장ARS번호', 'nunique'), 승차=('승차총승객수', 'sum'), 일수=('사용일자', 'nunique'))
rt['승차'] /= N_DAYS
rt['유형'] = rt.index.map(route_type)
print(f'노선 {len(rt)}개, 30일 모두 기록 {int((rt["일수"] == N_DAYS).sum())}개, 유형 {rt["유형"].value_counts().to_dict()}')
print(f'승차 0인 노선 {int((rt["승차"] == 0).sum())}개, 정류장 2개 미만 {int((rt["정류장수"] < 2).sum())}개')
rt = rt[(rt['승차'] > 0) & (rt['정류장수'] >= 2) & (rt['일수'] == N_DAYS)].copy()
rt['정류장당 승차'] = rt['승차'] / rt['정류장수']


def route_row(name, d, n=10000):
    rho, p = stats.spearmanr(d['정류장수'], d['정류장당 승차'])
    # 기준선 : 승차를 노선 사이에 섞어도 분모가 같아 음의 상관이 생기는 정도
    x = d['정류장수'].values
    b = d['승차'].values
    rx = stats.rankdata(x)
    perm = np.array([np.corrcoef(rx, stats.rankdata(RNG.permutation(b) / x))[0, 1] for _ in range(n)])
    p_base = (np.sum(perm <= rho) + 1) / (n + 1) if rho < np.median(perm) else (np.sum(perm >= rho) + 1) / (n + 1)
    fit = stats.linregress(np.log(x), np.log(b))
    return {'구분': name, '노선 수': len(d), 'ρ': rho, 'p': p, '기준선 ρ 중앙값': np.median(perm), 'p(기준선 한쪽)': p_base,
            '탄력성(log 승차~log 정류장)': fit.slope, '탄력성 95% 하': fit.slope - 1.96 * fit.stderr,
            '탄력성 95% 상': fit.slope + 1.96 * fit.stderr, 'r²': fit.rvalue ** 2}


route_rows = [route_row('전체', rt)]
for ty in ['간선', '지선', '마을', '심야', '광역']:
    d = rt[rt['유형'] == ty]
    if len(d) >= 8:
        route_rows.append(route_row(ty, d, 3000))
rrt = pd.DataFrame(route_rows).set_index('구분')
print(rrt.round(3).to_string())
main.append({'후보': '9 노선 정류장 수→정류장당 승차', '값': rrt.loc['전체', 'ρ'], '값 종류': 'Spearman ρ', 'p': rrt.loc['전체', 'p']})
q = pd.qcut(rt['정류장수'], 5)
print(rt.groupby(q, observed=True).agg(노선=('승차', 'size'), 승차중앙값=('승차', 'median'), 정류장당승차중앙값=('정류장당 승차', 'median')).round(1).to_string())

# ── 종합 ──────────────────────────────────────────────────
title('종합 : 9개 대표 값과 BH 보정')
m = pd.DataFrame(main)
m['q'] = bh(m['p'])
print(m.round(4).to_string(index=False))
