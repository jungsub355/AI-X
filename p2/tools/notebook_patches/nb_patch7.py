"""scheme·rawfiles를 p2/ 아래로 옮긴 데 맞춰 노트북 경로와 안내 문구를 고친다."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NB = Path(__file__).resolve().parents[2] / 'p2_bus_prototype' / '01_정류장_유동량_지도.ipynb'
REPL = [
    ("SCHEME = BASE / 'scheme'\nRAW = BASE / 'rawfiles'",
     "SCHEME = BASE.parent / 'scheme'      # 교재 자료 : p2 전체가 함께 쓰도록 p2/ 아래에 둔다\nRAW = BASE.parent / 'rawfiles'       # 추가로 받은 자료"),
    ('- 데이터 : `scheme/`(교재 CSV 5개), `rawfiles/`(추가 CSV 3개 + 2022년 지하철 승하차·서울시 역사마스터·역사 표준데이터·도로현황조서 zip), p1의 행정동 경계·지하철역 좌표.',
     '- 데이터 : `p2/scheme/`(교재 CSV 5개), `p2/rawfiles/`(추가 CSV 3개 + 2022년 지하철 승하차·서울시 역사마스터·역사 표준데이터·도로현황조서 zip), p1의 행정동 경계·지하철역 좌표. '
     '`scheme/`·`rawfiles/`는 p2의 여러 프로젝트가 함께 쓰도록 노트북 폴더의 한 단계 위(`p2/`)에 있다.'),
]
nb = json.loads(NB.read_text(encoding='utf-8'))
done = 0
for cell in nb['cells']:
    text = ''.join(cell['source'])
    new = text
    for old, rep in REPL:
        if old in new:
            new, done = new.replace(old, rep), done + 1
    if new != text:
        parts = new.split('\n')
        cell['source'] = [p + '\n' for p in parts[:-1]] + [parts[-1]]
assert done == len(REPL), f'바꾼 곳 {done} / {len(REPL)}'
NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'노트북 {done}곳 수정')
