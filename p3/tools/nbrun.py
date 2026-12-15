"""노트북의 코드 셀을 실제 커널(jupyter_client)로 처음부터 실행하고 출력을 노트북에 저장한다.
사용 : <p3 파이썬> nbrun.py <노트북 경로>
셀마다 600초 안에 끝나야 한다(오래 걸리는 셀이 있으면 nb_insert_run.py·nb_append_run.py를 쓴다). 오류가 난 셀도 출력에 담고 계속한다.
2026-12-12 OMEN 세션 e12a91fb에서 만들어 p3_EDA_v3.ipynb 1–10절 실행에 썼다(p3 환경에 nbconvert가 없어 jupyter_client로 직접 실행).
"""
import json
import sys
from pathlib import Path
from jupyter_client.manager import start_new_kernel

nb_path = Path(sys.argv[1]).resolve()
raw = nb_path.read_bytes()
nb = json.loads(raw.decode("utf-8"))
km, kc = start_new_kernel(kernel_name="python3", cwd=str(nb_path.parent))
kc.execute("%matplotlib inline", store_history=False)
kc.get_shell_msg(timeout=60)
n = 0
errors = 0
try:
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        msg_id = kc.execute(src)
        outs = []
        while True:
            m = kc.get_iopub_msg(timeout=600)
            if m["parent_header"].get("msg_id") != msg_id:
                continue
            t, c = m["msg_type"], m["content"]
            if t == "status" and c["execution_state"] == "idle":
                break
            if t == "stream":
                if outs and outs[-1]["output_type"] == "stream" and outs[-1]["name"] == c["name"]:
                    outs[-1]["text"] += c["text"]
                else:
                    outs.append({"output_type": "stream", "name": c["name"], "text": c["text"]})
            elif t in ("display_data", "execute_result"):
                o = {"output_type": t, "data": c["data"], "metadata": c.get("metadata", {})}
                if t == "execute_result":
                    o["execution_count"] = c["execution_count"]
                outs.append(o)
            elif t == "error":
                errors += 1
                outs.append({"output_type": "error", "ename": c["ename"], "evalue": c["evalue"],
                             "traceback": c["traceback"]})
        reply = kc.get_shell_msg(timeout=60)
        n += 1
        cell["execution_count"] = reply["content"].get("execution_count", n)
        for o in outs:
            if o["output_type"] == "stream":
                o["text"] = o["text"].splitlines(keepends=True)
            for k, v in o.get("data", {}).items():
                if k.startswith("text/") and isinstance(v, str):
                    o["data"][k] = v.splitlines(keepends=True)
        cell["outputs"] = outs
        print(f"코드 셀 {n} 실행, 출력 {len(outs)}개" + (" (오류)" if any(o['output_type'] == 'error' for o in outs) else ""))
finally:
    kc.stop_channels()
    km.shutdown_kernel(now=True)

nl = "\r\n" if b"\r\n" in raw else "\n"
text = json.dumps(nb, ensure_ascii=False, indent=1) + "\n"
nb_path.write_bytes(text.replace("\n", nl).encode("utf-8"))
print("저장", nb_path, "/ 오류 셀", errors)
