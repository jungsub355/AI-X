"""보고서 md → HTML → PDF (Edge headless 인쇄). 표준 라이브러리만 쓴다.

사용 : python md_to_pdf.py <입력 md> <출력 폴더> [--theme report] [--keep-work <폴더>]
출력 폴더에는 PDF만 생긴다(2026-11-16 OMEN). 중간 html과 Edge 임시 프로필은 시스템 임시 폴더에 만들고 끝나면 지운다.
--keep-work <폴더>를 주면 중간 파일을 그 폴더에 남긴다(모양 확인용, 리포 밖이나 tools/_work 아래를 쓴다).
이 보고서에 쓰인 문법(제목, 문단, 중첩 목록, 표, 인용 상자, 굵게, 형광 `==글자==`, 인라인 코드, 링크, 한 줄짜리 그림 `![캡션](경로)`, 작은 글씨 `<sub>`, 줄바꿈 `<br>`)만 처리한다.
그림 경로는 md 파일 위치 기준 상대 경로다(2026-10-29 gram에서 그림과 PDF 생성 대기를 더함).
--theme report (2026-11-10 OMEN) : 표지 띠, 번호 강조 제목, 남색 머리 표, 쪽 번호, 인용 상자 종류(**한눈에 / **핵심 / **결론·**공통 결론 / **주의)를 쓴다.
옵션이 없으면 예전 모양 그대로 만든다(이전 보고서를 같은 모양으로 다시 만들 수 있게).
"""
import html
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
MD_DIR = Path('.')       # 그림 경로의 기준(main에서 입력 md의 폴더로 바꾼다)
IMG_RE = re.compile(r'^!\[(.*)\]\((.+)\)\s*$')

EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

CSS = """
@page { size: A4; margin: 15mm 14mm 16mm 14mm; }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Malgun Gothic', sans-serif; font-size: 9.4pt; line-height: 1.6; color: #1f2329; margin: 0; }
h1 { font-size: 20pt; margin: 0 0 4px; letter-spacing: -0.5px; }
.subtitle { font-size: 11.5pt; font-weight: 700; color: #374151; margin: 0 0 6px; }
.meta { color: #6b7280; font-size: 8.4pt; margin: 0 0 14px; padding-bottom: 9px; border-bottom: 3px solid #c2410c; }
h2 { font-size: 14pt; border-bottom: 2px solid #1f2329; padding-bottom: 4px; margin: 24px 0 10px; break-after: avoid; }
h3 { font-size: 11pt; color: #c2410c; margin: 16px 0 6px; break-after: avoid; }
p { margin: 6px 0; }
ul, ol { margin: 4px 0 8px; padding-left: 22px; }
li { margin: 2px 0; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 10px; font-size: 8.5pt; line-height: 1.5; }
th, td { border: 1px solid #d5d9e0; padding: 5px 7px; vertical-align: top; word-break: keep-all; overflow-wrap: anywhere; }
th { background: #f1f3f6; text-align: left; }
td.r, th.r { text-align: right; }
td.r { white-space: nowrap; }
tr { break-inside: avoid; }
code { font-family: Consolas, 'Malgun Gothic', monospace; background: #f1f3f6; padding: 0 3px; border-radius: 3px; font-size: 0.9em; color: #374151; }
blockquote { margin: 10px 0 12px; padding: 8px 14px; break-inside: avoid; }
blockquote.summary { background: #f3f5f8; border-left: 5px solid #1f2329; }
blockquote.warn { background: #fff7ed; border-left: 5px solid #f59e0b; }
blockquote.note { background: #f3f5f8; border-left: 5px solid #9ca3af; }
blockquote p:first-child { margin-top: 0; }
.badge { display: inline-block; font-size: 7.6pt; font-weight: 700; color: #374151; background: #e5e8ee;
         border-radius: 10px; padding: 1px 9px; margin-left: 8px; vertical-align: 2px; }
ol.toc { columns: 2; column-gap: 28px; }
.source { font-size: 8pt; color: #6b7280; margin-top: 10px; }
.pb { break-after: page; height: 0; }
figure { margin: 8px 0 12px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 225mm; }
figcaption { font-size: 8pt; color: #6b7280; margin-top: 3px; }
.sub { font-size: 8pt; color: #6b7280; }
"""

THEME = None             # main에서 --theme 값을 넣는다

# 보고서용 템플릿 : 남색 표지 띠, 왼쪽 막대 제목, 남색 머리 표와 줄무늬 행, 종류별 인용 상자, 쪽 번호
REPORT_CSS = """
@page { size: A4; margin: 15mm 15mm 17mm 15mm;
  @bottom-center { content: counter(page) " / " counter(pages); font-family: 'Malgun Gothic', sans-serif; font-size: 7.6pt; color: #8a94a6; } }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; box-sizing: border-box; }
body { font-family: 'Malgun Gothic', sans-serif; font-size: 9.5pt; line-height: 1.68; color: #1b2430; margin: 0; word-break: keep-all; }
header.cover { background: #16324f; color: #fff; padding: 18px 22px 15px; border-radius: 6px; margin: 0 0 16px; }
header.cover h1 { font-size: 21pt; line-height: 1.3; margin: 0 0 6px; color: #fff; letter-spacing: -0.4px; }
header.cover .subtitle { font-size: 11pt; font-weight: 700; color: #cfe0f5; margin: 0 0 10px; }
header.cover .meta { font-size: 8.3pt; color: #a9bfd8; margin: 0; padding: 0; border: 0; }
h2 { font-size: 14.5pt; color: #16324f; margin: 22px 0 10px; padding: 6px 12px; border-left: 6px solid #2a78d6;
     background: #eaf2fc; border-radius: 0 4px 4px 0; break-after: avoid; }
h2 .num { color: #2a78d6; margin-right: 9px; }
h3 { font-size: 11pt; line-height: 1.45; color: #16324f; margin: 16px 0 7px; padding-bottom: 4px; border-bottom: 1.5px solid #dfe4ec; break-after: avoid; }
h3 .num { color: #d9541e; margin-right: 7px; }
p { margin: 6px 0; }
strong { color: #0f2a45; }
mark { background: #ffe58a; color: inherit; padding: 0 2px; border-radius: 2px; }
ul, ol { margin: 4px 0 8px; padding-left: 20px; }
li { margin: 3px 0; }
li::marker { color: #2a78d6; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 8.6pt; line-height: 1.5; }
thead th { background: #16324f; color: #fff; font-weight: 700; text-align: left; padding: 6px 8px; border: 0; }
td { padding: 5px 8px; border-bottom: 1px solid #dfe4ec; vertical-align: top; overflow-wrap: anywhere; }
tbody tr:nth-child(even) td { background: #f6f8fb; }
td:first-child { font-weight: 700; color: #16324f; }
td.r, th.r { text-align: right; }
td.r { white-space: nowrap; font-variant-numeric: tabular-nums; }
tr { break-inside: avoid; }
code { font-family: Consolas, 'Malgun Gothic', monospace; background: #eef1f5; padding: 0 3px; border-radius: 3px; font-size: 0.88em; color: #374151; }
blockquote { margin: 10px 0 12px; padding: 9px 14px; border-radius: 0 5px 5px 0; break-inside: avoid; }
blockquote p:first-child { margin-top: 0; }
blockquote p:last-child, blockquote ul:last-child { margin-bottom: 0; }
blockquote.summary { background: #eef4fb; border-left: 6px solid #16324f; }
blockquote.key { background: #fdf0e9; border-left: 6px solid #d9541e; }
blockquote.concl { background: #ecf6f0; border-left: 6px solid #1b8a5a; }
blockquote.warn { background: #fff7ed; border-left: 6px solid #f59e0b; }
blockquote.note { background: #f3f5f8; border-left: 6px solid #9aa5b4; }
.source { font-size: 7.8pt; color: #7a8699; margin-top: 6px; }
.pb { break-after: page; height: 0; }
figure { margin: 10px 0 14px; padding: 8px 8px 6px; border: 1px solid #dfe4ec; border-radius: 6px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 210mm; }
figcaption { font-size: 7.9pt; color: #5b6576; margin-top: 5px; text-align: left; line-height: 1.5; }
.sub { font-size: 7.9pt; color: #5b6576; line-height: 1.5; }
"""


def inline(text):
    codes = []

    def keep(m):
        codes.append(f'<code>{html.escape(m.group(1), quote=False)}</code>')
        return f'\x00{len(codes) - 1}\x00'

    s = re.sub(r'`([^`]*)`', keep, text)
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'==(.+?)==', r'<mark>\1</mark>', s)          # 형광 표시(예전 보고서에는 쓰이지 않음)
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)          # 링크는 글자만 남긴다(목차 앵커)
    # 작은 글씨 <sub>…</sub>와 줄바꿈 <br>만 태그로 살린다(2026-12-15 OMEN, 그 전에는 글자 그대로 찍혔다)
    s = s.replace('&lt;sub&gt;', '<span class="sub">').replace('&lt;/sub&gt;', '</span>')
    s = re.sub(r'&lt;br\s*/?&gt;', '<br>', s)
    return re.sub('\x00(\\d+)\x00', lambda m: codes[int(m.group(1))], s)


LIST_RE = re.compile(r'^(\s*)([-*]|\d+\.)\s+(.*)$')


def render_list(items, cls=''):
    out, stack = [], []
    for indent, ordered, text in items:
        tag = 'ol' if ordered else 'ul'
        while stack and indent < stack[-1][0]:
            out.append(f'</li></{stack.pop()[1]}>')
        if stack and indent == stack[-1][0]:
            out.append('</li>')
        else:
            attr = f' class="{cls}"' if cls and not stack else ''
            out.append(f'<{tag}{attr}>')
            stack.append((indent, tag))
        out.append(f'<li>{inline(text)}')
    while stack:
        out.append(f'</li></{stack.pop()[1]}>')
    return ''.join(out)


def render_table(rows):
    split = lambda r: [c.strip() for c in r.strip().strip('|').split('|')]
    head, align, body = split(rows[0]), split(rows[1]), [split(r) for r in rows[2:]]
    right = [a.endswith(':') and not a.startswith(':') for a in align]
    cell = lambda tag, c, i: f'<{tag}{" class=r" if right[i] else ""}>{inline(c)}</{tag}>'
    out = ['<table><thead><tr>', *[cell('th', c, i) for i, c in enumerate(head)], '</tr></thead><tbody>']
    for r in body:
        out += ['<tr>', *[cell('td', c, i) for i, c in enumerate(r)], '</tr>']
    return ''.join(out + ['</tbody></table>'])


def convert(lines, top=True):
    out, i, para = [], 0, []
    in_header = top          # 제목 아래 첫 인용 상자 전까지 : 부제와 메타 줄
    toc_next = False

    def flush():
        nonlocal para
        if not para:
            return
        text = ' '.join(para)
        para = []
        if re.fullmatch(r'`[^`]+`', text) and out and out[-1].startswith('<h3'):
            out[-1] = out[-1].replace('</h3>', f'<span class="badge">{html.escape(text[1:-1])}</span></h3>')
        elif in_header and re.fullmatch(r'\*\*.+\*\*', text):
            out.append(f'<p class="subtitle">{inline(text[2:-2])}</p>')
        elif text.startswith('**출처**'):
            out.append(f'<p class="source">{inline(text)}</p>')
        else:
            out.append(f'<p>{inline(text)}</p>')

    while i < len(lines):
        line = lines[i]
        if not line.strip():
            flush(); i += 1; continue
        if line.strip() == '---':
            flush(); i += 1; continue
        if line.strip() == '<!-- pagebreak -->':
            flush(); out.append('<div class="pb"></div>'); i += 1; continue
        im = IMG_RE.match(line.strip())
        if im:
            flush()
            src = (MD_DIR / im.group(2)).resolve()
            if not src.exists():
                sys.exit(f'그림 파일이 없다 : {src}')
            out.append(f'<figure><img src="{src.as_uri()}" alt="{html.escape(im.group(1))}">'
                       f'<figcaption>{inline(im.group(1))}</figcaption></figure>')
            i += 1; continue
        m = re.match(r'^(#{1,3})\s+(.*)$', line)
        if m:
            flush()
            level, text = len(m.group(1)), m.group(2)
            toc_next = text == '목차'
            text = re.sub(r'\s*\((메인|선택)\)$', r' <span class="badge">\1</span>', inline(text))
            out.append(f'<h{level}>{text}</h{level}>')
            i += 1; continue
        if line.startswith('>'):
            flush()
            block = []
            while i < len(lines) and lines[i].startswith('>'):
                block.append(re.sub(r'^>\s?', '', lines[i])); i += 1
            first = next((b for b in block if b.strip()), '')
            cls = 'summary' if first.startswith('**한눈에') else 'warn' if first.startswith('**주의') else 'note'
            if THEME == 'report' and cls == 'note':
                cls = 'key' if first.startswith('**핵심') else 'concl' if first.startswith(('**결론', '**공통 결론')) else 'note'
            out.append(f'<blockquote class="{cls}">{convert(block, top=False)}</blockquote>')
            in_header = False
            continue
        if line.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|$', lines[i + 1].strip()):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i]); i += 1
            out.append(render_table(rows))
            continue
        if LIST_RE.match(line):
            flush()
            items = []
            while i < len(lines) and lines[i].strip():
                lm = LIST_RE.match(lines[i])
                if lm:
                    items.append((len(lm.group(1)), lm.group(2)[0].isdigit(), lm.group(3)))
                elif lines[i].startswith(' ') and items:      # 목록 항목이 다음 줄로 이어지는 경우
                    indent, ordered, text = items[-1]
                    items[-1] = (indent, ordered, text + ' ' + lines[i].strip())
                else:
                    break
                i += 1
            if in_header:
                keep = [t for _, _, t in items if not t.startswith(('같은 내용의 PDF', '이 문서의 경로'))]
                out.append(f'<p class="meta">{" · ".join(inline(t) for t in keep)}</p>')
            else:
                out.append(render_list(items, 'toc' if toc_next else ''))
            toc_next = False
            continue
        para.append(line.strip()); i += 1
    flush()
    return '\n'.join(out)


def main():
    global MD_DIR, THEME
    args = sys.argv[1:]
    if '--theme' in args:
        k = args.index('--theme')
        THEME = args[k + 1]
        del args[k:k + 2]
    keep_work = None
    if '--keep-work' in args:
        k = args.index('--keep-work')
        keep_work = Path(args[k + 1]).resolve()
        del args[k:k + 2]
    md, out_dir = Path(args[0]).resolve(), Path(args[1]).resolve()   # 상대 경로도 받는다(as_uri는 절대 경로만)
    MD_DIR = md.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    if keep_work:
        keep_work.mkdir(parents=True, exist_ok=True)
    work = keep_work or Path(tempfile.mkdtemp(prefix='md_to_pdf_'))   # 중간 html과 Edge 프로필 자리
    try:
        render(md, out_dir, work)
    finally:
        if keep_work is None:
            remove_tree(work)


def remove_tree(path):
    # Edge가 끝난 직후에는 프로필 파일을 잠시 잡고 있을 수 있어 몇 번 다시 시도한다.
    for _ in range(20):
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            return
        time.sleep(0.5)
    print('임시 폴더를 다 지우지 못했다(지워도 된다) :', path, file=sys.stderr)


def render(md, out_dir, work):
    lines = md.read_text(encoding='utf-8').splitlines()
    title = lines[0].lstrip('# ').strip()
    body, css = convert(lines), CSS
    if THEME == 'report':
        css = REPORT_CSS
        body = re.sub(r'(<h1>.*?</h1>\s*(?:<p class="subtitle">.*?</p>\s*)?<p class="meta">.*?</p>)',
                      r'<header class="cover">\1</header>', body, count=1, flags=re.S)
        body = re.sub(r'<h2>(\d+)\.\s*', r'<h2><span class="num">\1</span>', body)
        body = re.sub(r'<h3>(\d+\.\d+)\s+', r'<h3><span class="num">\1</span>', body)
    page = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{css}</style></head><body>{body}</body></html>')
    html_path, pdf_path = work / f'{md.stem}.html', out_dir / f'{md.stem}.pdf'
    html_path.write_text(page, encoding='utf-8')
    print('HTML :', html_path)
    pdf_path.unlink(missing_ok=True)          # 이전에 만든 PDF가 있으면 아래 대기 확인을 바로 통과하므로 지운다(출력 폴더 안의 사본)

    # 사용자의 Edge 프로필과 섞이지 않도록 임시 프로필 폴더를 따로 쓴다(출력 폴더가 아니라 중간 폴더 안).
    subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', '--no-pdf-header-footer',
                    f'--user-data-dir={work / "edge_profile"}', f'--print-to-pdf={pdf_path}',
                    html_path.as_uri()], check=True, timeout=180)
    for _ in range(120):          # Edge가 끝난 뒤에 PDF를 쓰는 PC가 있다(gram) : 최대 60초 기다린다
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            break
        time.sleep(0.5)
    else:
        sys.exit(f'PDF가 만들어지지 않았다 : {pdf_path}')
    print('PDF  :', pdf_path, f'({pdf_path.stat().st_size / 1024:.0f}KB)')


if __name__ == '__main__':
    main()
