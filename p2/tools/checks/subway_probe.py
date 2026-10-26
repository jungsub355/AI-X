"""2022년 4월 지하철 승하차의 역 이름이 p1 역 좌표(2019년 무렵)와 얼마나 맞는지 확인."""
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
pd.set_option('display.unicode.east_asian_width', True)

RAW = Path(r'D:\1_workspace\0.python\AI-X\p2\rawfiles')
P1 = Path(r'D:\1_workspace\0.python\AI-X\p1\aix_beginner_p1_eda_vibe_final\rawfiles\지하철노선위경도정보2.csv')

sub = pd.read_csv(RAW / 'CARD_SUBWAY_MONTH_2022.csv', encoding='cp949', usecols=range(6), dtype={'사용일자': str})
apr = sub[sub['사용일자'].str.startswith('202204')]
print(f"2022년 전체 {len(sub):,}행, 4월 {len(apr):,}행, 날짜 {apr['사용일자'].nunique()}일")
print('노선명 :', sorted(apr['노선명'].unique()))

norm = lambda s: re.sub(r'\(.*?\)', '', s).strip()
st = apr.groupby(['노선명', '역명'])[['승차총승객수', '하차총승객수']].sum().reset_index()
st['키'] = st['역명'].map(norm)
coords = pd.read_csv(P1, encoding='utf-8')
coords['키'] = coords['역이름'].map(norm)
names = set(coords['키'])
miss = st[~st['키'].isin(names)].sort_values('승차총승객수', ascending=False)
print(f"역(노선×역) {len(st)}개 중 좌표 이름이 없는 것 {len(miss)}개, 승차 비중 {miss['승차총승객수'].sum() / st['승차총승객수'].sum():.2%}")
print(miss.to_string(index=False))
