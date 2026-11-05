"""군집 27·28 노선 설계 발표 자료를 만든다. 수치는 저장된 결과에서 읽고, 그림은 발표용으로 제목과 표 번호를 빼고 다시 뽑는다.

사용 (p2 가상환경) : build_deck.py
입력 : p2/tools/_work/cluster27_route.pkl, cluster27_stops.pkl, cluster28_*.pkl, cluster2728_*.pkl (각 스크립트의 --save)
출력 : reports/ppt/ 의 pptx와 그림 폴더. 렌더링 확인은 render_deck.ps1
python-pptx는 프로젝트 의존성에 없다. p2/tools/_work/pylib에 둔다. 없으면 :
  uv pip install --python p2/.venv/Scripts/python.exe --target p2/tools/_work/pylib python-pptx
"""
import pickle
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
P2 = TOOLS.parents[2]
sys.path.insert(0, str(P2 / "tools" / "_work" / "pylib"))
sys.path.insert(0, str(TOOLS))
sys.stdout.reconfigure(encoding="utf-8")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from lxml import etree  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

import cluster27_figs as figs  # noqa: E402

REP = TOOLS.parents[1] / "reports"
WORK = P2 / "tools" / "_work"
NAME = "p2_군집27_28_노선설계_발표_v2_2026-11-05"
IMG = REP / "ppt" / f"{NAME}_images"
IMG.mkdir(parents=True, exist_ok=True)
load = lambda n: pickle.load(open(WORK / n, "rb"))
R27, S27 = load("cluster27_route.pkl"), load("cluster27_stops.pkl")
R28, S28 = load("cluster28_route.pkl"), load("cluster28_stops.pkl")
RL, SL = load("cluster2728_route.pkl"), load("cluster2728_stops.pkl")


def to_500(res, st):
    """점수, 효과, 수요, 유지율을 간격 500 m 재구성(삭제 후보 포함) 값으로 바꾼다. 슬라이드의 정류장 수, 보행 시간과 같은 기준이다."""
    w = np.random.default_rng(42).dirichlet([1, 1, 1], 10000)
    for key, table_key, rate_key in (("본 순위", "ok", "by_hub"), ("회차 가정", "turn_ok", "turn_rate")):
        if key not in st:
            continue
        wide_scored = st[key]["wide_scored"].set_index("번호")
        t = res[table_key].copy()
        for col, src in (("S", "S 전"), ("E", "E 전"), ("수요", "수요 전")):
            t[col] = t["번호"].map(wide_scored[src])
        t = t.sort_values("S", ascending=False)
        t["유지율"] = np.bincount((w @ np.c_[t["E"], t["C"], 1 - t["K"]].T).argmax(axis=1), minlength=len(t)) / len(w)
        rate = t.groupby("허브키")["유지율"].sum().sort_values(ascending=False)
        names = t.drop_duplicates("허브키").set_index("허브키")["허브이름"]
        res[table_key], res[rate_key] = t, rate.set_axis(names[rate.index].to_numpy())


for _res, _st in ((R27, S27), (R28, S28), (RL, SL)):
    to_500(_res, _st)

GREEN, MID, TINT, ORANGE, INK, MUTED, WHITE = "1F4D3A", "3E7C62", "E8F1EC", "EB6834", "1C1C1C", "5A5F5C", "FFFFFF"
FONT = "Malgun Gothic"


# ---------- 그림 ----------
def clean(fig, name, size=None, titles=False, cols=None, legend_size=11, adjust=None):
    """슬라이드 자리에 맞춰 크기를 정하고, 보고서용 제목과 표 번호를 지워 저장한다. titles=True면 패널 제목은 남긴다."""
    if fig._suptitle is not None:
        fig._suptitle.set_visible(False)
    if size:
        fig.set_size_inches(*size)
    for ax in fig.axes:
        if not titles:
            ax.set_title("", loc="left")
        for t in ax.texts:
            if t.get_text().strip().isdigit():
                t.set_visible(False)
        if cols and ax.get_legend() is not None:
            handles, labels = ax.get_legend_handles_labels()
            ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(.5, 0), frameon=False, ncols=cols, fontsize=legend_size)
    if adjust:
        fig.subplots_adjust(**adjust)
    elif size:
        fig.tight_layout()
    path = IMG / name
    fig.savefig(path, dpi=190, bbox_inches="tight", pad_inches=.06)
    plt.close(fig)
    return path


def overview():
    fig, ax = plt.subplots(figsize=(7.2, 7.4))
    pts = np.vstack(list(RL["homes_of"].values()))
    hubs = RL["passed"].head(2)
    frame = figs._frame([pts, hubs[["x", "y"]].to_numpy()], 650)
    figs._base_map(ax, RL, frame)
    for no, marker, color in ((27, "o", figs.ORANGE), (28, "^", figs.BLUE)):
        h = RL["homes_of"][no]
        ax.scatter(*h.T, s=36, marker=marker, color=color, edgecolor="#fcfcfb", linewidth=.5, zorder=7, label=f"군집 {no} 취약 건물 {len(h)}개")
    for _, r in hubs.iterrows():
        ax.scatter(r["x"], r["y"], s=190, marker="*", color=figs.AQUA, edgecolor=figs.INK, linewidth=.7, zorder=8)
        ax.annotate(figs._short(r["이름"]), (r["x"], r["y"]), xytext=(11, 0), textcoords="offset points", va="center", fontsize=11, fontweight="bold", zorder=9, bbox=dict(facecolor="#fcfcfb", edgecolor="none", alpha=.85, pad=1))
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 0), frameon=False, ncols=2, fontsize=10.5)
    return clean(fig, "overview.png")


def wide(res, st, key, rank=0):
    table = res["ok"] if key == "본 순위" else res["turn_ok"]
    n = int(table.iloc[rank]["번호"])
    return table.iloc[rank], st[key]["wide_scored"].set_index("번호").loc[n], st[key]["wide"][n], (res["cands"] if key == "본 순위" else res["turn"])[n]


t27, w27, p27, c27 = wide(R27, S27, "본 순위")
tt, wt, pt, ct = wide(R27, S27, "회차 가정")
t28, w28, p28, c28 = wide(R28, S28, "본 순위")
okl = RL["ok"]
first_l = okl.iloc[0]
rank_l = int(np.flatnonzero((okl["허브이름"] != first_l["허브이름"]).to_numpy())[0])
tl1, wl1, pl1, cl1 = wide(RL, SL, "본 순위")
tl2, wl2, pl2, cl2 = wide(RL, SL, "본 순위", rank_l)

fig_overview = overview()
R27_TOP = dict(R27)
R27_TOP["passed"] = R27["passed"].head(10)
TALL = (4.7, 6.6)
fig_baseline = clean(figs.fig_baseline(R27), "baseline.png", size=(11.6, 3.7), titles=True)
fig_hubs = clean(figs.fig_hubs(R27_TOP), "hubs.png", size=(7.4, 5.5))
fig_stability = clean(figs.fig_stability(R27), "stability.png", size=(8.2, 3.3), titles=True)
strip = figs.fig_stop_strip(R27, S27, "회차 가정", plans="wide")
for ax in strip.axes:
    ax.set_ylabel("300 m 안 인구(명)", fontsize=9)
    ax.set_ylim(0, 6200)
fig_strip = clean(strip, "strip27.png", size=(12, 4.2), titles=True, adjust=dict(top=.93, bottom=.2, left=.07, right=.99, hspace=.34))
fig_r27 = clean(figs.fig_routes(R27), "route27.png", size=TALL, cols=1)
fig_r27t = clean(figs.fig_turn(R27), "route27_turn.png", size=TALL, cols=1)
fig_s27 = clean(figs.fig_stop_map(R27, S27, "본 순위", plans="wide"), "stops27.png", size=TALL, cols=2, legend_size=9.5)
fig_s27t = clean(figs.fig_stop_map(R27, S27, "회차 가정", plans="wide"), "stops27_turn.png", size=TALL, cols=2, legend_size=9.5)
fig_s28 = clean(figs.fig_stop_map(R28, S28, "본 순위", plans="wide"), "stops28.png", size=TALL, cols=2, legend_size=9.5)
fig_c28 = clean(figs.fig_coverage(R28, p28, ""), "coverage28.png", size=(4.9, 6.6), cols=1)
fig_loop = clean(figs.fig_loop(RL), "loop.png", size=(8.2, 6.8), cols=2)


# ---------- 슬라이드 도구 ----------
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK, TITLE_ONLY = prs.slide_layouts[6], prs.slide_layouts[5]
for layout in (TITLE_ONLY,):
    for ph in layout.placeholders:
        if ph.placeholder_format.idx == 0:
            ph.left, ph.top, ph.width, ph.height = Inches(.6), Inches(.38), Inches(12.1), Inches(.85)


def rgb(h):
    return RGBColor.from_string(h)


def style_run(run, size, color=INK, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    run.font.name = FONT
    r_pr = run._r.get_or_add_rPr()
    r_pr.set("lang", "ko-KR")
    r_pr.set("altLang", "en-US")
    for tag in ("ea", "cs"):
        el = r_pr.find(f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}")
        if el is None:
            el = etree.SubElement(r_pr, f"{{http://schemas.openxmlformats.org/drawingml/2006/main}}{tag}")
        el.set("typeface", FONT)


def fill_text(frame, paragraphs, size=15, color=INK, align=PP_ALIGN.LEFT, gap=6):
    """paragraphs : 문자열 또는 [(글자, {size, color, bold})...]의 목록."""
    frame.word_wrap = True
    for i, para in enumerate(paragraphs):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_after = Pt(gap)
        p._p.get_or_add_pPr().set("eaLnBrk", "0")
        p._p.get_or_add_pPr().set("latinLnBrk", "0")
        runs = [(para, {})] if isinstance(para, str) else para
        for text, opt in runs:
            r = p.add_run()
            r.text = text
            style_run(r, opt.get("size", size), opt.get("color", color), opt.get("bold", False))


def add_text(slide, x, y, w, h, paragraphs, size=15, color=INK, align=PP_ALIGN.LEFT, gap=6, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    fill_text(tf, paragraphs, size, color, align, gap)
    return box


def card(slide, x, y, w, h, fill=TINT):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = .05
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def picture(slide, path, x, y, w, h, align="center"):
    """비율을 지켜 영역 안에 맞춘다."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    return pic


def stat(slide, x, y, w, value, label, fill=TINT, value_size=25):
    h = 1.12
    card(slide, x, y, w, h, fill)
    add_text(slide, x + .15, y + .12, w - .3, .55, [[(value, {"size": value_size, "bold": True, "color": GREEN})]])
    add_text(slide, x + .15, y + .72, w - .3, .34, [[(label, {"size": 12, "color": MUTED})]])


page = {"n": 0}


def new_slide(title):
    s = prs.slides.add_slide(TITLE_ONLY)
    page["n"] += 1
    tf = s.shapes.title.text_frame
    tf.clear()
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p._p.get_or_add_pPr().set("latinLnBrk", "0")
    r = p.add_run()
    r.text = title
    style_run(r, 30, GREEN, True)
    add_text(s, 12.2, 7.05, .6, .28, [[(str(page["n"] + 1), {"size": 11, "color": MUTED})]], align=PP_ALIGN.RIGHT)
    return s


def dark(s):
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(GREEN)


def arrow(slide, x1, y1, x2, y2, color=MID):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd")
    tail.set("type", "triangle")


def node(slide, x, y, w, h, text, fill=WHITE, color=INK, size=13):
    s = card(slide, x, y, w, h, fill)
    s.adjustments[0] = .3
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Inches(.04)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    fill_text(tf, [[(text, {"size": size, "bold": True, "color": color})]], align=PP_ALIGN.CENTER, gap=0)


def caption(slide, x, y, w, head, body, h=.55):
    """그림 설명. 작은 글자로 그림 바로 위나 아래에 둔다."""
    add_text(slide, x, y, w, h, [[(head + " ", {"size": 11, "bold": True, "color": MID}), (body, {"size": 11, "color": MUTED})]], gap=0)


# ---------- 표지 ----------
s = prs.slides.add_slide(BLANK)
dark(s)
add_text(s, .7, 1.75, 6.4, 2.1, [[("고지대 취약 군집", {"size": 38, "bold": True, "color": WHITE})], [("마을버스 노선 설계", {"size": 38, "bold": True, "color": WHITE})]], gap=4)
add_text(s, .7, 3.85, 6.4, .9, [[("종로구 군집 27·28 (부암동)", {"size": 20, "color": "CFE3D8"})], [("데이터 기준 2022년 4월", {"size": 16, "color": "CFE3D8"})]])
card(s, 7.45, .55, 5.35, 6.4, WHITE)
picture(s, fig_overview, 7.55, .65, 5.15, 6.2)

# ---------- 선정 방식 ----------
s = new_slide("대상 : 부암동의 두 취약 군집")
for k, (name, rank, n, dist, sl) in enumerate((("군집 27", "개선 순위 1위", "9개", "706 m", "10.8도"), ("군집 28", "개선 순위 3위", "70개", "384 m", "14.5도"))):
    x = .6 + k * 3.45
    card(s, x, 1.45, 3.25, 2.95)
    add_text(s, x + .22, 1.62, 2.85, .8, [[(name, {"size": 22, "bold": True, "color": GREEN})], [(rank, {"size": 14, "color": MUTED})]], gap=2)
    add_text(s, x + .22, 2.55, 2.85, 1.75, [[("취약 건물 ", {"size": 14}), (n, {"size": 15, "bold": True})], [("가장 가까운 정류장까지 평균 ", {"size": 14}), (dist, {"size": 15, "bold": True})], [("평균 경사 ", {"size": 14}), (sl, {"size": 15, "bold": True})]], gap=7)
add_text(s, .6, 4.65, 6.7, 2.3, [
    [("취약 건물의 기준", {"size": 17, "bold": True, "color": GREEN})],
    "주거 건물 중에서 경사가 10도 이상이고, 가장 가까운 버스 정류장까지 직선 300 m가 넘는 건물입니다.",
    "이 건물들이 반경 200 m 안에 5채 이상 모인 곳을 군집으로 묶었습니다.",
    "건물 목록은 군집을 만든 조원의 파일을 그대로 썼습니다.",
], size=15, gap=7)
picture(s, fig_overview, 7.55, 1.3, 5.2, 5.6)

s = new_slide("노선을 고른 순서")
steps = [("1", "기준값", "2022년 실제 마을버스 247개 노선에서 길이와 정류장 간격을 잽니다"),
         ("2", "허브", "지하철역과 큰 정류장 중 갈아타기 좋은 곳에 점수를 매깁니다"),
         ("3", "후보", "실제 도로 위에서만 허브와 군집을 잇는 경로를 만듭니다"),
         ("4", "점수", "효과, 연결, 비용을 같은 식으로 계산해 노선을 비교합니다"),
         ("5", "검정", "가중치를 10,000번 바꿔도 같은 노선이 1위인지 확인합니다"),
         ("6", "점유·정류장", "겹치는 기존 마을버스를 찾고 정류장을 정리합니다")]
for i, (no, head, body) in enumerate(steps):
    col, row = i % 3, i // 3
    x, y = .6 + col * 4.1, 1.55 + row * 2.35
    card(s, x, y, 3.85, 2.1)
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + .2), Inches(y + .2), Inches(.55), Inches(.55))
    c.fill.solid()
    c.fill.fore_color.rgb = rgb(GREEN)
    c.line.fill.background()
    c.text_frame.margin_left = c.text_frame.margin_right = 0
    c.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    fill_text(c.text_frame, [[(no, {"size": 16, "bold": True, "color": WHITE})]], align=PP_ALIGN.CENTER, gap=0)
    add_text(s, x + .9, y + .24, 2.8, .5, [[(head, {"size": 20, "bold": True, "color": GREEN})]])
    add_text(s, x + .22, y + .92, 3.42, 1.1, [body], size=15)
add_text(s, .6, 6.42, 12.1, .5, [[("점수 식과 판단선은 후보 노선을 만들기 전에 정했고, 이후에는 코드 검토에서 찾은 오류만 고쳤습니다.", {"size": 15, "bold": True, "color": MID})]])

s = new_slide("1. 기준값 : 실제 마을버스에서 잰다")
picture(s, fig_baseline, .55, 1.25, 12.2, 3.75)
caption(s, .75, 5.0, 5.85, "왼쪽", "마을버스 247개 노선의 왕복 길이. 세로선은 기준값과 후보 길이", h=.3)
caption(s, 6.95, 5.0, 5.8, "오른쪽", "같은 노선들의 정류장 사이 간격. 점선은 중앙값", h=.3)
for k, (value, label) in enumerate((("12,781 m", "노선 길이 한도"), ("232 m", "정류장 간격 중앙값"), ("16개", "허브 시내버스 노선 조건"))):
    stat(s, .6 + k * 2.3, 5.4, 2.15, value, label, value_size=22)
add_text(s, 7.7, 5.33, 5.05, 1.6, [
    "길이 한도나 정류장 간격을 임의로 정하지 않고, 2022년 4월 서울 마을버스의 실제 값에서 가져왔습니다.",
    "자료에 실제 경로가 없어, 정류장 사이를 표준노드링크 도로로 이어 길이를 추정했습니다.",
], size=14, gap=7)

s = new_slide("2. 허브 : 갈아타기 좋은 곳을 점수로 고른다")
picture(s, fig_hubs, 5.95, 1.3, 6.85, 5.65)
add_text(s, .6, 1.42, 5.1, 5.5, [
    [("통과 조건", {"size": 17, "bold": True, "color": GREEN})],
    "지하철역이거나 시내버스 노선이 16개 이상인 곳만 허브 후보로 둡니다. 16은 2022년 마을버스가 실제로 연결하는 가장 큰 환승 지점의 중앙값입니다.",
    "군집에서 도로로 6,391 m(마을버스 편도 90% 값) 안에 있어야 합니다.",
    [("허브 점수 = (환승 + 크기 + 가까움) ÷ 3", {"size": 17, "bold": True, "color": GREEN})],
    [("환승 ", {"bold": True}), ("갈아탈 수 있는 노선 수와 그 노선들이 향하는 방향의 수", {})],
    [("크기 ", {"bold": True}), ("지하철 승하차량과 버스 운행 횟수 중 높은 쪽", {})],
    [("가까움 ", {"bold": True}), ("군집에서 도로를 따라 잰 거리가 짧을수록 높음", {})],
    "각 값은 서울 전체에서 몇 번째 수준인지(백분위, 0–1)로 바꿔 단위를 맞춥니다.",
], size=14, gap=8)

s = new_slide("3. 후보 : 실제 도로 위 경로만 만든다")
add_text(s, .6, 1.42, 6.2, 2.4, [
    [("도로", {"size": 17, "bold": True, "color": GREEN})],
    "국가 표준노드링크(2022-05-11판) 위의 경로만 씁니다. 고속도로와 도시고속도로는 뺍니다.",
    "군집 28은 안쪽에 표준노드링크 도로가 없습니다. 건물을 300 m 안에 가장 많이 넣는 도로 지점을 찾아, 그 주변을 지나가게 했습니다.",
], size=15, gap=8)
add_text(s, .6, 4.0, 6.2, 2.9, [
    [("후보에서 빼는 경우", {"size": 17, "bold": True, "color": GREEN})],
    "전체 길이가 한도(12,781 m)를 넘는 경로",
    "2022년 마을버스와 50% 이상 겹쳐 이미 점유된 경로",
    "같은 허브를 쓰고 경로가 90% 이상 같은 후보는 하나만 남깁니다.",
    "원형 노선은 한도 안의 후보가 없어 한도를 넓혀 따로 비교했습니다.",
], size=15, gap=7)
for y, label, nodes in ((1.5, "왕복", ["허브", "군집", "회차", "허브"]), (3.0, "군집 앞 회차(가정)", ["허브", "군집 앞", "돌아옴", "허브"]), (4.5, "원형", ["허브", "군집 28", "군집 27", "허브"])):
    card(s, 7.1, y, 5.65, 1.3)
    add_text(s, 7.3, y + .1, 5.2, .35, [[(label, {"size": 14, "bold": True, "color": MID})]])
    for i, name in enumerate(nodes):
        x = 7.3 + i * 1.33
        node(s, x, y + .52, 1.03, .58, name, fill=(GREEN if name == "허브" else WHITE), color=(WHITE if name == "허브" else INK), size=12)
        if i < 3:
            arrow(s, x + 1.05, y + .81, x + 1.31, y + .81)
add_text(s, 7.1, 5.95, 5.65, .95, ["표준노드링크에는 군집 27 앞에 돌 수 있는 지점이 없어, 군집 앞 회차는 가정으로 따로 계산했습니다."], size=14)

s = new_slide("4. 점수 : 효과, 연결, 비용을 같은 비중으로")
card(s, .6, 1.4, 12.15, .85, GREEN)
add_text(s, .8, 1.4, 11.75, .85, [[("노선 점수 S = 100 × ( 효과 + 연결 + (1 − 비용) ) ÷ 3", {"size": 22, "bold": True, "color": WHITE})]], anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
cols = [("효과 : 주민에게 얼마나 도움이 되나", [("포함 비율", "새 정류장 300 m 안에 드는 취약 건물의 비율"), ("수요", "정류장 주변 300 m 인구가 2022년 마을버스 노선 중 몇 번째 수준인가"), ("보행 부담 감소", "가까운 정류장까지 걷는 시간이 얼마나 줄었나. 경사를 반영합니다")]),
        ("연결 : 어디로 갈아탈 수 있나", [("환승", "허브에서 갈아탈 수 있는 노선과 방향"), ("접근", "허브까지 왕복 길이가 짧을수록 높음")]),
        ("비용 : 얼마나 부담되나", [("왕복 길이", "2022년 마을버스 노선과 비교한 길이 수준"), ("마을버스 중복", "기존 마을버스와 겹치는 도로의 비율")])]
for k, (head, items) in enumerate(cols):
    x = .6 + k * 4.1
    card(s, x, 2.45, 3.95, 3.3)
    paras = [[(head, {"size": 16, "bold": True, "color": GREEN})]]
    for a, b in items:
        paras.append([(a + " ", {"size": 15, "bold": True}), (b, {"size": 15})])
    add_text(s, x + .2, 2.6, 3.55, 3.05, paras, gap=9)
add_text(s, .6, 5.93, 12.15, 1.0, [
    "세 묶음의 중요도를 정할 근거가 데이터에 없어 1/3씩 두고, 이 선택이 결론을 바꾸는지 다음 단계에서 검정합니다.",
    "항목은 모두 0–1로 바꿉니다. 묶음 안에서는 항목을 똑같은 비중으로 평균합니다.",
], size=14, gap=4)

s = new_slide("5. 검정 : 가중치를 바꿔도 1위인지 본다")
picture(s, fig_stability, 5.9, 1.3, 6.9, 3.1)
n_main, n_turn = len(R27["ok"]), len(R27["turn_ok"])
caption(s, 5.95, 4.42, 3.35, "왼쪽", f"군집 27 본 순위 후보 {n_main}개. 허브별 1위 비율, 점선은 판단선", h=.5)
caption(s, 9.45, 4.42, 3.35, "오른쪽", f"군집 27 군집 앞 회차 가정 후보 {n_turn}개. 값은 간격 500 m 기준", h=.5)
add_text(s, .6, 1.45, 5.05, 3.4, [
    [("1위 유지율", {"size": 17, "bold": True, "color": GREEN})],
    "효과, 연결, 비용의 가중치 조합을 합이 1이 되도록 무작위로 10,000번 뽑습니다.",
    "뽑을 때마다 모든 후보의 점수를 다시 계산해, 허브별로 1위를 한 비율을 잽니다.",
    [("70% 이상이면 결론으로 씁니다.", {"bold": True})],
], size=15, gap=9)
card(s, .6, 5.05, 12.15, 1.8)
add_text(s, .85, 5.18, 11.65, 1.6, [
    [("수요 추정", {"size": 17, "bold": True, "color": GREEN})],
    "마을버스 정류장 승차량을 주변 연면적, 인구, 경사로 회귀했습니다. 교차 검증 R²가 0.055로 미리 정한 기준 0.1보다 낮았습니다.",
    "그래서 승차량 예측값을 쓰지 않고, 정류장 300 m 안 평균 인구의 백분위로 대체했습니다.",
], size=15, gap=6)

s = new_slide("6. 점유와 정류장 : 마지막에 정리한다")
caption(s, .6, 3.02, 12.15, "그림", f"군집 27 회차 가정 경복궁역 노선({tt['길이'] / 1000:.1f} km)의 정류장. 위 칸은 허브 → 회차, 아래 칸은 회차 → 허브. 막대 높이는 정류장 300 m 안 인구", h=.3)
picture(s, fig_strip, .55, 3.32, 12.2, 3.68)
add_text(s, .6, 1.32, 5.9, 1.9, [
    [("기존 마을버스 점유", {"size": 17, "bold": True, "color": GREEN})],
    "2022년 마을버스의 정류장 사이를 도로로 이어 경로를 추정하고, 후보 도로와 30 m 안에서 겹치는 길이를 잽니다. 50% 이상이면 이미 점유로 보고 후보에서 뺍니다.",
], size=14, gap=6)
add_text(s, 6.85, 1.32, 5.9, 1.9, [
    [("정류장 다시 세기", {"size": 17, "bold": True, "color": GREEN})],
    [("핵심 ", {"bold": True}), ("취약 건물마다 가장 가까운 정류장은 남깁니다", {})],
    [("간격 500 m ", {"bold": True}), ("그 사이는 기존 정류장을 먼저 쓰고, 없으면 신규를 넣습니다", {})],
    [("삭제 후보 ", {"bold": True}), ("주변 인구 100명 이하이거나, 빼도 잃는 인구가 10명 이하인 곳", {})],
], size=14, gap=4)

# ---------- 결과 ----------
s = new_slide("군집 27 : 노선 (정류장 간격 500 m 기준)")
caption(s, .6, 1.25, 4.0, "왼쪽 : 본 순위", "표준노드링크 노드(X)까지 가서 돌아오는 왕복. 1위와 허브가 다른 최고점 후보")
caption(s, 4.75, 1.25, 4.0, "오른쪽 : 회차 가정", "군집 27 앞에서 돌 수 있다고 가정한 왕복. 1위와 2위")
picture(s, fig_r27, .55, 1.82, 4.1, 5.18)
picture(s, fig_r27t, 4.7, 1.82, 4.1, 5.18)
for k, (head, a, rows) in enumerate((("본 순위 1위 : 광화문 왕복", f"{t27['길이']:,.0f} m", [f"노선 점수 {t27['S']:.1f}점", f"1위 유지율 {R27['by_hub'].iloc[0] * 100:.1f}%", f"마을버스 중복 {t27['중복'] * 100:.0f}%", f"수요 백분위 {t27['수요'] * 100:.1f}%"]),
                                     ("군집 앞 회차 가정 1위 : 경복궁역", f"{tt['길이']:,.0f} m", [f"노선 점수 {tt['S']:.1f}점", f"1위 유지율 {R27['turn_rate'].iloc[0] * 100:.1f}%", f"마을버스 중복 {tt['중복'] * 100:.0f}%", f"수요 백분위 {tt['수요'] * 100:.1f}%"]))):
    y = 1.4 + k * 2.8
    card(s, 8.95, y, 3.8, 2.65)
    add_text(s, 9.15, y + .13, 3.4, 2.45, [[(head, {"size": 14, "bold": True, "color": MID})], [(a, {"size": 23, "bold": True, "color": GREEN})], *rows], size=14, gap=3)

s = new_slide("군집 27 : 정류장 (간격 500 m)")
caption(s, .6, 1.25, 4.0, "왼쪽 : 광화문 왕복", f"정류장 {len(p27)}곳. 겹치지 않게 진행 방향 오른쪽으로 밀어 그림. 신규 위치는 계산값")
caption(s, 4.75, 1.25, 4.0, "오른쪽 : 경복궁역 회차 가정", f"정류장 {len(pt)}곳. 표시 방법은 왼쪽과 같음")
picture(s, fig_s27, .55, 1.82, 4.1, 5.18)
picture(s, fig_s27t, 4.7, 1.82, 4.1, 5.18)
col_x = 8.95
for k, (head, a, b, c, d, e) in enumerate((("광화문 왕복", f"52곳 → {len(p27)}곳", f"핵심 {int((p27['역할'] == '핵심').sum())}곳", f"삭제 후보 {int((p27['판단'] != '유지').sum())}곳", f"기존 {w27['기존']}, 신규 {w27['신규']}", f"보행 {R27['t_before'].mean():.1f}분 → {w27['보행 전']:.2f}분"),
                                           ("경복궁역 (회차 가정)", f"34곳 → {len(pt)}곳", f"핵심 {int((pt['역할'] == '핵심').sum())}곳", f"삭제 후보 {int((pt['판단'] != '유지').sum())}곳", f"기존 {wt['기존']}, 신규 {wt['신규']}", f"보행 {R27['t_before'].mean():.1f}분 → {wt['보행 전']:.2f}분"))):
    y = 1.4 + k * 2.8
    card(s, col_x, y, 3.8, 2.65)
    add_text(s, col_x + .2, y + .13, 3.4, 2.45, [[(head, {"size": 15, "bold": True, "color": MID})], [(a, {"size": 23, "bold": True, "color": GREEN})], b + " · " + c, d, e, "건물 포함 100%"], size=14, gap=3)

s = new_slide("군집 28 : 경복궁역 왕복 (정류장 간격 500 m 기준)")
caption(s, .6, 1.25, 4.0, "왼쪽 : 노선 전체", f"정류장 {len(p28)}곳과 군집 28 건물. 신규 위치는 계산값")
caption(s, 4.75, 1.25, 4.2, "오른쪽 : 군집 28 확대", "정류장 300 m 안 건물(검정)과 밖 건물(빨강 테두리)")
picture(s, fig_s28, .55, 1.82, 4.1, 5.18)
picture(s, fig_c28, 4.7, 1.82, 4.3, 5.18)
col_x = 9.15
vals = [(f"{t28['길이']:,.0f} m", "길이"), (f"{t28['S']:.1f}점", f"노선 점수, 유지율 {R28['by_hub'].iloc[0] * 100:.1f}%"), (f"{w28['포함 전'] * 100:.0f}%", f"건물 포함 ({round(w28['포함 전'] * 70)}개 / 70개)"), (f"{R28['t_before'].mean():.1f} → {w28['보행 전']:.1f}분", "평균 보행 시간"), (f"{len(p28)}곳", f"정류장 (기존 {w28['기존']}, 신규 {w28['신규']})"), (f"{t28['중복'] * 100:.0f}%", "마을버스 중복")]
for i, (value, label) in enumerate(vals):
    y = 1.35 + i * .94
    card(s, col_x, y, 3.6, .85)
    add_text(s, col_x + .15, y + .06, 3.3, .42, [[(value, {"size": 19, "bold": True, "color": GREEN})]])
    add_text(s, col_x + .15, y + .51, 3.3, .3, [[(label, {"size": 12, "color": MUTED})]])

s = new_slide("통합 원형 노선 : 회차 없이 잇는다 (정류장 간격 500 m 기준)")
picture(s, fig_loop, .5, 1.25, 7.65, 5.78)
add_text(s, 8.3, 1.35, 4.5, .4, [[("경복궁역 → 인왕산로 → 북악산로 → 대사관로 → 삼청로 → 경복궁역", {"size": 13, "bold": True, "color": MID})]])
rows = [(f"{tl2['길이']:,.0f} m", f"경복궁역 ({tl2['S']:.1f}점)"), (f"{tl1['길이']:,.0f} m", f"광화문 ({tl1['S']:.1f}점)")]
for i, (value, label) in enumerate(rows):
    x = 8.3 + i * 2.28
    stat(s, x, 2.0, 2.18, value, label, value_size=20)
cover = {no: float((np.hypot(h[:, None, 0] - pl2["x"].to_numpy(), h[:, None, 1] - pl2["y"].to_numpy()).min(axis=1) <= 300).mean()) for no, h in RL["homes_of"].items()}
vals = [(f"{cover[27] * 100:.0f}% / {cover[28] * 100:.0f}%", "군집 27 / 군집 28 건물 포함"), (f"{len(pl2)}곳 → {wl2['유지 기존'] + wl2['유지 신규']}곳", "경복궁역 정류장 (후보 제외)"), (f"{tl2['중복'] * 100:.0f}%", "마을버스 중복"), (f"{tl2['종로구'] * 100:.0f}% / {(1 - tl2['종로구']) * 100:.0f}%", "종로구 / 성북구 길이"), ("0곳", "회차 지점")]
for i, (value, label) in enumerate(vals):
    y = 3.25 + i * .75
    card(s, 8.3, y, 4.46, .68)
    add_text(s, 8.45, y + .03, 1.95, .62, [[(value, {"size": 16, "bold": True, "color": GREEN})]], anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, 10.4, y + .03, 2.3, .62, [[(label, {"size": 12, "color": MUTED})]], anchor=MSO_ANCHOR.MIDDLE)

s = new_slide("세 가지 안 비교 (정류장 간격 500 m 기준)")
rows = [["", "A. 두 노선 (27 군집 앞 회차)", "B. 두 노선 (27 광화문 왕복)", "C. 통합 원형"],
        ["전체 길이", f"{tt['길이'] + t28['길이']:,.0f} m", f"{t27['길이'] + t28['길이']:,.0f} m", f"{tl2['길이']:,.0f} m"],
        ["정류장 (500 m)", f"{len(pt) + len(p28)}곳", f"{len(p27) + len(p28)}곳", f"{len(pl2)}곳"],
        ["건물 포함 27 / 28", f"100% / {w28['포함 전'] * 100:.0f}%", f"100% / {w28['포함 전'] * 100:.0f}%", f"{cover[27] * 100:.0f}% / {cover[28] * 100:.0f}%"],
        ["노선 점수", f"{tt['S']:.1f} / {t28['S']:.1f}", f"{t27['S']:.1f} / {t28['S']:.1f}", f"{tl2['S']:.1f}"],
        ["허브", "경복궁역", "광화문, 경복궁역", "경복궁역"],
        ["회차", "군집 27 앞 회차 공간 필요", "북악산로 왕복 5.1 km", "없음"],
        ["구 경계", "종로구 안", "거의 종로구 안", f"성북구 {(1 - tl2['종로구']) * 100:.0f}%"],
        ["길이 한도 12,781 m", "노선별 충족", "노선별 충족", "초과"]]
table = s.shapes.add_table(len(rows), 4, Inches(.6), Inches(1.45), Inches(12.15), Inches(5.3)).table
for j, w in enumerate((2.55, 3.4, 3.2, 3.0)):
    table.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    table.rows[i].height = Inches(.58)
    for j, value in enumerate(row):
        cell = table.cell(i, j)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(GREEN if i == 0 else (TINT if j == 0 else WHITE))
        tf = cell.text_frame
        fill_text(tf, [[(value, {"size": 15, "bold": i == 0 or j == 0, "color": WHITE if i == 0 else INK})]], gap=0)

s = prs.slides.add_slide(BLANK)
dark(s)
page["n"] += 1
add_text(s, .7, .65, 12, .8, [[("남은 확인", {"size": 34, "bold": True, "color": WHITE})]])
items = [("군집 27 앞 회차 공간", "A안과 B안을 가릅니다"), ("도로 너비", "인왕산로, 사직로, 대사관로, 삼청로"), ("인왕산로 차량 제한 표시", "약 270 m 구간"), ("수요 근거", "정류장 주변 인구가 2022년 노선의 하위 5% 이내"), ("2022년 당시 규정", "구 경계, 노선 길이, 중복 구간"), ("배경 조사", "상권, 공공시설, 거주민 나이대")]
for i, (head, body) in enumerate(items):
    col, row = i % 2, i // 2
    x, y = .7 + col * 6.1, 1.75 + row * 1.68
    card(s, x, y, 5.85, 1.45, "2E6A52")
    add_text(s, x + .25, y + .22, 5.35, 1.1, [[(head, {"size": 20, "bold": True, "color": WHITE})], [(body, {"size": 15, "color": "DCEBE3"})]], gap=6)

out = REP / "ppt" / f"{NAME}.pptx"
prs.core_properties.title = "고지대 취약 군집 마을버스 노선 설계"
prs.save(out)
print("저장", out, "슬라이드", len(prs.slides))
print("값", t27["길이"], t27["S"], tt["길이"], tt["S"], t28["길이"], t28["S"], tl1["길이"], tl2["길이"], cover, tl2["종로구"], w27["수요 전"], wt["수요 전"], w28["수요 전"], wl2["수요 전"])
