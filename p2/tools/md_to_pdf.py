"""보고서 md → HTML → PDF (Edge headless 인쇄). 표준 라이브러리만 쓴다.

사용 : python md_to_pdf.py <입력 md> <출력 폴더>
이 보고서에 쓰인 문법(제목, 문단, 중첩 목록, 표, 인용 상자, 굵게, 인라인 코드, 링크, 한 줄짜리 그림 `![캡션](경로)`)만 처리한다.
그림 경로는 md 파일 위치 기준 상대 경로다(2026-10-29 gram에서 그림과 PDF 생성 대기를 더함).
"""
import html
import re
import subprocess
import sys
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
"""


def inline(text):
    codes = []

    def keep(m):
        codes.append(f'<code>{html.escape(m.group(1), quote=False)}</code>')
        return f'\x00{len(codes) - 1}\x00'

    s = re.sub(r'`([^`]*)`', keep, text)
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)          # 링크는 글자만 남긴다(목차 앵커)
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
    global MD_DIR
    md, out_dir = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()   # 상대 경로도 받는다(as_uri는 절대 경로만)
    MD_DIR = md.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = md.read_text(encoding='utf-8').splitlines()
    title = lines[0].lstrip('# ').strip()
    page = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{CSS}</style></head><body>{convert(lines)}</body></html>')
    html_path, pdf_path = out_dir / f'{md.stem}.html', out_dir / f'{md.stem}.pdf'
    html_path.write_text(page, encoding='utf-8')
    print('HTML :', html_path)
    pdf_path.unlink(missing_ok=True)          # 이전에 만든 PDF가 있으면 아래 대기 확인을 바로 통과하므로 지운다(출력 폴더 안의 사본)

    # 사용자의 Edge 프로필과 섞이지 않도록 임시 프로필 폴더를 따로 쓴다.
    subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', '--no-pdf-header-footer',
                    f'--user-data-dir={out_dir / "edge_profile"}', f'--print-to-pdf={pdf_path}',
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
