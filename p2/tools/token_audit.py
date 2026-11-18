# -*- coding: utf-8 -*-
"""대화 기록(jsonl)을 읽기만 해서 토큰 소모처를 집계한다. 아무 파일도 고치지 않는다.
출력은 화면과 tools/_work/token_audit_report.txt 에만 쓴다.
가중치는 상대 비교용이다(입력 1, 캐시 쓰기 1.25, 캐시 읽기 0.1, 출력 5). 실제 사용량 한도 계산식이 아니다."""
import collections
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

CLAUDE = Path.home() / ".claude"
PROJECTS = CLAUDE / "projects"
MEMORY = PROJECTS / "d--1-workspace-0-python" / "memory"
REPO = Path(__file__).resolve().parents[2]  # AI-X
HANDOFF = REPO / "2026-11-18_p3_handoff_Omen16.md"  # 2026-11-19 p3 handoff로 바꿈(p2 handoff는 11-17에 끝남)
W = {"in": 1.0, "cw": 1.25, "cr": 0.1, "out": 5.0}
KST = dt.timedelta(hours=9)
CHARS_PER_TOKEN = 3.0  # 한글·코드 섞인 글의 대략값
IMAGE_TOKENS = 1500  # 그림 1장의 대략값
WRAP_RE = re.compile(r"마무리|세션 정리|스레드 정리|이 세션 정리|handoff 정리|오늘 끝|기록해")
APPROVE_RE = re.compile(
    r"^(응|네|넵|ㅇㅇ|ㅇ|그래|해|해줘|실행|실행해|진행|진행해|진행시켜|좋아|허락|승인|ok|okay|ㄱㄱ|고고|yes|y|계속|계속해|작업 계속해)$",
    re.I,
)
TAG_RE = re.compile(r"<(system-reminder|ide_[a-z_]+|local-command-[a-z]+)>.*?</\1>", re.S)


def weighted(c):
    return c["in"] * W["in"] + c["cw"] * W["cw"] + c["cr"] * W["cr"] + c["out"] * W["out"]


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None) + KST
    except ValueError:
        return None


def prompt_of(content):
    if isinstance(content, str):
        text = content
    else:
        text = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    text = TAG_RE.sub("", text).strip()
    m = re.search(r"<command-name>(.*?)</command-name>", text)
    if m:
        return m.group(1).strip()
    if text.startswith("<task-notification"):
        return "(백그라운드 알림)"
    if text.startswith(("[Request interrupted", "Caveat:", "<local-command")):
        return ""
    return re.sub(r"\s+", " ", text)


def result_size(content):
    if isinstance(content, str):
        return len(content), 0
    chars = images = 0
    for b in content or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text":
            chars += len(b.get("text", ""))
        elif b.get("type") == "image":
            images += 1
        elif b.get("type") == "tool_reference":
            chars += 50
    return chars, images


def label_of(name, inp):
    inp = inp or {}
    if name in ("Read", "NotebookEdit", "Write", "Edit"):
        return f"{name}:{Path(str(inp.get('file_path') or inp.get('notebook_path') or '?')).name}"
    if name in ("Bash", "PowerShell"):
        cmd = str(inp.get("command", ""))
        m = re.search(r"([\w\-]+\.py)", cmd)
        return f"{name}:{m.group(1)}" if m else f"{name}:{' '.join(cmd.split()[:2])[:40]}"
    if name == "Grep":
        return f"Grep:{Path(str(inp.get('path', '.'))).name}"
    if name == "Glob":
        return f"Glob:{Path(str(inp.get('path', '.'))).name}"
    if name == "Skill":
        return f"Skill:{inp.get('skill')}"
    if name == "Agent":
        return f"Agent:{str(inp.get('subagent_type', 'general'))}"
    return name


class Session:
    def __init__(self, path):
        self.path = path
        self.id = path.stem[:8]
        self.subagent = "subagent" in str(path).lower() or path.stem.startswith("agent-")
        self.calls, self.results, self.requests = [], [], []
        self.compacts = 0
        self.writes = collections.Counter()


def analyze(path):
    s = Session(path)
    tools, seen, seg = {}, {}, []
    cur, after_boundary = None, False

    def close_segment():
        for r in seg:
            r["linger"] = len(s.calls) - r["arrival"]
        seg.clear()

    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            t = rec.get("type")
            if t == "system" and rec.get("subtype") == "compact_boundary":
                s.compacts += 1
                close_segment()
                after_boundary = True
            elif t == "assistant":
                msg = rec.get("message") or {}
                if msg.get("model") == "<synthetic>":
                    continue
                mid = msg.get("id") or id(rec)
                u = msg.get("usage") or {}
                c = seen.get(mid)
                if c is None:
                    c = {
                        "ts": parse_ts(rec.get("timestamp")),
                        "model": msg.get("model", "?"),
                        "in": 0, "cw": 0, "cr": 0, "out": 0,
                        "visible": 0, "side": bool(rec.get("isSidechain")),
                        "after_boundary": after_boundary,
                    }
                    after_boundary = False
                    seen[mid] = c
                    s.calls.append(c)
                    if cur is not None:
                        cur["calls"].append(c)
                c["in"] = max(c["in"], u.get("input_tokens") or 0)
                c["cw"] = max(c["cw"], u.get("cache_creation_input_tokens") or 0)
                c["cr"] = max(c["cr"], u.get("cache_read_input_tokens") or 0)
                c["out"] = max(c["out"], u.get("output_tokens") or 0)
                for b in msg.get("content") or []:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text":
                        c["visible"] += len(b.get("text", ""))
                    elif b.get("type") == "tool_use":
                        inp = b.get("input") or {}
                        tools[b.get("id")] = (b.get("name"), inp)
                        c["visible"] += len(json.dumps(inp, ensure_ascii=False))
                        if b.get("name") in ("Write", "Edit"):
                            target = str(inp.get("file_path", ""))
                            body = inp.get("content") or inp.get("new_string") or ""
                            s.writes[target] += len(body)
            elif t == "user":
                if rec.get("isCompactSummary"):
                    continue
                content = (rec.get("message") or {}).get("content")
                has_result = False
                if isinstance(content, list):
                    for b in content:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            has_result = True
                            name, inp = tools.get(b.get("tool_use_id"), ("?", {}))
                            chars, images = result_size(b.get("content"))
                            r = {
                                "tool": name, "label": label_of(name, inp), "chars": chars, "images": images,
                                "arrival": len(s.calls), "linger": 0,
                                "key": (name, json.dumps(inp, sort_keys=True, ensure_ascii=False)),
                            }
                            s.results.append(r)
                            seg.append(r)
                if not has_result and not rec.get("isMeta") and not rec.get("isSidechain"):
                    p = prompt_of(content)
                    if p:
                        cur = {"prompt": p, "ts": parse_ts(rec.get("timestamp")), "calls": [], "sid": s.id}
                        s.requests.append(cur)
    close_segment()
    return s


def est_tokens(r):
    return r["chars"] / CHARS_PER_TOKEN + r["images"] * IMAGE_TOKENS


def fmt(n):
    n = float(n)
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e3:
        return f"{n / 1e3:.0f}K"
    return f"{n:.0f}"


def main():
    out = []
    emit = out.append
    files, resolved = [], set()
    for root, dirs, names in os.walk(PROJECTS):
        dirs[:] = [d for d in dirs if not d.startswith("memory")]
        for n in names:
            if n.endswith(".jsonl"):
                p = Path(root) / n
                key = str(p).lower()
                if key not in resolved:
                    resolved.add(key)
                    files.append(p)
    sessions = [analyze(p) for p in files]
    sessions = [s for s in sessions if s.calls]
    calls = [c for s in sessions for c in s.calls]
    total = sum(weighted(c) for c in calls) or 1

    emit(f"[0] 전체 : 기록 {len(sessions)}개, API 호출 {len(calls)}번 (이 PC의 로컬 기록만. gram·클라우드 제외)")
    for k, nm in (("in", "입력"), ("cw", "캐시 쓰기"), ("cr", "캐시 읽기"), ("out", "출력")):
        amt = sum(c[k] for c in calls)
        emit(f"    {nm:8s} {fmt(amt):>8s}  가중 몫 {amt * W[k] / total * 100:5.1f}%")
    sub = sum(weighted(c) for s in sessions for c in s.calls if s.subagent or c["side"])
    emit(f"    서브에이전트 가중 몫 {sub / total * 100:.1f}%")
    models = collections.Counter()
    for c in calls:
        models[c["model"]] += weighted(c)
    emit("    모델별 : " + ", ".join(f"{m} {v / total * 100:.0f}%" for m, v in models.most_common(5)))

    emit("\n[1] 일별 (KST, 최근 21일) : 호출 / 가중 / 평균 컨텍스트 / 출력 / 보이지 않는 출력 추정(생각) 비율")
    days = collections.defaultdict(list)
    for c in calls:
        if c["ts"]:
            days[c["ts"].date()].append(c)
    for d in sorted(days)[-21:]:
        cs = days[d]
        ctx = sum(c["in"] + c["cw"] + c["cr"] for c in cs) / len(cs)
        o = sum(c["out"] for c in cs)
        vis = sum(c["visible"] for c in cs) / CHARS_PER_TOKEN
        emit(f"    {d}  {len(cs):5d}  {fmt(sum(weighted(c) for c in cs)):>8s}  {fmt(ctx):>6s}  {fmt(o):>6s}  {max(0, o - vis) / max(o, 1) * 100:4.0f}%")

    emit("\n[2] 세션 상위 12 : 세션 / 폴더 / KST 기간 / 호출 / 가중 몫 / 평균·최대 컨텍스트 / compact")
    for s in sorted(sessions, key=lambda s: -sum(weighted(c) for c in s.calls))[:12]:
        ts = [c["ts"] for c in s.calls if c["ts"]]
        ctxs = [c["in"] + c["cw"] + c["cr"] for c in s.calls]
        rng = f"{min(ts):%m-%d %H:%M}–{max(ts):%m-%d %H:%M}" if ts else "?"
        emit(f"    {s.id} {s.path.parent.name[-22:]:22s} {rng} {len(s.calls):5d} {sum(weighted(c) for c in s.calls) / total * 100:5.1f}% "
             f"{fmt(sum(ctxs) / len(ctxs)):>6s}/{fmt(max(ctxs)):>6s} c{s.compacts}")

    reqs = [r for s in sessions for r in s.requests if r["calls"]]
    emit("\n[3] 비싼 사용자 요청 상위 25 : 가중 몫 / 호출 / 날짜 / 세션 / 요청 앞부분")
    for r in sorted(reqs, key=lambda r: -sum(weighted(c) for c in r["calls"]))[:25]:
        ww = sum(weighted(c) for c in r["calls"])
        emit(f"    {ww / total * 100:5.2f}% {len(r['calls']):4d}번 {r['ts']:%m-%d %H:%M} {r['sid']} {r['prompt'][:42]}")

    emit("\n[4] 요청 종류 : 건수 / 호출 / 가중 몫 / 건당 가중")
    groups = collections.defaultdict(list)
    for r in reqs:
        p = r["prompt"]
        k = "마무리·기록" if WRAP_RE.search(p) else "승인(짧은 답)" if APPROVE_RE.match(re.sub(r"[\s.!~,]", "", p)) else "백그라운드 알림" if p.startswith("(백그라운드") else "그 밖의 요청"
        groups[k].append(r)
    for k, rs in sorted(groups.items(), key=lambda kv: -sum(weighted(c) for r in kv[1] for c in r["calls"])):
        ww = sum(weighted(c) for r in rs for c in r["calls"])
        emit(f"    {k:14s} {len(rs):5d}건 {sum(len(r['calls']) for r in rs):6d}번 {ww / total * 100:5.1f}% {fmt(ww / len(rs)):>7s}")

    emit("\n[5] 세션 시작 크기(첫 호출 컨텍스트 = 시스템 프롬프트·스킬 목록·메모리 등), 최근 15개 세션")
    mains = sorted((s for s in sessions if not s.subagent and s.calls[0]["ts"]), key=lambda s: s.calls[0]["ts"])
    for s in mains[-15:]:
        c = s.calls[0]
        emit(f"    {c['ts']:%m-%d %H:%M} {s.id} {fmt(c['in'] + c['cw'] + c['cr']):>6s}")

    results = [dict(r, sid=s.id) for s in sessions for r in s.results]
    emit("\n[6] 도구별 : 횟수 / 결과 글자 / 추정 토큰 / 상주 비용 몫(결과 토큰 × 이후 호출 수 × 0.1)")
    by_tool = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])
    by_label = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])
    for r in results:
        for bucket, key in ((by_tool, r["tool"]), (by_label, r["label"])):
            b = bucket[key]
            b[0] += 1
            b[1] += r["chars"]
            b[2] += est_tokens(r)
            b[3] += est_tokens(r) * r["linger"] * W["cr"]
    for k, b in sorted(by_tool.items(), key=lambda kv: -kv[1][3])[:12]:
        emit(f"    {str(k):14s} {b[0]:6d} {fmt(b[1]):>8s} {fmt(b[2]):>8s} {b[3] / total * 100:5.1f}%")

    emit("\n[7] 상주 비용이 큰 파일·명령 상위 30 : 횟수 / 추정 토큰 합 / 상주 비용 몫")
    for k, b in sorted(by_label.items(), key=lambda kv: -kv[1][3])[:30]:
        emit(f"    {k[:52]:52s} {b[0]:5d} {fmt(b[2]):>8s} {b[3] / total * 100:5.1f}%")

    emit("\n[8] 같은 세션에서 똑같은 호출을 다시 한 경우 (Read·Grep·Glob·Bash·PowerShell)")
    dup_tok = dup_n = 0.0
    dups = collections.defaultdict(lambda: [0, 0.0])
    for s in sessions:
        seen = set()
        for r in s.results:
            if r["tool"] not in ("Read", "Grep", "Glob", "Bash", "PowerShell"):
                continue
            if r["key"] in seen:
                dup_n += 1
                dup_tok += est_tokens(r)
                dups[r["label"]][0] += 1
                dups[r["label"]][1] += est_tokens(r)
            seen.add(r["key"])
    emit(f"    반복 {int(dup_n)}번, 추정 {fmt(dup_tok)} 토큰 (compact 뒤 다시 읽기, 수정 뒤 확인이 섞여 있음)")
    for k, b in sorted(dups.items(), key=lambda kv: -kv[1][1])[:12]:
        emit(f"    {k[:52]:52s} {b[0]:4d}번 {fmt(b[1]):>8s}")

    emit("\n[9] 캐시 재작성 (쓰기 2만 이상이고 읽기보다 큼). 직전 호출과의 간격별")
    buckets = collections.defaultdict(lambda: [0, 0.0])
    for s in sessions:
        prev = None
        for i, c in enumerate(s.calls):
            if c["cw"] >= 20000 and c["cw"] > c["cr"]:
                if i == 0:
                    k = "세션 첫 호출"
                elif c["after_boundary"]:
                    k = "compact 직후"
                elif prev and c["ts"]:
                    gap = (c["ts"] - prev).total_seconds() / 60
                    k = "간격 5분 미만" if gap < 5 else "간격 5–60분" if gap < 60 else "간격 60분 이상"
                else:
                    k = "간격 모름"
                buckets[k][0] += 1
                buckets[k][1] += c["cw"] * W["cw"]
            prev = c["ts"] or prev
    for k, b in sorted(buckets.items(), key=lambda kv: -kv[1][1]):
        emit(f"    {k:14s} {b[0]:4d}번 가중 몫 {b[1] / total * 100:5.1f}%")
    gaps = collections.Counter()
    for s in sessions:
        prev = None
        for c in s.calls:
            if prev and c["ts"]:
                gap = (c["ts"] - prev).total_seconds() / 60
                if gap >= 5:
                    gaps["5–60분" if gap < 60 else "60분 이상"] += 1
            prev = c["ts"] or prev
    emit(f"    5분 이상 멈춘 뒤 이어진 호출 : {dict(gaps)}")

    emit("\n[10] 기록 파일에 쓴 글자 (Write·Edit 합) : handoff / 날짜 로그 / 스레드 기록 / 규칙 메모리 / MEMORY.md")
    wr = collections.Counter()
    for s in sessions:
        for target, n in s.writes.items():
            name = Path(target).name
            if "handoff" in name:
                wr["handoff"] += n
            elif name.startswith("ai-x-log"):
                wr["날짜 로그"] += n
            elif name.startswith(("ai-x-thread", "thread-")):
                wr["스레드 기록"] += n
            elif name == "MEMORY.md":
                wr["MEMORY.md"] += n
            elif "memory" in target.lower() and name.endswith(".md"):
                wr["규칙 메모리"] += n
    emit("    " + ", ".join(f"{k} {fmt(v)}" for k, v in wr.most_common()))

    emit("\n[11] 파일 크기")
    lines = HANDOFF.read_text(encoding="utf-8", errors="replace").split("\n")
    tree_lines = tree_bytes = 0
    i = 0
    trees = []
    while i < len(lines):
        if lines[i].startswith("### 이 PC("):
            j = i + 1
            while j < len(lines) and not lines[j].startswith(("## ", "### ")):
                j += 1
            trees.append((i + 1, j - i))
            tree_lines += j - i
            tree_bytes += sum(len(x.encode("utf-8")) + 1 for x in lines[i:j])
            i = j
        else:
            i += 1
    hb = HANDOFF.stat().st_size
    emit(f"    handoff {len(lines)}줄 {fmt(hb)}B, 구조도 {len(trees)}벌 {tree_lines}줄({tree_lines / len(lines) * 100:.0f}%) {fmt(tree_bytes)}B({tree_bytes / hb * 100:.0f}%) : {trees}")
    cats = collections.Counter()
    for p in MEMORY.glob("*.md"):
        n = p.stat().st_size
        cats["MEMORY.md" if p.name == "MEMORY.md" else "날짜 로그" if p.name.startswith("ai-x-log") else "스레드 기록" if p.name.startswith(("ai-x-thread", "thread-")) else "규칙·프로젝트"] += n
    emit("    메모리 : " + ", ".join(f"{k} {fmt(v)}B" for k, v in cats.most_common()))
    desc = collections.Counter()
    for base, tag in ((CLAUDE / "skills", "스킬"), (CLAUDE / "plugins" / "synced", "플러그인")):
        for p in base.rglob("SKILL.md"):
            m = re.search(r"^description:\s*(.*)$", p.read_text(encoding="utf-8", errors="replace"), re.M)
            desc[tag + " 개수"] += 1
            desc[tag + " 설명 글자"] += len(m.group(1)) if m else 0
    emit("    매번 올라가는 스킬 설명 : " + ", ".join(f"{k} {v}" for k, v in desc.items()))

    text = "\n".join(out)
    (Path(__file__).resolve().parent / "_work" / "token_audit_report.txt").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
