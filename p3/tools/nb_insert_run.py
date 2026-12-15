# 노트북의 셀 N 뒤에 여러 셀(.md = 마크다운, .py = 코드)을 끼워 넣는다. 준비 셀을 p3 커널로 실행한 뒤 새 코드 셀을 차례로 실행해 출력을 담는다.
# 모든 셀의 첫 줄 번호([셀 N], # [셀 N])를 1부터 다시 매긴다. 새 셀에서 오류가 나면 저장하지 않는다.
# 실행 중에 노트북 파일이 바뀌었으면 덮어쓰지 않고 p3\tools\_work\nb_insert\에 사본으로 저장한다.
# 실행 : <p3 파이썬> nb_insert_run.py <노트북> <기대 셀 수> <이 셀 뒤에(1부터)> <준비 셀(쉼표)> <test|run> <파일 …>
#   - 파일 이름이 .pre.py로 끝나면 실행만 하고 노트북에 넣지 않는다(준비 코드).
#   - test : 새 셀을 실행만 하고 저장하지 않는다. 아래 TEST_SUBS로 p3_EDA_v3 34·36절 코드를 작게 줄인다(다른 셀에는 영향 없음).
#   - 화면 출력을 파일로 보낼 때는 PYTHONIOENCODING=utf-8을 붙인다. MPLBACKEND=Agg를 주면 그림이 셀에 저장되지 않는다.
# 2026-12-15 OMEN 세션 d6cdb80b에서 만들어 p3_EDA_v3.ipynb 34-1–40절을 넣는 데 썼다.
import sys, json, uuid, queue, re, time
from pathlib import Path
from jupyter_client import KernelManager

nb_path = Path(sys.argv[1]); expect = int(sys.argv[2]); after = int(sys.argv[3])
setup = [int(x) for x in sys.argv[4].split(",") if x]
mode = sys.argv[5]; files = [Path(f) for f in sys.argv[6:]]
TEST_SUBS = {  # 시험 실행 : 주인 2명, 경우 1개로 줄임
    "OWNERS34 = [1, 3, 5, 6, 7, 8, 11, 14, 15, 16, 17, 19, 22, 23, 25, 26, 27, 28, 29, 30]": "OWNERS34 = [1, 27]",
    'SEARCH34 = {"GaussianNB": GaussianNB(), "QuadraticDiscriminantAnalysis": QuadraticDiscriminantAnalysis()}  # 재실행은 두 모델만':
        'SEARCH34 = {"GaussianNB": GaussianNB(), "QuadraticDiscriminantAnalysis": QuadraticDiscriminantAnalysis()}; RUNS34 = [(0.8, "① 3개 고정")]',
    'for name, Cls in all_estimators(type_filter="classifier"):  # 분류기 전체':
        'for name, Cls in [e for e in all_estimators(type_filter="classifier") if e[0] in ("GaussianNB", "QuadraticDiscriminantAnalysis")]:',
    "OWNERS36 = [1, 3, 5, 6, 7, 8, 11, 14, 15, 16, 17, 19, 22, 23, 25, 26, 27, 28, 29, 30]": "OWNERS36 = [1, 27]",
}

mtime0 = nb_path.stat().st_mtime
nb = json.loads(nb_path.read_text(encoding="utf-8"))
cells = nb["cells"]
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
            print(c["text"], end="", flush=True)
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


def lines(s):
    return s.rstrip("\n").splitlines(keepends=True)


new = []
try:
    o, _, _ = run("import sys; print(sys.executable)")
    for n in setup:
        _, _, err = run("".join(cells[n - 1]["source"]))
        if err:
            sys.exit(f"준비 셀 {n} 오류 : 저장하지 않음\n{err}")
        print(f"\n준비 셀 {n} 실행 끝", flush=True)
    for f in files:
        src = f.read_text(encoding="utf-8")
        if f.name.endswith(".pre.py"):  # 실행만 하고 노트북에 넣지 않는 준비 코드
            _, _, err = run(src.replace("OWNERS34 = [1, 3, 5, 6, 7, 8, 11, 14, 15, 16, 17, 19, 22, 23, 25, 26, 27, 28, 29, 30]", "OWNERS34 = [1, 27]") if mode == "test" else src)
            if err:
                sys.exit(f"준비 코드 {f.name} 오류 : 저장하지 않음\n{err}")
            print(f"\n준비 코드 {f.name} 실행 끝", flush=True)
            continue
        if f.suffix == ".md":
            new.append({"cell_type": "markdown", "id": uuid.uuid4().hex[:8], "metadata": {}, "source": lines(src)})
            continue
        code = src
        if mode == "test":
            for a, b in TEST_SUBS.items():
                code = code.replace(a, b)
        t0 = time.time()
        print(f"\n########## {f.name} 실행 시작 {time.strftime('%H:%M:%S')}", flush=True)
        outs, count, err = run(code)
        print(f"\n########## {f.name} 끝 ({(time.time() - t0) / 60:.1f}분)", flush=True)
        if err:
            sys.exit(f"새 셀 {f.name} 오류 : 저장하지 않음\n{err}")
        new.append({"cell_type": "code", "execution_count": count, "id": uuid.uuid4().hex[:8], "metadata": {},
                    "outputs": outs, "source": lines(src)})
finally:
    kc.stop_channels(); km.shutdown_kernel(now=True)

if mode == "test":
    sys.exit("시험 실행 끝 : 노트북은 저장하지 않음")

cells[after:after] = new
pat = {"markdown": re.compile(r"^\[셀 \d+\]"), "code": re.compile(r"^# \[셀 \d+\]")}
for i, c in enumerate(cells, 1):
    first = c["source"][0] if c["source"] else ""
    if not pat[c["cell_type"]].match(first):
        sys.exit(f"셀 {i}의 첫 줄에 번호가 없음 : 저장하지 않음 ({first[:40]!r})")
    lab = f"[셀 {i}]" if c["cell_type"] == "markdown" else f"# [셀 {i}]"
    c["source"][0] = pat[c["cell_type"]].sub(lab.replace("\\", "\\\\"), first, count=1)

text = json.dumps(nb, ensure_ascii=False, indent=1) + "\n"
if nb_path.stat().st_mtime != mtime0:
    alt_dir = Path(__file__).resolve().parent / "_work" / "nb_insert"
    alt_dir.mkdir(parents=True, exist_ok=True)
    alt = alt_dir / (nb_path.stem + ".inserted.ipynb")
    alt.write_text(text, encoding="utf-8")
    sys.exit(f"실행 중에 노트북 파일이 바뀌어 덮어쓰지 않음. 결과는 {alt}")
nb_path.write_text(text, encoding="utf-8")
print(f"\n노트북 저장 : 셀 {len(cells)}개 (셀 {after + 1}–{after + len(new)} 새로 넣음)")
