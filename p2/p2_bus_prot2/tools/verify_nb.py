"""빌드한 prot2 01·02 노트북이 빌더의 셀 정의와 같고, 출력(검정 결과·그림)이 제대로 들어갔는지 확인한다. 노트북은 읽기만 한다.

사용 (p2 가상환경) : python verify_nb.py
- 셀 수·종류·소스가 빌더(01 : build_nb.py ORDER + cells_code.py·cells_md.py, 02 : build_nb02.py CELLS)와 같은가
- 실행 번호가 1부터 차례대로인가, 오류 출력·출력이 없는 코드 셀, 그림 수와 PNG 머리
- 출력에 '[검정 : 이름]'이 있는 셀마다 그림 수와 바로 앞 제목(검정이 분석 항목 아래에 들어갔는가)
- 문단에 '~'가 두 번 이상인 마크다운 셀(GitHub 등에서 취소선으로 보일 수 있음)
"""
import base64
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from cells_code import C, cell_label  # noqa: E402
from cells_md import M  # noqa: E402
import build_nb02  # noqa: E402

src_of = lambda c: ''.join(c['source'])
LABEL = re.compile(r'(?:# )?\[셀 (\d+)\]\n')      # 빌더가 셀 맨 위에 다는 셀 번호(cell_label)


def body(c):
    """셀 번호를 뗀 소스."""
    s = src_of(c)
    m = LABEL.match(s)
    return s[m.end():].lstrip('\n') if m else s


def out_text(c):
    t = []
    for o in c.get('outputs', []):
        if o['output_type'] == 'stream':
            t.append(''.join(o['text']))
        elif 'data' in o:
            t.append(''.join(o['data'].get('text/plain', '')))
    return '\n'.join(t)


def pngs(c):
    return [o['data']['image/png'] for o in c.get('outputs', []) if 'image/png' in o.get('data', {})]


def check(label, nb_path, expected):
    nb = json.loads(Path(nb_path).read_text(encoding='utf-8'))
    cells = nb['cells']
    print(f'\n===== {label} : {Path(nb_path).name}')
    print(f'  셀 수 : 노트북 {len(cells)} / 빌더 {len(expected)}')
    diff = [i + 1 for i, (c, (k, s)) in enumerate(zip(cells, expected))
            if c['cell_type'] != k or src_of(c) != cell_label(k, s.strip('\n'), i + 1)]
    print(f"  종류·소스(셀 번호 포함)가 빌더와 다른 셀 : {diff or '없음'}")
    bad_no = [i + 1 for i, c in enumerate(cells) if (m := LABEL.match(src_of(c))) is None or int(m.group(1)) != i + 1]
    print(f"  맨 위 셀 번호가 없거나 위치와 다른 셀 : {bad_no or '없음'}")
    code = [c for c in cells if c['cell_type'] == 'code']
    ec = [c.get('execution_count') for c in code]
    print(f'  코드 셀 {len(code)}개, 실행 번호가 1부터 차례대로인가 : {ec == list(range(1, len(code) + 1))}')
    err = [(i + 1, o['ename']) for i, c in enumerate(cells) for o in c.get('outputs', []) if o['output_type'] == 'error']
    empty = [i + 1 for i, c in enumerate(cells) if c['cell_type'] == 'code' and not c.get('outputs')]
    print(f"  오류 출력 : {err or '없음'} / 출력이 없는 코드 셀 : {empty or '없음'} (import·함수 정의만 하는 셀이면 정상)")
    imgs = [base64.b64decode(b) for c in code for b in pngs(c)]
    print(f"  그림 {len(imgs)}장, PNG 머리가 깨진 그림 {sum(raw[:8] != b'\x89PNG\r\n\x1a\n' for raw in imgs)}장")
    for i, c in enumerate(cells):
        if c['cell_type'] != 'code':
            continue
        names = re.findall(r'\[검정 : (.+?)\]', out_text(c))
        if not names:
            continue
        head = next((body(cells[j]).splitlines()[0][:40] for j in range(i - 1, -1, -1)
                     if cells[j]['cell_type'] == 'markdown' and body(cells[j]).lstrip().startswith('#')), '')
        print(f"    셀 {i + 1} : 검정 {', '.join(names)} / 그림 {len(pngs(c))}장 / 바로 앞 제목 : {head}")
    tilde = [i + 1 for i, c in enumerate(cells) if c['cell_type'] == 'markdown'
             and any(p.count('~') >= 2 for p in src_of(c).split('\n\n'))]
    print(f"  문단에 '~'가 두 번 이상인 마크다운 셀 : {tilde or '없음'}")
    return nb


src01 = (TOOLS / 'build_nb.py').read_text(encoding='utf-8')
order = re.findall(r"'(md|code):(\w+)'", src01.split('ORDER = [', 1)[1].split(']', 1)[0])
check('01', TOOLS.parent / '01_교재데이터_필요구_선별.ipynb',
      [('markdown' if k == 'md' else 'code', (M if k == 'md' else C)[n]) for k, n in order])
nb2 = check('02', TOOLS.parent / '02_외부데이터_보완_선별.ipynb', build_nb02.CELLS)
same = [i + 1 for i, c in enumerate(nb2['cells']) if c['cell_type'] == 'code' and body(c) == C['stat_helpers'].strip('\n')]
print(f"\n02 노트북에서 01의 공통 검정 도구(stat_helpers)와 같은 셀 : {same or '없음'}")
