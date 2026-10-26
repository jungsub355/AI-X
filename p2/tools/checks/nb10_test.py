"""노트북 01_정류장_유동량_지도.ipynb 10절(데이터 개요와 품질 점검) 테스트.
준비 부분은 노트북 1·2절과 같다. '# ==== 10-x ====' 아래가 노트북에 넣을 셀이고, '# [진단]' 줄은 넣지 않는다.
마지막 블록은 13-1절에 덧붙일 '구가 어긋나는 정류장 예시' 테스트다.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 220)
pd.set_option('display.max_columns', 30)
pd.set_option('display.unicode.east_asian_width', True)

BASE = Path(r'D:\1_workspace\0.python\AI-X\p2\p2_bus_prototype')
SCHEME, RAW = BASE.parent / 'scheme', BASE.parent / 'rawfiles'

bus = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  dtype={'버스정류장ARS번호': str, '노선번호': str})
bus['사용일자'] = pd.to_datetime(bus['사용일자'].astype(str))
raw_n = len(bus)                                                     # [진단]
raw_names = bus['역명'].nunique()                                    # [진단]
raw_med_max = bus['승차총승객수'].describe()[['50%', 'max']].to_dict()  # [진단]
raw_ars = bus['버스정류장ARS번호'].copy()                              # [진단]
bus = bus[bus['버스정류장ARS번호'] != '~'].copy()
bus['유동량'] = bus['승차총승객수'] + bus['하차총승객수']
N_DAYS = bus['사용일자'].nunique()

print('=' * 30, '10-1')
# ==== 10-1 ====
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']   # ARS번호 앞 두 자리 01~25 순서 (11절과 같은 목록)

print(f"결측(NaN) 칸 : {bus.isna().sum().sum()}개")
print(f"정류장 : ARS번호 {bus['버스정류장ARS번호'].nunique():,}개, 이름 {bus['역명'].nunique():,}개")
print('행(노선×정류장×일)당 승차 :', bus['승차총승객수'].describe()[['50%', 'max']].to_dict())
print(f"[진단] 가상 정류장 포함 : 이름 {raw_names:,}개, 행당 승차 {raw_med_max}")

# 요일 유형별 하루 승차 (2022년 4월에는 공휴일이 없다)
daily_on = bus.groupby('사용일자')['승차총승객수'].sum()
dow = daily_on.index.dayofweek
day_tbl = daily_on.groupby(np.select([dow < 5, dow == 5], ['평일', '토요일'], '일요일')).agg(
    일수='size', 최소='min', 최대='max', 평균='mean')
day_tbl['평일 대비'] = (day_tbl['평균'] / day_tbl.loc['평일', '평균']).round(2)
day_tbl[['최소', '최대', '평균']] = (day_tbl[['최소', '최대', '평균']] / 1e4).round(0)   # 만 명
print('요일 유형별 하루 승차(만 명) :')
print(day_tbl.to_string())

# 승차 기준 상위 노선·정류장 (8절과 6절은 승차 + 하차 기준이라 순위가 조금 다르다)
print(bus.groupby('노선번호').agg(노선명=('노선명', 'first'), 월승차=('승차총승객수', 'sum'))
         .nlargest(3, '월승차').to_string())
print(bus.groupby('버스정류장ARS번호').agg(정류장명=('역명', 'first'), 월승차=('승차총승객수', 'sum'))
         .nlargest(3, '월승차').to_string())

print('=' * 30, '10-2')
# ==== 10-2 ====
bus_station = pd.read_csv(SCHEME / '1.1 bus_station.csv', encoding='utf-8-sig', dtype={'ARS-ID': str})
st_ars = bus_station['ARS-ID'].str.zfill(5)
st_gu = st_ars.str[:2].astype(int).map(lambda i: GU[i - 1] if 1 <= i <= 25 else '서울 외').value_counts()
print(f"서울 정류장 목록 : {len(bus_station):,}개. 많은 구 {st_gu.head(3).to_dict()}, 가장 적은 구 {st_gu.tail(1).to_dict()}")
in_list = bus['버스정류장ARS번호'].isin(st_ars)
print(f"승하차 행 중 이 목록과 맞는 비율 : {in_list.mean():.1%}")
print(f"[진단] 가상 정류장 포함 기준 : {raw_ars.isin(st_ars).sum() / raw_n:.1%}")
out_seoul = bus['버스정류장ARS번호'].str[:2].astype(int) > 25
print(f"ARS 앞자리 26 이상(서울 밖) : {out_seoul.sum():,}행")

print('=' * 30, '10-3')
# ==== 10-3 ====
SEOUL = (11010, 11250)                 # 생활이동의 서울 구 코드 범위
GU_CODE = {11000 + 10 * (i + 1): gu for i, gu in enumerate(GU)}
WEEKDAY_N = {'월': 4, '화': 4, '수': 4, '목': 4, '금': 5, '토': 5, '일': 4}   # 2022년 4월의 요일별 날 수

mv_parts, n_rows, t_min, t_max = [], 0, np.inf, -np.inf
seen = {'지역': set(), '나이': set(), '이동유형': set(), '요일': set()}
for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                      usecols=['요일', '도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동유형',
                               '평균 이동 시간(분)', '이동인구(합)'],
                      dtype={'이동인구(합)': str}):
    n_rows += len(ch)
    seen['지역'] |= set(ch['출발 시군구 코드']) | set(ch['도착 시군구 코드'])
    for col in ['나이', '이동유형', '요일']:
        seen[col] |= set(ch[col])
    t_min, t_max = min(t_min, ch['평균 이동 시간(분)'].min()), max(t_max, ch['평균 이동 시간(분)'].max())
    star = ch['이동인구(합)'].eq('*')
    o, d = ch['출발 시군구 코드'], ch['도착 시군구 코드']
    mv_parts.append(pd.DataFrame({
        '요일': ch['요일'], '도착시간': ch['도착시간'],
        '출발': o.where(o.between(*SEOUL), 0), '도착': d.where(d.between(*SEOUL), 0),   # 서울 밖은 0
        '고령': ch['나이'] >= 65,
        '값': pd.to_numeric(ch['이동인구(합)'].where(~star)).fillna(0), '별': star.astype(int), '행': 1,
    }).groupby(['요일', '도착시간', '출발', '도착', '고령'], as_index=False)[['값', '별', '행']].sum())
mv_all = pd.concat(mv_parts).groupby(['요일', '도착시간', '출발', '도착', '고령'], as_index=False).sum()
mv_all['인원'] = mv_all['값'] + 1.5 * mv_all['별']        # '*'(3명 미만)는 1.5명으로 가정

print(f"전체 {n_rows:,}행, '*' {mv_all['별'].sum():,}행({mv_all['별'].sum() / n_rows:.1%})")
print(f"지역 {len(seen['지역'])}개(서울 {sum(SEOUL[0] <= c <= SEOUL[1] for c in seen['지역'])}개), "
      f"나이 {len(seen['나이'])}개 {sorted(seen['나이'])}, 이동유형 {sorted(seen['이동유형'])}, "
      f"요일 {sorted(seen['요일'])}, 평균 이동 시간 {t_min}~{t_max}분")

o_in, d_in = mv_all['출발'] > 0, mv_all['도착'] > 0
kind = np.select([o_in & d_in, o_in & ~d_in, ~o_in & d_in], ['서울→서울', '서울→경기·인천', '경기·인천→서울'], '서울 밖→서울 밖')
in_out = mv_all.groupby(kind)[['행', '인원']].sum()
in_out['이동량 비중'] = (in_out['인원'] / in_out['인원'].sum()).round(3)
print(in_out.to_string())

to_seoul = mv_all[d_in]
hour_share = to_seoul.groupby('도착시간')['인원'].sum() / to_seoul['인원'].sum()
print('서울 도착 시간대 비중 상위 :', hour_share.nlargest(3).round(3).to_dict())
day_avg = to_seoul.groupby('요일')['인원'].sum() / pd.Series(WEEKDAY_N)
print('서울 도착 요일별 하루 평균(만 명) :', (day_avg.reindex(list(WEEKDAY_N)) / 1e4).round(0).to_dict())

# 월 단위 유입/유출 : 다른 지역에서 그 구로 들어온 이동 ÷ 그 구에서 다른 지역으로 나간 이동
from_seoul = mv_all[o_in]
gu_in = to_seoul[to_seoul['출발'] != to_seoul['도착']].groupby('도착')['인원'].sum()
gu_out = from_seoul[from_seoul['출발'] != from_seoul['도착']].groupby('출발')['인원'].sum()
print(f"구별 유입/유출 비율 : {(gu_in / gu_out).min():.3f} ~ {(gu_in / gu_out).max():.3f}")
print(f"[진단] 같은 구 안 이동 포함 : "
      f"{(to_seoul.groupby('도착')['인원'].sum() / from_seoul.groupby('출발')['인원'].sum()).agg(['min', 'max']).round(3).to_dict()}")

print('=' * 30, '10-4')
# ==== 10-4 ====
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))
ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
for col in ['세대', '계', '계.2', '세대당인구', '65세이상고령자']:
    ppl[col] = num(ppl[col])
ppl = ppl.set_index('자치구')
tot, ppl_gu = ppl.loc['합계'], ppl.drop('합계')
print(f"주민등록({ppl['기간'].iloc[0]}) 서울 합계 : 인구 {tot['계']:,}명, {tot['세대']:,}세대, 65세 이상 {tot['65세이상고령자']:,}명")
print(f"인구 최다 {ppl_gu['계'].idxmax()} {ppl_gu['계'].max():,}명, 최소 {ppl_gu['계'].idxmin()} {ppl_gu['계'].min():,}명, "
      f"세대당인구 최저 {ppl_gu['세대당인구'].idxmin()} {ppl_gu['세대당인구'].min()}명")
print('등록외국인 비율 상위 :', (ppl_gu['계.2'] / ppl_gu['계'] * 100).nlargest(6).round(1).to_dict())

# 업종 : 헤더 3줄(업종 묶음 → 업종명 → 사업체수/종사자수), 천 단위 쉼표, 해당 업종 없음은 '-'
biz_raw = pd.read_csv(SCHEME / '1.4 business_type.csv', encoding='utf-8-sig', header=None, dtype=str)
biz = biz_raw.iloc[3:].set_axis(['자치구', '동'] + [f'{u}_{k}' for u, k in zip(biz_raw.iloc[1, 2:], biz_raw.iloc[2, 2:])],
                                axis=1).reset_index(drop=True)
BIZ_COLS = biz.columns[2:]
print(f"'-' 칸 : {(biz[BIZ_COLS] == '-').sum().sum()}개")
biz[BIZ_COLS] = biz[BIZ_COLS].replace('-', '0').apply(num)
biz_dong = biz[(biz['자치구'] != '합계') & (biz['동'] != '소계')]
biz_gu = biz[biz['동'] == '소계'].set_index('자치구')[BIZ_COLS]
same = (biz_dong.groupby('자치구')[BIZ_COLS].sum().reindex(biz_gu.index) == biz_gu).all().all()
print(f"동 {len(biz_dong)}행, 구 소계 {len(biz_gu)}행, 구 소계 = 동 합계 : {same}")
print('의류 도매(남녀용 겉옷 및 셔츠) 종사자 상위 :', biz_gu['남녀용 겉옷 및 셔츠 도매업_종사자수'].nlargest(3).to_dict())

print('=' * 30, '10-5')
# ==== 10-5 ====
loc_all = pd.read_csv(RAW / '2022년각월1일기준_서울시버스정류소위치정보.csv', encoding='cp949', dtype={'STTN_NO': str})
loc_apr = loc_all[loc_all['STDR_DE'] == 20220401]
print(f"정류소 위치 : 전체 {len(loc_all):,}행(기준일 {loc_all['STDR_DE'].nunique()}개), 2022-04-01 기준 {len(loc_apr):,}개")
STTN_TYPE = {0: '일반차로', 1: '중앙차로', 2: '일반중앙차로', 3: '가로변전일', 4: '가로변시간', 5: '마을버스', 6: '가상정류장'}
print('정류소 유형 :', loc_apr['STTN_TY'].map(STTN_TYPE).value_counts().to_dict())
print("이름에 '장애인'·'택시'가 들어간 정류장 :")
print(loc_apr.loc[loc_apr['STTN_NM'].str.contains('장애인|택시'), ['STTN_NO', 'STTN_NM', 'STTN_TY']].to_string(index=False))
route_all = pd.read_csv(RAW / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str)
print(f"노선별 정류소 : 전체 {len(route_all):,}행")
hourly_shape = pd.read_csv(RAW / '2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv', encoding='cp949').shape
print(f"시간대별 승하차(4월) : {hourly_shape[0]:,}행 × {hourly_shape[1]}열")

print('=' * 30, '10-6')
# ==== 10-6 ====
from scipy import stats

sb = bus[bus['버스정류장ARS번호'].str[:2].astype(int).between(1, 25)].copy()   # 서울 번호대 정류장
sb['자치구'] = sb['버스정류장ARS번호'].str[:2].astype(int).map(lambda i: GU[i - 1])
sb_stop = (sb.groupby(['자치구', '버스정류장ARS번호'])
             .agg(정류장명=('역명', 'first'), 승차=('승차총승객수', 'sum'), 노선수=('노선번호', 'nunique'))
             .reset_index())
weekday = sb['사용일자'].dt.dayofweek < 5
n_wd, n_we = sb.loc[weekday, '사용일자'].nunique(), sb.loc[~weekday, '사용일자'].nunique()


def top10_share(s):
    """승차 상위 10% 정류장이 그 구 승차에서 차지하는 비율."""
    s = s.sort_values(ascending=False)
    return s.iloc[:max(1, int(len(s) * 0.1))].sum() / s.sum()


mv_seoul = to_seoul.assign(자치구=to_seoul['도착'].map(GU_CODE))
mv_sum = mv_seoul.groupby('자치구')['인원'].sum()
share_of = lambda mask: mv_seoul[mask].groupby('자치구')['인원'].sum() / mv_sum
gu_tbl = pd.DataFrame({
    '월 승차(만 명)': sb_stop.groupby('자치구')['승차'].sum() / 1e4,
    '노선 수': sb.groupby('자치구')['노선번호'].nunique(),
    '정류장 수': sb_stop.groupby('자치구').size(),
    '정류장당 노선 수': sb_stop.groupby('자치구')['노선수'].mean(),
    '주말/평일': (sb[~weekday].groupby('자치구')['승차총승객수'].sum() / n_we)
                / (sb[weekday].groupby('자치구')['승차총승객수'].sum() / n_wd),
    '상위 10% 정류장 점유율': sb_stop.groupby('자치구')['승차'].apply(top10_share),
    '출근(7~9시) 도착 비중': share_of(mv_seoul['도착시간'].between(7, 9)),
    '심야(0~4시) 도착 비중': share_of(mv_seoul['도착시간'].between(0, 4)),
    '65세+ 도착 비중': share_of(mv_seoul['고령']),
    '수도권 유입 비중': share_of(mv_seoul['출발'] == 0),
}).reindex(GU)
gu_tbl.insert(1, '인구 1인당 월 승차', gu_tbl['월 승차(만 명)'] * 1e4 / ppl_gu['계'].reindex(GU))

for col, n, big in [('정류장당 노선 수', 2, False), ('주말/평일', 2, False), ('주말/평일', 2, True),
                    ('상위 10% 정류장 점유율', 3, True), ('출근(7~9시) 도착 비중', 3, True),
                    ('심야(0~4시) 도착 비중', 2, True), ('65세+ 도착 비중', 2, True), ('수도권 유입 비중', 5, True)]:
    s = gu_tbl[col].nlargest(n) if big else gu_tbl[col].nsmallest(n)
    print(f"{col} {'상위' if big else '하위'} : {s.round(3).to_dict()}")

taxi = biz_gu['택시운송업_종사자수'] + biz_gu['용달 화물자동차 운송업_종사자수']
rho, p = stats.spearmanr(taxi.reindex(GU), gu_tbl['인구 1인당 월 승차'])
print(f"택시·용달 종사자 수 vs 인구 1인당 승차 : Spearman ρ = {rho:.2f}, p = {p:.4f}")
rho2, p2 = stats.spearmanr((taxi / ppl_gu['계']).reindex(GU), gu_tbl['인구 1인당 월 승차'])   # [진단]
print(f"[진단] 인구 대비 택시·용달 종사자로 보면 : ρ = {rho2:.2f}, p = {p2:.4f}")
print('강동구 승차 상위 정류장 :')
print(sb_stop[sb_stop['자치구'] == '강동구'].nlargest(10, '승차')[['버스정류장ARS번호', '정류장명', '승차', '노선수']].to_string(index=False))

print(gu_tbl.sort_values('인구 1인당 월 승차', ascending=False).round(3).to_string())

print('=' * 30, '13-1 덧붙일 부분')
# ==== 13-1 덧붙임 테스트 (13-1의 경계 판정 함수를 그대로 옮김) ====
GEO_PATH = BASE.parents[1] / 'p1' / 'aix_beginner_p1_eda_vibe_final' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson'
seoul_geo = json.loads(GEO_PATH.read_text(encoding='utf-8'))
gu_polys = []
for f in seoul_geo['features']:
    geom = f['geometry']
    for rings in (geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]):
        rings = [np.asarray(ring, dtype=float) for ring in rings]
        pts = np.vstack(rings)
        gu_polys.append((f['properties']['adm_nm'].split()[1], rings, (*pts.min(axis=0), *pts.max(axis=0))))


def assign_gu(lon, lat):
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    out = np.full(len(lon), '서울 외', dtype=object)
    for gu, rings, (x0, y0, x1, y1) in gu_polys:
        idx = np.where((lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1))[0]
        if len(idx) == 0:
            continue
        px, py = lon[idx, None], lat[idx, None]
        cross = np.zeros(len(idx), dtype=int)
        for ring in rings:
            xi, yi, xj, yj = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
            with np.errstate(divide='ignore', invalid='ignore'):
                cross += (((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi) + xi)).sum(axis=1)
        out[idx[cross % 2 == 1]] = gu
    return out


loc = loc_apr.assign(버스정류장ARS번호=loc_apr['STTN_NO'].str.zfill(5)).groupby('버스정류장ARS번호').agg(
    경도=('CRDNT_X', 'mean'), 위도=('CRDNT_Y', 'mean')).reset_index()
loc['구_좌표'] = assign_gu(loc['경도'], loc['위도'])
bus['구_ARS'] = bus['버스정류장ARS번호'].str[:2].astype(int).map(lambda i: GU[i - 1] if 1 <= i <= 25 else '서울 외')
bus['구_좌표'] = bus['버스정류장ARS번호'].map(loc.set_index('버스정류장ARS번호')['구_좌표']).fillna('좌표 없음')
one = bus.drop_duplicates('버스정류장ARS번호')
one = one[(one['구_ARS'] != '서울 외') & (one['구_좌표'] != '좌표 없음')]
# --- 13-1에 덧붙일 줄 ---
print('ARS 앞자리는 서울 구인데 좌표는 서울 밖인 정류장 :')
print(one.loc[one['구_좌표'] == '서울 외', ['버스정류장ARS번호', '역명', '구_ARS']].to_string(index=False))
