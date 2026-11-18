"""인계용 : handoff의 오래된 절을 월별 보관 파일(리포 루트 handoff_archive\\p3_YYYY-MM.md)로 옮긴다. 글자는 고치지 않는다.
- 2026-11-19부터 대상은 p3 handoff다. p2 handoff(2026-10-26_p2_handoff_Omen16.md)는 11-17에 끝났고, 그 보관은 handoff_archive\\YYYY-MM.md에 있다.

사용 : python handoff_archive.py          (옮긴다. 하루 마무리 때 구조도 갱신 바로 전에 쓴다)
      python handoff_archive.py --check  (옮길 절만 보여 주고 파일은 쓰지 않는다)
- handoff는 최신 절이 위에 있다. 위에서부터 양쪽 PC(OMEN, gram)의 절이 한 번씩 나올 때까지 남기고, 그 아래 절을 옮긴다.
  새 세션이 "자기 PC 절이 나오기 전까지" 읽는 규칙이 깨지지 않게 하려는 것이다. 한쪽 PC의 절만 있으면 옮기지 않는다.
- 절은 `## YYYY-MM-DD …` 제목으로 나눈다. PC는 제목에 든 이름으로 판단한다. 맨 위 `## 남은 일`은 날짜 제목이 아니라서 그대로 남는다.
- 보관 파일도 최신 절이 위에 온다. 옮긴 줄 수가 맞지 않으면 쓰지 않고 멈춘다.
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')      # sys.exit(문구)는 stderr로 나간다
ROOT = Path(__file__).resolve().parents[2]          # AI-X
HANDOFF = ROOT / '2026-11-18_p3_handoff_Omen16.md'
PREFIX = 'p3_'                                      # 보관 파일 이름 앞부분(p2 보관과 섞이지 않게)
ARCHIVE = ROOT / 'handoff_archive'
HEADING = re.compile(r'^## (\d{4}-\d{2})-\d{2}')

raw = HANDOFF.read_bytes().decode('utf-8')
lines = raw.split('\n')
eol = '\r' if raw.count('\r\n') > raw.count('\n') / 2 else ''     # 줄을 '\n'으로 나눴으므로 CRLF면 줄 끝에 \r이 남아 있다
starts = [i for i, line in enumerate(lines) if HEADING.match(line)]
if not starts:
    sys.exit('handoff에서 날짜 제목을 찾지 못했다')
head = lines[:starts[0]]
blocks = [lines[a:b] for a, b in zip(starts, starts[1:] + [len(lines)])]

seen, keep = set(), len(blocks)
for n, block in enumerate(blocks):
    seen |= {pc for pc in ('omen', 'gram') if pc in block[0].lower()}
    if len(seen) == 2:
        keep = n + 1
        break
moved = blocks[keep:]
print(f'남기는 절 {keep}개, 옮기는 절 {len(moved)}개')
for block in blocks[:keep]:
    print(f'  남김 : {block[0].strip()[:70]}')
if not moved:
    sys.exit(0)

by_month = {}
for block in moved:
    by_month.setdefault(HEADING.match(block[0]).group(1), []).append(block)
kept = head + [line for block in blocks[:keep] for line in block]
if len(kept) + sum(len(block) for block in moved) != len(lines):
    sys.exit('멈춤 : 나눈 줄 수가 원본과 다르다')
if '--check' in sys.argv:
    for month, group in by_month.items():
        print(f'  {PREFIX}{month}.md 로 : 절 {len(group)}개, {sum(len(block) for block in group)}줄')
    sys.exit(0)

ARCHIVE.mkdir(exist_ok=True)
for month, group in by_month.items():
    path = ARCHIVE / f'{PREFIX}{month}.md'
    title = f'# {PREFIX[:-1]} handoff 보관 {month} (최신 절이 위)'
    old = path.read_bytes().decode('utf-8').split('\n')[2:] if path.exists() else []    # 제목과 빈 줄을 뗀다
    new = [title + eol, eol] + [line for block in group for line in block]
    if new[-1] != '' and not old:
        new.append('')                                # 파일 끝 줄바꿈
    path.write_bytes('\n'.join(new + old).encode('utf-8'))
    print(f'  {path.name} : 절 {len(group)}개, {sum(len(block) for block in group)}줄 옮김')
HANDOFF.write_bytes('\n'.join(kept).encode('utf-8'))
print(f'handoff {len(lines)}줄 → {len(kept)}줄')
