"""노트북 2차 수정 : Q8(도로 데이터), Q10(2022년 4월 지하철) 반영. 사용 : python nb_patch2.py <입력 ipynb> <출력 ipynb>"""
import json
import sys
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
src_nb, dst_nb = Path(sys.argv[1]), Path(sys.argv[2])

Q8_MD = r'''### 15-6. Q8 : 도로 면적 대비 지연

- 데이터 : 국토교통부 도로현황조서(2022년 말 기준, 국토교통 통계누리 `rawfiles/2022년말_기준_도로현황조서(원본)_최종.zip`)의 서울 **특별시도·구도 '행정구역 차로별 현황'**. 구별·차로 수별 도로 연장(m)이 있다. 서울 안 고속국도·일반국도(약 200km)는 구별 값이 없어 뺐다.
- 도로 면적 대리 지표 : 차로-km = Σ(차로 수 × 연장). '2차로 이하'는 2차로, '10차로 이상'은 10차로로 본다. 구 면적(14-1절)으로 나눠 **차로-km 밀도(km²당)** 를 만든다.
- 도로 자료(2022년 말)는 버스 자료(2022년 4월)보다 8개월 뒤다. 구별 도로 연장은 짧은 기간에 크게 변하지 않는다고 본다.
- xlsx를 읽는 패키지(openpyxl)를 새로 설치하지 않도록, zip 안의 xlsx를 표준 라이브러리(zipfile, xml)로 읽는다.
- 15-3절의 도착 구별 출근·퇴근 지연과 비교한다. 생활이동 이동 시간에는 지하철·도보가 섞여 있어 도로 혼잡의 직접 지표가 아니므로 퇴근 지연을 주로 본다.
- 2×2 분류 : 차로-km 밀도(중앙값 기준) × 퇴근 지연(중앙값 기준) → "도로가 넓은데 지연이 큰 구", "도로가 넓고 지연이 작은 구" 등. 출근 때 이동 시간이 가장 많이 줄어드는 구도 함께 본다.'''

Q8_CODE = r'''import io
import zipfile
import xml.etree.ElementTree as ET

ROAD_ZIP = RAW / '2022년말_기준_도로현황조서(원본)_최종.zip'
XNS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
       'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}


def xlsx_sheet_rows(data, sheet_name):
    """xlsx 바이트에서 시트 하나의 행을 {열 문자: 값} 목록으로 읽는다(표준 라이브러리만 사용)."""
    book = zipfile.ZipFile(io.BytesIO(data))
    shared = [''.join(t.text or '' for t in si.iter(f'{{{XNS["m"]}}}t'))
              for si in ET.fromstring(book.read('xl/sharedStrings.xml')).findall('m:si', XNS)]
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(book.read('xl/_rels/workbook.xml.rels'))}
    sheet = next(s for s in ET.fromstring(book.read('xl/workbook.xml')).find('m:sheets', XNS) if s.get('name') == sheet_name)
    path = 'xl/' + rels[sheet.get(f'{{{XNS["r"]}}}id')].lstrip('/').removeprefix('xl/')
    rows = []
    for row in ET.fromstring(book.read(path)).iter(f'{{{XNS["m"]}}}row'):
        cells = {}
        for c in row.findall('m:c', XNS):
            v = c.find('m:v', XNS)
            text = v.text if v is not None else ''.join(t.text or '' for t in c.iter(f'{{{XNS["m"]}}}t'))
            cells[re.match(r'[A-Z]+', c.get('r')).group()] = shared[int(text)] if c.get('t') == 's' else text
        rows.append(cells)
    return rows


def zip_member(archive, keyword):
    """zip 안 파일 가운데 이름(cp949)에 keyword가 들어간 파일을 읽는다."""
    for info in archive.infolist():
        name = info.filename if info.flag_bits & 0x800 else info.filename.encode('cp437').decode('cp949')
        if keyword in name:
            return archive.read(info)
    raise KeyError(keyword)


LANE_COLS = {'D': 2, 'E': 4, 'F': 6, 'G': 8, 'H': 10}   # 2차로 이하, 4·6·8차로, 10차로 이상 (B 연장, C 포장도 소계)
road_rows = []
with zipfile.ZipFile(ROAD_ZIP) as archive:
    for kind, keyword in [('특별시도', '특별광역시도_현황'), ('구도', '구도_현황')]:
        for cells in xlsx_sheet_rows(zip_member(archive, keyword), '서울특별시'):
            if cells.get('A', '').strip() in GU:
                road_rows.append({'자치구': cells['A'].strip(), '구분': kind, '연장m': float(cells['B']),
                                  '차로m': sum(float(cells.get(col) or 0) * lanes for col, lanes in LANE_COLS.items())})
road = pd.DataFrame(road_rows)
print('구분별 구 수 :', road.groupby('구분').size().to_dict(),
      '/ 연장(km) :', (road.groupby('구분')['연장m'].sum() / 1000).round(0).to_dict())
road = road.groupby('자치구')[['연장m', '차로m']].sum().reindex(GU)
road['도로연장km'] = road['연장m'] / 1000
road['차로km'] = road['차로m'] / 1000
road['차로km/km²'] = road['차로km'] / gu_area
road = road.join(arr_delay)

for col in ['출근 지연', '퇴근 지연']:
    rho, p = stats.spearmanr(road['차로km/km²'], road[col])
    print(f"차로-km 밀도 vs {col} : Spearman ρ = {rho:.2f}, p = {p:.4f}")
wide, slow = road['차로km/km²'] >= road['차로km/km²'].median(), road['퇴근 지연'] >= road['퇴근 지연'].median()
road['유형'] = np.select([wide & slow, wide & ~slow, ~wide & slow],
                       ['도로 넓음 · 퇴근 지연 큼', '도로 넓음 · 퇴근 지연 작음', '도로 좁음 · 퇴근 지연 큼'], '도로 좁음 · 퇴근 지연 작음')
for kind, d in road.groupby('유형'):
    print(f"{kind} : {', '.join(d.index)}")
print('출근 때 이동 시간이 가장 많이 줄어드는 구(출근 지연 하위 5) :', road['출근 지연'].nsmallest(5).round(3).to_dict())
road[['도로연장km', '차로km', '차로km/km²', '출근 지연', '퇴근 지연', '유형']].round(3).sort_values('차로km/km²', ascending=False)'''

Q10_MD = r'''### 16-2. Q10 : 광진·성동의 낮은 버스 승차는 지하철로 설명되는가

- 데이터
  - **2022년 4월 지하철 승하차** : 서울 열린데이터광장 OA-12914 `rawfiles/CARD_SUBWAY_MONTH_2022.csv`(일별·역별, 서울교통공사·한국철도공사·공항철도·9호선·우이신설선)에서 4월만 쓴다. 신분당선·경전철은 이 자료에 없다.
  - **역 좌표** : p1의 역 위경도(`지하철노선위경도정보2.csv`, 2019년 무렵, 수도권만)를 기본으로 한다. 2022년 4월 승하차에는 있는데 좌표가 없는 역은 공공데이터포털 전국도시철도역사정보표준데이터(`rawfiles/전국도시철도역사정보표준데이터.csv`, 수도권 주소만)로 채우고, 거기에도 없으면(강일, 남위례 등) **역 이름 + '역'으로 시작하는 2022-04-01 버스정류장 좌표의 평균**으로 채운다.
- (1) 지하철 접근성 : 정류장마다 가장 가까운 역까지 거리 → 거리 구간별 정류장 유동량(Kruskal-Wallis), 구별 "역 500m 안 정류장 비율"과 13-3절 잔차(Spearman)
- (2) **버스 + 지하철 잔차** : log(버스 승차 + 지하철 승차)를 log(유동인구 도착)로 회귀한 잔차. 지하철이 버스를 대신한다면 광진·성동은 0 쪽으로 올라오고, 버스 공급이 부족한 구는 낮게 남는다.
- (3) 지하철 몫 = 지하철 승차 ÷ (버스 + 지하철 승차)와 버스 잔차의 Spearman 상관
- (4) 16-1절 구 쌍에 "두 구를 모두 지나는 지하철 호선 수"를 붙여 버스·지하철 모두 직결이 없는 쌍을 찾는다.'''

Q10_CODE = r'''SUBWAY_PATH = BASE.parents[1] / 'p1' / 'aix_beginner_p1_eda_vibe_final' / 'rawfiles' / '지하철노선위경도정보2.csv'
norm_station = lambda s: re.sub(r'\(.*?\)', '', str(s)).strip()

# (가) 역 좌표 : p1 역 위경도(2019년 무렵). 부산·대구 등 다른 도시 역이 섞여 있어 수도권만 쓴다.
subway_lines = pd.read_csv(SUBWAY_PATH, encoding='utf-8')
subway_lines = subway_lines[subway_lines['역지역'] == '수도권'].assign(키=lambda d: d['역이름'].map(norm_station))

# (나) 2022년 4월 지하철 승하차 (서울 열린데이터광장 OA-12914, 일별·역별 → 4월 합계)
card = pd.read_csv(RAW / 'CARD_SUBWAY_MONTH_2022.csv', encoding='cp949', usecols=range(6), dtype={'사용일자': str})
card = card[card['사용일자'].str.startswith('202204')]
sub_station = (card.groupby(['노선명', '역명'])[['승차총승객수', '하차총승객수']].sum().reset_index()
               .assign(키=lambda d: d['역명'].map(norm_station)))
print(f"2022년 4월 지하철 : {card['사용일자'].nunique()}일, 노선×역 {len(sub_station)}개, 월 승차 {sub_station['승차총승객수'].sum():,}명")

# (다) p1에 없는 역 좌표 보충 : 표준데이터(수도권 주소) → 같은 이름으로 시작하는 2022-04-01 버스정류장 평균
std = pd.read_csv(RAW / '전국도시철도역사정보표준데이터.csv', encoding='utf-8-sig')
std = std[std['역사도로명주소'].astype(str).str.match(r'^(서울|경기|인천)')]
std_xy = (std.assign(키=std['역사명'].map(norm_station).str.replace(r'역$', '', regex=True))
             .groupby('키')[['역위도', '역경도']].mean())
add_rows = []
for (line, key), _ in sub_station[~sub_station['키'].isin(subway_lines['키'])].groupby(['노선명', '키']):
    if key in std_xy.index:
        lat, lon, src = std_xy.loc[key, '역위도'], std_xy.loc[key, '역경도'], '표준데이터'
    else:
        hit = loc_apr[loc_apr['STTN_NM'].str.match(rf'^{re.escape(key)}역')]
        if hit.empty:
            continue
        lat, lon, src = hit['CRDNT_Y'].mean(), hit['CRDNT_X'].mean(), f'버스정류장 {len(hit)}곳 평균'
    add_rows.append({'역이름': key, '역지역': '수도권', '위도': lat, '경도': lon, '호선': line, '키': key, '좌표출처': src})
added = pd.DataFrame(add_rows)
print('좌표를 보충한 역 :', ', '.join(f"{r.역이름}({r.호선}, {r.좌표출처})" for r in added.itertuples()))
subway_lines = pd.concat([subway_lines.assign(좌표출처='p1(2019)'), added], ignore_index=True)
subway_lines['자치구'] = assign_gu(subway_lines['경도'], subway_lines['위도'])
# 환승역은 호선마다 한 줄이다. 이름과 좌표(약 100m)가 같으면 한 역으로 묶는다.
subway = subway_lines.assign(키2=subway_lines['키'] + subway_lines['위도'].round(3).astype(str)
                                 + subway_lines['경도'].round(3).astype(str)).drop_duplicates('키2').reset_index(drop=True)
print(f"역 {len(subway)}개(수도권) 중 서울 안 {(subway['자치구'] != '서울 외').sum()}개")

# (라) 16-1절 구 쌍에 "두 구를 모두 지나는 지하철 호선 수"를 붙인다.
line_gu = pd.crosstab(subway_lines['호선'], subway_lines['자치구']).reindex(columns=GU, fill_value=0).clip(upper=1)
direct_sub = line_gu.T.dot(line_gu)
od_gap['지하철 직결 호선 수'] = [direct_sub.loc[a, b] for a, b in od_gap.index]
no_direct = od_gap[(od_gap['직결 노선 수'] == 0) & (od_gap['지하철 직결 호선 수'] == 0)]
print(f"버스·지하철 모두 직결이 없는 구 쌍 {len(no_direct)}개, 출근 인원 상위 :")
print(no_direct.nlargest(8, '출근 하루인원').round(1).to_string())
print('버스 직결이 없는 출근 상위 구 쌍의 지하철 직결 호선 수 :')
print(od_gap[od_gap['직결 노선 수'] == 0].nlargest(8, '출근 하루인원')[['출근 하루인원', '지하철 직결 호선 수']]
      .round(1).to_string())

# (마) 정류장마다 가장 가까운 역
dx = stop_dong['경도'].to_numpy()[:, None] - subway['경도'].to_numpy()[None, :]
dy = stop_dong['위도'].to_numpy()[:, None] - subway['위도'].to_numpy()[None, :]
dist = np.hypot(dx * M_PER_LON, dy * M_PER_LAT)
stop_dong['역거리m'] = dist.min(axis=1)
stop_dong['가까운역'] = subway['역이름'].to_numpy()[dist.argmin(axis=1)]
dist_band = pd.cut(stop_dong['역거리m'], [0, 300, 600, 1000, np.inf], labels=['300m 이내', '300~600m', '600m~1km', '1km 넘음'])
by_band = stop_dong.groupby(dist_band, observed=True)['일평균유동량'].agg(정류장수='size', 중앙값='median', 평균='mean')
kw = stats.kruskal(*[g['일평균유동량'] for _, g in stop_dong.groupby(dist_band, observed=True)])
print(f"역까지 거리 구간별 정류장 일평균 유동량 (Kruskal-Wallis p = {kw.pvalue:.2e})")
print(by_band.round(0).to_string())

# (바) 구별 지하철 승차와 "버스 + 지하철" 잔차
sub_station = sub_station.merge(subway_lines.groupby('키')[['위도', '경도']].mean(), left_on='키', right_index=True, how='left')
print('좌표가 없어 구를 정하지 못한 지하철 역 :', sub_station.loc[sub_station['위도'].isna(), '역명'].tolist())
sub_station['자치구'] = assign_gu(sub_station['경도'].fillna(0), sub_station['위도'].fillna(0))
gu_sub = pd.DataFrame({
    '서울 안 역 수': subway[subway['자치구'].isin(GU)].groupby('자치구').size(),
    '역 500m 안 정류장 비율': stop_dong.groupby('자치구')['역거리m'].apply(lambda s: (s <= 500).mean()),
    '정류장-역 거리 중앙값m': stop_dong.groupby('자치구')['역거리m'].median(),
    '지하철 월 승차': sub_station[sub_station['자치구'].isin(GU)].groupby('자치구')['승차총승객수'].sum(),
    '잔차(13-3)': gu_df['잔차'],
}).reindex(GU)
gu_sub['역 수 / km²'] = gu_sub['서울 안 역 수'] / gu_area
gu_sub['지하철 몫'] = gu_sub['지하철 월 승차'] / (gu_sub['지하철 월 승차'] + gu_df['승차'])
gu_sub['잔차(버스+지하철)'] = log_resid(gu_df['승차'] + gu_sub['지하철 월 승차'], gu_df['유동_도착'])
print(f"버스 + 지하철 승차 vs 유동인구 : Pearson r = {stats.pearsonr(gu_df['승차'] + gu_sub['지하철 월 승차'], gu_df['유동_도착'])[0]:.3f} "
      f"(버스만 {stats.pearsonr(gu_df['승차'], gu_df['유동_도착'])[0]:.3f})")
for col in ['역 500m 안 정류장 비율', '역 수 / km²', '지하철 몫']:
    rho, p = stats.spearmanr(gu_sub[col], gu_sub['잔차(13-3)'])
    print(f"{col} vs 버스 잔차 : Spearman ρ = {rho:.2f}, p = {p:.4f}")
print('버스 + 지하철 잔차가 낮은 5구 :', gu_sub['잔차(버스+지하철)'].nsmallest(5).round(2).to_dict())
print('버스 + 지하철 잔차가 높은 5구 :', gu_sub['잔차(버스+지하철)'].nlargest(5).round(2).to_dict())
gu_sub.round(3).sort_values('잔차(13-3)')'''

Q11_MD_OLD = '- 역 좌표에 2021년 개통한 5호선 강일역이 없으므로 **강일동·상일동 쪽의 역 거리는 실제보다 멀게** 나온다.'
Q11_MD_NEW = '- 역 좌표는 16-2절에서 2022년 4월 기준으로 보충했다(강일역은 같은 이름 버스정류장 좌표의 평균).'

FLOW_CODE = r'''cand = ['강동구', '광진구', '성동구', '관악구', '성북구', '서대문구']
top_gap = od_gap[od_gap['중심거리km'] >= 5].nlargest(30, '공백 지수')
flow_tbl = pd.DataFrame({
    '잔차(13-3)': gu_df['잔차'],
    '잔차(버스+지하철)(Q10)': gu_sub['잔차(버스+지하철)'],
    '지하철 몫(Q10)': gu_sub['지하철 몫'],
    '노선 수': gu_df['노선수_ARS'],
    '역 500m 안 정류장 비율(Q10)': gu_sub['역 500m 안 정류장 비율'],
    '출근 공백 상위 30쌍 중 도착지(Q9)': top_gap.index.get_level_values(1).value_counts(),
    '출근 공백 상위 30쌍 중 출발지(Q9)': top_gap.index.get_level_values(0).value_counts(),
    '심야 공백 지수 순위(Q13)': night_gap['공백 지수'].rank(ascending=False),
    '연령×시간 군집(Q16)': age_cluster,
    '20~34세 저녁·심야 %(Q16)': profile['20~34세 저녁·심야'] * 100,
    '65세 이상 낮 %(Q16)': profile['65세 이상 낮'] * 100,
}).reindex(GU)
flow_tbl[['출근 공백 상위 30쌍 중 도착지(Q9)', '출근 공백 상위 30쌍 중 출발지(Q9)']] = flow_tbl[
    ['출근 공백 상위 30쌍 중 도착지(Q9)', '출근 공백 상위 30쌍 중 출발지(Q9)']].fillna(0)
print('서울 25개 구 중앙값 :', flow_tbl.drop(columns='연령×시간 군집(Q16)').median().round(3).to_dict())
flow_tbl.loc[cand].round(3)'''

nb = json.loads(src_nb.read_text(encoding='utf-8'))
texts = [''.join(c['source']) for c in nb['cells']]


def lines(s):
    parts = s.split('\n')
    return [p + '\n' for p in parts[:-1]] + [parts[-1]]


def find(prefix):
    hits = [i for i, t in enumerate(texts) if t.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]


i = find('### 15-6. Q8')
nb['cells'][i]['source'] = lines(Q8_MD)
nb['cells'].insert(i + 1, {'cell_type': 'code', 'id': uuid.uuid4().hex[:8], 'metadata': {}, 'execution_count': None,
                           'outputs': [], 'source': lines(Q8_CODE)})
texts.insert(i + 1, Q8_CODE)
nb['cells'][find('### 16-2. Q10')]['source'] = lines(Q10_MD)
nb['cells'][find('SUBWAY_PATH = ')]['source'] = lines(Q10_CODE)
j = find('### 16-3. Q11')
assert Q11_MD_OLD in texts[j]
nb['cells'][j]['source'] = lines(texts[j].replace(Q11_MD_OLD, Q11_MD_NEW))
nb['cells'][find("cand = ['강동구'")]['source'] = lines(FLOW_CODE)
dst_nb.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'저장 : {dst_nb} (셀 {len(nb["cells"])}개)')
