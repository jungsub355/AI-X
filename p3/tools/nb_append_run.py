# 노트북 끝에 마크다운 셀 1개와 코드 셀 1개를 붙이고, 앞 셀(준비용)을 p3 커널로 실행한 뒤 새 코드 셀을 실행해 출력을 저장한다.
# 앞 셀의 출력은 건드리지 않는다. 새 셀에서 오류가 나면 저장하지 않는다.
# 실행 : <p3 파이썬> nb_append_run.py <노트북> <마크다운 파일> <코드 파일> <준비 셀 번호(1부터, 쉼표)> <기대하는 현재 셀 수> [test|replace]
#   - test : 실행만 하고 저장하지 않는다. replace : 이 도구가 붙인 끝 두 셀을 지우고 다시 만든다.
#   - 셀 번호 표시([셀 N])는 붙이지 않으므로 md·코드 파일 첫 줄에 직접 적는다. 셀을 중간에 넣을 때는 nb_insert_run.py를 쓴다.
# 2026-12-14 OMEN 세션 76836631에서 만들어 p3_EDA_v3.ipynb 17–34절을 붙이는 데 썼다.
import sys, json, uuid, queue
from pathlib import Path
from jupyter_client import KernelManager

nb_path, md_path, code_path = map(Path, sys.argv[1:4])
setup = [int(x) for x in sys.argv[4].split(",")]
expect = int(sys.argv[5])

nb = json.loads(nb_path.read_text(encoding="utf-8"))
cells = nb["cells"]
if len(sys.argv) > 6 and sys.argv[6] == "replace":  # 이 도구가 붙인 끝 두 셀을 다시 만들 때
    if len(cells) != expect + 2 or not "".join(cells[-1]["source"]).startswith("".join(code_path.read_text(encoding="utf-8").splitlines(keepends=True)[:1])):
        sys.exit("끝 셀이 바꿀 셀과 다름 : 저장하지 않음")
    del cells[-2:]
if len(cells) != expect:
    sys.exit(f"셀 수가 {len(cells)}개라 기대한 {expect}개와 다름 : 저장하지 않음")

km = KernelManager(kernel_name="python3")
km.start_kernel(cwd=str(nb_path.parent))
kc = km.client(); kc.start_channels(); kc.wait_for_ready(timeout=60)


def run(src):
    msg_id = kc.execute(src)
    outs, count, err = [], None, None
    while True:
        try:
            m = kc.get_iopub_msg(timeout=7200)
        except queue.Empty:
            raise RuntimeError("시간 초과")
        if m["parent_header"].get("msg_id") != msg_id:
            continue
        t, c = m["msg_type"], m["content"]
        if t == "status" and c["execution_state"] == "idle":
            break
        if t == "execute_input":
            count = c["execution_count"]
        elif t == "stream":
            if outs and outs[-1]["output_type"] == "stream" and outs[-1]["name"] == c["name"]:
                outs[-1]["_t"] += c["text"]
            else:
                outs.append({"name": c["name"], "output_type": "stream", "_t": c["text"]})
        elif t in ("display_data", "execute_result"):
            o = {"data": c["data"], "metadata": c.get("metadata", {}), "output_type": t}
            if t == "execute_result":
                o["execution_count"] = c["execution_count"]
            outs.append(o)
        elif t == "error":
            err = "\n".join(c["traceback"])
            outs.append({"ename": c["ename"], "evalue": c["evalue"], "output_type": "error", "traceback": c["traceback"]})
    for o in outs:
        if "_t" in o:
            o["text"] = o.pop("_t").splitlines(keepends=True)
        for k, v in o.get("data", {}).items():
            if isinstance(v, str) and k.startswith("text/"):
                o["data"][k] = v.splitlines(keepends=True)
    return outs, count, err


try:
    o, _, _ = run("import sys; print(sys.executable)")
    print("커널 파이썬 :", "".join(o[0]["text"]).strip())
    for n in setup:
        src = "".join(cells[n - 1]["source"])
        _, _, err = run(src)
        if err:
            sys.exit(f"준비 셀 {n} 오류 : 저장하지 않음\n{err}")
        print(f"준비 셀 {n} 실행 끝")
    code = code_path.read_text(encoding="utf-8")
    outs, count, err = run(code)
    for o in outs:
        if o["output_type"] == "stream":
            print("".join(o["text"]))
    if err:
        sys.exit(f"새 셀 오류 : 저장하지 않음\n{err}")
finally:
    kc.stop_channels(); km.shutdown_kernel(now=True)


if len(sys.argv) > 6 and sys.argv[6] == "test":  # 시험 : 실행만 하고 노트북은 저장하지 않음
    sys.exit("시험 실행 끝 : 노트북은 저장하지 않음")


def lines(s):
    return s.rstrip("\n").splitlines(keepends=True)


cells.append({"cell_type": "markdown", "id": uuid.uuid4().hex[:8], "metadata": {},
              "source": lines(md_path.read_text(encoding="utf-8"))})
cells.append({"cell_type": "code", "execution_count": count, "id": uuid.uuid4().hex[:8], "metadata": {},
              "outputs": outs, "source": lines(code)})
nb_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"노트북 저장 : 셀 {len(cells)}개")
