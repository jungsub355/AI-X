"""인계용 : 이 PC의 AI-X 프로젝트 폴더·파일 전체 구조를 git 상태와 함께 마크다운으로 출력한다.

사용 : python project_tree.py                    (AI-X 루트 기준, 화면에 출력만 한다)
      python project_tree.py --write <project_tree.md> (같은 내용을 제목과 함께 그 파일에 덮어쓴다. 하루 마무리 때 맨 마지막에 쓴다. 구조도는 리포 루트 project_tree.md 1개만 둔다)
- 머리말 : PC 이름, 경로, git 브랜치·HEAD·원격과의 차이, p2 가상환경 파이썬 버전
- 나무 구조 : 파일마다 [추적] / [새 파일](git이 아직 모름, add하면 올라감) / [무시](.gitignore) / [삭제됨](추적 중인데 디스크에 없음)
  무시된 폴더는 한 줄로 줄이고 파일 수·크기를 적는다. `.git`, 가상환경(`.venv`)은 내용을 적지 않는다.
"""
import datetime
import os
import platform
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[2]          # AI-X
SKIP_DIRS = {'.git', '.venv', '__pycache__', '.ipynb_checkpoints'}


def git(*args):
    out = subprocess.run(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, capture_output=True)
    return out.stdout.decode('utf-8', 'replace')


def zlist(*args):
    return [p for p in git(*args, '-z').split('\0') if p]


def size_text(n):
    for unit, k in (('GB', 1 << 30), ('MB', 1 << 20), ('KB', 1 << 10)):
        if n >= k:
            return f'{n / k:.1f}{unit}'
    return f'{n}B'


def dir_stats(path):
    files = [f for f in path.rglob('*') if f.is_file()]
    return len(files), sum(f.stat().st_size for f in files)


tracked = set(zlist('ls-files'))
deleted = set(zlist('ls-files', '--deleted'))
new = set(zlist('ls-files', '--others', '--exclude-standard'))
ignored = zlist('ls-files', '--others', '--ignored', '--exclude-standard', '--directory')

entries = {}                                          # 상대 경로 → (상태, 종류)
for p in tracked:
    entries[p] = ('삭제됨' if p in deleted else '추적', 'file')
for p in new:
    entries[p] = ('새 파일', 'file')
for p in ignored:
    entries[p.rstrip('/')] = ('무시', 'dir' if p.endswith('/') else 'file')

tree = lambda: defaultdict(tree)
root = tree()
for rel, info in entries.items():
    parts = rel.split('/')
    if any(part in SKIP_DIRS for part in parts[:-1]) or parts[-1] in SKIP_DIRS and info[1] == 'dir':
        top = next(i for i, part in enumerate(parts) if part in SKIP_DIRS)
        node = root
        for part in parts[:top]:
            node = node[part]
        node[parts[top] + '/'].setdefault('__skip__', True)
        continue
    node = root
    for part in parts[:-1]:
        node = node[part]
    node.setdefault('__files__', {})[parts[-1]] = info

lines = []


def walk(node, path, depth):
    names = sorted(k for k in node if k not in ('__files__', '__skip__'))
    files = node.get('__files__', {})
    for name in sorted(set(names) | set(files), key=lambda s: (s in files and files[s][1] == 'file', s.lower())):
        pad = '  ' * depth
        full = path / name.rstrip('/')
        if name in files:
            state, kind = files[name]
            if kind == 'dir':
                n, b = dir_stats(full)
                lines.append(f'{pad}{name}/  [무시 폴더 : 파일 {n:,}개, {size_text(b)}]')
            else:
                size = size_text(full.stat().st_size) if full.exists() else '-'
                lines.append(f'{pad}{name}  [{state}] {size}')
            continue
        child = node[name]
        if child.get('__skip__'):
            note = '가상환경, 내용 생략' if name.startswith('.venv') else 'git 내부, 생략' if name == '.git/' else '캐시, 생략'
            lines.append(f'{pad}{name}  [무시 : {note}]')
            continue
        lines.append(f'{pad}{name}/')
        walk(child, full, depth + 1)


walk(root, ROOT, 0)
venv_py = ROOT / 'p2' / '.venv' / 'Scripts' / 'python.exe'
py_ver = subprocess.run([str(venv_py), '--version'], capture_output=True, text=True).stdout.strip() if venv_py.exists() else '없음'
counts = defaultdict(int)
for state, kind in entries.values():
    counts[state] += 1
pc = os.environ.get('COMPUTERNAME', platform.node())
out = [
    f'- 작성 : {datetime.datetime.now():%Y-%m-%d %H:%M} (KST), PC {pc}, 사용자 {os.environ.get("USERNAME", "")}',
    f'- 프로젝트 경로 : `{ROOT}`',
    f'- git : {git("status", "-sb").splitlines()[0]}, HEAD `{git("log", "-1", "--format=%h %s").strip()}`',
    f'- p2 가상환경 : `p2\\.venv` ({py_ver})',
    f'- 항목 수 : 추적 {counts["추적"]}, 새 파일 {counts["새 파일"]}, 삭제됨 {counts["삭제됨"]}, 무시 {counts["무시"]}(무시 폴더는 1개로 셈)',
    '- 표시 : [추적] git이 추적 / [새 파일] git이 아직 모름(add하면 올라감) / [무시] .gitignore 대상 / [삭제됨] 추적 중인데 디스크에 없음',
    '', '```text', 'AI-X/', *('  ' + line for line in lines), '```',
]
if '--write' in sys.argv:
    target = Path(sys.argv[sys.argv.index('--write') + 1])
    with open(target, 'w', encoding='utf-8') as f:
        f.write(f'# 프로젝트 폴더·파일 구조 (마지막으로 쓴 PC : {pc}, `p2\\tools\\project_tree.py`)\n\n'
                + '\n'.join(out) + '\n')
    print(f'덮어씀 : {target} ({len(out)}줄)')
else:
    print('\n'.join(out))
