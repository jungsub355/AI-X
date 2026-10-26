"""reports 폴더를 md/ 와 pdf/ 로 나누고, md 문서와 노트북 안의 경로 참조를 새 위치로 고친다."""
import json
import re
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
BASE = Path(r'D:\1_workspace\0.python\AI-X\p2\p2_bus_prototype')
REP = BASE / 'reports'
NB = BASE / '01_정류장_유동량_지도.ipynb'
PATH_RE = re.compile(r'reports/(p2_[^\s`\'")|<>]*?\.(md|pdf))')
fix = lambda text: PATH_RE.sub(lambda m: f'reports/{m.group(2)}/{m.group(1)}', text)

# 1) 파일 옮기기 (열려 있어 잠긴 파일은 건너뛰고 알린다)
for ext in ['md', 'pdf']:
    (REP / ext).mkdir(exist_ok=True)
    for f in sorted(REP.glob(f'*.{ext}')):
        try:
            shutil.move(str(f), str(REP / ext / f.name))
            print(f'옮김 : {f.name} → reports/{ext}/')
        except PermissionError as e:
            print(f'못 옮김(다른 프로그램이 사용 중) : {f.name} ({e})')

# 2) md 문서 안의 참조
for f in sorted((REP / 'md').glob('*.md')):
    text = f.read_text(encoding='utf-8')
    new = fix(text)
    if new != text:
        f.write_text(new, encoding='utf-8')
        print(f'참조 수정 : {f.name} ({len(PATH_RE.findall(text))}곳)')

# 3) 노트북 셀 소스 안의 참조
nb = json.loads(NB.read_text(encoding='utf-8'))
n = 0
for cell in nb['cells']:
    text = ''.join(cell['source'])
    new = fix(text)
    if new != text:
        n += len(PATH_RE.findall(text))
        parts = new.split('\n')
        cell['source'] = [p + '\n' for p in parts[:-1]] + [parts[-1]]
NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'노트북 참조 수정 : {n}곳')
