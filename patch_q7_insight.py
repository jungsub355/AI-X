"""노트북 7번 인사이트 셀(id=752c1804, 97번 셀)의 내용만 q7_insight.md로 교체
- 다른 셀·출력·메타데이터는 건드리지 않음
"""
import json

NB = '1.지하철 이용승객 분석 EDA 프로젝트_vibe.ipynb'
CELL_ID = '752c1804'

with open(NB, encoding='utf-8') as f:
    nb = json.load(f)

text = open('q7_insight.md', encoding='utf-8').read().rstrip('\n')
lines = text.split('\n')
source = [l + '\n' for l in lines[:-1]] + [lines[-1]]

hits = [i for i, c in enumerate(nb['cells']) if c.get('id') == CELL_ID]
assert len(hits) == 1 and nb['cells'][hits[0]]['cell_type'] == 'markdown', hits
nb['cells'][hits[0]]['source'] = source

with open(NB, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
    f.write('\n')
print(f'셀 {hits[0] + 1} (id={CELL_ID}) 교체 완료, {len(source)}줄')
