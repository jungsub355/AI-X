"""prot2 01·02 노트북의 셀을 이 프로세스에서 차례로 실행하면서 그림을 PNG로 저장한다(그림 확인용, 노트북 파일은 만들지 않음).

사용 (p2 가상환경) : python render_figs.py <01|02> <출력 폴더> [셀 이름 ...]
- 01 : dev_run.py의 ORDER 순서로 cells_code.py 셀을 실행한다. 생활이동 셀(mv)은 _work의 캐시(mv_cache.py)로 대신한다.
       셀 이름을 주면 그 셀의 마지막 식 값(표)만 출력한다.
- 02 : build_nb02.py의 CELLS를 실행한다(생활이동 1.44GB를 읽어 약 1분).
- 그림 이름 : 01은 '<순번>_<셀 이름>.png', 02는 '<순번>.png'. 셀에서 오류가 나면 종료 코드 1.
"""
import ast
import os
import pickle
import sys
import time
import traceback
from pathlib import Path

os.environ['MPLBACKEND'] = 'Agg'
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
TOOLS = Path(__file__).resolve().parent
WORK = TOOLS.parents[1] / 'tools' / '_work'              # p2/tools/_work
sys.path.insert(0, str(TOOLS))
import matplotlib  # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

pd.set_option('display.width', 220)
pd.set_option('display.max_columns', 40)
pd.set_option('display.unicode.east_asian_width', True)
which, OUT = sys.argv[1], Path(sys.argv[2])
only = sys.argv[3:]
OUT.mkdir(parents=True, exist_ok=True)
n_fig, cur = [0], ['']


def show(*a, **k):
    n_fig[0] += 1
    plt.savefig(OUT / (f'{n_fig[0]:02d}_{cur[0]}.png' if cur[0] else f'{n_fig[0]:02d}.png'), dpi=80)
    plt.close('all')


if which == '01':
    from cells_code import C
    src = (TOOLS / 'dev_run.py').read_text(encoding='utf-8')
    order = ast.literal_eval(src.split('ORDER = ', 1)[1].split(']', 1)[0] + ']')
    cells = [(name, C[name]) for name in order]
else:
    import build_nb02
    cells = [('', s) for k, s in build_nb02.CELLS if k == 'code']
os.chdir(TOOLS.parent)                                   # 노트북 폴더(p2/p2_bus_prot2)
ns = {'__name__': '__main__'}
for i, (name, code) in enumerate(cells, 1):
    cur[0] = name
    if which == '01' and name == 'mv':
        d = pickle.load(open(WORK / 'prot2_mv_cache.pkl', 'rb'))
        if 'n_seoul' not in d:
            sys.exit('캐시가 옛 형식이다(n_seoul 없음). mv_cache.py를 다시 실행한다')
        ns.update(arr=d['arr'], od=d['od'], n_rows=d['n'], n_seoul=d['n_seoul'], SEOUL=(11010, 11250))
        continue
    t0 = time.time()
    try:
        tree = ast.parse(code)
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        exec(compile(tree, name or f'<cell {i}>', 'exec'), ns)
        if 'plt' in ns:
            ns['plt'].show = show
        val = eval(compile(ast.Expression(last.value), name or f'<cell {i}>', 'eval'), ns) if last is not None else None
        if name in only and val is not None:
            print(f'===== {name}')
            print(val.to_string() if hasattr(val, 'to_string') else val)
    except Exception:
        print(f'===== {name or f"셀 {i}"} 오류')
        traceback.print_exc()
        sys.exit(1)
print(f'그림 {n_fig[0]}장 저장 : {OUT}')
