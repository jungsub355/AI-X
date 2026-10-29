"""빌더가 없는 노트북의 모든 셀 맨 위에 셀 번호를 단다(1부터, VS Code 순서). 코드 = '# [셀 n]', 마크다운·raw = '[셀 n]' + 빈 줄.

사용 : python nb_number_cells.py [--check] <노트북 경로> ...
- 이미 번호가 있으면 떼고 다시 매긴다(셀을 넣거나 뺀 뒤 다시 돌려도 된다).
- 쓰기 전 확인 (둘 다 통과해야 쓴다. --check는 확인만 하고 쓰지 않는다)
  (A) 형식 : 들여쓰기(1·2·4·압축)·구분자·한글 이스케이프 조합 가운데 원본 파일을 한 글자도 다르지 않게 다시 만드는 형식을 찾는다.
      그 형식으로 쓰므로 번호 말고는 바뀌는 글자가 없다. 찾지 못하면 쓰지 않는다. 줄바꿈(CRLF/LF)·BOM·끝 줄바꿈도 그대로 둔다.
  (B) 내용 : 새 노트북에서 번호를 떼면 원본과 같다(셀 종류·소스·출력·메타데이터, 노트북 메타데이터).
- prot2 01·02는 빌더(p2_bus_prot2/tools/build_nb.py·build_nb02.py)가 번호를 달므로 이 도구를 쓰지 않는다.
"""
import copy
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
CODE_LABEL = re.compile(r'# \[셀 \d+\]\n?')
TEXT_LABEL = re.compile(r'\[셀 \d+\]\n?')
FORMATS = [(i, None, a) for i in (1, 2, 4) for a in (False, True)] + \
          [(None, (',', ':'), a) for a in (False, True)] + [(None, (', ', ': '), a) for a in (False, True)]


def as_list(src):
    return src.splitlines(keepends=True) if isinstance(src, str) else list(src)


def strip_label(cell):
    """셀 맨 위의 번호(있으면)를 뗀 source 목록."""
    src = as_list(cell['source'])
    if cell['cell_type'] == 'code':
        if src and CODE_LABEL.fullmatch(src[0]):
            src = src[1:]
    elif src and TEXT_LABEL.fullmatch(src[0]):
        src = src[1:]
        if src and src[0] == '\n':
            src = src[1:]
    return src


def add_label(cell, n):
    src = strip_label(cell)
    if cell['cell_type'] == 'code':
        head = [f'# [셀 {n}]' + ('\n' if src else '')]
    else:
        head = [f'[셀 {n}]' + ('\n' if src else '')] + (['\n'] if src else [])
    new = head + src
    return new if isinstance(cell['source'], list) else ''.join(new)


def plain(nb):
    """번호를 뗀 비교용 내용."""
    d = copy.deepcopy(nb)
    for c in d['cells']:
        c['source'] = ''.join(strip_label(c))
    return d


def number(path, write):
    raw = path.read_bytes()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    crlf = '\r\n' in text
    body = text.replace('\r\n', '\n')
    end = '\n' if body.endswith('\n') else ''
    nb = json.loads(body)
    fmt = next((f for f in FORMATS if json.dumps(nb, indent=f[0], separators=f[1], ensure_ascii=f[2]) + end == body), None)
    new_nb = copy.deepcopy(nb)
    for n, cell in enumerate(new_nb['cells'], 1):
        cell['source'] = add_label(cell, n)
    same = plain(new_nb) == plain(nb)
    ok = fmt is not None and same
    cells = new_nb['cells']
    desc = ('압축' if fmt[0] is None else f'들여쓰기 {fmt[0]}') + (', 한글 이스케이프' if fmt[2] else '') if fmt else '형식을 다시 만들지 못함'
    print(f"{'OK ' if ok else '중단'} {path.name} : 셀 {len(cells)}개(코드 {sum(c['cell_type'] == 'code' for c in cells)}), "
          f"{desc}, {'CRLF' if crlf else 'LF'}{', BOM' if bom else ''} / 번호 뗀 내용 = 원본 : {same}")
    if ok and write:
        out = json.dumps(new_nb, indent=fmt[0], separators=fmt[1], ensure_ascii=fmt[2]) + end
        if crlf:
            out = out.replace('\n', '\r\n')
        path.write_bytes((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8'))
    return ok


write = '--check' not in sys.argv
paths = [Path(a) for a in sys.argv[1:] if a != '--check']
results = [number(p, write) for p in paths]
print(f"\n{'썼다' if write else '확인만 했다(--check)'} : {sum(results)}/{len(results)}개 통과")
