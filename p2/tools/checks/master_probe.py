"""사용자가 받은 '서울시 역사마스터 정보.csv' 확인 : 형식, 2022년 4월 지하철 역과의 대응, p1 좌표와의 차이."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
pd.set_option('display.unicode.east_asian_width', True)
RAW = Path(r'D:\1_workspace\0.python\AI-X\p2\rawfiles')
P1 = r'D:\1_workspace\0.python\AI-X\p1\aix_beginner_p1_eda_vibe_final\rawfiles\지하철노선위경도정보2.csv'
norm = lambda s: re.sub(r'\(.*?\)', '', str(s)).strip()

path = RAW / '서울시 역사마스터 정보.csv'
raw = path.read_bytes()
enc = next(e for e in ['utf-8-sig', 'cp949'] if not raw.decode(e, errors='strict') is None and _ok(e)) if False else None
for e in ['utf-8-sig', 'cp949']:
    try:
        raw.decode(e)
        enc = e
        break
    except UnicodeDecodeError:
        pass
print('인코딩 :', enc)
print('앞 3줄 :', raw.decode(enc).splitlines()[:3])
m = pd.read_csv(path, encoding=enc)
print(f'행 {len(m)}, 열 {list(m.columns)}')
print('호선 :', m.iloc[:, 2].value_counts().to_dict())

name_col, line_col, lat_col, lon_col = m.columns[1], m.columns[2], m.columns[3], m.columns[4]
m['키'] = m[name_col].map(norm).str.replace(r'역$', '', regex=True)
print('좌표 범위 : 위도', m[lat_col].min(), '~', m[lat_col].max(), '/ 경도', m[lon_col].min(), '~', m[lon_col].max())
for key in ['강일', '남위례', '하남시청', '하남검단산', '미사', '하남풍산', '신림', '관악산', '샛강']:
    hit = m[m['키'].str.startswith(key)]
    print(f'  {key} :', hit[[name_col, line_col, lat_col, lon_col]].to_dict('records'))

card = pd.read_csv(RAW / 'CARD_SUBWAY_MONTH_2022.csv', encoding='cp949', usecols=range(6), dtype={'사용일자': str})
card = card[card['사용일자'].str.startswith('202204')]
keys = set(card['역명'].map(norm))
print(f'2022년 4월 지하철 역 이름 {len(keys)}개 중 역사마스터에 있는 것 {len(keys & set(m["키"]))}개')
print('역사마스터에 없는 2022년 4월 역 :', sorted(keys - set(m['키'])))

p1 = pd.read_csv(P1, encoding='utf-8')
p1 = p1[p1['역지역'] == '수도권'].assign(키=lambda d: d['역이름'].map(norm))
both = (m.groupby('키')[[lat_col, lon_col]].mean()
          .join(p1.groupby('키')[['위도', '경도']].mean(), how='inner', rsuffix='_p1'))
d = np.hypot((both[lat_col] - both['위도_p1']) * 111_000, (both[lon_col] - both['경도_p1']) * 88_200)
print('이름 대조 : 불암산', m[m['키'].str.startswith('불암산')][[name_col, line_col]].to_dict('records'),
      '/ 서울', m[m['키'] == '서울'][[name_col, line_col]].to_dict('records'))
print(f'역사마스터·p1 둘 다 있는 역 {len(both)}개 : 좌표 차이 중앙값 {d.median():.0f}m, 90% {d.quantile(0.9):.0f}m, 최대 {d.max():.0f}m')
print('차이가 큰 역 :', d.nlargest(8).round(0).to_dict())
