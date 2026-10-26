"""노트북 01_정류장_유동량_지도.ipynb 13절 테스트.
앞부분(준비)은 노트북 1·2·4·7-1·8·11절에서 13절이 쓰는 변수만 그대로 옮긴 것이고,
'# ==== 13-x ====' 아래가 노트북에 넣을 셀이다.
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import folium
import branca.colormap as cm

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
pd.set_option('display.unicode.east_asian_width', True)

BASE = Path(r'D:\1_workspace\0.python\AI-X\p2\p2_bus_prototype')
os.chdir(BASE)
SCHEME, RAW = BASE.parent / 'scheme', BASE.parent / 'rawfiles'
OUT = Path(os.environ.get('NB13_OUT', Path(__file__).resolve().parents[1] / '_work' / 'nb13_out'))
OUT.mkdir(exist_ok=True)

bus = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  dtype={'버스정류장ARS번호': str, '노선번호': str})
bus = bus[bus['버스정류장ARS번호'] != '~'].copy()
N_DAYS = 30

loc = pd.read_csv(RAW / '2022년각월1일기준_서울시버스정류소위치정보.csv', encoding='cp949', dtype={'STTN_NO': str})
loc = loc[loc['STDR_DE'] == 20220401].copy()
loc['버스정류장ARS번호'] = loc['STTN_NO'].str.zfill(5)
loc = (loc.groupby('버스정류장ARS번호')
          .agg(경도=('CRDNT_X', 'mean'), 위도=('CRDNT_Y', 'mean'))
          .reset_index())

route_stops = pd.read_csv(RAW / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str)
route_stops = route_stops[route_stops['STDR_DE'] == '20220401'].copy()
shifted = route_stops['Unnamed: 9'].notna()
route_stops.loc[shifted, 'NODE_NM'] = route_stops.loc[shifted, 'NODE_NM'] + ',' + route_stops.loc[shifted, 'CRDNT_X']
route_stops.loc[shifted, 'CRDNT_X'] = route_stops.loc[shifted, 'CRDNT_Y']
route_stops.loc[shifted, 'CRDNT_Y'] = route_stops.loc[shifted, 'Unnamed: 9']
route_stops[['CRDNT_X', 'CRDNT_Y']] = route_stops[['CRDNT_X', 'CRDNT_Y']].astype(float)
route_stops['노선번호'] = route_stops['ROUTE_NM'].map(lambda s: re.sub(r'(?<=[0-9A-Z])[가-힣]+$', '', s))

GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']

# ==== 13-1 ====
import json
from scipy import stats

# 구 경계 : p1에서 쓴 서울 행정동 경계(2019-04-03). 행정동 이름의 두 번째 단어가 자치구다.
GEO_PATH = BASE.parents[1] / 'p1' / 'aix_beginner_p1_eda_vibe_final' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson'
seoul_geo = json.loads(GEO_PATH.read_text(encoding='utf-8'))
gu_polys = []   # (자치구, 고리 좌표 목록, 경계 상자)
for f in seoul_geo['features']:
    f['properties']['gu'] = f['properties']['adm_nm'].split()[1]
    geom = f['geometry']
    for rings in (geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]):
        rings = [np.asarray(ring, dtype=float) for ring in rings]
        pts = np.vstack(rings)
        gu_polys.append((f['properties']['gu'], rings, (*pts.min(axis=0), *pts.max(axis=0))))


def assign_gu(lon, lat):
    """좌표마다 자치구 이름을 돌려준다(광선 투사, 짝홀 규칙). 어느 구에도 없으면 '서울 외'."""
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


loc['구_좌표'] = assign_gu(loc['경도'], loc['위도'])
route_stops['구_경유'] = assign_gu(route_stops['CRDNT_X'], route_stops['CRDNT_Y'])
bus['구_ARS'] = bus['버스정류장ARS번호'].str[:2].astype(int).map(lambda i: GU[i - 1] if 1 <= i <= 25 else '서울 외')
bus['구_좌표'] = bus['버스정류장ARS번호'].map(loc.set_index('버스정류장ARS번호')['구_좌표']).fillna('좌표 없음')
seoul_bus = bus[bus['구_ARS'] != '서울 외']

one = bus.drop_duplicates('버스정류장ARS번호')
one = one[(one['구_ARS'] != '서울 외') & (one['구_좌표'] != '좌표 없음')]
print(f"ARS 앞자리 구 ≠ 좌표 구 : {(one['구_ARS'] != one['구_좌표']).sum():,} / {len(one):,}개 정류장")

gu_routes = pd.DataFrame({
    '노선수_ARS': seoul_bus.groupby('구_ARS')['노선번호'].nunique(),
    '노선수_좌표': bus[bus['구_좌표'].isin(GU)].groupby('구_좌표')['노선번호'].nunique(),
    '노선수_경유': route_stops[route_stops['구_경유'].isin(GU)].groupby('구_경유')['노선번호'].nunique(),
}).reindex(GU)
gd_ars = set(seoul_bus.loc[seoul_bus['구_ARS'] == '강동구', '노선번호'])
gd_via = set(route_stops.loc[route_stops['구_경유'] == '강동구', '노선번호'])
print(f'강동구 노선(ARS 방식, {len(gd_ars)}개) :', ', '.join(sorted(gd_ars)))
print('경유 좌표로만 강동구를 지나는 노선 :', ', '.join(sorted(gd_via - gd_ars)) or '없음')
print(gu_routes.sort_values('노선수_ARS').head(8).to_string())

# ==== 13-2 ====
# 생활이동 : 서울 구에 도착한 행만 필요한 묶음으로 미리 합친다. '*'(3명 미만)는 행 수를 따로 세어 두고 나중에 대체값을 곱한다.
MV_KEYS = ['도착코드', '외부출발', '심야', '출근', '고령']
mv_parts = []
for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                      usecols=['도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동인구(합)'],
                      dtype={'이동인구(합)': str}):
    ch = ch[ch['도착 시군구 코드'].between(11010, 11250)]
    star = ch['이동인구(합)'].eq('*')
    mv_parts.append(pd.DataFrame({
        '도착코드': ch['도착 시군구 코드'],
        '외부출발': ~ch['출발 시군구 코드'].between(11010, 11250),
        '심야': ch['도착시간'].between(0, 4), '출근': ch['도착시간'].between(7, 9), '고령': ch['나이'] >= 65,
        '값': pd.to_numeric(ch['이동인구(합)'].where(~star)).fillna(0), '별': star.astype(int),
    }).groupby(MV_KEYS, as_index=False)[['값', '별']].sum())
mv_agg = pd.concat(mv_parts).groupby(MV_KEYS, as_index=False).sum()
print(f"서울 도착 '*' 행 : {mv_agg['별'].sum():,}")

GU_CODE = {11000 + 10 * (i + 1): gu for i, gu in enumerate(GU)}   # 생활이동의 구 코드 11010~11250 (종로구 ~ 강동구)


def moving_by_gu(star_value):
    """'*'을 star_value명으로 바꿨을 때 구별 도착 유동인구와 시간대·연령 비중."""
    d = mv_agg.assign(인원=mv_agg['값'] + star_value * mv_agg['별'])
    out = pd.DataFrame({'유동_도착': d.groupby('도착코드')['인원'].sum()})
    out['수도권유입'] = d[d['외부출발']].groupby('도착코드')['인원'].sum()
    for col, flag in [('심야비중', '심야'), ('출근비중', '출근'), ('고령도착비중', '고령')]:
        out[col] = d[d[flag]].groupby('도착코드')['인원'].sum() / out['유동_도착']
    return out.rename(index=GU_CODE).reindex(GU)


people_raw = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
people_raw = people_raw[people_raw['자치구'].isin(GU)].set_index('자치구').reindex(GU)
to_num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))
people = pd.DataFrame({'거주인구': to_num(people_raw['계']), '세대당인구': to_num(people_raw['세대당인구']),
                       '고령자': to_num(people_raw['65세이상고령자'])})
people['고령비율'] = people['고령자'] / people['거주인구']
people.head(3)

# ==== 13-3 ====
gu_df = pd.DataFrame({
    '승차': seoul_bus.groupby('구_ARS')['승차총승객수'].sum(),
    '승차_좌표': bus[bus['구_좌표'].isin(GU)].groupby('구_좌표')['승차총승객수'].sum(),
    '정류장수': seoul_bus.groupby('구_ARS')['버스정류장ARS번호'].nunique(),
}).reindex(GU).join(gu_routes).join(people).join(moving_by_gu(1.5))
gu_df['1인당승차'] = gu_df['승차'] / gu_df['거주인구']
gu_df['정류장일평균승차'] = gu_df['승차'] / gu_df['정류장수'] / N_DAYS


def corr_row(x, y):
    r, p = stats.pearsonr(x, y)
    rho, p_rho = stats.spearmanr(x, y)
    return {'Pearson r': r, 'p': p, 'Spearman ρ': rho, 'p(ρ)': p_rho}


def log_resid(y, x):
    """log(y)를 log(x)로 회귀한 잔차. 음수면 x에 비해 y가 적다."""
    b1, b0 = np.polyfit(np.log(x), np.log(y), 1)
    return pd.Series(np.log(y) - (b0 + b1 * np.log(x)), index=y.index)


print('X → 구별 월 버스 승차 (n = 25)')
print(pd.DataFrame({
    '노선 수 (ARS 방식)': corr_row(gu_df['노선수_ARS'], gu_df['승차']),
    '노선 수 (경유 좌표 방식)': corr_row(gu_df['노선수_경유'], gu_df['승차_좌표']),
    '유동인구(도착 합계)': corr_row(gu_df['유동_도착'], gu_df['승차']),
    '정류장 수': corr_row(gu_df['정류장수'], gu_df['승차']),
    '수도권에서 들어오는 유동인구': corr_row(gu_df['수도권유입'], gu_df['승차']),
    '거주인구': corr_row(gu_df['거주인구'], gu_df['승차']),
}).T.round(3).to_string())

# '*' 대체값을 바꿔도 "유동인구에 비해 승차가 적은/많은 구"가 같은가
sens = []
for sv in [0, 1, 1.5, 2, 2.9]:
    flow = moving_by_gu(sv)['유동_도착']
    res = log_resid(gu_df['승차'], flow)
    sens.append({"'*' 대체값": sv, 'Pearson r': round(stats.pearsonr(flow, gu_df['승차'])[0], 3),
                 '승차 적은 3구': ', '.join(res.nsmallest(3).index), '승차 많은 3구': ', '.join(res.nlargest(3).index)})
print(pd.DataFrame(sens).to_string(index=False))
gu_df['잔차'] = log_resid(gu_df['승차'], gu_df['유동_도착'])

# ==== 13-4 ====
def two_group_test(x, y):
    """x가 중앙값보다 큰 구(상위)와 나머지(하위)의 y를 Welch t검정과 Mann-Whitney U검정으로 비교한다."""
    hi = x > x.median()
    t = stats.ttest_ind(y[hi], y[~hi], equal_var=False)
    u = stats.mannwhitneyu(y[hi], y[~hi], alternative='two-sided')
    return {'상위 평균': y[hi].mean(), '하위 평균': y[~hi].mean(), 'Welch p': t.pvalue, 'Mann-Whitney p': u.pvalue}


h3 = two_group_test(gu_df['노선수_ARS'], gu_df['1인당승차'])
h4 = two_group_test(gu_df['고령비율'], gu_df['정류장일평균승차'])
h5 = corr_row(gu_df['심야비중'], gu_df['세대당인구'])
hyp = pd.DataFrame({
    '가설': ['H3 노선 수 상위 구 → 1인당 승차 많음', 'H4 고령 비율 상위 구 → 정류장 일평균 승차 많음',
             'H5 심야 도착 비중 ↔ 세대당인구 (음의 상관)'],
    '검정': ['Welch t', 'Welch t', 'Pearson'],
    'p': [h3['Welch p'], h4['Welch p'], h5['p']],
    '보조 p': [h3['Mann-Whitney p'], h4['Mann-Whitney p'], h5['p(ρ)']],
})
# Holm 보정 : p를 작은 순으로 (가설 수 - 순위)를 곱하고, 앞 값보다 작아지지 않게 누적 최댓값을 취한다.
order = hyp['p'].sort_values().index
hyp.loc[order, 'Holm p'] = (hyp.loc[order, 'p'] * np.arange(len(hyp), 0, -1)).cummax().clip(upper=1).to_numpy()
hyp['5% 기각'] = hyp['Holm p'] < 0.05
print(f"H3 평균 : 상위 {h3['상위 평균']:.1f}회 / 하위 {h3['하위 평균']:.1f}회, "
      f"H4 평균 : 상위 {h4['상위 평균']:.0f}명 / 하위 {h4['하위 평균']:.0f}명, H5 r = {h5['Pearson r']:.2f}")
print(hyp.round(4).to_string(index=False))

# ==== 13-5 ====
RES_BINS = [-0.6, -0.3, -0.1, 0.1, 0.3, 0.6]
res_cmap = cm.StepColormap(['#b2182b', '#ef8a62', '#f7f7f7', '#67a9cf', '#2166ac'], index=RES_BINS,
                           vmin=RES_BINS[0], vmax=RES_BINS[-1],
                           caption='유동인구 대비 버스 승차 (log 잔차) : 빨강 = 예상보다 적음, 파랑 = 많음')
for f in seoul_geo['features']:
    row = gu_df.loc[f['properties']['gu']]
    f['properties'].update({'잔차': round(float(row['잔차']), 2), '노선수': int(row['노선수_ARS']),
                            '1인당': f"{row['1인당승차']:.1f}회"})

fmap_gu = folium.Map(location=[37.5502, 126.982], zoom_start=11, tiles='OpenStreetMap')
folium.GeoJson(
    seoul_geo, name='구별 잔차',
    style_function=lambda f: {'fillColor': res_cmap(float(np.clip(f['properties']['잔차'], -0.59, 0.59))),
                              'fillOpacity': 0.7, 'color': '#888888', 'weight': 0.2},
    tooltip=folium.GeoJsonTooltip(fields=['gu', '잔차', '노선수', '1인당'],
                                  aliases=['자치구', '잔차', '지나는 노선 수', '인구 1인당 월 승차']),
).add_to(fmap_gu)
res_cmap.add_to(fmap_gu)
fmap_gu.save(OUT / '01_구별_유동대비승차_잔차지도.html')
print('지도 저장 :', OUT / '01_구별_유동대비승차_잔차지도.html')  # 노트북 출력에는 넣지 않는다. 브라우저로 연다.
