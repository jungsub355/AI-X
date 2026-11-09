"""cluster2728_highland_geo.py의 main() 앞부분(동별 표를 만드는 구간)을 그대로 실행해 동별 값을 저장하고,
서울비교 v3 결론 장의 표와 대조한다. 리포 파일은 읽기만 한다.

사용 : python summary_extract_dong.py (출력 : p2/tools/_work/cluster2728_dong_table.pkl)
"""
import re
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
TOOLS = Path(__file__).resolve().parent
REP = TOOLS.parents[1] / 'reports'
V3 = REP / 'md' / 'p2_군집27_28_서울비교_통계분석_보고서_v3_유효결론_2026-11-10.md'
OUT = TOOLS.parents[2] / 'tools' / '_work' / 'cluster2728_dong_table.pkl'
sys.path.insert(0, str(TOOLS))
sys.argv = [sys.argv[0]]
import cluster2728_highland_geo as hg  # noqa: E402

src = (TOOLS / 'cluster2728_highland_geo.py').read_text(encoding='utf-8').splitlines()
a = src.index('def main():') + 1
b = next(i for i, s in enumerate(src) if s.startswith('    items = ['))
code = textwrap.dedent('\n'.join(src[a:b]))
ns = dict(vars(hg))
exec(compile(code, 'highland_geo_main_part', 'exec'), ns)
d = ns['d']

ITEMS = {'밤 65세 이상 비율': '밤65비율', '낮 65세 이상 비율': '낮65비율', '정류장 수': '정류장수', '마을 정류장 수': '마을정류장수', '노선 수': '노선수',
         '정류장 300 m 밖 비율(생활권 격자)': '정류장300밖', '마을버스 300 m 밖 비율(주거 건물)': '주거마을300밖',
         '공급 잔차 : 정류장(밤 인구 대비)': '잔차 정류장(밤 인구 대비)', '공급 잔차 : 마을 정류장(낮 65세 이상 대비)': '잔차 마을 정류장(낮 65세 이상 대비)', '공급 잔차 : 정류장(낮 인구 대비)': '잔차 정류장(낮 인구 대비)'}
table = {}
for line in V3.read_text(encoding='utf-8').splitlines():
    c = [x.strip() for x in line.strip().strip('|').split('|')]
    if len(c) == 9 and re.match(r'^[+-]\d\.\d{3}$', c[1]) and ' – ' in c[2]:
        table[c[0]] = c

H, L = d[d['고지대동']], d[~d['고지대동'] & d['고지대비율'].notna()]
print(f'고지대 동 {len(H)}, 나머지 동 {len(L)}')
bad = 0
for name, col in ITEMS.items():
    rho, _, n = hg.spear(d['고지대비율'], d[col])
    m1, m0 = H[col].median(), L[col].median()
    t = table[name]
    fmt = (f'{rho:+.3f}', f'{m1:,.3f}', f'{m0:,.3f}')
    want = (t[1], t[4], t[5])
    ok = fmt[0] == want[0] and abs(m1 - float(want[1].replace(',', ''))) < 0.0006 and abs(m0 - float(want[2].replace(',', ''))) < 0.0006
    bad += not ok
    print(('일치' if ok else '불일치'), name, fmt, want, f'n={n}', f'고지대 {H[col].notna().sum()}', f'나머지 {L[col].notna().sum()}')
print('불일치 수 :', bad)
d[['자치구', '동', '고지대비율', '고지대동'] + list(ITEMS.values())].to_pickle(OUT)
print('저장 :', OUT)
