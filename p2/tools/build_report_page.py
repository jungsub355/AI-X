"""보고서 md를 그림 내장 HTML 한 장으로 변환하고, 변환 전후 숫자 순서를 대조한다.

용도 : 로컬에서 만든 보고서를 클라우드 세션(휴대폰)에서 보겠다고 요청했을 때 Artifact로 게시할 HTML을 만든다(그 요청 없이는 쓰지 않음).
사용 : <p2 파이썬> build_report_page.py <보고서 md> <출력 html> [페이지 제목]
출력 html은 scratchpad에 두고 리포에 넣지 않는다. `<!-- pagebreak -->`는 뺀다.
(2026-11-05 세션 e3de9f54에서 만들고 2026-11-10 세션 72509302에서 제목 인수·pagebreak 제거를 더해 옮김)
"""
import base64
import html
import re
import sys
from pathlib import Path

md_path = Path(sys.argv[1])
out_path = Path(sys.argv[2])
page_title = sys.argv[3] if len(sys.argv) > 3 else md_path.stem
source = md_path.read_text(encoding="utf-8")
# PDF용 쪽 나눔 표시(<!-- pagebreak -->)는 페이지에 넣지 않는다
source = re.sub(r"(?m)^<!--.*?-->\s*$\n?", "", source)
lines = source.splitlines()


def inline(text):
    escaped = html.escape(text, quote=False)
    with_code = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", with_code)


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def render_table(block):
    head = cells(block[0])
    aligns = ["num" if c.replace(" ", "").endswith(":") else "" for c in cells(block[1])]
    wide = len(head) >= 7
    cls = "wide" if wide else ""
    rows = ["<thead><tr>" + "".join(
        f'<th scope="col" class="{a}">{inline(h)}</th>' for h, a in zip(head, aligns)
    ) + "</tr></thead><tbody>"]
    for row in block[2:]:
        values = cells(row)
        rows.append("<tr>" + "".join(
            f'<td class="{a}">{inline(v)}</td>' for v, a in zip(values, aligns)
        ) + "</tr>")
    rows.append("</tbody>")
    return f'<div class="scroll" tabindex="0"><table class="{cls}">' + "".join(rows) + "</table></div>"


def render_figure(line):
    m = re.match(r"!\[(.*)\]\((.+)\)$", line)
    alt, rel = m.group(1), m.group(2)
    data = base64.b64encode((md_path.parent / rel).read_bytes()).decode("ascii")
    return (
        f'<figure><img src="data:image/png;base64,{data}" alt="{html.escape(alt)}" loading="lazy">'
        f"<figcaption>{inline(alt)}</figcaption></figure>"
    )


def render(block_lines):
    out, i = [], 0
    while i < len(block_lines):
        line = block_lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("### "):
            out.append(f"<h3>{inline(line[4:])}</h3>")
            i += 1
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
            i += 1
        elif line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
            i += 1
        elif line.startswith(">"):
            j = i
            while j < len(block_lines) and block_lines[j].startswith(">"):
                j += 1
            inner = [re.sub(r"^> ?", "", x) for x in block_lines[i:j]]
            out.append(f'<aside class="summary">{render(inner)}</aside>')
            i = j
        elif line.startswith("|"):
            j = i
            while j < len(block_lines) and block_lines[j].startswith("|"):
                j += 1
            out.append(render_table(block_lines[i:j]))
            i = j
        elif line.startswith("- "):
            j = i
            while j < len(block_lines) and block_lines[j].startswith("- "):
                j += 1
            out.append("<ul>" + "".join(f"<li>{inline(x[2:])}</li>" for x in block_lines[i:j]) + "</ul>")
            i = j
        elif re.match(r"\d+\. ", line):
            j = i
            while j < len(block_lines) and re.match(r"\d+\. ", block_lines[j]):
                j += 1
            out.append("<ol>" + "".join(
                f"<li>{inline(re.sub(r'^[0-9]+[.] ', '', x))}</li>" for x in block_lines[i:j]
            ) + "</ol>")
            i = j
        elif line.startswith("!["):
            out.append(render_figure(line))
            i += 1
        else:
            out.append(f"<p>{inline(line)}</p>")
            i += 1
    return "\n".join(out)


STYLE = """
<title>__TITLE__</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;700&display=swap">
<style>
/* 레이아웃 : 읽기용 한 단, 넓은 표만 자체 가로 스크롤. 색은 보고서 그림의 파랑(점선 개선 후)·주황(경사도)에서 가져옴 */
:root {
  --bg: #f6f8fb; --surface: #e8eef6; --fg: #17212e; --muted: #526072;
  --line: #cbd5e2; --accent: #1f5f9e; --drop: #b4530f; --sticky: #f6f8fb;
  --font: "IBM Plex Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", sans-serif;
  --mono: ui-monospace, "Cascadia Code", Consolas, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #121922; --surface: #1c2733; --fg: #e6ecf3; --muted: #9dabbb;
  --line: #33414f; --accent: #7db6ea; --drop: #f0a264; --sticky: #121922; color-scheme: dark;
} }
:root[data-theme="dark"] {
  --bg: #121922; --surface: #1c2733; --fg: #e6ecf3; --muted: #9dabbb;
  --line: #33414f; --accent: #7db6ea; --drop: #f0a264; --sticky: #121922; color-scheme: dark;
}
body { background: var(--bg); color: var(--fg); font-family: var(--font); font-size: 16px; line-height: 1.7; word-break: keep-all; }
main { max-width: 860px; margin: 0 auto; padding-block: 28px 64px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
main > * { margin-block: 0 16px; }
h1 { font-size: clamp(1.5rem, 5vw, 2.1rem); line-height: 1.3; font-weight: 700; text-wrap: balance; color: var(--accent); }
h2 { font-size: 1.3rem; line-height: 1.35; font-weight: 700; margin-top: 40px; padding-bottom: 6px; border-bottom: 1px solid var(--line); text-wrap: balance; }
h3 { font-size: 1.08rem; font-weight: 700; margin-top: 28px; color: var(--drop); }
p, li { overflow-wrap: anywhere; }
ul, ol { padding-left: 1.3em; display: grid; gap: 6px; }
code { font-family: var(--mono); font-size: .86em; background: var(--surface); padding: .1em .35em; border-radius: 3px; overflow-wrap: anywhere; }
.summary { background: var(--surface); padding: 18px 18px 8px; border-radius: 8px; }
.summary > * { margin: 0 0 12px; }
.summary code { background: var(--bg); }
.scroll { overflow-x: auto; -webkit-overflow-scrolling: touch; border: 1px solid var(--line); border-radius: 6px; }
.scroll:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
table { border-collapse: collapse; width: 100%; font-size: .88rem; line-height: 1.45; }
th, td { padding: 8px 10px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--line); }
tbody tr:last-child td { border-bottom: 0; }
th { font-weight: 700; white-space: nowrap; color: var(--muted); }
.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
table.wide td:not(.num) { min-width: 6.5em; }
table.wide th:first-child, table.wide td:first-child { position: sticky; left: 0; background: var(--sticky); min-width: 0; }
figure { margin-inline: 0; }
figure img { display: block; width: 100%; height: auto; background: #fff; border-radius: 6px; border: 1px solid var(--line); }
figcaption { font-size: .85rem; color: var(--muted); margin-top: 8px; }
.origin { font-size: .8rem; color: var(--muted); margin-top: 40px; border-top: 1px solid var(--line); padding-top: 12px; overflow-wrap: anywhere; }
</style>
"""

body = render(lines)
origin = f'<p class="origin">원본 : {html.escape(md_path.name)} · 표는 옆으로 밀어서 볼 수 있습니다.</p>'
page = STYLE.replace("__TITLE__", html.escape(page_title)) + "<main>\n" + body + "\n" + origin + "\n</main>\n"
out_path.write_text(page, encoding="utf-8")

# 변환 전후 숫자 순서 대조
md_no_img = re.sub(r"!\[(.*)\]\(.+\)", r"\1", source)
html_text = re.sub(r"<style.*?</style>", "", body, flags=re.S)
html_text = re.sub(r'src="data:[^"]+"', "", html_text)
html_text = re.sub(r'alt="[^"]*"', "", html_text)
html_text = html.unescape(re.sub(r"<[^>]+>", " ", html_text))
num = re.compile(r"\d[\d,.]*")
a, b = num.findall(md_no_img), num.findall(html_text)
# 표 구분선과 목록 번호는 HTML에서 사라지므로 번호 목록만 md에서 제외해 비교
md_cmp = re.sub(r"(?m)^\d+\. ", "", md_no_img)
a = num.findall(md_cmp)
print("md 숫자", len(a), "/ html 숫자", len(b), "/ 일치", a == b)
print("표", body.count("<table"), "/ 그림", body.count("<figure"), "/ 표 행", body.count("<tr>"))
print("남은 마크다운 기호 **:", html_text.count("**"), "/ 크기", f"{out_path.stat().st_size:,}", "bytes")
