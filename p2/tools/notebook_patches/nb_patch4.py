"""노트북 16-2절(Q10) 역 좌표를 서울시 역사마스터 우선으로 바꾼다. 사용 : python nb_patch4.py <입력 ipynb> <출력 ipynb>"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
src_nb, dst_nb = Path(sys.argv[1]), Path(sys.argv[2])

MD_OLD = '''  - **역 좌표** : p1의 역 위경도(`지하철노선위경도정보2.csv`, 2019년 무렵, 수도권만)를 기본으로 한다. 2022년 4월 승하차에는 있는데 좌표가 없는 역은 공공데이터포털 전국도시철도역사정보표준데이터(`rawfiles/전국도시철도역사정보표준데이터.csv`, 수도권 주소만)로 채우고, 거기에도 없으면(강일, 남위례 등) **역 이름 + '역'으로 시작하는 2022-04-01 버스정류장 좌표의 평균**으로 채운다.'''
MD_NEW = '''  - **역 좌표** : 서울시 역사마스터 정보(서울 열린데이터광장 OA-21232, `rawfiles/서울시 역사마스터 정보.csv`)를 1순위로 쓴다. 2022년 4월 뒤에 개통한 노선(신림선·신분당선 신사 연장 2022년 5월, 별내선·GTX-A 2024년)은 빼고, 2022년 4월 승하차나 p1 역 목록에 있는 역 이름만 남긴다. 역사마스터에 이름이 없는 역(당고개 → 2024년 불암산으로 이름 변경 등)은 p1의 역 위경도(2019년 무렵, 수도권만), 그다음 공공데이터포털 전국도시철도역사정보표준데이터, 그다음 같은 이름으로 시작하는 2022-04-01 버스정류장 좌표 평균 순서로 채운다.
  - 이름이 같은 다른 역(5호선 양평과 경의중앙선 양평 등)이 있으므로 지하철 승하차와 좌표는 **역 이름 + 호선**으로 맞춘다.'''

CODE_OLD_HEAD = '''# (가) 역 좌표 : p1 역 위경도(2019년 무렵). 부산·대구 등 다른 도시 역이 섞여 있어 수도권만 쓴다.
subway_lines = pd.read_csv(SUBWAY_PATH, encoding='utf-8')
subway_lines = subway_lines[subway_lines['역지역'] == '수도권'].assign(키=lambda d: d['역이름'].map(norm_station))

# (나) 2022년 4월 지하철 승하차 (서울 열린데이터광장 OA-12914, 일별·역별 → 4월 합계)
card = pd.read_csv(RAW / 'CARD_SUBWAY_MONTH_2022.csv', encoding='cp949', usecols=range(6), dtype={'사용일자': str})
card = card[card['사용일자'].str.startswith('202204')]
sub_station = (card.groupby(['노선명', '역명'])[['승차총승객수', '하차총승객수']].sum().reset_index()
               .assign(키=lambda d: d['역명'].map(norm_station)))
print(f"2022년 4월 지하철 : {card['사용일자'].nunique()}일, 노선×역 {len(sub_station)}개, 월 승차 {sub_station['승차총승객수'].sum():,}명")
'''
CODE_NEW_HEAD = '''MASTER_PATH = RAW / '서울시 역사마스터 정보.csv'
LATER_LINES = ['신림선', '신분당선(연장2)', '별내선', '수도권 광역급행철도']   # 2022년 4월 뒤 개통(2022년 5월 ~ 2024년)
LINE_ALIAS = {'중앙선': '경의중앙선', '경의선': '경의중앙선', '공항철도1호선': '공항철도1호선', '9호선2~3단계': '9호선(연장)'}
same_line = lambda a, b: str(a).replace(' ', '') in {str(b).replace(' ', ''), LINE_ALIAS.get(str(b).replace(' ', ''), '')}

# (가) 2022년 4월 지하철 승하차 (서울 열린데이터광장 OA-12914, 일별·역별 → 4월 합계)
card = pd.read_csv(RAW / 'CARD_SUBWAY_MONTH_2022.csv', encoding='cp949', usecols=range(6), dtype={'사용일자': str})
card = card[card['사용일자'].str.startswith('202204')]
sub_station = (card.groupby(['노선명', '역명'])[['승차총승객수', '하차총승객수']].sum().reset_index()
               .assign(키=lambda d: d['역명'].map(norm_station)))
print(f"2022년 4월 지하철 : {card['사용일자'].nunique()}일, 노선×역 {len(sub_station)}개, 월 승차 {sub_station['승차총승객수'].sum():,}명")

# (나) 역 좌표 1순위 : 서울시 역사마스터(OA-21232). 2022년 4월 뒤 개통 노선은 빼고, 2022년 4월 승하차·p1 역 목록에 있는 이름만 남긴다.
p1_lines = pd.read_csv(SUBWAY_PATH, encoding='utf-8')
p1_lines = p1_lines[p1_lines['역지역'] == '수도권'].assign(키=lambda d: d['역이름'].map(norm_station))   # 다른 도시 역 제외
master = pd.read_csv(MASTER_PATH, encoding='cp949').assign(키=lambda d: d['역사명'].map(norm_station))
master = master[~master['호선'].isin(LATER_LINES) & master['키'].isin(set(sub_station['키']) | set(p1_lines['키']))]
subway_lines = pd.concat([
    master.rename(columns={'역사명': '역이름'})[['역이름', '키', '호선', '위도', '경도']].assign(좌표출처='역사마스터'),
    p1_lines[~p1_lines['키'].isin(master['키'])][['역이름', '키', '호선', '위도', '경도']].assign(좌표출처='p1(2019)'),
], ignore_index=True)
print(f"역사마스터 {len(master)}행 사용(제외 노선 : {', '.join(LATER_LINES)}), "
      f"역사마스터에 이름이 없어 p1 좌표를 쓴 역 {subway_lines.loc[subway_lines['좌표출처'] == 'p1(2019)', '키'].nunique()}개")
'''

CODE_OLD_ADD = '''added = pd.DataFrame(add_rows)
print('좌표를 보충한 역 :', ', '.join(f"{r.역이름}({r.호선}, {r.좌표출처})" for r in added.itertuples()))
subway_lines = pd.concat([subway_lines.assign(좌표출처='p1(2019)'), added], ignore_index=True)'''
CODE_NEW_ADD = '''added = pd.DataFrame(add_rows, columns=['역이름', '역지역', '위도', '경도', '호선', '키', '좌표출처'])
print('표준데이터·버스정류장으로 보충한 역 :', ', '.join(f"{r.역이름}({r.호선}, {r.좌표출처})" for r in added.itertuples()) or '없음')
subway_lines = pd.concat([subway_lines, added.drop(columns='역지역')], ignore_index=True)
subway_lines[['위도', '경도']] = subway_lines[['위도', '경도']].astype(float)'''

CODE_OLD_DEDUP = '''subway_lines['자치구'] = assign_gu(subway_lines['경도'], subway_lines['위도'])
# 환승역은 호선마다 한 줄이다. 이름과 좌표(약 100m)가 같으면 한 역으로 묶는다.
subway = subway_lines.assign(키2=subway_lines['키'] + subway_lines['위도'].round(3).astype(str)
                                 + subway_lines['경도'].round(3).astype(str)).drop_duplicates('키2').reset_index(drop=True)'''
CODE_NEW_DEDUP = '''subway_lines['자치구'] = assign_gu(subway_lines['경도'], subway_lines['위도'])
# 환승역은 호선마다 한 줄이고 좌표도 조금씩 다르다. 같은 이름의 좌표가 모두 1km 안이면 한 역(평균 좌표)으로 묶고,
# 멀리 떨어진 동명이역(5호선 양평과 경의중앙선 양평 등)은 따로 둔다.
span = subway_lines.groupby('키').agg(a=('위도', 'min'), b=('위도', 'max'), c=('경도', 'min'), d=('경도', 'max'))
span = np.hypot((span['b'] - span['a']) * M_PER_LAT, (span['d'] - span['c']) * M_PER_LON)
near = subway_lines['키'].map(span) <= 1000
subway = pd.concat([
    subway_lines[near].groupby('키').agg(역이름=('역이름', 'first'), 위도=('위도', 'mean'), 경도=('경도', 'mean')).reset_index(),
    subway_lines[~near].drop_duplicates(['키', '위도', '경도'])[['키', '역이름', '위도', '경도']],
], ignore_index=True)
subway['자치구'] = assign_gu(subway['경도'], subway['위도'])'''

CODE_OLD_DX = "(다) p1에 없는 역 좌표 보충 : 표준데이터(수도권 주소) → 같은 이름으로 시작하는 2022-04-01 버스정류장 평균"
CODE_NEW_DX = "(다) 역사마스터·p1에 없는 역 좌표 보충 : 표준데이터(수도권 주소) → 같은 이름으로 시작하는 2022-04-01 버스정류장 평균"

CODE_OLD_MERGE = '''sub_station = sub_station.merge(subway_lines.groupby('키')[['위도', '경도']].mean(), left_on='키', right_index=True, how='left')'''
CODE_NEW_MERGE = '''def station_xy(row):
    """지하철 승하차의 (노선명, 역명)에 좌표를 붙인다. 이름이 같은 다른 역이 있으므로 호선이 맞는 좌표를 먼저 쓴다."""
    cand = subway_lines[subway_lines['키'] == row['키']]
    same = cand[cand['호선'].map(lambda line: same_line(line, row['노선명']))]
    return (same if len(same) else cand)[['위도', '경도']].mean()


sub_station[['위도', '경도']] = sub_station.apply(station_xy, axis=1)'''

nb = json.loads(src_nb.read_text(encoding='utf-8'))
done = 0
for cell in nb['cells']:
    text = ''.join(cell['source'])
    new = text
    for old, rep in [(MD_OLD, MD_NEW), (CODE_OLD_HEAD, CODE_NEW_HEAD), (CODE_OLD_ADD, CODE_NEW_ADD),
                     (CODE_OLD_DX, CODE_NEW_DX), (CODE_OLD_MERGE, CODE_NEW_MERGE), (CODE_OLD_DEDUP, CODE_NEW_DEDUP)]:
        if old in new:
            new, done = new.replace(old, rep), done + 1
    if new != text:
        parts = new.split('\n')
        cell['source'] = [p + '\n' for p in parts[:-1]] + [parts[-1]]
assert done == 6, f'바꾼 곳 {done} / 6'
dst_nb.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'저장 : {dst_nb}')
