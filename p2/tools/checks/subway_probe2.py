"""역 이름이 같은데 위치가 다른 역(동명이역) 확인 : p1 좌표에서 이름 하나에 1km 넘게 떨어진 좌표가 있는 경우."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
P1 = Path(__file__).resolve().parents[3] / 'p1' / 'rawfiles' / '지하철노선위경도정보2.csv'
CARD = Path(__file__).resolve().parents[2] / 'rawfiles' / 'CARD_SUBWAY_MONTH_2022.csv'
norm = lambda s: re.sub(r'\(.*?\)', '', str(s)).strip()

p1 = pd.read_csv(P1, encoding='utf-8').assign(키=lambda d: d['역이름'].map(norm))
print('역지역 :', p1['역지역'].value_counts().to_dict())
p1 = p1[p1['역지역'] == '수도권']
spread = p1.groupby('키').agg(n=('호선', 'size'), 호선=('호선', lambda s: ', '.join(sorted(set(s)))),
                              dlat=('위도', lambda s: s.max() - s.min()), dlon=('경도', lambda s: s.max() - s.min()))
spread['거리km'] = np.hypot(spread['dlat'] * 111, spread['dlon'] * 88.2)
card = pd.read_csv(CARD, encoding='cp949', usecols=range(6), dtype={'사용일자': str})
card = card[card['사용일자'].str.startswith('202204')]
keys = set(card['역명'].map(norm))
amb = spread[(spread['거리km'] > 1) & spread.index.isin(keys)]
print('이름이 같고 1km 넘게 떨어진 역 :')
print(amb.round(2).to_string())
print(card[card['역명'].map(norm).isin(amb.index)].groupby(['역명', '노선명']).size().to_string())
print('p1 호선 값 :', sorted(p1['호선'].unique()))
