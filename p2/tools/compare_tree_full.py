"""구조도 파일(리포 루트 project_tree.md)의 다른 PC 구조도와 이 PC 구조도를 모든 항목에 대해 대조한다. compare_tree.py에서 이상이 보일 때 쓴다.

사용 : python compare_tree_full.py <project_tree.md> [--pc <PC 이름>]
- 파일을 쓰지 않는다. 이 PC 구조도는 같은 폴더의 project_tree.py를 실행해 만든다.
- 출력 : 양쪽 머리말(HEAD, 파이썬 버전, 항목 수), (1) 다른 PC에만 있는 항목 (2) 이 PC에만 있는 항목 (3) git 상태가 다른 항목
  (4) 크기·파일 수가 다른 [무시] 항목 (5) 추적 파일 대조 (6) 이 PC의 git 상태
- (5)는 구조도의 크기가 HEAD 내용 그대로이거나 모두 LF, 모두 CRLF로 바꾼 크기와 같은지 본다. 구조도 크기는 반올림 값이라 내용이 같다는 증명은 아니다.
  내용이 같은지는 (6)의 status가 비어 있고 HEAD가 origin과 같은지로 본다. 구조도를 쓴 뒤 커밋에서 내용이 바뀐 파일은 "설명 안 됨"으로 나온다.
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
ROOT = TOOLS.parents[1]                       # AI-X
LINE = re.compile(r'^( *)(.+?)(?:  \[(.+?)\](.*))?$')


def git(*args):
    return subprocess.run(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, capture_output=True).stdout


def size_text(n):
    for unit, k in (('GB', 1 << 30), ('MB', 1 << 20), ('KB', 1 << 10)):
        if n >= k:
            return f'{n / k:.1f}{unit}'
    return f'{n}B'


def parse(lines):
    """구조도 줄 → {경로: (표시, 크기)}. compare_tree.py와 달리 표시가 없는 폴더 줄도 담는다."""
    out, stack = {}, []
    for line in lines:
        m = LINE.match(line.split(' — ')[0].rstrip())          # 줄 끝 설명(새로 받은 데이터 표시)은 뗀다
        depth, name = len(m.group(1)) // 2, m.group(2)
        stack = stack[:depth] + [name.rstrip('/')]
        out['/'.join(stack)] = (m.group(3) or '', (m.group(4) or '').strip())
    return out


def blocks(text):
    """(PC 이름, 머리말 줄 목록, 블록 줄 목록) 목록. 머리말 '- 작성 : …, PC <이름>, …' 뒤의 첫 ```text 블록만 고른다."""
    found, pc, head = [], None, []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.search(r'PC ([^,\s]+)', lines[i]) if lines[i].startswith('- 작성') else None
        if m:
            pc, head = m.group(1), []
        if lines[i].startswith('- '):
            head.append(lines[i])
        if lines[i].strip() == '```text':
            j = i + 1
            while j < len(lines) and lines[j].strip() != '```':
                j += 1
            body = lines[i + 1:j]
            if pc and body and body[0].startswith('AI-X/'):
                found.append((pc, head, body))
            pc = None
            i = j
        i += 1
    return found


def kind(tag):
    return tag.split(' ')[0] if tag else '폴더'


tree_file = Path(sys.argv[1])
me = os.environ.get('COMPUTERNAME', platform.node())
want = sys.argv[sys.argv.index('--pc') + 1] if '--pc' in sys.argv else None
cands = [c for c in blocks(tree_file.read_text(encoding='utf-8'))
         if (c[0].upper() == want.upper() if want else c[0].upper() != me.upper())]
if not cands:
    sys.exit(f'{tree_file.name}에서 {"PC " + want if want else "다른 PC"}의 구조도를 찾지 못했다(이 PC : {me}). 마지막 하루 마무리를 이 PC에서 했으면 비교할 것이 없다')
other_pc, other_head, other_lines = cands[-1]
mine = subprocess.run([sys.executable, str(TOOLS / 'project_tree.py')], capture_output=True, check=True).stdout.decode('utf-8')
_, my_head, my_lines = blocks(mine)[-1]
o, g = parse(other_lines), parse(my_lines)

print(f'비교 : 다른 PC {other_pc} ({tree_file.name}) ↔ 이 PC {me}')
for name, head in ((other_pc, other_head), (me, my_head)):
    print(f'\n[{name}]')
    for line in head:
        if line.startswith(('- 작성', '- git', '- p2', '- 항목')):
            print(f'  {line}')

only_o = [k for k in o if k not in g]
only_g = [k for k in g if k not in o]
print(f'\n(1) {other_pc}에만 있는 항목 {len(only_o)}개')
for k in only_o:
    print(f'  - [{o[k][0] or "폴더"}] {k}  {o[k][1]}')
print(f'\n(2) 이 PC에만 있는 항목 {len(only_g)}개')
for k in only_g:
    print(f'  + [{g[k][0] or "폴더"}] {k}  {g[k][1]}')

both = [k for k in o if k in g]
states = [k for k in both if kind(o[k][0]) != kind(g[k][0])]
print(f'\n(3) git 상태가 다른 항목 {len(states)}개')
for k in states:
    print(f'  ~ {k} : {o[k][0]} → {g[k][0]}')

ignored = [k for k in both if kind(o[k][0]).startswith('무시') and o[k] != g[k]]
print(f'\n(4) 크기·파일 수가 다른 [무시] 항목 {len(ignored)}개')
for k in ignored:
    print(f'  ~ {k} : [{o[k][0]}] {o[k][1]} → [{g[k][0]}] {g[k][1]}')

files = [p for p in git('ls-files', '-z').decode('utf-8').split('\0') if p]
same, eol, unexplained, absent = 0, 0, [], []
for rel in files:
    key = 'AI-X/' + rel
    if key not in o:
        absent.append(rel)
        continue
    blob = git('show', f'HEAD:{rel}')
    lf = len(blob) - blob.count(b'\r\n')
    crlf = lf + blob.replace(b'\r\n', b'\n').count(b'\n')
    shown = o[key][1]
    if shown == size_text(len(blob)):
        same += 1
    elif shown in (size_text(lf), size_text(crlf)):
        eol += 1
    else:
        unexplained.append(f'{rel} : 구조도 {shown}, HEAD {len(blob)}B, LF {lf}B, CRLF {crlf}B')
print(f'\n(5) 추적 파일 {len(files)}개 : HEAD 크기와 같음 {same}, 줄바꿈만 다름 {eol}, 설명 안 됨 {len(unexplained)}, {other_pc} 구조도에 없음 {len(absent)}')
for line in unexplained:
    print(f'  ? {line}')
for rel in absent:
    print(f'  + {rel}')

print('\n(6) 이 PC의 git 상태')
print(f'  status --short : {git("status", "--short").decode("utf-8").strip() or "(비어 있음)"}')
print(f'  HEAD {git("rev-parse", "--short", "HEAD").decode().strip()} / origin/main {git("rev-parse", "--short", "origin/main").decode().strip()}')
