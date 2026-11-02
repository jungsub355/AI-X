"""cells_md.py + cells_code.py로 노트북을 만들고, p2 .venv 커널로 처음부터 실행해 출력을 저장한다.

사용 : python build_nb.py <노트북 경로>   (p2 가상환경 파이썬으로 실행한다. 그 파이썬이 커널이 된다)
셀에서 오류가 나면 노트북을 저장하지 않고(기존 파일 유지) 종료 코드 1로 끝난다.
"""
import json
import sys
import time
import uuid
from pathlib import Path

from jupyter_client.kernelspec import KernelSpecManager
from jupyter_client.manager import KernelManager

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')      # sys.exit(문구)는 stderr로 나간다
sys.path.insert(0, str(Path(__file__).parent))
WORK = Path(__file__).resolve().parents[2] / 'tools' / '_work'   # p2/tools/_work (gitignore 대상)
from cells_code import C, cell_label  # noqa: E402
from cells_md import M  # noqa: E402

ORDER = [
    'md:title', 'md:guide',
    'md:catA', 'md:a1', 'code:setup', 'md:a2', 'code:bus', 'md:a3', 'code:supply', 'md:a4', 'code:mv', 'code:mv_post',
    'md:a5', 'code:people', 'md:a6', 'code:helpers', 'md:a7', 'code:stat_helpers',
    'md:catB', 'md:t1', 'code:t1', 'code:t1_plot', 'md:t1_raw', 'code:t1_raw', 'md:t1_res', 'md:t1_test', 'code:t1_test',
    'md:catC', 'md:t2', 'code:t2', 'code:t2_plot', 'md:t2_raw', 'code:t2_raw', 'md:t2_res', 'md:t2_test', 'code:t2_test',
    'md:t5', 'code:t5', 'md:t5_res', 'md:t5_test', 'code:t5_test',
    'md:t6', 'code:t6', 'md:t6_res', 'md:t6_test', 'code:t6_test',
    'md:catD', 'md:t3', 'code:t3', 'code:t3_plot', 'md:t3_raw', 'code:t3_raw', 'md:t3_res', 'md:t3_test', 'code:t3_test',
    'md:t7', 'code:t7', 'md:t7_res', 'md:t7_test', 'code:t7_test',
    'md:catE', 'md:t4', 'code:t4', 'code:t4_plot', 'md:t4_res', 'md:t4_test', 'code:t4_test', 'md:t4_rank', 'code:t4_rank',
    'md:t8', 'code:t8', 'md:t8_raw', 'code:t8_raw', 'md:t8_res', 'md:t8_test', 'code:t8_test',
    'md:t9', 'code:t9', 'md:t9_res', 'md:t9_test', 'code:t9_test',
    'md:catF', 'md:f_note',
    'md:catG', 'code:sum_list', 'code:sum_tbl', 'md:g_work', 'code:sum_work', 'code:sum_plot', 'md:g_corr',
    'code:sum_corr', 'md:g_test', 'code:sum_test', 'code:sum_test_plot', 'md:g_res',
]


def lines(src):
    parts = src.split('\n')
    return [p + '\n' for p in parts[:-1]] + [parts[-1]]


cells = []
for no, item in enumerate(ORDER, 1):              # no = 셀 번호(1부터). 셀 맨 위에 단다
    kind, key = item.split(':')
    cid = uuid.uuid5(uuid.NAMESPACE_URL, item).hex[:8]
    if kind == 'md':
        cells.append({'cell_type': 'markdown', 'id': cid, 'metadata': {}, 'source': lines(cell_label('markdown', M[key], no))})
    else:
        cells.append({'cell_type': 'code', 'id': cid, 'metadata': {}, 'execution_count': None, 'outputs': [],
                      'source': lines(cell_label('code', C[key], no))})

nb_path = Path(sys.argv[1])
nb = {'cells': cells, 'nbformat': 4, 'nbformat_minor': 5,
      'metadata': {'kernelspec': {'display_name': 'Python 3 (ipykernel)', 'language': 'python', 'name': 'python3'},
                   'language_info': {'name': 'python'}}}

# 이 스크립트를 실행한 파이썬(p2 .venv)으로 커널을 띄운다. 이름(python3)으로 찾으면 다른 PC의 다른 파이썬이 잡힐 수 있다
spec_dir = WORK / 'kernels' / 'aixp2'
spec_dir.mkdir(parents=True, exist_ok=True)
(spec_dir / 'kernel.json').write_text(json.dumps({
    'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
    'display_name': 'aix-p2', 'language': 'python'}), encoding='utf-8')
ksm = KernelSpecManager()
ksm.kernel_dirs = [str(spec_dir.parent)]
km = KernelManager(kernel_name='aixp2', kernel_spec_manager=ksm)
km.start_kernel(cwd=str(nb_path.parent))
kc = km.client()
kc.start_channels()
kc.wait_for_ready(timeout=120)
errors, n = 0, 0
t_all = time.time()
try:
    for cell in cells:
        if cell['cell_type'] != 'code':
            continue
        n += 1
        t0 = time.time()
        msg_id = kc.execute(''.join(cell['source']))
        outs = []
        while True:
            msg = kc.get_iopub_msg(timeout=900)
            if msg['parent_header'].get('msg_id') != msg_id:
                continue
            t, c = msg['msg_type'], msg['content']
            if t == 'status' and c['execution_state'] == 'idle':
                break
            if t == 'stream':
                if outs and outs[-1]['output_type'] == 'stream' and outs[-1]['name'] == c['name']:
                    outs[-1]['text'] += c['text']
                else:
                    outs.append({'output_type': 'stream', 'name': c['name'], 'text': c['text']})
            elif t in ('execute_result', 'display_data'):
                o = {'output_type': t, 'data': c['data'], 'metadata': c.get('metadata', {})}
                if t == 'execute_result':
                    o['execution_count'] = c['execution_count']
                outs.append(o)
            elif t == 'error':
                errors += 1
                outs.append({'output_type': 'error', 'ename': c['ename'], 'evalue': c['evalue'],
                             'traceback': c['traceback']})
                print(f"[오류] 셀 {n}: {c['ename']}: {c['evalue']}")
                print('\n'.join(c['traceback'])[-3000:])
        for o in outs:          # 스트림 텍스트는 줄 단위 목록으로 저장(nbformat 관례)
            if o['output_type'] == 'stream':
                o['text'] = lines(o['text'])
        cell['outputs'] = outs
        cell['execution_count'] = n
        print(f'셀 {n} {time.time() - t0:.1f}s', flush=True)
        if errors:
            break
finally:
    kc.stop_channels()
    km.shutdown_kernel(now=True)

if errors:
    sys.exit(f'오류로 멈춤 : 코드 셀 {n}번에서 오류. 노트북은 저장하지 않았다(기존 {nb_path.name} 그대로)')
nb_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'저장 {nb_path} ({nb_path.stat().st_size / 1024:.0f}KB), 코드 셀 {n}개, 오류 {errors}개, 전체 {time.time() - t_all:.0f}s')
