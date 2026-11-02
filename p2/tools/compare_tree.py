"""구조도 파일(리포 루트 project_tree.md)에 있는 다른 PC의 구조도와 이 PC의 구조도(project_tree.py 출력)를 비교해, git이 추적하지 않는 [무시] 파일의 차이를 보여 준다.

사용 : python compare_tree.py <project_tree.md> [--pc <PC 이름>]
- 파일 안의 구조도(project_tree.py가 쓴 ```text 블록) 가운데, 바로 앞 머리말의 PC 이름이 이 PC와 다른 마지막 블록을 고른다
  (--pc로 지정 가능, 대소문자 구분 없음). 이 PC 이름은 project_tree.py와 같게 COMPUTERNAME으로 읽는다.
- 이 PC 구조도는 같은 폴더의 project_tree.py를 실행해 만든다(파일은 쓰지 않는다).
- 출력 : (1) 다른 PC에는 있고 이 PC에는 없는 [무시] 항목 (2) 이 PC에만 있는 [무시] 항목 (3) 둘 다 있는데 크기·표시가 다른 [무시] 항목
  구조도 줄 끝의 설명(" — …", 새로 받은 데이터 표시)은 비교에서 뺀다.
"""
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')      # sys.exit(문구)는 stderr로 나간다
TOOLS = Path(__file__).resolve().parent
LINE = re.compile(r'^( *)(.+?)(?:  \[(.+?)\](.*))?$')


def parse(lines):
    """구조도 줄 → {경로: (표시, 크기)}. 표시가 있는 줄만 담는다."""
    out, stack = {}, []
    for line in lines:
        if not line.strip() or not (line.startswith(' ') or line.startswith('AI-X/')):
            continue
        m = LINE.match(line.split(' — ')[0].rstrip())          # 줄 끝 설명(새로 받은 데이터 표시)은 뗀다
        depth, name, tag, rest = len(m.group(1)) // 2, m.group(2), m.group(3) or '', (m.group(4) or '')
        stack = stack[:depth] + [name.rstrip('/')]
        if tag:
            out['/'.join(stack)] = (tag, rest.strip())
    return out


def blocks(text):
    """(PC 이름, 블록 줄 목록) 목록. project_tree.py가 쓴 구조도만 고른다 :
    머리말 '- 작성 : …, PC <이름>, …' 뒤에 처음 나오는 ```text 블록이고, 첫 줄이 'AI-X/'인 것.
    머리말 없이 나오는 다른 ```text 블록(실행 로그 등)은 건너뛴다."""
    found, pc = [], None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.search(r'PC ([^,\s]+)', lines[i]) if lines[i].startswith('- 작성') else None
        if m:
            pc = m.group(1)
        if lines[i].strip() == '```text':
            j = i + 1
            while j < len(lines) and lines[j].strip() != '```':
                j += 1
            body = lines[i + 1:j]
            if pc and body and body[0].startswith('AI-X/'):
                found.append((pc, body))
            pc = None                                  # 머리말 하나에 블록 하나
            i = j
        i += 1
    return found


tree_file = Path(sys.argv[1])
me = os.environ.get('COMPUTERNAME', platform.node())   # project_tree.py가 구조도 머리말에 쓰는 이름과 같게 읽는다
want = sys.argv[sys.argv.index('--pc') + 1] if '--pc' in sys.argv else None
cands = [(pc, b) for pc, b in blocks(tree_file.read_text(encoding='utf-8'))
         if (pc.upper() == want.upper() if want else pc.upper() != me.upper())]
if not cands:
    sys.exit(f'{tree_file.name}에서 {"PC " + want if want else "다른 PC"}의 구조도를 찾지 못했다(이 PC : {me}). 마지막 하루 마무리를 이 PC에서 했으면 비교할 것이 없다')
other_pc, other_lines = cands[-1]
mine = subprocess.run([sys.executable, str(TOOLS / 'project_tree.py')], capture_output=True, check=True).stdout.decode('utf-8')
o, g = parse(other_lines), parse(mine.splitlines())
print(f'비교 : 다른 PC {other_pc} ({tree_file.name}) ↔ 이 PC {me}')
print(f'\n(1) {other_pc}에는 있고 이 PC에는 없는 [무시] 항목')
for k, (t, r) in o.items():
    if t.startswith('무시') and k not in g:
        print(f'  - {k}  {r}')
print(f'\n(2) 이 PC에만 있는 [무시] 항목')
for k, (t, r) in g.items():
    if t.startswith('무시') and k not in o:
        print(f'  + {k}  {r}')
print('\n(3) 둘 다 있는데 크기·표시가 다른 [무시] 항목')
for k in o:
    if k in g and o[k][0].startswith('무시') and o[k] != g[k]:
        print(f'  ~ {k}  {o[k][1]} → {g[k][1]}')
