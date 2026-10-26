"""노트북 기존 코드 셀 + nb_cells.py의 새 셀을 노트북 순서대로 실행하는 테스트 러너.

사용 : python nb_runner.py [--cache]   (--cache : 1.44GB 읽는 두 셀을 저장해 둔 집계로 대신함)
로그 : tools/_work/nb_run.log, 지도 : tools/_work/nb_out/ (실제 outputs/는 건드리지 않음)
노트북에 이미 들어간 셀만 실행하려면 --as-is 를 쓴다.
"""
import ast
import contextlib
import io
import json
import os
import pickle
import re
import sys
import time
import traceback
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SCRATCH = TOOLS / '_work'          # 실행 산출물(로그·지도·캐시)은 여기에만 쓴다. gitignore 대상
SCRATCH.mkdir(exist_ok=True)
os.environ['MPLBACKEND'] = 'Agg'
os.environ['MPLCONFIGDIR'] = str(SCRATCH / 'mplconfig')
sys.path.insert(0, str(TOOLS / 'notebook_patches'))
import nb_cells  # noqa: E402

NB_REAL = Path(r'D:\1_workspace\0.python\AI-X\p2\p2_bus_prototype\01_정류장_유동량_지도.ipynb')
NB = Path(sys.argv[sys.argv.index('--nb') + 1]) if '--nb' in sys.argv else NB_REAL
OUT = SCRATCH / 'nb_out'
OUT.mkdir(exist_ok=True)
LOG = SCRATCH / 'nb_run.log'
USE_CACHE = '--cache' in sys.argv
MV13_CACHE = SCRATCH / 'cache_mv_agg.pkl'
MV13_RE = re.compile(r"mv_parts = \[\]\n.*?\nmv_agg = pd\.concat\(mv_parts\)[^\n]*\n", re.S)

import pandas as pd  # noqa: E402

pd.set_option('display.width', 220)
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 60)
pd.set_option('display.unicode.east_asian_width', True)


def run(src, ns, show_last):
    tree = ast.parse(src)
    last = tree.body.pop() if show_last and tree.body and isinstance(tree.body[-1], ast.Expr) else None
    exec(compile(tree, '<cell>', 'exec'), ns)
    if last is not None:
        val = eval(compile(ast.Expression(last.value), '<cell>', 'eval'), ns)
        if isinstance(val, (pd.DataFrame, pd.Series)):
            print(val.to_string(max_rows=60))
        elif val is not None:
            print(repr(val))


def main():
    nb = json.loads(NB.read_text(encoding='utf-8'))
    plan = []
    as_is = '--as-is' in sys.argv          # 노트북에 이미 들어간 셀만 그대로 실행
    for cell in nb['cells']:
        src = ''.join(cell['source'])
        if as_is:
            if cell['cell_type'] == 'code':
                plan.append((f'셀 {cell["id"]}', src, True))
            continue
        if cell['id'] in nb_cells.PATCH:
            anchor, add = nb_cells.PATCH[cell['id']]
            assert anchor in src, f'PATCH 기준 줄 없음 : {cell["id"]}'
            src = src.replace(anchor, anchor + '\n' + add)
        if cell['cell_type'] == 'code':
            plan.append((f'기존 {cell["id"]}', src, False))
        for kind, label, new_src in nb_cells.INSERT_AFTER.get(cell['id'], []):
            if kind == 'code':
                plan.append((label, new_src, True))

    os.chdir(NB_REAL.parent)               # 사본을 실행해도 데이터 경로는 원래 노트북 폴더 기준
    ns = {'__name__': '__main__'}
    t_all = time.time()
    with open(LOG, 'w', encoding='utf-8') as log:
        for label, src, is_new in plan:
            buf, t0 = io.StringIO(), time.time()
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    if label in nb_cells.HEAVY and USE_CACHE:
                        split, names = nb_cells.HEAVY[label]
                        run(src[:src.index(split)], ns, False)
                        ns.update(pickle.loads((SCRATCH / f'cache_{label}.pkl').read_bytes()))
                        print('(캐시 사용)')
                    elif label == '기존 a726c5ed' and USE_CACHE:
                        ns['mv_agg'] = pd.read_pickle(MV13_CACHE)
                        run(MV13_RE.sub('', src), ns, is_new)
                        print('(캐시 사용)')
                    else:
                        run(src, ns, is_new)
                        if label in nb_cells.HEAVY:
                            _, names = nb_cells.HEAVY[label]
                            (SCRATCH / f'cache_{label}.pkl').write_bytes(pickle.dumps({k: ns[k] for k in names}))
                        if label == '기존 a726c5ed':
                            ns['mv_agg'].to_pickle(MV13_CACHE)
                if label in ('기존 a5264842', '셀 a5264842'):
                    ns['OUT'] = OUT          # 지도는 tools/_work/nb_out으로 저장 (실제 outputs/를 건드리지 않음)
                ok = True
            except Exception:
                buf.write(traceback.format_exc())
                ok = False
            dt = time.time() - t0
            log.write(f'\n===== {label} ({dt:.1f}s) {"OK" if ok else "ERROR"} =====\n{buf.getvalue()}')
            log.flush()
            print(f'{label:>14} {dt:6.1f}s {"OK" if ok else "ERROR"}', flush=True)
            if not ok:
                print(buf.getvalue()[-3000:])
                break
    print(f'전체 {time.time() - t_all:.0f}s, 로그 : {LOG}')


if __name__ == '__main__':
    main()
