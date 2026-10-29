"""nb_cells.py의 셀을 노트북에 넣는다(출력 없는 상태). 같은 라벨의 셀이 이미 있으면 멈춘다."""
import json
import sys
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nb_cells  # noqa: E402

NB = Path(__file__).resolve().parents[2] / 'p2_bus_prototype' / '01_정류장_유동량_지도.ipynb'
nb = json.loads(NB.read_text(encoding='utf-8'))
existing = ''.join(''.join(c['source']) for c in nb['cells'])
assert '## 10. 데이터 개요와 품질 점검' not in existing and '## 14. 추가 분석 준비' not in existing, '이미 들어 있음'


def make(kind, src):
    lines = src.split('\n')
    cell = {'cell_type': kind, 'id': uuid.uuid4().hex[:8], 'metadata': {},
            'source': [l + '\n' for l in lines[:-1]] + [lines[-1]]}
    if kind == 'code':
        cell.update(execution_count=None, outputs=[])
    return cell


out = []
for cell in nb['cells']:
    if cell['id'] in nb_cells.PATCH:
        anchor, add = nb_cells.PATCH[cell['id']]
        src = ''.join(cell['source'])
        assert anchor in src
        cell['source'] = make('code', src.replace(anchor, anchor + '\n' + add))['source']
    out.append(cell)
    for kind, _, src in nb_cells.INSERT_AFTER.get(cell['id'], []):
        out.append(make(kind, src))
nb['cells'] = out
NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f"셀 {len(out)}개 저장 (추가 {sum(len(v) for v in nb_cells.INSERT_AFTER.values())}개, 수정 {len(nb_cells.PATCH)}개)")
