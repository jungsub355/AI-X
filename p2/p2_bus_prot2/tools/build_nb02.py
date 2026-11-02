"""02 노트북(교재 + 외부 데이터 보완 선별)의 셀 정의, 테스트 실행, 노트북 만들기.

사용 (p2 가상환경) :
  python build_nb02.py --test    셀 코드를 이 프로세스에서 차례로 실행해 출력을 본다(노트북 파일은 만들지 않음)
  python build_nb02.py --build   노트북을 만들고 커널로 처음부터 실행해 출력까지 저장한다
두 방식 모두 셀에서 오류가 나면 종료 코드 1로 끝난다. --build는 그때 노트북을 저장하지 않는다(기존 파일 유지).
"""
import ast
import contextlib
import io
import json
import os
import sys
import time
import traceback
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')      # sys.exit(문구)는 stderr로 나간다
TOOLS = Path(__file__).resolve().parent
NB_DIR = TOOLS.parent                                   # p2/p2_bus_prot2
NB_PATH = NB_DIR / '02_외부데이터_보완_선별.ipynb'
WORK = NB_DIR.parent / 'tools' / '_work'                # p2/tools/_work (gitignore 대상)
sys.path.insert(0, str(TOOLS))
from cells_code import C as C01, cell_label             # noqa: E402  01 노트북의 통계 검정 도구('stat_helpers')를 그대로 쓴다

CELLS = []


def md(src):
    CELLS.append(('markdown', src.strip('\n')))


def code(src):
    CELLS.append(('code', src.strip('\n')))


# ---------------------------------------------------------------- 머리말
md(r'''
# 02. 교재 데이터 + 외부 데이터로 보완한 구 선별

- 01 노트북(`01_교재데이터_필요구_선별.ipynb`)은 **교재 CSV 5개만** 썼다. 이 노트북은 **교재 데이터에 외부 데이터를 더해** 두 가지를 다룬다.
  1. 01의 지정 주제 3(낮 시간 65세 이상 이동이 잦은데 마을버스가 부족한 구)을 외부 데이터로 보완한다.
  2. 고지대 구 가운데 유동인구가 많은 구를 고르고, 그 안에서 (2-1) 유동인구 대비, (2-2) 거주인구 대비 정류장·노선이 부족한 구를 고른다.
- 데이터 기준 : 2022년 4월 (외부 자료도 2022년 4월에 맞췄다)
- 경로는 모두 이 노트북 폴더(`AI-X/p2/p2_bus_prot2/`) 기준이다. 교재 자료는 `../scheme/`, 외부 자료는 `../rawfiles/`와 `../../p1/rawfiles/`에 있다.

| 구분 | 자료 | 출처 | 파일 | 쓰는 곳 |
|---|---|---|---|---|
| 교재 | 버스 승하차, 정류장 목록, 생활이동, 주민등록 | 교재 제공 CSV | `scheme/1.1~1.3` | 노선 유형·공급표, 유동인구(도착), 거주인구 |
| **외부** | 행정동 단위 서울 생활인구(내국인) | 서울 열린데이터광장 OA-14991 | `rawfiles/LOCAL_PEOPLE_DONG_2022_상반기.zip` 안의 2022년 4월 파일 | 동별 낮 시간 65세 이상 생활인구 |
| **외부** | 서울시 버스정류소 위치정보 | 서울 열린데이터광장 OA-15067 | `rawfiles/2022년각월1일기준_서울시버스정류소위치정보.csv` (2022-04-01 기준) | 정류장 좌표 |
| **외부** | 서울 행정동 경계(2019-04-03, 424개 동) | p1 분석에서 쓴 경계 | `p1/rawfiles/seoul_hangjeongdong_20190403.geojson` | 정류장 → 동, 동 면적, 정류장 300m 권역 |
''')

# ---------------------------------------------------------------- A. 준비
md(r'''
## A. 준비

### A-1. 라이브러리와 공통 값
''')
code(r'''
from pathlib import Path
import json
import re
import zipfile

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.spatial import cKDTree

plt.rc('font', family='Malgun Gothic')
plt.rc('axes', unicode_minus=False)
sns.set_theme(font='Malgun Gothic', rc={'axes.unicode_minus': False}, style='whitegrid')
pd.set_option('display.max_columns', 30)
pd.set_option('display.width', 200)

BASE = Path.cwd()                         # p2/p2_bus_prot2
SCHEME = BASE.parent / 'scheme'           # 교재 자료
RAW = BASE.parent / 'rawfiles'            # 외부 자료 (p2 공용)
GEO_PATH = BASE.parents[1] / 'p1' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson'   # 외부 자료 (p1 공용)

GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']   # ARS번호 앞 두 자리 01~25 순서
GU_CODE = {11000 + 10 * (i + 1): gu for i, gu in enumerate(GU)}   # 생활이동 구 코드 11010~11250
N_DAYS = 30                               # 2022년 4월 : 30일 (공휴일 없음)
STAR = 1.5                                # 생활이동 '*'(3명 미만)는 1.5명으로 둔다
TOP_N = 5                                 # 주제마다 선별하는 구 수
DAY = range(10, 16)                       # 낮 : 10~15시 (01 노트북 주제 3과 같음)
WALK_M = 300                              # 고령층 도보 접근 거리 : 정류장에서 300m
LIVE_M = 500                              # 생활권 격자 : 어느 버스 정류장에서든 500m 안
CELL_M = 100                              # 격자 간격(m)
M_PER_LON, M_PER_LAT = 88_200, 111_000    # 서울 위도에서 경도·위도 1도의 길이(m). prototype 노트북 9-2절과 같은 근사
''')

md(r'''
### A-2. 교재 : 버스 승하차와 구별 공급표

- 01 노트북 A-2·A-3절과 같은 방법이다. `~` 행(가상 기점·종점)과 서울 밖 정류장(ARS 앞 두 자리 26 이상)을 뺀다.
- 노선 유형은 데이터에 열이 없어 번호 규칙으로 나눈다(N = 심야, 한글 + 숫자 = 마을, 세 자리 = 간선, 9로 시작하는 네 자리 = 광역, 그 밖의 네 자리 = 지선).
- 정류장 수는 교재 정류장 목록 기준, 마을 정류장 수는 4월에 마을버스 승하차 기록이 있는 정류장 수다.
''')
code(r'''
bus_all = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                      dtype={'버스정류장ARS번호': str, '노선번호': str})
bus_all = bus_all[bus_all['버스정류장ARS번호'] != '~'].copy()     # '~' = 가상 기점·종점(차고지)
bus_all['앞두자리'] = bus_all['버스정류장ARS번호'].str[:2].astype(int)
assert bus_all['사용일자'].nunique() == N_DAYS


def route_type(no):
    """노선번호 규칙으로 유형을 나눈다(데이터에 유형 열이 없다)."""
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


bus_all['유형'] = bus_all['노선번호'].map(route_type)
bus = bus_all[bus_all['앞두자리'].between(1, 25)].copy()       # 서울 정류장만
bus['자치구'] = bus['앞두자리'].map(lambda i: GU[i - 1])
stop_route = bus.drop_duplicates(['버스정류장ARS번호', '노선번호'])[['자치구', '버스정류장ARS번호', '노선번호', '유형']]

station_list = pd.read_csv(SCHEME / '1.1 bus_station.csv', encoding='utf-8-sig', dtype={'ARS-ID': str})
st_pre = station_list['ARS-ID'].str[:2].astype(int)
station_list['자치구'] = st_pre.map(lambda i: GU[i - 1] if 1 <= i <= 25 else None)

maeul = stop_route[stop_route['유형'] == '마을']
supply = pd.DataFrame({
    '정류장 수': station_list.groupby('자치구').size(),                          # 교재 정류장 목록 기준
    '운행 정류장 수': stop_route.groupby('자치구')['버스정류장ARS번호'].nunique(),   # 4월 승하차 기록이 있는 정류장
    '노선 수': stop_route.groupby('자치구')['노선번호'].nunique(),
    '마을 노선 수': maeul.groupby('자치구')['노선번호'].nunique(),
    '마을 정류장 수': maeul.groupby('자치구')['버스정류장ARS번호'].nunique(),
}).reindex(GU).fillna(0).astype(int)
print('노선 유형별 노선 수 :', stop_route.drop_duplicates('노선번호')['유형'].value_counts().to_dict())
print(f"정류장 목록 {supply['정류장 수'].sum():,}개, 운행 정류장 {supply['운행 정류장 수'].sum():,}개, "
      f"마을 정류장 {maeul['버스정류장ARS번호'].nunique():,}개")
supply.sort_values('노선 수')
''')

md(r'''
### A-3. 교재 : 생활이동 도착과 주민등록

- 생활이동(1.44GB)을 한 번 읽어 서울 구에 **도착한** 이동을 요일 × 도착시간 × 도착 구 × 나이로 모은다(약 1분).
- 유동인구 = 구에 도착한 이동의 하루 평균(30일). 01 노트북 A-4절과 같은 값이다.
- 주민등록(2022년 1분기)에서 거주인구와 65세 이상 인구를 쓴다.
''')
code(r'''
ARR_KEYS = ['요일', '도착시간', '도착', '나이']
parts, n_rows = [], 0
for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                      usecols=['요일', '도착시간', '도착 시군구 코드', '나이', '이동인구(합)'], dtype={'이동인구(합)': str}):
    n_rows += len(ch)
    ch = ch[ch['도착 시군구 코드'].between(11010, 11250)]
    star = ch['이동인구(합)'].eq('*')
    val = pd.to_numeric(ch['이동인구(합)'].where(~star)).fillna(0) + STAR * star
    parts.append(pd.DataFrame({'요일': ch['요일'], '도착시간': ch['도착시간'], '도착': ch['도착 시군구 코드'],
                               '나이': ch['나이'], '인원': val}).groupby(ARR_KEYS, as_index=False)['인원'].sum())
arr = pd.concat(parts).groupby(ARR_KEYS, as_index=False)['인원'].sum()
del parts
arr['자치구'] = arr['도착'].map(GU_CODE)


def arrivals(mask=None, days=N_DAYS):
    """조건(mask)에 맞는 생활이동 도착 인원의 구별 하루 평균."""
    d = arr if mask is None else arr[mask]
    return d.groupby('자치구')['인원'].sum().reindex(GU, fill_value=0) / days


num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))
ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
ppl = ppl[ppl['자치구'].isin(GU)].set_index('자치구').reindex(GU)
people = pd.DataFrame({'거주인구': num(ppl['계']), '65세 이상': num(ppl['65세이상고령자'])})
flow = arrivals()
print(f'생활이동 {n_rows:,}행 → 서울 도착 하루 평균 {flow.sum():,.0f}명')
print(f"주민등록 {ppl['기간'].iloc[0]} : 거주인구 {people['거주인구'].sum():,}명, 65세 이상 {people['65세 이상'].sum():,}명")
''')

md(r'''
### A-4. 통계 검정 방법

각 선별 아래에 **검정** 절을 둔다. 01 노트북 A-7절과 같은 도구(같은 코드)를 쓴다.

| 검정 | 쓰는 곳 | 전체 검정 | 구별 검정 |
|---|---|---|---|
| **회귀 잔차 검정** (`supply_test`) | C-4 마을 정류장, D-4 (2-1), D-5 (2-2) | log(공급) = a + b·log(수요)의 기울기 b t검정, Spearman 순위 상관 | 외부 스튜던트화 잔차의 한쪽 t검정 (자유도 n − 3) |
| **집단 비교 검정** (`group_test`) | C-4 동별 마을버스 300m 밖 비율, D-2 동별 고지대 비율 | Kruskal-Wallis (구마다 분포가 다른가) | 그 구의 동 vs 나머지 동 Mann-Whitney U 한쪽 검정 |

- 회귀는 25개 구로 맞추고, 검정과 **Holm 보정**은 그 선별의 대상 구(예 : 낮 65세 이상 생활인구가 많은 13개 구, 고지대·유동 많음 5개 구)에만 한다.
- 그림 : 왼쪽 = 근거 자료(회귀선과 95% 예측구간 / 구별 동 분포), 오른쪽 = 구별 검정 결과. 빨강 = 선별된 구, 파랑 = 선별되지 않은 구, 회색 = 검정 대상 아님, 검은 테두리 = Holm 보정 뒤에도 유의.
- 구가 25개뿐이라 검정력이 낮다. "유의하지 않다"는 "이 자료로는 우연과 구별할 수 없다"는 뜻이다. 동 단위 검정은 이웃한 동끼리 비슷한 값을 가지기 쉬워(공간 자기상관) p값이 실제보다 작게 나올 수 있다.
''')
code(C01['stat_helpers'])

# ---------------------------------------------------------------- B. 외부 데이터
md(r'''
## B. 외부 데이터 읽기

### B-1. 정류장 좌표 (서울시 버스정류소 위치정보, OA-15067)

- 파일에는 2022년 매월 1일 기준 목록이 들어 있다. 2022-04-01 목록을 먼저 쓰고, 거기에 없는 정류장은 4월에 가까운 달의 좌표로 채운다.
- 이 파일의 정류장 번호(`STTN_NO`)는 앞자리 0이 빠져 있어 5자리로 맞춘다(`1001` → `01001`).
- 교재 승하차의 정류장(ARS번호)과 맞춘다. 교재 정류장 목록(1.1 bus_station.csv)에는 좌표가 없다.
''')
code(r'''
loc_all = pd.read_csv(RAW / '2022년각월1일기준_서울시버스정류소위치정보.csv', encoding='cp949', dtype={'STTN_NO': str})
loc_all['ARS'] = loc_all['STTN_NO'].str.zfill(5)
loc_all['월 차이'] = (loc_all['STDR_DE'] // 100 % 100 - 4).abs()
loc = (loc_all.sort_values(['월 차이', 'STDR_DE']).drop_duplicates('ARS')
       .rename(columns={'CRDNT_X': '경도', 'CRDNT_Y': '위도'})[['ARS', 'STTN_NM', '경도', '위도', 'STDR_DE']])
print('기준일 :', sorted(loc_all['STDR_DE'].unique()))

stops = (stop_route.groupby('버스정류장ARS번호')
         .agg(자치구=('자치구', 'first'), 노선수=('노선번호', 'nunique'), 마을=('유형', lambda s: (s == '마을').any()))
         .reset_index().rename(columns={'버스정류장ARS번호': 'ARS'})
         .merge(loc, on='ARS', how='left'))
has_xy = stops['경도'].notna()
print(f"운행 정류장 {len(stops):,}개 중 좌표가 있는 정류장 {has_xy.sum():,}개({has_xy.mean():.1%}), "
      f"그중 2022-04-01 목록 {(stops['STDR_DE'] == 20220401).sum():,}개")
print(f"마을버스 정류장 {stops['마을'].sum():,}개 중 좌표 있음 {(has_xy & stops['마을']).sum():,}개")
stops = stops[has_xy].copy()
''')

md(r'''
### B-2. 행정동 경계와 정류장 → 행정동

- p1에서 쓴 서울 행정동 경계(2019-04-03, 424개 동)를 쓴다. prototype 노트북 14-1절과 같은 방법(경계 상자로 거른 뒤 반직선 교차 검사)으로 정류장을 동에 넣는다.
- 동 면적은 경위도를 미터로 근사(서울 위도 기준)해 다각형 넓이로 구한다.
''')
code(r'''
geo = json.loads(GEO_PATH.read_text(encoding='utf-8'))


def build_polys(geo, key):
    """geojson 다각형마다 (이름, 고리 좌표 목록, 경계 상자)를 만든다."""
    polys = []
    for feat in geo['features']:
        geom = feat['geometry']
        for rings in (geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]):
            rings = [np.asarray(ring, dtype=float) for ring in rings]
            pts = np.vstack(rings)
            polys.append((key(feat), rings, (*pts.min(axis=0), *pts.max(axis=0))))
    return polys


def assign_area(lon, lat, polys):
    """좌표마다 polys의 이름을 돌려준다. 어느 영역에도 없으면 '서울 외'."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    out = np.full(len(lon), '서울 외', dtype=object)
    for name, rings, (x0, y0, x1, y1) in polys:
        idx = np.where((lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1))[0]
        if len(idx) == 0:
            continue
        px, py = lon[idx, None], lat[idx, None]
        cross = np.zeros(len(idx), dtype=int)
        for ring in rings:
            xi, yi, xj, yj = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
            with np.errstate(divide='ignore', invalid='ignore'):
                cross += (((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi) + xi)).sum(axis=1)
        out[idx[cross % 2 == 1]] = name
    return out


def ring_area_km2(ring):
    x, y = ring[:, 0] * M_PER_LON, ring[:, 1] * M_PER_LAT
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2 / 1e6


dong_polys = build_polys(geo, lambda feat: feat['properties']['adm_nm'])
dong = pd.DataFrame([{'행정동': f['properties']['adm_nm'], '동코드': f['properties']['adm_cd2'][:8]}
                     for f in geo['features']]).drop_duplicates('행정동').set_index('행정동')
dong['자치구'] = dong.index.str.split().str[1]
dong['면적km²'] = pd.Series([ring_area_km2(r[0]) - sum(ring_area_km2(h) for h in r[1:]) for _, r, _ in dong_polys],
                           index=[n for n, _, _ in dong_polys]).groupby(level=0).sum()
stops['행정동'] = assign_area(stops['경도'], stops['위도'], dong_polys)
inside = stops['행정동'] != '서울 외'
same_gu = stops.loc[inside, '행정동'].str.split().str[1] == stops.loc[inside, '자치구']
print(f"행정동 {len(dong)}개, 면적 합 {dong['면적km²'].sum():.0f}km²")
print(f"정류장 {len(stops):,}개 중 서울 행정동 안 {inside.sum():,}개, ARS 앞자리 구와 좌표 구가 같은 정류장 {same_gu.mean():.1%}")
''')

md(r'''
### B-3. 행정동 단위 서울 생활인구 (OA-14991, 2022년 4월)

- 생활인구는 "그 시간에 그 동에 있는 사람 수"다(통신 데이터 + 공공 데이터로 추정). 생활이동(이동 건수)과 달리 **집에 머무는 사람도 들어간다.**
- 65세 이상 = 남녀 65~69세 + 70세 이상. 낮 = 10~15시. 4월 30일 × 6시간의 **시간당 평균**을 쓴다.
- 4월 파일은 줄마다 칸이 머리글보다 하나 많다(줄 끝 쉼표). 그대로 읽으면 첫 열이 색인이 되어 열이 한 칸씩 밀리므로 `index_col=False`로 읽는다.
- 행정동코드(8자리)는 경계 파일의 `adm_cd2` 앞 8자리와 맞춘다. 2019년 뒤에 나뉘거나 바뀐 동은 경계와 맞지 않아, 동 단위 분석에서는 빠지고 구 합계에는 들어간다(구 = 코드 앞 5자리).
''')
code(r'''
OLD_COLS = ['남자65세부터69세생활인구수', '남자70세이상생활인구수', '여자65세부터69세생활인구수', '여자70세이상생활인구수']
with zipfile.ZipFile(RAW / 'LOCAL_PEOPLE_DONG_2022_상반기.zip') as z, z.open('LOCAL_PEOPLE_DONG_202204.csv') as f:
    lp = pd.read_csv(f, encoding='utf-8-sig', usecols=['기준일ID', '시간대구분', '행정동코드', '총생활인구수'] + OLD_COLS,
                     dtype={'행정동코드': str}, index_col=False)
assert lp['기준일ID'].between(20220401, 20220430).all() and lp['기준일ID'].nunique() == N_DAYS
assert lp['시간대구분'].nunique() == 24 and lp['행정동코드'].str.len().eq(8).all()
lp['65세 이상'] = lp[OLD_COLS].sum(axis=1)
lp_day = lp[lp['시간대구분'].isin(DAY)].groupby('행정동코드')[['65세 이상', '총생활인구수']].mean()   # 낮 시간당 평균

gu_of_code = {c[:5]: g for c, g in zip(dong['동코드'], dong['자치구'])}
lp_day['자치구'] = lp_day.index.str[:5].map(gu_of_code)
code_to_dong = pd.Series(dong.index, index=dong['동코드'])
lp_day['행정동'] = lp_day.index.map(code_to_dong)
lost = lp_day['행정동'].isna()
print(f"생활인구 4월 : 행정동 {len(lp_day)}개, 구를 못 찾은 코드 {lp_day['자치구'].isna().sum()}개")
print(f"경계와 맞지 않는 동 {lost.sum()}개(낮 65세 이상 생활인구의 {lp_day.loc[lost, '65세 이상'].sum() / lp_day['65세 이상'].sum():.1%}) :",
      ', '.join(f"{c}({g})" for c, g in lp_day.loc[lost, '자치구'].items()))
dong['65세+ 낮 생활인구'] = lp_day.dropna(subset=['행정동']).set_index('행정동')['65세 이상']
lp_gu = lp_day.groupby('자치구')[['65세 이상', '총생활인구수']].sum().reindex(GU)
print(f"서울 낮 시간당 평균 생활인구 {lp_gu['총생활인구수'].sum():,.0f}명, 그중 65세 이상 {lp_gu['65세 이상'].sum():,.0f}명")
''')

# ---------------------------------------------------------------- C. 주제 3 보완
md(r'''
## C. 주제 3 보완 : 낮 시간 65세 이상이 많은데 마을버스가 부족한 구

### C-1. 01 노트북 주제 3 재현 (교재 데이터만)

- 수요 : 65세 이상(생활이동 나이 65·70·75·80)이 10~15시에 도착한 하루 평균 인원
- **마을 공백 지수** = (마을 정류장 1곳당 65세 이상 낮 도착) ÷ (서울 전체 값). 1보다 크면 서울 평균보다 마을버스 정류장이 부족하다.
- 선별 : 65세 이상 낮 도착이 중앙값 이상인 13개 구 가운데 마을 공백 지수 상위 5개
''')
code(r'''
old_day = arr['도착시간'].isin(DAY) & (arr['나이'] >= 65)
senior = pd.DataFrame({
    '65세+ 낮 도착(하루)': arrivals(old_day),
    '65세+ 인구': people['65세 이상'],
    '마을 노선 수': supply['마을 노선 수'],
    '마을 정류장 수': supply['마을 정류장 수'],
})


def gap_index(demand, stops_n):
    """정류장 1곳당 수요 ÷ 서울 전체 값."""
    return demand / stops_n / (demand.sum() / stops_n.sum())


senior['마을 공백 지수(교재)'] = gap_index(senior['65세+ 낮 도착(하루)'], senior['마을 정류장 수'])
busy_text = senior['65세+ 낮 도착(하루)'] >= senior['65세+ 낮 도착(하루)'].median()
chosen_text = senior.loc[busy_text, '마을 공백 지수(교재)'].nlargest(TOP_N).index.tolist()
print('교재 데이터만 쓴 주제 3 선별(01 노트북과 같아야 함) :', ', '.join(chosen_text))
senior.loc[chosen_text].round(2)
''')

md(r'''
### C-2. 수요를 생활인구로 바꿔 보기 (외부 : 생활인구)

- 생활이동 도착은 "10~15시에 그 구에 **도착한 이동**"이다. 다른 구에서 들어오는 이동이 많은 중구·종로처럼 방문 중심인 구가 크게 나오고, 집 근처에서 짧게 다니는 고령층은 이동 1건으로 잡히지 않을 수 있다.
- 생활인구는 "10~15시에 그 구에 **있는** 65세 이상"이다. 집에 머무는 주민도 들어가므로, 생활권 안의 짧은 이동(마을버스가 맡는 수요)의 잠재 규모에 더 가깝다.
- 두 수요로 마을 공백 지수를 각각 계산해 비교한다.
''')
code(r'''
senior['65세+ 낮 생활인구'] = lp_gu['65세 이상']
senior['마을 공백 지수(생활인구)'] = gap_index(senior['65세+ 낮 생활인구'], senior['마을 정류장 수'])
senior['도착 ÷ 생활인구'] = senior['65세+ 낮 도착(하루)'] / senior['65세+ 낮 생활인구']
rho_d, p_d = stats.spearmanr(senior['65세+ 낮 도착(하루)'], senior['65세+ 낮 생활인구'])
rho_g, p_g = stats.spearmanr(senior['마을 공백 지수(교재)'], senior['마을 공백 지수(생활인구)'])
print(f'65세+ 낮 도착 vs 낮 생활인구 : ρ = {rho_d:.2f} (p = {p_d:.4f})')
print(f'마을 공백 지수 교재 vs 생활인구 : ρ = {rho_g:.2f} (p = {p_g:.4f})')
print('도착 ÷ 생활인구 상위(방문 중심) :', senior['도착 ÷ 생활인구'].nlargest(4).round(2).to_dict())
senior[['65세+ 낮 도착(하루)', '65세+ 낮 생활인구', '도착 ÷ 생활인구', '마을 정류장 수',
        '마을 공백 지수(교재)', '마을 공백 지수(생활인구)']].round(2).sort_values('마을 공백 지수(생활인구)', ascending=False)
''')

md(r'''
### C-3. 공급을 "걸어서 닿는 범위"로 바꿔 보기 (외부 : 정류장 좌표, 행정동 경계)

- 정류장 **수**는 정류장이 한곳에 몰려 있어도 같게 센다. 고령층에게는 집에서 정류장까지 걸어서 닿는지가 중요하다.
- 서울을 100m 격자로 나누고, 격자마다 가장 가까운 마을버스 정류장·버스 정류장까지 거리를 잰다.
- **생활권 격자** : 어느 버스 정류장에서든 500m 안인 격자. 산·하천처럼 사람이 살지 않는 땅이 "공백"으로 잡히지 않게 한다.
- 동마다 생활권 격자 가운데 마을버스 정류장 300m 밖인 비율을 구하고, 동의 낮 65세 이상 생활인구에 곱해 **마을버스 300m 밖 65세 이상**을 추정한다(동 안에서는 고르게 산다고 가정).
- 같은 방법으로 **모든 버스 정류장 300m 밖** 비율도 구한다. 마을버스는 없어도 다른 버스가 가까운 곳을 가려 보기 위해서다.
''')
code(r'''
x0, y0 = min(b[0] for *_, b in dong_polys), min(b[1] for *_, b in dong_polys)
x1, y1 = max(b[2] for *_, b in dong_polys), max(b[3] for *_, b in dong_polys)
gx, gy = np.meshgrid(np.arange(x0, x1, CELL_M / M_PER_LON), np.arange(y0, y1, CELL_M / M_PER_LAT))
grid = pd.DataFrame({'경도': gx.ravel(), '위도': gy.ravel()})
grid['행정동'] = assign_area(grid['경도'], grid['위도'], dong_polys)
grid = grid[grid['행정동'] != '서울 외'].copy()

to_m = lambda d: np.column_stack([d['경도'] * M_PER_LON, d['위도'] * M_PER_LAT])
grid['정류장 거리'] = cKDTree(to_m(stops)).query(to_m(grid))[0]
grid['마을 거리'] = cKDTree(to_m(stops[stops['마을']])).query(to_m(grid))[0]
live = grid[grid['정류장 거리'] <= LIVE_M]
cov = live.groupby('행정동').agg(생활권격자=('마을 거리', 'size'),
                               마을300밖=('마을 거리', lambda d: (d > WALK_M).mean()),
                               정류장300밖=('정류장 거리', lambda d: (d > WALK_M).mean()))
dong = dong.join(cov)
dong['마을300밖 65세+'] = dong['65세+ 낮 생활인구'] * dong['마을300밖']
dong['정류장300밖 65세+'] = dong['65세+ 낮 생활인구'] * dong['정류장300밖']
print(f"서울 격자 {len(grid):,}개({len(grid) * CELL_M ** 2 / 1e6:.0f}km²), 생활권 격자 {len(live):,}개({len(live) / len(grid):.0%})")
print(f"생활권 격자 중 마을버스 정류장 {WALK_M}m 밖 {(live['마을 거리'] > WALK_M).mean():.1%}, "
      f"모든 버스 정류장 {WALK_M}m 밖 {(live['정류장 거리'] > WALK_M).mean():.1%}")

g = dong.dropna(subset=['65세+ 낮 생활인구', '생활권격자']).groupby('자치구')
senior['마을 300m 밖 비율'] = (g['마을300밖 65세+'].sum() / g['65세+ 낮 생활인구'].sum()).reindex(GU)
senior['정류장 300m 밖 비율'] = (g['정류장300밖 65세+'].sum() / g['65세+ 낮 생활인구'].sum()).reindex(GU)
senior['마을 300m 밖 65세+'] = g['마을300밖 65세+'].sum().reindex(GU)
senior[['65세+ 낮 생활인구', '마을 정류장 수', '마을 300m 밖 비율', '정류장 300m 밖 비율', '마을 300m 밖 65세+']] \
    .round({'65세+ 낮 생활인구': 0, '마을 300m 밖 비율': 3, '정류장 300m 밖 비율': 3, '마을 300m 밖 65세+': 0}) \
    .sort_values('마을 300m 밖 비율', ascending=False)
''')

md(r'''
### C-4. 보완한 주제 3 선별

- 대상 : 낮 65세 이상 **생활인구**가 25개 구 중앙값 이상인 구(13개)
- 점수 : 마을 공백 지수(생활인구 기준)와 마을버스 300m 밖 비율을 25개 구 안의 백분위로 바꿔 평균한다(1 = 가장 필요). 두 지표가 서로 다른 면(정류장 1곳이 맡는 사람 수 / 걸어서 닿지 않는 사람 비율)을 보기 때문이다.
- 상위 5개를 고르고 01 노트북(교재만)의 선별과 비교한다.
''')
code(r'''
busy = senior['65세+ 낮 생활인구'] >= senior['65세+ 낮 생활인구'].median()
pct = senior[['마을 공백 지수(생활인구)', '마을 300m 밖 비율']].rank(pct=True)
senior['보완 점수'] = pct.mean(axis=1)
chosen3 = senior.loc[busy, '보완 점수'].nlargest(TOP_N).index.tolist()
print(f'낮 65세 이상 생활인구가 중앙값 이상인 구 {busy.sum()}개 중 보완 점수 상위 {TOP_N}개 :', ', '.join(chosen3))
print('01 노트북(교재만)과 겹치는 구 :', ', '.join(g for g in chosen3 if g in chosen_text) or '없음')
print('01에서만 뽑힌 구 :', ', '.join(g for g in chosen_text if g not in chosen3) or '없음',
      '/ 보완에서만 뽑힌 구 :', ', '.join(g for g in chosen3 if g not in chosen_text) or '없음')

fig, ax = plt.subplots(figsize=(8, 6.5))
s = senior['보완 점수'].where(busy).dropna().sort_values()
ax.barh(s.index, s.values, color=['#d62728' if g in chosen3 else '#9ecae1' for g in s.index])
ax.set_title('주제 3 보완 : 낮 65세 이상 생활인구 상위 13개 구의 마을버스 부족 점수')
ax.set_xlabel('보완 점수 (마을 공백 지수·마을버스 300m 밖 비율의 백분위 평균, 1 = 가장 필요)')
plt.tight_layout()
plt.show()
senior.loc[busy].sort_values('보완 점수', ascending=False)[
    ['65세+ 낮 생활인구', '마을 노선 수', '마을 정류장 수', '마을 공백 지수(교재)', '마을 공백 지수(생활인구)',
     '마을 300m 밖 비율', '정류장 300m 밖 비율', '보완 점수']].round(3)
''')

md(r'''
#### C-4 검정

- 보완 점수는 두 지표의 백분위 평균이므로, 두 지표를 각각 검정한다. 검정 대상은 낮 65세 이상 생활인구가 중앙값 이상인 13개 구다.
- (1) **마을 정류장 수** : 전체 가설 "낮 65세 이상 생활인구가 많은 구에 마을 정류장도 많은가", 구별 가설 H0 "회귀선 예상과 같다" / H1 "예상보다 적다"
- (2) **마을버스 300m 밖 비율(동 단위)** : 전체 가설 "구마다 동의 300m 밖 비율 분포가 다른가", 구별 가설 H0 "그 구 동들과 나머지 동들이 같다" / H1 "그 구 동들이 더 높다"
''')
code(r'''
eval3 = senior.index[busy]
supply_test('C 보완 주제 3 : 마을 정류장', senior['65세+ 낮 생활인구'], senior['마을 정류장 수'], chosen3, eval_gu=eval3,
            xlabel='낮 65세 이상 생활인구', ylabel='마을 정류장 수')
plot_test('C 보완 주제 3 : 마을 정류장', 'C-4 검정 (1) : 낮 65세 이상 생활인구에 비해 마을버스 정류장이 적은 구 (검정 대상 13개 구)')
cov_dong = dong.dropna(subset=['마을300밖'])
group_test('C 보완 주제 3 : 마을버스 300m 밖(동)', cov_dong['마을300밖'], cov_dong['자치구'], chosen3, eval_gu=eval3,
           side='greater', what='마을버스 300m 밖 비율', unit='동')
plot_test('C 보완 주제 3 : 마을버스 300m 밖(동)', 'C-4 검정 (2) : 생활권이 마을버스 정류장에서 300m 넘게 떨어진 비율이 높은 구 (동 단위)')
''')

md(r'''
### C-5. 동 단위 후보

- 마을버스 정류장 300m 밖에 있는 낮 65세 이상(추정)이 많은 동. 다른 버스 정류장도 300m 밖인 비율을 함께 보면, 마을버스 신설이 가장 필요한 곳(둘 다 높음)과 다른 버스로 갈음되는 곳(마을만 높음)을 나눌 수 있다.
''')
code(r'''
cols = ['자치구', '65세+ 낮 생활인구', '마을300밖', '정류장300밖', '마을300밖 65세+']
top_dong = dong.dropna(subset=['마을300밖 65세+']).nlargest(15, '마을300밖 65세+')[cols]
print('선별된 구 안에서 마을버스 300m 밖 65세 이상이 많은 동 :')
for gu in chosen3:
    d = dong[dong['자치구'] == gu].dropna(subset=['마을300밖 65세+']).nlargest(3, '마을300밖 65세+')
    print(f"  {gu} : " + ', '.join(f"{n.split()[-1]}({v:,.0f}명, 마을 밖 {r:.0%})"
                                   for n, v, r in zip(d.index, d['마을300밖 65세+'], d['마을300밖'])))
top_dong.round({'65세+ 낮 생활인구': 0, '마을300밖': 3, '정류장300밖': 3, '마을300밖 65세+': 0})
''')

# ---------------------------------------------------------------- D. 고지대 구
md(r'''
## D. 고지대 구 가운데 유동인구가 많은 구, 그 안에서 정류장·노선이 부족한 구

### D-1. 수치표고모델 읽기 (외부 : 국토지리정보원 공개DEM 90m)

- 국토지리정보원 국토정보플랫폼의 **공개DEM**(격자 90m, 1:50,000 도엽 단위)을 쓴다. 파일은 `rawfiles/dem/`의 zip이다.
- **분석은 2022년판**으로 한다(버스 자료와 같은 해). 2025년판은 교차 검증·비교에만 쓴다.
- 서울은 도엽 4개(37608 북서, 37612 남서, 37705 북동, 37709 남동)로 덮인다. 37607·37706·37710은 서울 밖이다.
- zip 안의 `.img`(ERDAS Imagine 형식)를 압축을 풀지 않고 표준 라이브러리로 읽는다. 무압축 실수(f32) 블록이라 별도 패키지가 필요 없다. 빈 값은 -9999다.
- 좌표계는 UTM-K(Korea 2000 / Unified CS : 횡메르카토르, GRS80, 중앙 경선 127.5°, 원점 위도 38°, 축척 0.9996, 가산값 1,000,000 / 2,000,000)다. 경위도 점을 이 좌표로 바꾼 뒤 **가장 가까운 90m 칸의 높이**를 쓴다.
''')
code(r'''
import struct

DEM_DIR = RAW / 'dem'
DEM_MAIN, DEM_CHECK = '2022', '2025'      # 분석 / 교차 검증


def read_hfa(zip_path):
    """zip 안의 ERDAS Imagine(.img) DEM을 읽는다(무압축 f32 블록만). (높이 배열, 왼쪽 위 칸 중심 x, y, 칸 크기)"""
    with zipfile.ZipFile(zip_path) as z:
        data = z.read(next(n for n in z.namelist() if n.lower().endswith('.img')))
    assert data[:15] == b'EHFA_HEADER_TAG'
    stack, nodes = [struct.unpack_from('<IIIHI', data, struct.unpack_from('<I', data, 16)[0])[2]], {}
    while stack:                                   # HFA 노드 트리 : 노드 종류 → 데이터 위치
        ptr = stack.pop()
        while ptr:
            nxt, _, _, child, dptr, _ = struct.unpack_from('<6I', data, ptr)
            nodes.setdefault(data[ptr + 88:ptr + 120].split(b'\0')[0].decode('latin1'), dptr)
            if child:
                stack.append(child)
            ptr = nxt
    w, h, _, ptype, bw, bh = struct.unpack_from('<iiHHii', data, nodes['Eimg_Layer'])
    assert ptype == 9, '자료형이 f32가 아님'
    p = nodes['Eprj_MapInfo']
    p += 8 + struct.unpack_from('<I', data, p)[0]  # 투영 이름 건너뜀
    ulx, uly = struct.unpack_from('<dd', data, p + 8)
    cell = struct.unpack_from('<d', data, p + 8 + 24 + 24)[0]
    q = nodes['Eimg_NonInitializedValue'] + 8
    nodata = struct.unpack_from('<d' if struct.unpack_from('<iiHH', data, q)[2] == 10 else '<f', data, q + 12)[0]
    info, nbx = nodes['Edms_State'] + 14 + 8, -(-w // bw)
    z = np.full((-(-h // bh) * bh, nbx * bw), np.nan, dtype=np.float32)
    for i in range(struct.unpack_from('<i', data, nodes['Edms_State'])[0]):
        _, off, _, valid, comp = struct.unpack_from('<hIiHH', data, info + 14 * i)
        assert comp == 0, '압축된 블록'
        if valid:
            r, c = divmod(i, nbx)
            z[r * bh:(r + 1) * bh, c * bw:(c + 1) * bw] = np.frombuffer(data, '<f4', bw * bh, off).reshape(bh, bw)
    z = z[:h, :w]
    z[z == nodata] = np.nan
    return z, ulx, uly, cell


A_GRS, F_GRS = 6_378_137.0, 1 / 298.257222101


def to_utmk(lon, lat):
    """경위도(GRS80) → UTM-K. 횡메르카토르 전개식(Snyder, Map Projections 1987)."""
    e2 = F_GRS * (2 - F_GRS)
    ep2 = e2 / (1 - e2)
    phi, lam = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))

    def merid(p):
        return A_GRS * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p
                        - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * np.sin(2 * p)
                        + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * np.sin(4 * p) - 35 * e2 ** 3 / 3072 * np.sin(6 * p))

    n = A_GRS / np.sqrt(1 - e2 * np.sin(phi) ** 2)
    t, c, a = np.tan(phi) ** 2, ep2 * np.cos(phi) ** 2, (lam - np.radians(127.5)) * np.cos(phi)
    x = 1_000_000 + 0.9996 * n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t ** 2 + 72 * c - 58 * ep2) * a ** 5 / 120)
    y = 2_000_000 + 0.9996 * (merid(phi) - merid(np.radians(38.0)) + n * np.tan(phi) * (
        a ** 2 / 2 + (5 - t + 9 * c + 4 * c ** 2) * a ** 4 / 24 + (61 - 58 * t + t ** 2 + 600 * c - 330 * ep2) * a ** 6 / 720))
    return x, y


def elevation(sheets, lon, lat):
    """경위도 점마다 가장 가까운 DEM 칸의 높이(m). 도엽이 겹치면 먼저 값이 있는 도엽을 쓴다."""
    x, y = to_utmk(lon, lat)
    out = np.full(len(x), np.nan)
    for z, ulx, uly, cell in sheets.values():
        col, row = np.rint((x - ulx) / cell).astype(int), np.rint((uly - y) / cell).astype(int)
        ok = np.isnan(out) & (row >= 0) & (row < z.shape[0]) & (col >= 0) & (col < z.shape[1])
        out[ok] = z[row[ok], col[ok]]
    return out


dem = {DEM_MAIN: {}, DEM_CHECK: {}}
for f in sorted(DEM_DIR.glob('*공개DEM_*_img_*.zip')):
    sheet, year = re.search(r'_(\d{5})_img_(\d{4})', f.name).groups()
    if year in dem:
        dem[year][sheet] = read_hfa(f)
print({y: sorted(s) for y, s in dem.items()})
grid['고도'] = elevation(dem[DEM_MAIN], grid['경도'], grid['위도'])
grid['고도(2025)'] = elevation(dem[DEM_CHECK], grid['경도'], grid['위도'])
stops['고도'] = elevation(dem[DEM_MAIN], stops['경도'], stops['위도'])
print(f"서울 100m 격자 {len(grid):,}개 중 {DEM_MAIN}년판 높이가 있는 격자 {grid['고도'].notna().mean():.2%}, "
      f"{DEM_CHECK}년판 {grid['고도(2025)'].notna().mean():.2%}")
for name, lon, lat in [('남산 정상', 126.9882, 37.5512), ('북한산 백운대', 126.9778, 37.6587), ('서울시청', 126.9780, 37.5665)]:
    print(f'  점검 : {name} {elevation(dem[DEM_MAIN], [lon], [lat])[0]:.0f}m')
d = (grid['고도(2025)'] - grid['고도']).dropna()
print(f"2022 vs 2025 : 격자 높이 순위 상관 {grid[['고도', '고도(2025)']].corr('spearman').iloc[0, 1]:.4f}, "
      f"차이 절댓값 중앙값 {d.abs().median():.2f}m")
''')

md(r'''
### D-2. 고지대 구

- 사람이 사는 곳의 높이를 보려고 **생활권 격자**(어느 버스 정류장에서든 500m 안, C-3절)의 높이만 쓴다. 산꼭대기가 구 평균을 끌어올리지 않게 하기 위해서다.
- **고지대 격자** = 생활권 격자 가운데 서울 생활권 높이 상위 25%(서울 생활권 높이의 75번째 백분위 이상)
- **고지대 비율** = 구 생활권 격자 가운데 고지대 격자 비율. 서울 전체는 정의상 25%다.
- **고지대 구** = 고지대 비율이 서울 전체(25%)보다 큰 구
- 2025년판으로 같은 계산을 해서 고지대 구가 같은지 확인한다.
''')
code(r'''
live = grid[grid['정류장 거리'] <= LIVE_M]
cut = live['고도'].quantile(0.75)
cut25 = live['고도(2025)'].quantile(0.75)
terrain = pd.DataFrame({
    '생활권 높이 중앙값(m)': live.groupby(live['행정동'].str.split().str[1])['고도'].median(),
    '고지대 비율': live.assign(h=live['고도'] >= cut).groupby(live['행정동'].str.split().str[1])['h'].mean(),
    '고지대 비율(2025)': live.assign(h=live['고도(2025)'] >= cut25).groupby(live['행정동'].str.split().str[1])['h'].mean(),
    '정류장 높이 중앙값(m)': stops.groupby('자치구')['고도'].median(),
}).reindex(GU)
high_gu = terrain.index[terrain['고지대 비율'] > 0.25].tolist()
high_gu25 = terrain.index[terrain['고지대 비율(2025)'] > 0.25].tolist()
print(f'고지대 격자 기준 : 서울 생활권 높이 75번째 백분위 {cut:.1f}m (2025년판 {cut25:.1f}m)')
print(f'고지대 구 {len(high_gu)}개 :', ', '.join(terrain.loc[high_gu, '고지대 비율'].sort_values(ascending=False).index))
print('2025년판으로 고지대 구가 같은가 :', set(high_gu) == set(high_gu25),
      '/ 다른 구 :', sorted(set(high_gu) ^ set(high_gu25)) or '없음')
rho, _ = stats.spearmanr(terrain['생활권 높이 중앙값(m)'], terrain['정류장 높이 중앙값(m)'])
print(f'생활권 높이 중앙값 vs 정류장 높이 중앙값 : ρ = {rho:.2f}')

fig, ax = plt.subplots(figsize=(8, 6.5))
s = terrain['고지대 비율'].sort_values()
ax.barh(s.index, s.values, color=['#d62728' if g in high_gu else '#9ecae1' for g in s.index])
ax.axvline(0.25, color='gray', ls='--', lw=1, label='서울 전체 25%')
ax.set_title(f'D-2 : 구 생활권 가운데 고지대(해발 {cut:.0f}m 이상) 비율 ({DEM_MAIN}년 공개DEM)')
ax.set_xlabel('고지대 비율')
ax.legend()
plt.tight_layout()
plt.show()
terrain.round({'생활권 높이 중앙값(m)': 1, '고지대 비율': 3, '고지대 비율(2025)': 3, '정류장 높이 중앙값(m)': 1}) \
    .sort_values('고지대 비율', ascending=False)
''')

md(r'''
#### D-2 검정

- 고지대 구는 "구 생활권의 고지대 격자 비율 > 25%"로 정했다. 격자는 수만 개이고 이웃끼리 높이가 비슷해, 격자 단위로 검정하면 거의 모든 차이가 유의하게 나온다. 그래서 **동 단위**(동마다 생활권 격자의 고지대 비율)로 검정한다.
- 전체 가설 : 구마다 동의 고지대 비율 분포가 다른가 (Kruskal-Wallis)
- 구별 가설 : H0 "그 구 동들의 고지대 비율이 나머지 동들과 같다" / H1 "더 높다" (Mann-Whitney U, 한쪽, 25개 구 Holm 보정)
''')
code(r'''
high_dong = live.assign(h=live['고도'] >= cut).groupby('행정동')['h'].mean()
group_test('D 고지대 구(동별 고지대 비율)', high_dong.values, high_dong.index.str.split().str[1], high_gu,
           side='greater', what='고지대 비율', unit='동')
plot_test('D 고지대 구(동별 고지대 비율)', 'D-2 검정 : 동의 고지대 비율이 다른 구보다 높은 구 (빨강 = 고지대 구)')
''')

md(r'''
### D-3. 고지대 구 가운데 유동인구가 많은 구

- 유동인구 = 교재 생활이동의 구별 하루 평균 도착(A-3절, 01 노트북과 같은 값)
- 유동인구가 많은 구 = 25개 구 중앙값 이상
''')
code(r'''
gu_tbl = pd.DataFrame({'고지대 비율': terrain['고지대 비율'], '하루 유동(도착)': flow, '거주인구': people['거주인구'],
                       '정류장 수': supply['정류장 수'], '노선 수': supply['노선 수']})
busy_flow = gu_tbl['하루 유동(도착)'] >= gu_tbl['하루 유동(도착)'].median()
target = [g for g in gu_tbl.index if g in high_gu and busy_flow[g]]
print(f"유동인구 중앙값 {gu_tbl['하루 유동(도착)'].median():,.0f}명/일")
print(f'고지대 구 {len(high_gu)}개 중 유동인구가 많은 구 {len(target)}개 :', ', '.join(target))
print('고지대이지만 유동인구가 중앙값보다 적은 구 :', ', '.join(g for g in high_gu if g not in target) or '없음')
gu_tbl.loc[high_gu].assign(유동많음=busy_flow[high_gu]).round({'고지대 비율': 3, '하루 유동(도착)': 0}) \
    .sort_values('하루 유동(도착)', ascending=False)
''')

md(r'''
### D-4. (2-1) 유동인구 대비 정류장 수·노선 수가 부족한 구

- **유동 대비 정류장 지수** = (정류장 수 ÷ 하루 유동) ÷ 25개 구의 중앙값. 1보다 작으면 유동인구에 비해 정류장이 적다.
- **유동 대비 노선 지수** = (노선 수 ÷ 하루 유동) ÷ 25개 구의 중앙값
- 노선은 여러 구를 지나므로 서울 합계로 나누지 않고 25개 구의 중앙값을 기준(= 1)으로 쓴다.
- 선별 : D-3의 구 가운데 **두 지수의 평균이 1보다 작은 구**(평균이 작은 순)
''')
code(r'''
rel = lambda s: s / s.median()
gu_tbl['유동 대비 정류장 지수'] = rel(gu_tbl['정류장 수'] / gu_tbl['하루 유동(도착)'])
gu_tbl['유동 대비 노선 지수'] = rel(gu_tbl['노선 수'] / gu_tbl['하루 유동(도착)'])
gu_tbl['유동 대비 평균'] = gu_tbl[['유동 대비 정류장 지수', '유동 대비 노선 지수']].mean(axis=1)
t21 = gu_tbl.loc[target].sort_values('유동 대비 평균')
chosen21 = t21.index[t21['유동 대비 평균'] < 1].tolist()
print('(2-1) 고지대 · 유동인구 많음 · 유동 대비 정류장·노선 부족 :', ', '.join(chosen21) or '없음')
t21[['하루 유동(도착)', '정류장 수', '노선 수', '유동 대비 정류장 지수', '유동 대비 노선 지수', '유동 대비 평균']].round(3)
''')

md(r'''
#### D-4 원자료 지표 (나누지 않음)

- 두 지수의 평균 대신 **정차 쌍**(정류장마다 서는 노선 수의 합) 하나를 공급으로 쓴다.
- 선별 : D-3의 구 가운데 정차 쌍이 25개 구 중앙값(1,400)보다 적은 구
- 비교용이다. D-6 정리와 F절은 위 지수 평균 선별을 그대로 쓴다.
- 결과 : **중구(950), 종로(1,287)**. 기존 선별(서초·중구)에서 서초가 빠지고 종로가 들어왔다.
  - 서초는 유동이 많아 지수가 낮았지만, 정차 쌍은 1,850으로 다섯 구 가운데 가장 많다.
  - 종로는 지수 평균이 1.02로 경계에 있어 기존 규칙에서 빠졌던 구다.
''')
code(r'''
stop_pairs = stop_route.groupby('자치구').size().reindex(gu_tbl.index)    # (정류장, 노선) 쌍의 수
pair_med = stop_pairs.median()
raw21 = gu_tbl.loc[target, ['하루 유동(도착)', '정류장 수', '노선 수', '유동 대비 평균']].assign(정차쌍=stop_pairs[target])
chosen21_raw = raw21.index[raw21['정차쌍'] < pair_med].tolist()
print(f'정차 쌍 25개 구 중앙값 : {pair_med:,.0f}')
print(f"기존 지표 선별 : {', '.join(chosen21) or '없음'} / 원자료 선별 : {', '.join(chosen21_raw) or '없음'}")
raw21.assign(기존선별=raw21.index.isin(chosen21), 원자료선별=raw21.index.isin(chosen21_raw)).round(3).sort_values('정차쌍')
''')

md(r'''
#### D-4 검정

- 검정 대상 : 고지대 · 유동인구 많음 구(D-3). 정류장 수와 노선 수를 각각 검정한다.
- 전체 가설 : 유동인구가 많은 구에 정류장(노선)도 많은가 (log(공급) ~ log(하루 유동))
- 구별 가설 : H0 "그 구의 정류장(노선) 수는 회귀선 예상과 같다" / H1 "예상보다 적다"
''')
code(r'''
for what in ['정류장 수', '노선 수']:
    supply_test(f'D (2-1) 유동 대비 {what}', gu_tbl['하루 유동(도착)'], gu_tbl[what], chosen21, eval_gu=target,
                xlabel='하루 유동(도착)', ylabel=what)
for what in ['정류장 수', '노선 수']:
    plot_test(f'D (2-1) 유동 대비 {what}', f'D-4 검정 : 유동인구에 비해 {what}가 적은 고지대 구 (검정 대상 = 고지대·유동 많음 {len(target)}개 구)')
''')

md(r'''
### D-5. (2-2) 거주인구 대비 정류장 수·노선 수가 부족한 구

- **거주 대비 정류장 지수** = (정류장 수 ÷ 거주인구) ÷ 25개 구의 중앙값, **거주 대비 노선 지수**도 같은 방식
- 거주인구는 교재 주민등록(2022년 1분기)이다.
- 선별 : D-3의 구 가운데 **두 지수의 평균이 1보다 작은 구**(평균이 작은 순)
''')
code(r'''
gu_tbl['거주 대비 정류장 지수'] = rel(gu_tbl['정류장 수'] / gu_tbl['거주인구'])
gu_tbl['거주 대비 노선 지수'] = rel(gu_tbl['노선 수'] / gu_tbl['거주인구'])
gu_tbl['거주 대비 평균'] = gu_tbl[['거주 대비 정류장 지수', '거주 대비 노선 지수']].mean(axis=1)
t22 = gu_tbl.loc[target].sort_values('거주 대비 평균')
chosen22 = t22.index[t22['거주 대비 평균'] < 1].tolist()
print('(2-2) 고지대 · 유동인구 많음 · 거주인구 대비 정류장·노선 부족 :', ', '.join(chosen22) or '없음')
print('(2-1)과 (2-2)에 모두 뽑힌 구 :', ', '.join(g for g in chosen21 if g in chosen22) or '없음')
t22[['거주인구', '정류장 수', '노선 수', '거주 대비 정류장 지수', '거주 대비 노선 지수', '거주 대비 평균']].round(3)
''')

md(r'''
#### D-5 원자료 지표 (나누지 않음)

- 거주인구와 정차 쌍을 나누지 않고 그대로 둔다.
- 선별 : D-3의 구 가운데 거주인구가 25개 구 중앙값(394,649명) 이상이고 정차 쌍이 중앙값(1,400)보다 적은 구
- 비교용이다. D-6 정리와 F절은 위 지수 평균 선별을 그대로 쓴다.
- 결과 : **해당하는 구가 없다.** 기존 선별 관악은 주민이 50만 명으로 많지만 정차 쌍이 1,522로 중앙값보다 조금 많다.
  - 주민이 많은 관악·성북·서초는 정차 쌍도 중앙값보다 많고, 정차 쌍이 적은 중구·종로는 주민이 적다.
''')
code(r'''
res_med = gu_tbl['거주인구'].median()
raw22 = gu_tbl.loc[target, ['거주인구', '정류장 수', '노선 수', '거주 대비 평균']].assign(정차쌍=stop_pairs[target])
chosen22_raw = raw22.index[(raw22['거주인구'] >= res_med) & (raw22['정차쌍'] < pair_med)].tolist()
print(f'거주인구 25개 구 중앙값 : {res_med:,.0f}, 정차 쌍 중앙값 : {pair_med:,.0f}')
print(f"기존 지표 선별 : {', '.join(chosen22) or '없음'} / 원자료 선별 : {', '.join(chosen22_raw) or '없음'}")
raw22.assign(기존선별=raw22.index.isin(chosen22), 원자료선별=raw22.index.isin(chosen22_raw)).round(3).sort_values('정차쌍')
''')

md(r'''
#### D-5 검정

- 검정 대상과 방법은 D-4 검정과 같고, 수요를 **거주인구**로 바꾼다.
''')
code(r'''
for what in ['정류장 수', '노선 수']:
    supply_test(f'D (2-2) 거주 대비 {what}', gu_tbl['거주인구'], gu_tbl[what], chosen22, eval_gu=target,
                xlabel='거주인구', ylabel=what)
for what in ['정류장 수', '노선 수']:
    plot_test(f'D (2-2) 거주 대비 {what}', f'D-5 검정 : 거주인구에 비해 {what}가 적은 고지대 구 (검정 대상 = 고지대·유동 많음 {len(target)}개 구)')
''')

md(r'''
### D-6. 정리 : 고지대 구의 지표 한눈에 보기
''')
code(r'''
summary = gu_tbl.loc[high_gu, ['고지대 비율', '하루 유동(도착)', '거주인구', '정류장 수', '노선 수',
                               '유동 대비 정류장 지수', '유동 대비 노선 지수', '거주 대비 정류장 지수', '거주 대비 노선 지수']].copy()
summary['유동 많음'] = busy_flow[high_gu]
summary['(2-1) 선별'] = summary.index.isin(chosen21)
summary['(2-2) 선별'] = summary.index.isin(chosen22)

# 교차 검증 : 2025년판 DEM으로 고지대 구를 정하면 선별이 달라지는가
target25 = [g for g in GU if g in high_gu25 and busy_flow[g]]
c21_25 = [g for g in gu_tbl.loc[target25].sort_values('유동 대비 평균').index if gu_tbl.loc[g, '유동 대비 평균'] < 1]
c22_25 = [g for g in gu_tbl.loc[target25].sort_values('거주 대비 평균').index if gu_tbl.loc[g, '거주 대비 평균'] < 1]
print(f'2025년판 DEM : 고지대 구 {len(high_gu25)}개, 고지대·유동 많음 {", ".join(target25)}')
print(f'  (2-1) {", ".join(c21_25) or "없음"} / (2-2) {", ".join(c22_25) or "없음"} → 2022년판과 같은가 : '
      f'{c21_25 == chosen21 and c22_25 == chosen22}')
print(f"  2025년판에서만 고지대인 구의 하루 유동 : "
      f"{ {g: round(flow[g]) for g in sorted(set(high_gu25) - set(high_gu))} } (중앙값 {flow.median():,.0f})")
summary.round(3).sort_values('고지대 비율', ascending=False)
''')

md(r'''
### D-7. 검정 : 고지대일수록 공급이 부족한가

- D절의 바탕 가설은 "고지대 구는 (유동·거주에 비해) 정류장·노선이 부족하다"이다. 25개 구에서 고지대 비율과 공급의 벗어남(D-4·D-5 검정의 "실제 ÷ 예상", 1보다 작으면 부족)의 Spearman 순위 상관을 본다.
- H0 "고지대 비율과 공급의 벗어남은 관계가 없다" / H1 "고지대 비율이 높을수록 공급이 예상보다 적다"(음의 상관, 한쪽)
''')
code(r'''
rows = []
for name in ['D (2-1) 유동 대비 정류장 수', 'D (2-1) 유동 대비 노선 수', 'D (2-2) 거주 대비 정류장 수', 'D (2-2) 거주 대비 노선 수']:
    ratio = tests[name][0]['실제 ÷ 예상']
    r = stats.spearmanr(terrain['고지대 비율'], ratio, alternative='less')
    rows.append({'공급 벗어남': name.removeprefix('D '), 'Spearman ρ': r.statistic, '한쪽 p': r.pvalue})
elev = pd.DataFrame(rows).set_index('공급 벗어남')
print('고지대 비율이 높을수록 공급이 예상보다 적은가 :',
      ', '.join(f"{k} ρ = {v['Spearman ρ']:.2f}(p = {v['한쪽 p']:.3f})" for k, v in elev.iterrows()))

fig, axes = plt.subplots(1, 4, figsize=(16, 4.2), sharex=True)
for ax, name in zip(axes, ['D (2-1) 유동 대비 정류장 수', 'D (2-1) 유동 대비 노선 수', 'D (2-2) 거주 대비 정류장 수', 'D (2-2) 거주 대비 노선 수']):
    ratio = tests[name][0]['실제 ÷ 예상']
    ax.scatter(terrain['고지대 비율'], ratio, s=40, color=[C_SEL if g in high_gu else C_OTHER for g in GU],
               edgecolor='white', linewidth=0.8)
    ax.axhline(1, color='#636363', lw=1)
    ax.axvline(0.25, color='#444444', ls='--', lw=1)
    for g in target:
        ax.annotate(short(g), (terrain.loc[g, '고지대 비율'], ratio[g]), fontsize=8, xytext=(3, 3), textcoords='offset points')
    ax.set_title(f"{name.removeprefix('D ')}\nρ = {elev.loc[name.removeprefix('D '), 'Spearman ρ']:.2f}, "
                 f"한쪽 p = {elev.loc[name.removeprefix('D '), '한쪽 p']:.3f}", fontsize=9)
    ax.set_xlabel('고지대 비율 (점선 = 25%)')
axes[0].set_ylabel('공급 실제 ÷ 회귀 예상 (1 = 예상과 같음)')
fig.suptitle('D-7 : 고지대 비율과 공급 부족의 관계 (빨강 = 고지대 구, 이름 = 고지대·유동 많음 구)', fontsize=11)
plt.tight_layout()
plt.show()
elev.round(3)
''')

md(r'''
## E. 요약

**1. 주제 3 보완 (교재 + 생활인구·정류장 좌표·행정동 경계)**
- 교재만 쓴 01 노트북의 선별(송파·중구·동대문·강동·강남)이 그대로 재현된다.
- 수요를 낮 시간 65세 이상 **생활인구**로, 공급을 **마을버스 정류장 300m 권역**으로 보완하면 **송파·중랑·동대문·강남·강동**이 뽑힌다.
  - 중구가 빠진다 : 다른 구에서 찾아오는 고령층 도착은 많지만 낮에 머무는 65세 이상은 중앙값보다 적고(4.5만 명), 다른 버스 정류장이 가깝다(생활권의 3.6%만 300m 밖).
  - 중랑구가 들어온다 : 마을버스 2개 노선·39개 정류장뿐이고 생활권의 78%가 마을버스 300m 밖이다.
- 송파는 두 방법 모두 1위다(마을 정류장 13곳, 생활권의 94%가 마을버스 300m 밖).

**2. 고지대 구 (교재 + 국토지리정보원 공개DEM 2022년판)**
- 고지대 구(생활권 가운데 해발 48m 이상 비율이 서울 평균 25%보다 큰 구) 9개 가운데 유동인구가 많은 구는 **서초·중구·종로·관악·성북**이다.
- (2-1) 유동인구 대비 정류장·노선이 부족한 구 : **서초**(정류장 0.84, 노선 0.72), **중구**(정류장 0.40)
- (2-2) 거주인구 대비 정류장·노선이 부족한 구 : **관악**(정류장 0.82, 노선 0.88)
- 2025년판 DEM으로 해도 선별 결과는 같다(고지대 구에 도봉이 더해지지만 유동인구가 중앙값보다 적다).

**한계** : 생활인구는 통신 데이터 기반 추정치이고, 동 안에서는 고르게 산다고 가정했다. DEM은 90m 격자라 좁은 골목의 경사는 잡히지 않는다. 노선 유형은 번호 규칙으로 나눴다. 행정동 경계는 2019년 기준이라 강북구 6개 동이 생활인구와 맞지 않는다.
''')

md(r'''
## F. 검정 한눈에 보기

- 표 : 검정 항목마다 전체 검정(수요–공급 관계 또는 구 사이 차이)의 통계량과 p값, 선별된 구 가운데 유의한 구의 수
- 그림 : 행 = 검정 항목, 열 = 25개 구. 색이 진할수록 그 구가 그 항목에서 유의하게 벗어났다(-log10 한쪽 p, 1.3 = p 0.05).
  - ● = 그 항목에서 선별된 구(D-2 행은 고지대 구), ★ = 한쪽 p < 0.05, ★★ = Holm 보정 뒤에도 p < 0.05, 회색 = 검정 대상이 아닌 구
- D-7(고지대 비율과 공급 부족의 상관)은 구별 검정이 아니라 이 그림에 넣지 않았다. D-7 표를 본다.
''')
code(r'''
test_table().round(4)
''')
code(r'''
order = sorted(GU, key=lambda g: (-sum(t[0].loc[g, '선별'] for t in tests.values()), GU.index(g)))   # 선별이 많은 구부터
plot_test_summary(order=order, title='02 노트북 검정 한눈에 보기 (열 = 선별이 많은 구 순)')
''')


# ---------------------------------------------------------------- 실행 도구
def run_test():
    """셀 코드를 이 프로세스에서 차례로 실행한다(노트북 파일은 만들지 않는다)."""
    os.environ['MPLBACKEND'] = 'Agg'
    os.chdir(NB_DIR)
    import pandas as pd
    pd.set_option('display.width', 220)
    pd.set_option('display.max_columns', 40)
    pd.set_option('display.unicode.east_asian_width', True)
    ns = {'__name__': '__main__'}
    t_all = time.time()
    for i, (kind, src) in enumerate(CELLS, 1):
        if kind != 'code':
            continue
        t0, buf = time.time(), io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                tree = ast.parse(src)
                last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
                exec(compile(tree, f'<cell {i}>', 'exec'), ns)
                if last is not None:
                    val = eval(compile(ast.Expression(last.value), f'<cell {i}>', 'eval'), ns)
                    if val is not None:
                        print(val.to_string() if hasattr(val, 'to_string') else repr(val))
            ok = True
        except Exception:
            buf.write(traceback.format_exc())
            ok = False
        print(f'===== 셀 {i} ({time.time() - t0:.1f}s) {"OK" if ok else "ERROR"} =====')
        print(buf.getvalue())
        if not ok:
            sys.exit(1)
    print(f'전체 {time.time() - t_all:.0f}s')


def lines(text):
    return text.splitlines(keepends=True)


def run_build():
    """노트북을 만들고 p2 가상환경 커널로 처음부터 실행해 출력을 저장한다."""
    from jupyter_client.kernelspec import KernelSpecManager
    from jupyter_client.manager import KernelManager

    nb = {'cells': [], 'metadata': {'kernelspec': {'display_name': 'Python 3 (ipykernel)', 'language': 'python',
                                                   'name': 'python3'},
                                    'language_info': {'name': 'python'}},
          'nbformat': 4, 'nbformat_minor': 5}
    for no, (kind, src) in enumerate(CELLS, 1):     # no = 셀 번호(1부터). 셀 맨 위에 단다
        cell = {'cell_type': kind, 'id': uuid.uuid4().hex[:8], 'metadata': {}, 'source': lines(cell_label(kind, src, no))}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        nb['cells'].append(cell)

    # 이 스크립트를 실행한 파이썬(p2 .venv)으로 커널을 띄운다
    spec_dir = WORK / 'kernels' / 'aixp2'
    spec_dir.mkdir(parents=True, exist_ok=True)
    (spec_dir / 'kernel.json').write_text(json.dumps({
        'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
        'display_name': 'aix-p2', 'language': 'python'}), encoding='utf-8')
    ksm = KernelSpecManager()
    ksm.kernel_dirs = [str(spec_dir.parent)]
    km = KernelManager(kernel_name='aixp2', kernel_spec_manager=ksm)
    km.start_kernel(cwd=str(NB_DIR))
    kc = km.client()
    kc.start_channels()
    kc.wait_for_ready(timeout=120)
    ok_all, t_all = True, time.time()
    try:
        for i, cell in enumerate(nb['cells'], 1):
            if cell['cell_type'] != 'code':
                continue
            t0 = time.time()
            msg_id = kc.execute(''.join(cell['source']))
            outputs, count, err = [], None, False
            while True:
                msg = kc.get_iopub_msg(timeout=1800)
                if msg['parent_header'].get('msg_id') != msg_id:
                    continue
                t, c = msg['msg_type'], msg['content']
                if t == 'status' and c['execution_state'] == 'idle':
                    break
                if t == 'execute_input':
                    count = c['execution_count']
                elif t == 'stream':
                    if outputs and outputs[-1]['output_type'] == 'stream' and outputs[-1]['name'] == c['name']:
                        outputs[-1]['text'] = lines(''.join(outputs[-1]['text']) + c['text'])
                    else:
                        outputs.append({'output_type': 'stream', 'name': c['name'], 'text': lines(c['text'])})
                elif t in ('display_data', 'execute_result'):
                    data = {k: (lines(v) if k.startswith('text/') and isinstance(v, str) else v) for k, v in c['data'].items()}
                    out = {'output_type': t, 'data': data, 'metadata': c.get('metadata', {})}
                    if t == 'execute_result':
                        out['execution_count'] = c['execution_count']
                    outputs.append(out)
                elif t == 'error':
                    outputs.append({'output_type': 'error', 'ename': c['ename'], 'evalue': c['evalue'],
                                    'traceback': c['traceback']})
                    err = True
            cell['outputs'], cell['execution_count'] = outputs, count
            print(f'셀 {i:>3} {time.time() - t0:6.1f}s {"ERROR" if err else "OK"}', flush=True)
            if err:
                print('\n'.join(outputs[-1]['traceback'])[-3000:])
                ok_all = False
                break
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
    if not ok_all:      # 반쯤 실행된 노트북으로 기존 파일을 덮어쓰지 않고, 종료 코드 1로 실패를 알린다
        sys.exit(f'오류로 멈춤 : 셀 {i}에서 오류. 노트북은 저장하지 않았다(기존 {NB_PATH.name} 그대로)')
    NB_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'완료 : {NB_PATH} ({NB_PATH.stat().st_size / 1024:.0f}KB), 전체 {time.time() - t_all:.0f}s')


if __name__ == '__main__':
    if '--build' in sys.argv:
        run_build()
    else:
        run_test()
