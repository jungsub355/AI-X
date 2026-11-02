# -*- coding: utf-8 -*-
"""Stop 훅 : 컨텍스트가 20만의 배수를 새로 넘으면 세션 교체 권고 문구를 띄운다.
사용 : 훅은 stdin으로 JSON을 받는다. `--now <transcript.jsonl>`은 지금 크기만 출력한다(상태 파일을 쓰지 않는다).
compact로 컨텍스트가 줄면 기준도 내려가므로, 다시 넘을 때 또 알린다."""
import json
import os
import sys
from pathlib import Path

STEP = 200_000
TAIL_BYTES = 4 * 1024 * 1024
STATE_DIR = Path(__file__).resolve().parent / "state"


def last_context(path):
    """대화 기록 끝에서 본 세션의 마지막 응답을 찾아 컨텍스트 크기를 돌려준다."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - TAIL_BYTES))
        lines = f.read().split(b"\n")
    for raw in reversed(lines):
        if b'"usage"' not in raw:
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        msg = rec.get("message") or {}
        if rec.get("type") != "assistant" or rec.get("isSidechain") or msg.get("model") == "<synthetic>":
            continue
        u = msg.get("usage") or {}
        return sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return None


def main():
    if "--now" in sys.argv:
        ctx = last_context(sys.argv[sys.argv.index("--now") + 1])
        print(f"context {ctx:,} tokens" if ctx is not None else "context unknown")
        return
    hook = json.loads(sys.stdin.buffer.read())
    ctx = last_context(hook["transcript_path"])
    if ctx is None:
        return
    bucket = ctx // STEP
    state = STATE_DIR / f"{hook['session_id']}.txt"
    last = int(state.read_text()) if state.exists() else 0
    if bucket != last:
        STATE_DIR.mkdir(exist_ok=True)
        state.write_text(str(bucket))
    if bucket > last:
        msg = (f"컨텍스트가 {bucket * 20}만 토큰을 넘었습니다(현재 약 {ctx / 10000:.1f}만). "
               "매 호출이 이만큼을 다시 읽습니다. 주제가 끝났으면 '세션 정리' 후 세션 교체를 권합니다.")
        print(json.dumps({"systemMessage": msg}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # 훅 실패가 작업을 막지 않게 한다
        print(f"context_watch: {type(e).__name__}: {e}", file=sys.stderr)
