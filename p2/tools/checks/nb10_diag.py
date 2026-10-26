"""10절 테스트에서 보고서와 다르게 나온 숫자의 계산 기준을 찾는 진단 스크립트(노트북에 넣지 않음)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
pd.set_option('display.unicode.east_asian_width', True)

BASE = Path(r'D:\1_workspace\0.python\AI-X\p2\p2_bus_prototype')
SCHEME, RAW = BASE.parent / 'scheme', BASE.parent / 'rawfiles'
CACHE = Path(__file__).resolve().parents[1] / '_work' / 'mv_all_cache.pkl'
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
GU_CODE = {11000 + 10 * (i + 1): gu for i, gu in enumerate(GU)}

raw = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  dtype={'버스정류장ARS번호': str, '노선번호': str})
raw['사용일자'] = pd.to_datetime(raw['사용일자'].astype(str))
bus = raw[raw['버스정류장ARS번호'] != '~'].copy()

print('[1] 143번 월 승차 : 가상 정류장 포함', raw.loc[raw['노선번호'] == '143', '승차총승객수'].sum(),
      '/ 제외', bus.loc[bus['노선번호'] == '143', '승차총승객수'].sum())

print('[2] 요일 유형별 평일 대비')
for name, df in [('가상 포함', raw), ('가상 제외', bus)]:
    d = df.groupby('사용일자')['승차총승객수'].sum()
    t = d.groupby(np.select([d.index.dayofweek < 5, d.index.dayofweek == 5], ['평일', '토'], '일')).agg(['mean', 'median'])
    print(f'  {name} 평균 기준 : 토 {t.loc["토", "mean"] / t.loc["평일", "mean"]:.3f}, 일 {t.loc["일", "mean"] / t.loc["평일", "mean"]:.3f}'
          f' / 중앙값 기준 : 토 {t.loc["토", "median"] / t.loc["평일", "median"]:.3f}, 일 {t.loc["일", "median"] / t.loc["평일", "median"]:.3f}')

sb = bus[bus['버스정류장ARS번호'].str[:2].astype(int).between(1, 25)].copy()
sb['자치구'] = sb['버스정류장ARS번호'].str[:2].astype(int).map(lambda i: GU[i - 1])
dow = sb['사용일자'].dt.dayofweek
per_day = lambda mask, col='승차총승객수': sb[mask].groupby('자치구')[col].sum() / sb.loc[mask, '사용일자'].nunique()
print('[3] 구별 주말/평일 변형 (최소 구, 최대 구)')
sb['승하차'] = sb['승차총승객수'] + sb['하차총승객수']
for name, num, col in [('토/평일', dow == 5, '승차총승객수'), ('일/평일', dow == 6, '승차총승객수'),
                       ('주말/평일', dow >= 5, '승차총승객수'), ('주말/평일(승+하)', dow >= 5, '승하차'),
                       ('토/평일(승+하)', dow == 5, '승하차')]:
    r = per_day(num, col) / per_day(dow < 5, col)
    print(f'  {name} : {r.idxmin()} {r.min():.3f} ~ {r.idxmax()} {r.max():.3f}')

# 생활이동 집계 (캐시가 있으면 다시 읽지 않는다)
if CACHE.exists():
    mv_all = pd.read_pickle(CACHE)
else:
    parts = []
    for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                          usecols=['요일', '도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동인구(합)'],
                          dtype={'이동인구(합)': str}):
        star = ch['이동인구(합)'].eq('*')
        o, d = ch['출발 시군구 코드'], ch['도착 시군구 코드']
        parts.append(pd.DataFrame({
            '요일': ch['요일'], '도착시간': ch['도착시간'],
            '출발': o.where(o.between(11010, 11250), 0), '도착': d.where(d.between(11010, 11250), 0),
            '고령': ch['나이'] >= 65,
            '값': pd.to_numeric(ch['이동인구(합)'].where(~star)).fillna(0), '별': star.astype(int),
        }).groupby(['요일', '도착시간', '출발', '도착', '고령'], as_index=False)[['값', '별']].sum())
    mv_all = pd.concat(parts).groupby(['요일', '도착시간', '출발', '도착', '고령'], as_index=False).sum()
    mv_all.to_pickle(CACHE)

to_seoul = mv_all[mv_all['도착'] > 0].copy()
for k in [1.5, 0]:
    to_seoul['인원'] = to_seoul['값'] + k * to_seoul['별']
    hs = to_seoul.groupby('도착시간')['인원'].sum() / to_seoul['인원'].sum()
    print(f"[4] '*'={k} 서울 도착 시간대 비중 : 7시 {hs[7]:.3f}, 8시 {hs[8]:.3f}, 9시 {hs[9]:.3f}, 17시 {hs[17]:.3f}, 18시 {hs[18]:.3f}")
to_seoul['인원'] = to_seoul['값'] + 1.5 * to_seoul['별']
to_seoul['자치구'] = to_seoul['도착'].map(GU_CODE)

print('[5] 수도권 유입 비중 변형 (상위 6구)')
ext = to_seoul['출발'] == 0
other = to_seoul['출발'] != to_seoul['도착']
tot = to_seoul.groupby('자치구')['인원'].sum()
variants = {
    '서울 도착 전체 대비': to_seoul[ext].groupby('자치구')['인원'].sum() / tot,
    '다른 지역에서 온 이동 대비': to_seoul[ext].groupby('자치구')['인원'].sum() / to_seoul[other].groupby('자치구')['인원'].sum(),
    "'*'=0, 전체 대비": to_seoul[ext].groupby('자치구')['값'].sum() / to_seoul.groupby('자치구')['값'].sum(),
    '출근 시간(7~9시)만': (to_seoul[ext & to_seoul['도착시간'].between(7, 9)].groupby('자치구')['인원'].sum()
                      / to_seoul[to_seoul['도착시간'].between(7, 9)].groupby('자치구')['인원'].sum()),
}
for name, s in variants.items():
    print(f'  {name} :', s.nlargest(6).round(3).to_dict())

print('[6] 업종 상관 변형 (vs 인구 1인당 월 승차, Spearman ρ)')
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))
ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2).set_index('자치구')
pop = num(ppl['계']).reindex(GU)
per_cap = sb.groupby('자치구')['승차총승객수'].sum().reindex(GU) / pop
biz_raw = pd.read_csv(SCHEME / '1.4 business_type.csv', encoding='utf-8-sig', header=None, dtype=str)
biz = biz_raw.iloc[3:].set_axis(['자치구', '동'] + [f'{u}_{k}' for u, k in zip(biz_raw.iloc[1, 2:], biz_raw.iloc[2, 2:])], axis=1)
cols = biz.columns[2:]
biz[cols] = biz[cols].replace('-', '0').apply(num)
g = biz[biz['동'] == '소계'].set_index('자치구').reindex(GU)
T, Y = '택시운송업', '용달 화물자동차 운송업'
for name, x in [('택시 종사자', g[f'{T}_종사자수']), ('용달 종사자', g[f'{Y}_종사자수']),
                ('택시+용달 종사자', g[f'{T}_종사자수'] + g[f'{Y}_종사자수']),
                ('택시+용달 사업체', g[f'{T}_사업체수'] + g[f'{Y}_사업체수']),
                ('택시+용달 종사자 / 인구', (g[f'{T}_종사자수'] + g[f'{Y}_종사자수']) / pop),
                ('택시+용달 사업체 / 인구', (g[f'{T}_사업체수'] + g[f'{Y}_사업체수']) / pop),
                ('택시+용달 종사자 비중(10개 업종 종사자 중)',
                 (g[f'{T}_종사자수'] + g[f'{Y}_종사자수']) / g[[c for c in cols if c.endswith('종사자수')]].sum(axis=1))]:
    print(f'  {name} : ρ = {stats.spearmanr(x, per_cap)[0]:.3f}')

print('[7] 정류장당 노선 수 변형 (하위 3구)')
stop = sb.groupby(['자치구', '버스정류장ARS번호'])['노선번호'].nunique()
print('  승하차 데이터, 정류장 평균 :', stop.groupby('자치구').mean().nsmallest(3).round(2).to_dict())
rs = pd.read_csv(RAW / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str)
rs = rs[rs['STDR_DE'] == '20220401']
rs['ARS'] = rs['STTN_NO'].str.zfill(5)
rs = rs[rs['ARS'].str[:2].str.isdigit() & rs['ARS'].str[:2].astype(int).between(1, 25)]
rs['자치구'] = rs['ARS'].str[:2].astype(int).map(lambda i: GU[i - 1])
print('  노선 경유 데이터, 정류장 평균 :', rs.groupby(['자치구', 'ARS'])['ROUTE_ID'].nunique().groupby('자치구').mean().nsmallest(3).round(2).to_dict())

print('[8] 강동구 정류장 : 이름에 강일·고덕이 들어간 정류장의 승차 순위 (강동구 정류장 수 중)')
gd = sb[sb['자치구'] == '강동구'].groupby('버스정류장ARS번호').agg(정류장명=('역명', 'first'), 승차=('승차총승객수', 'sum'),
                                                                   유동량=('승하차', 'sum'), 노선수=('노선번호', 'nunique'))
gd['승차순위'] = gd['승차'].rank(ascending=False).astype(int)
gd['유동량순위'] = gd['유동량'].rank(ascending=False).astype(int)
gd['노선당승차순위'] = (gd['승차'] / gd['노선수']).rank(ascending=False).astype(int)
print(f'  강동구 정류장 {len(gd)}개')
print(gd[gd['정류장명'].str.contains('강일|고덕')].sort_values('승차순위').head(15).to_string())

print('[9] 이름에 퇴계원이 들어간 정류장')
print(raw[raw['역명'].str.contains('퇴계원', na=False)].groupby('버스정류장ARS번호')['역명'].first().to_string())
