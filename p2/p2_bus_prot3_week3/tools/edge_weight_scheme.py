"""구간(간선) 가중치 1단계 : 교재 데이터만 쓴다. 노트북과 보고서는 건드리지 않는다.

간선 = 같은 노선에서 연속한 두 정류장(방향 있음). 교재 승하차 파일의 행 순서를 노선 경유 순서로 본다.
가중치 = 그 구간을 지나는 승객 수(재차 인원) = 노선 첫 정류장부터 누적한 (승차 − 하차), 명/일(30일 평균).
시간대 = 교재 버스 자료에 시간이 없으므로, 생활이동의 구별 도착시간 비중으로 승차·하차를 나눠 추정한다.
  승차 몫 = 그 구에서 출발한 이동 중 그 시간대 비중 / 하차 몫 = 그 구에 도착한 이동 중 그 시간대 비중
OA-1095(외부)는 행 순서가 맞는지 대조하는 데만 쓰고, 가중치 계산에는 쓰지 않는다.
결과 : ../outputs/ (csv, git 무시)
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
P2 = Path(__file__).resolve().parents[2]
WORK = P2 / 'tools' / '_work'
OUT = Path(__file__).resolve().parents[1] / 'outputs'
OUT.mkdir(exist_ok=True)
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
N_DAYS, STAR = 30, 1.5
BANDS = {'06–09시': range(6, 10), '10–15시': range(10, 16), '16–19시': range(16, 20)}
KEY = ['노선번호', '노선명']
BOARD, ALIGHT = '승차총승객수', '하차총승객수'
pd.set_option('display.width', 240)
pd.set_option('display.max_columns', 40)
pd.set_option('display.unicode.east_asian_width', True)

# ---------------- 1. 읽기와 노드
raw = pd.read_csv(P2 / 'scheme' / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  dtype={'버스정류장ARS번호': str, '노선번호': str})
ars = raw['버스정류장ARS번호']
raw['노드'] = ars.where(ars != '~', '~' + raw['역명'].astype(str))     # '~'(ARS 없는 기점·종점)도 승하차가 있어 누적에 넣는다
raw['순서'] = np.arange(len(raw))
# 노선·날짜의 행은 대부분 한 덩어리로 경유 순서대로 있고, 일부 행만 파일 앞쪽에 따로 떨어져 있다.
# 행 간격이 GAP을 넘으면 덩어리를 나누고, 가장 큰 덩어리(본체)만 순서에 쓴다. 떨어진 행의 승하차는 같은 정류장에 더한다.
GAP = 1000
DAY_KEY = KEY + ['사용일자']
gap = raw.groupby(DAY_KEY)['순서'].diff().fillna(0)
raw['덩어리'] = (gap > GAP).astype(int).groupby([raw[k] for k in DAY_KEY]).cumsum()
size = raw.groupby(DAY_KEY + ['덩어리'])['순서'].transform('size')
raw['본체'] = size == size.groupby([raw[k] for k in DAY_KEY]).transform('max')
print(f"본체 행 비중 {raw['본체'].mean():.2%}, 본체 밖 승차 비중 {raw.loc[~raw['본체'], BOARD].sum() / raw[BOARD].sum():.2%}")
raw['반복'] = 0
raw.loc[raw['본체'], '반복'] = raw[raw['본체']].groupby(DAY_KEY + ['노드']).cumcount()   # 본체 안에서 두 번 지나는 경우를 나눈다
print(f"행 {len(raw):,}개, 날짜 {raw['사용일자'].nunique()}개, 노선 {raw[KEY].drop_duplicates().shape[0]}개"
      f" (노선번호 {raw['노선번호'].nunique()}개), '~' 행 {(ars == '~').sum():,}개"
      f" (승차 {raw.loc[ars == '~', BOARD].sum() / raw[BOARD].sum():.2%})")
print(f"하루 승차 {raw[BOARD].sum() / N_DAYS:,.0f}명, 하차 {raw[ALIGHT].sum() / N_DAYS:,.0f}명")
print(f"같은 날 같은 노선에서 정류장이 두 번 나오는 행 {(raw['반복'] > 0).sum():,}개")

# ---------------- 2. 노선별 기준 순서 : 행이 가장 많은 날의 순서
body = raw[raw['본체']]
n_rows = body.groupby(KEY + ['사용일자']).size().rename('n').reset_index()
best = n_rows.sort_values(KEY + ['n', '사용일자'], ascending=[True, True, False, True]).drop_duplicates(KEY)
master = body.merge(best[KEY + ['사용일자']], on=KEY + ['사용일자']).sort_values('순서')
month = raw.groupby(KEY + ['노드', '반복'])[[BOARD, ALIGHT]].sum() / N_DAYS
master = master.drop(columns=[BOARD, ALIGHT]).merge(month.reset_index(), on=KEY + ['노드', '반복']).sort_values('순서')
print(f"기준 순서에 들어간 승차 비중 {master[BOARD].sum() / month[BOARD].sum():.2%}, 하차 비중 {master[ALIGHT].sum() / month[ALIGHT].sum():.2%}")

same, total = 0, 0
masters = {k: g['노드'].tolist() for k, g in master.groupby(KEY)}
for (no, nm, _), g in body.sort_values('순서').groupby(KEY + ['사용일자']):
    day, base = g['노드'].tolist(), masters[(no, nm)]
    common = set(day) & set(base)
    same += [x for x in day if x in common] == [x for x in base if x in common]
    total += 1
print(f"노선·날짜 {total:,}개 중 공통 정류장 순서가 기준과 같은 경우 {same / total:.1%}")

# ---------------- 3. 구와 시간대 몫
pre = pd.to_numeric(master['노드'].str[:2], errors='coerce')             # '~' 노드는 NaN
master['구코드'] = np.where(pre.isna(), np.nan, np.where(pre.between(1, 25), 11000 + 10 * pre, 0))
master['구코드'] = master.groupby(KEY)['구코드'].transform(lambda s: s.ffill().bfill()).fillna(0).astype(int)

d = pickle.load(open(WORK / 'prot2_mv_cache.pkl', 'rb'))
od = d['od'].copy()
od['인원'] = od['값'] + STAR * od['별']
all_out, all_in = od.groupby('출발')['인원'].sum(), od.groupby('도착')['인원'].sum()
for band, hours in BANDS.items():
    b = od[od['도착시간'].isin(hours)]
    s_out, s_in = b.groupby('출발')['인원'].sum() / all_out, b.groupby('도착')['인원'].sum() / all_in
    master[f'승차 {band}'] = master[BOARD] * master['구코드'].map(s_out).fillna(0)
    master[f'하차 {band}'] = master[ALIGHT] * master['구코드'].map(s_in).fillna(0)
    print(f"{band} 생활이동 비중 : 서울 도착 기준 {b.loc[b['도착'] > 0, '인원'].sum() / od.loc[od['도착'] > 0, '인원'].sum():.1%}")


# ---------------- 4. 노선별 누적
def carried(board, alight):
    """노선 안에서 승차 합과 하차 합을 맞춘 뒤(미태그 보정) 누적한 재차 인원. 마지막 값은 0이다."""
    if alight.sum() > 0:
        alight = alight * board.sum() / alight.sum()
    return np.cumsum(board - alight)


rows, neg, weight_all = [], {}, {}
COLS = {'하루 전체': (BOARD, ALIGHT), **{b: (f'승차 {b}', f'하차 {b}') for b in BANDS}}
for (no, nm), g in master.groupby(KEY, sort=False):
    nodes = g['노드'].to_numpy()
    if len(nodes) < 2:
        continue
    e = pd.DataFrame({'노선번호': no, '노선명': nm, '순번': np.arange(1, len(nodes)), '출발': nodes[:-1], '도착': nodes[1:],
                      '출발 구코드': g['구코드'].to_numpy()[:-1], '도착 구코드': g['구코드'].to_numpy()[1:]})
    for col, (bc, ac) in COLS.items():
        e[col] = carried(g[bc].to_numpy(), g[ac].to_numpy())[:-1]
    rows.append(e)
route_edge = pd.concat(rows, ignore_index=True)
route_edge = route_edge[route_edge['출발'] != route_edge['도착']]
print(f"\n노선별 간선 {len(route_edge):,}개")
for col in COLS:
    v = route_edge[col]
    print(f"  {col} : 음수 간선 {(v < 0).mean():.1%}, 음수 크기 합 ÷ 양수 크기 합 {-v[v < 0].sum() / v[v > 0].sum():.2%}")
    route_edge[col] = v.clip(lower=0)

# ---------------- 5. 정류장 쌍으로 합치기
name = master.drop_duplicates('노드').set_index('노드')['역명']
gu_of = lambda c: GU[(int(c) - 11010) // 10] if c else '서울 밖'
edge = route_edge.groupby(['출발', '도착']).agg(**{'노선 수': ('노선번호', 'nunique'), '출발 구코드': ('출발 구코드', 'first'),
                                                 '도착 구코드': ('도착 구코드', 'first'),
                                                 **{c: (c, 'sum') for c in COLS}}).reset_index()
edge.insert(1, '출발 정류장', edge['출발'].map(name))
edge.insert(3, '도착 정류장', edge['도착'].map(name))
edge['출발 구'], edge['도착 구'] = edge['출발 구코드'].map(gu_of), edge['도착 구코드'].map(gu_of)
for band, hours in BANDS.items():
    edge[f'{band} 시간당'] = edge[band] / len(hours)
edge = edge.drop(columns=['출발 구코드', '도착 구코드']).sort_values('하루 전체', ascending=False)
inner = edge[(edge['출발 구'] != '서울 밖') & (edge['도착 구'] != '서울 밖')]
print(f"정류장 쌍 간선 {len(edge):,}개 (서울 안 양 끝 {len(inner):,}개), 노드 {edge['출발'].nunique():,}개")

route_edge.to_csv(OUT / '간선가중치_교재만_노선별.csv', index=False, encoding='utf-8-sig')
edge.to_csv(OUT / '간선가중치_교재만_전체.csv', index=False, encoding='utf-8-sig')

# ---------------- 6. OA-1095와 순서 대조 (가중치 계산에는 쓰지 않는다)
oa = pd.read_csv(P2 / 'rawfiles' / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str,
                 usecols=['STDR_DE', 'ROUTE_ID', 'ROUTE_NM', 'STTN_SN', 'STTN_NO'])
oa = oa[oa['STDR_DE'] == '20220401'].copy()
oa['STTN_SN'] = oa['STTN_SN'].astype(int)
oa['STTN_NO'] = oa['STTN_NO'].str.zfill(5)
step = {1: set(), 2: set(), 3: set(), -1: set()}
for (nm, _), g in oa.sort_values('STTN_SN').groupby(['ROUTE_NM', 'ROUTE_ID']):
    s = g['STTN_NO'].tolist()
    for k in (1, 2, 3):
        step[k] |= {(nm, a, b) for a, b in zip(s, s[k:])}
    step[-1] |= {(nm, b, a) for a, b in zip(s, s[1:])}
chk = route_edge[~route_edge['출발'].str.startswith('~') & ~route_edge['도착'].str.startswith('~')]
keys = list(zip(chk['노선번호'], chk['출발'], chk['도착']))
routes_oa = set(oa['ROUTE_NM'])
in_oa = chk['노선번호'].isin(routes_oa).to_numpy()
status = np.select([np.array([k in step[1] for k in keys]), np.array([k in step[2] or k in step[3] for k in keys]),
                    np.array([k in step[-1] for k in keys]), ~in_oa], ['연속', '2–3칸 건너뜀', '역순', 'OA에 노선 없음'], '그 밖')
s = pd.Series(status)
print('\n교재 행 순서 vs OA-1095 (2022-04-01) :')
print((s.value_counts() / len(s)).round(4).to_string())
w = chk['하루 전체'].to_numpy()
print('가중치 합 기준 :')
print((pd.Series(w).groupby(status).sum() / w.sum()).round(4).sort_values(ascending=False).to_string())

# ---------------- 7. 결과 표
print('\n===== 시간대별 요약 (정류장 쌍 간선, 재차 인원)')
summary = pd.DataFrame({c: edge[c].describe(percentiles=[.5, .9, .99]) for c in COLS}).T
summary['합(명·구간/일)'] = [edge[c].sum() for c in COLS]
summary['시간당 합'] = [edge[c].sum() / (len(BANDS[c]) if c in BANDS else 24) for c in COLS]
print(summary.drop(columns=['count', 'std', 'min']).round(1).to_string())

print('\n시간대 간 가중치 순위 상관 (Spearman) :')
print(edge[list(BANDS)].corr(method='spearman').round(3).to_string())

SHOW = ['출발 정류장', '도착 정류장', '출발 구', '노선 수', '하루 전체', *BANDS]
for band in BANDS:
    print(f'\n===== {band} 가중치 상위 15개 간선')
    print(inner.nlargest(15, band)[SHOW].round(0).to_string(index=False))
print(f'\n전체 표 : {OUT}')
