"""안내 셀의 데이터 목록에 서울시 역사마스터 정보를 넣는다."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NB = Path(__file__).resolve().parents[2] / 'p2_bus_prototype' / '01_정류장_유동량_지도.ipynb'
OLD = '(추가 CSV 3개 + 2022년 지하철 승하차·역사 표준데이터·도로현황조서 zip)'
NEW = '(추가 CSV 3개 + 2022년 지하철 승하차·서울시 역사마스터·역사 표준데이터·도로현황조서 zip)'
nb = json.loads(NB.read_text(encoding='utf-8'))
hits = 0
for cell in nb['cells']:
    text = ''.join(cell['source'])
    if OLD in text:
        parts = text.replace(OLD, NEW).split('\n')
        cell['source'] = [p + '\n' for p in parts[:-1]] + [parts[-1]]
        hits += 1
assert hits == 1, hits
NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('안내 셀 갱신')
