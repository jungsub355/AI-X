"""발표용 보고서 그림·수치 뽑기 : prot2 01·02 셀을 실행해 그림(130dpi, 여백 자름)을 저장하고, 보고서에 쓸 표를 facts.txt로 출력한다.

사용 (p2 가상환경) : python report_figs.py <그림 폴더>
- 01은 dev_run.py ORDER 순서(생활이동 셀은 _work 캐시, 없으면 mv_cache.py 먼저), 02는 build_nb02.py CELLS(약 1분).
- 그림 이름 : 01_<셀 이름>_<번호>.png, 02_c<셀 번호>_<번호>.png, 01_selected_summary_1.png(가설 1–4만 모은 검정 히트맵).
- 보고서 그림 폴더(reports/images/<보고서 이름>/)로는 필요한 것만 골라 이름을 바꿔 복사한다(2026-10-29 v1·v2 참고).
"""
import ast, os, pickle, sys, time
from pathlib import Path
os.environ['MPLBACKEND'] = 'Agg'
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); pd.set_option('display.unicode.east_asian_width', True)
from cells_code import C
import build_nb02
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
facts = open(OUT / 'facts.txt', 'w', encoding='utf-8')
fp = lambda *a: print(*a, file=facts)
cur, cnt = [''], {}


def show(*a, **k):
    cnt[cur[0]] = cnt.get(cur[0], 0) + 1
    plt.savefig(OUT / f'{cur[0]}_{cnt[cur[0]]}.png', dpi=130, bbox_inches='tight')
    plt.close('all')


def run(cells, ns):
    for name, code in cells:
        cur[0] = name
        if name == '01_mv':
            d = pickle.load(open(TOOLS.parents[1] / 'tools' / '_work' / 'prot2_mv_cache.pkl', 'rb'))
            ns.update(arr=d['arr'], od=d['od'], n_rows=d['n'], n_seoul=d['n_seoul'], SEOUL=(11010, 11250))
            continue
        tree = ast.parse(code)
        exec(compile(tree, name, 'exec'), ns)
        if 'plt' in ns:
            ns['plt'].show = show


os.chdir(TOOLS.parent)
src = (TOOLS / 'dev_run.py').read_text(encoding='utf-8')
order = ast.literal_eval(src.split('ORDER = ', 1)[1].split(']', 1)[0] + ']')
ns1 = {'__name__': '__main__'}
run([(f'01_{n}', C[n]) for n in order], ns1)

SEL1 = ['1 야간 N버스 공백', '2 유동 대비 정류장', '3 고령 낮 이동·마을버스', '4 업무지구 정류장(A)', '4 업무지구 정류장(B)']
all_tests = ns1['tests']
ns1['tests'] = {k: all_tests[k] for k in SEL1}
cur[0] = '01_selected_summary'
ns1['plot_test_summary'](order=ns1['total'].index.tolist(), title='교재 데이터 가설 검정 한눈에 보기 (열 = 종합 순위 순)')
fp('===== 01 검정 표 (선택 가설)'); fp(ns1['test_table']().round(4).to_string())
ns1['tests'] = all_tests
for k in SEL1:
    t = all_tests[k][0]
    fp(f'===== 01 {k} 구별'); fp(t.round(4).to_string())
fp('===== 01 주제1 night'); fp(ns1['night'].round(3).sort_values('공백 지수', ascending=False).to_string())
fp('===== 01 주제2 flow'); fp(ns1['flow'].round(3).sort_values('부족 지수', ascending=False).to_string())
fp('===== 01 주제3 senior'); fp(ns1['senior'].round(3).sort_values('마을 공백 지수', ascending=False).to_string())
fp('busy3', list(ns1['senior'].index[ns1['busy']]))
fp('===== 01 주제4 work'); fp(ns1['work'].round(3).sort_values('업무 지수', ascending=False).to_string())
fp('zones', ns1['zones'], 'chosen4_by', ns1['chosen4_by'], 'zone_med_by', ns1['zone_med_by'], 'seoul_work', ns1['seoul_work'])
fp('===== 01 종합 total'); fp(ns1['total'].round(3).to_string())
fp('===== 01 sum_work'); fp(ns1['cmp'].to_string())
fp('chosen', {k: ns1['picked'][k][1] for k in ns1['picked']})

cells02 = [(f'02_c{i:02d}', s) for i, (k, s) in enumerate(build_nb02.CELLS, 1) if k == 'code']
ns2 = {'__name__': '__main__'}
run(cells02, ns2)
fp('===== 02 검정 표'); fp(ns2['test_table']().round(4).to_string())
for k, (t, ov) in ns2['tests'].items():
    fp(f'===== 02 {k} 구별'); fp(t.round(4).to_string())
fp('===== 02 senior'); fp(ns2['senior'].round(3).sort_values('보완 점수', ascending=False).to_string())
fp('busy02', list(ns2['senior'].index[ns2['busy']]), 'chosen3', ns2['chosen3'], 'chosen_text', ns2['chosen_text'])
fp('===== 02 terrain'); fp(ns2['terrain'].round(3).sort_values('고지대 비율', ascending=False).to_string())
fp('cut', ns2['cut'], 'cut25', ns2['cut25'], 'high_gu', ns2['high_gu'], 'high_gu25', ns2['high_gu25'])
fp('===== 02 gu_tbl'); fp(ns2['gu_tbl'].round(3).to_string())
fp('target', ns2['target'], 'chosen21', ns2['chosen21'], 'chosen22', ns2['chosen22'])
fp('===== 02 elev'); fp(ns2['elev'].round(4).to_string())
fp('===== 02 dong top'); fp(ns2['top_dong'].round(3).to_string())
facts.close()
print('완료', sorted(p.name for p in OUT.glob('*.png')))
