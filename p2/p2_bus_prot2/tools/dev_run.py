import os, sys, pickle, time, traceback
os.environ['MPLBACKEND'] = 'Agg'
sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / 'tools' / '_work'   # p2/tools/_work (gitignore 대상). mv_cache.py가 만든 집계 캐시가 있다
sys.path.insert(0, str(HERE))
from cells_code import C
import pandas as pd
os.chdir(HERE.parent)                        # p2/p2_bus_prot2 (노트북 폴더)
# build_nb.py ORDER의 코드 셀과 같은 순서(노트북 순서). 셀을 더하거나 옮기면 두 곳을 함께 고친다
ORDER = ['setup', 'bus', 'supply', 'mv', 'mv_post', 'people', 'helpers', 'stat_helpers',
         't1', 't1_plot', 't1_raw', 't1_test', 't2', 't2_plot', 't2_raw', 't2_test', 't5', 't5_test', 't6', 't6_test',
         't3', 't3_plot', 't3_raw', 't3_test', 't7', 't7_test', 't4', 't4_plot', 't4_test', 't4_rank', 't8', 't8_raw', 't8_test', 't9', 't9_test',
         'sum_list', 'sum_tbl', 'sum_work', 'sum_plot', 'sum_corr', 'sum_test', 'sum_test_plot']
only = sys.argv[1:] 
ns = {}
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.show = lambda *a, **k: plt.close('all')
for name in ORDER:
    src = C[name]
    if name == 'mv':
        d = pickle.load(open(WORK / 'prot2_mv_cache.pkl', 'rb'))
        if 'n_seoul' not in d:
            sys.exit('캐시가 옛 형식이다(n_seoul 없음). mv_cache.py를 다시 실행해 캐시를 만든다')
        ns.update(arr=d['arr'], od=d['od'], n_rows=d['n'], n_seoul=d['n_seoul'], SEOUL=(11010, 11250))
        continue
    t0 = time.time()
    lines = src.rstrip().split('\n')
    try:
        # 마지막 줄이 식이면 값을 출력한다
        import ast
        tree = ast.parse(src)
        last = tree.body[-1]
        if isinstance(last, ast.Expr):
            exec(compile(ast.Module(tree.body[:-1], []), name, 'exec'), ns)
            val = eval(compile(ast.Expression(last.value), name, 'eval'), ns)
        else:
            exec(compile(tree, name, 'exec'), ns); val = None
        if (not only) or name in only:
            print(f'===== {name} ({time.time()-t0:.1f}s)')
            if val is not None:
                print(val.to_string() if hasattr(val, 'to_string') else val)
    except Exception:
        print(f'===== {name} 오류'); traceback.print_exc()
        sys.exit(f'오류로 멈춤 : 셀 {name}')     # 종료 코드 1 (셸·스크립트에서 실패로 잡힌다)
