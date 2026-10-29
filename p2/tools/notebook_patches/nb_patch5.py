"""20절 요약의 Q10·Q11 숫자를 역사마스터 반영 결과로 고친다."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NB = Path(__file__).resolve().parents[2] / 'p2_bus_prototype' / '01_정류장_유동량_지도.ipynb'
REPL = [
    ('구별 승차와 유동인구의 상관이 0.57에서 0.88로 오르고', '구별 승차와 유동인구의 상관이 0.57에서 0.89로 오르고'),
    ('지하철 몫이 큰 구일수록 버스 잔차가 낮다(ρ = -0.58, p = 0.003). '
     '→ 광진·성동의 낮은 버스 승차는 지하철 대체로 설명되고, 강동은 버스와 지하철을 합쳐도 유동인구에 비해 승차가 적다. 양천(-0.35)이 두 번째로 낮게 새로 나온다.',
     '지하철 몫이 큰 구일수록 버스 잔차가 낮다(ρ = -0.60, p = 0.002). '
     '→ 광진·성동의 낮은 버스 승차는 지하철 대체로 설명되고, 강동은 지하철 몫(59%)이 서울 중앙값(52%)보다 높은데도 버스와 지하철을 합친 승차가 유동인구에 비해 가장 적다. '
     '양천(-0.27)이 두 번째로 낮게 새로 나온다. 역 좌표는 서울시 역사마스터 정보를 1순위로 썼다.'),
    ('강일역을 보충해도 강일동은 역 500m 안 정류장이 16%뿐이다.', '강일역을 반영해도 강일동은 역 500m 안 정류장이 18%뿐이다.'),
]
nb = json.loads(NB.read_text(encoding='utf-8'))
done = 0
for cell in nb['cells']:
    if cell['cell_type'] != 'markdown':
        continue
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
print(f'20절 요약 {done}곳 갱신')
