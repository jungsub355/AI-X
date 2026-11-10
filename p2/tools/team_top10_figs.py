"""팀 TOP 10 유형 분석 보고서 v4·v5(`p2_팀TOP10_유형분석_보고서_v5_2026-11-10`)의 그림 7개를 만들고 수익성 계산값을 출력한다.
(2026-11-10 OMEN 세션 72509302의 scratchpad `make_v4_figs.py`를 옮김. 입력 파일 없이 보고서 숫자를 코드에 적어 둔 그림 스크립트다)

숫자 출처(보고서에 적힌 값. 계산한 값은 주석에 적음)
- fig1 : 팀원 보고서의 Spearman 검정(v2 그림 1과 같음, 담당 표기 김중섭)
- fig2 : 군집 15·16 보고서 그림 10(경사 구간별 300 m 밖 인구), 총정리 v3 2.4절(높이 구간별 300 m 밖 주거 건물)
- fig3 : 군집 9·10 보고서(주말 25–50% 감소, 길상사 주말 33–43% 많음 → 0.50–0.75, 1.33–1.43으로 환산), 서울비교 v3 6절(1.05, 1.17, 서울 중앙값 0.655)
- fig4 : 군집 9·10 5장, 군집 15·16 1절, 서울비교 v3 9절
- fig5 : 이 보고서 4절의 유형 결정 기준
- fig6 : 각 보고서의 개선 전후 값
- fig7 : 운송원가 457,040원/대·일(2022년 서울 마을버스 재정지원 기준액, 언론 보도), 요금 900원(2022년 성인 카드),
         승차 추정은 서울비교 v3 9절(군집 27·28), 군집 16은 300 m 인구 3,978명 × 같은 절의 승차 ÷ 인구 비율 0.021/0.06/0.139
사용 : <p2 파이썬> team_top10_figs.py <출력 폴더>  (예 : p2\p2_teamidea\reports\images\p2_팀TOP10_유형분석_보고서_v5_2026-11-10)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 9})

SURF, INK, INK2, MUTED, GRID, AXIS = '#fcfcfb', '#0b0b0b', '#52514e', '#898781', '#e1e0d9', '#c3c2b7'
BLUE, ORANGE, AQUA, NAVY = '#2a78d6', '#eb6834', '#1baf7a', '#16324f'
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
OWNER = '김중섭'


def style(ax):
    ax.set_facecolor(SURF)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2)


def save(fig, name):
    fig.savefig(OUT / name, facecolor=SURF, bbox_inches='tight')
    plt.close(fig)


# ---------------------------------------------------------------- fig1 : 단위별 상관 검정
ROWS = [
    ('서울 전체', '경사 ↔ 정류장 거리 · 집계구 18,665 · 윤상혁', 0.084, True, 'acc'),
    ('서울 전체', f'고지대 비율 ↔ 정류장 300 m 밖 생활권 · 행정동 424 · {OWNER}', 0.248, True, 'acc'),
    ('서울 전체', '경사 ↔ 인구당 마을버스 정류장 · 행정동 423 · 윤상혁', 0.336, True, 'sup'),
    ('서울 전체', f'고지대 비율 ↔ 마을버스 정류장 수 · 행정동 424 · {OWNER}', 0.296, True, 'sup'),
    ('서울 전체', f'고지대 비율 ↔ 노선 수 · 행정동 424 · {OWNER}', -0.104, True, 'sup'),
    ('팀 28개 군집', '고도 ↔ 정류장 거리 · 윤상혁', 0.163, False, 'acc'),
    ('팀 28개 군집', '고도 ↔ 주변 노선 수 · 윤상혁', -0.572, True, 'sup'),
    ('팀 28개 군집', '팀 점수 ↔ 인구밀도 · 김민식', -0.45, True, 'score'),
    ('군집 안 건물', '군집 4 경사 ↔ 버스 보행거리 · 151동 · 김시은', -0.188, False, 'acc'),
    ('군집 안 건물', '군집 4 고도 ↔ 버스 보행거리 · 151동 · 김시은', -0.239, True, 'acc'),
    ('군집 안 건물', '군집 19 직선거리 ↔ 순고도차 · 183동 · 신제원', -0.061, False, 'acc'),
]
THEME = {'acc': (BLUE, '정류장 접근'), 'sup': (ORANGE, '마을버스·노선 공급'), 'score': (AQUA, '팀 점수')}
fig, ax = plt.subplots(figsize=(9.4, 5.6), dpi=200)
fig.patch.set_facecolor(SURF)
style(ax)
ypos, y, last, group_y = [], 0, None, {}
for unit, *_ in ROWS:
    if last is not None and unit != last:
        y += 0.7
    ypos.append(y)
    group_y.setdefault(unit, []).append(y)
    last = unit
    y += 1
ax.axvline(0, color=AXIS, linewidth=1)
for (unit, label, rho, sig, theme), yy in zip(ROWS, ypos):
    color = THEME[theme][0]
    ax.plot([0, rho], [yy, yy], color=color, linewidth=2, alpha=0.35, zorder=1)
    ax.scatter(rho, yy, s=70, zorder=3, linewidth=1.8, facecolor=color if sig else SURF, edgecolor=color)
    text = f'{rho:+.2f}' if round(rho, 2) == rho else f'{rho:+.3f}'
    ax.text(rho + (0.03 if rho >= 0 else -0.03), yy, text, ha='left' if rho >= 0 else 'right', va='center', fontsize=8, color=INK)
ax.set_yticks(ypos, [r[1] for r in ROWS], fontsize=8.2)
ax.invert_yaxis()
ax.set_xlim(-0.75, 0.55)
ax.set_xlabel('Spearman ρ', color=INK2)
ax.grid(axis='x', color=GRID, linewidth=0.6)
ax.set_axisbelow(True)
for unit, ys in group_y.items():
    ax.text(0.57, sum(ys) / len(ys), unit, ha='left', va='center', fontsize=9, color=INK, weight='bold')
handles = [plt.Line2D([], [], marker='o', linestyle='', markerfacecolor=c, markeredgecolor=c, markersize=7, label=n) for c, n in THEME.values()]
handles.append(plt.Line2D([], [], marker='o', linestyle='', markerfacecolor=SURF, markeredgecolor=MUTED, markeredgewidth=1.6,
                          markersize=7, label='속 빈 점 : 유의하지 않음'))
ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.35, 1.09), ncol=4, frameon=False, fontsize=8)
fig.tight_layout()
save(fig, 'fig1_test_scale.png')

# ---------------------------------------------------------------- fig2 : 구간별 정류장 300 m 밖 비율
PANELS = [('집계구 경사 구간 · 윤상혁(군집 16)', '정류장 300 m 밖 인구 비율(%)', ['5% 미만', '5–10%', '10–15%', '15% 이상'], [2.2, 3.6, 5.0, 11.9]),
          (f'주거 건물 높이 구간 · {OWNER}(군집 27·28)', '정류장 300 m 밖 주거 건물 비율(%)', ['48 m 미만', '48–100 m', '100–150 m', '150 m 이상'], [1.8, 4.5, 7.8, 17.0])]
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.4), dpi=200)
fig.patch.set_facecolor(SURF)
for ax, (title, ylab, labs, vals) in zip(axes, PANELS):
    style(ax)
    colors = [BLUE] * 3 + [ORANGE]
    ax.bar(range(4), vals, color=colors, width=0.62, edgecolor=SURF, linewidth=1.2)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.4, f'{v:.1f}%', ha='center', va='bottom', fontsize=8.6, color=INK)
    ax.set_xticks(range(4), labs, fontsize=8.4)
    ax.set_ylim(0, 19.5)
    ax.set_ylabel(ylab, color=INK2, fontsize=8.4)
    ax.set_title(title, loc='left', fontsize=9.4, color=INK, weight='bold')
    ax.grid(axis='y', color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.text(3, vals[3] / 2, f'{vals[3] / vals[0]:.1f}배', ha='center', va='center', fontsize=8.4, color='white', weight='bold')
fig.tight_layout()
save(fig, 'fig2_band.png')

# ---------------------------------------------------------------- fig3 : 주말 ÷ 평일 승차
W = [('군집 9·10 군집 쪽 정류장 · 김민식', 0.50, 0.75, BLUE), ('길상사 정류장(군집 9·10 옆) · 김민식', 1.33, 1.43, BLUE),
     (f'군집 27 반경 300 m · {OWNER}', 1.05, 1.05, ORANGE), (f'군집 28 반경 300 m · {OWNER}', 1.17, 1.17, ORANGE)]
fig, ax = plt.subplots(figsize=(8.8, 2.9), dpi=200)
fig.patch.set_facecolor(SURF)
style(ax)
ax.axvspan(0.3, 1.0, color='#eef3fa', zorder=0)
ax.axvspan(1.0, 1.6, color='#fdf1ea', zorder=0)
ax.axvline(1.0, color=AXIS, linewidth=1)
ax.axvline(0.655, color=INK2, linewidth=1, linestyle='--')
LBL = dict(fc=SURF, ec='none', pad=1.5)
ax.text(0.655, 3.75, '서울 정류장 중앙값 0.655', ha='center', va='center', fontsize=7.8, color=INK2, bbox=LBL)
ax.text(0.33, -0.85, '평일에 더 많이 탐', ha='left', va='center', fontsize=7.8, color=INK2, weight='bold')
ax.text(1.57, -0.85, '주말에 더 많이 탐', ha='right', va='center', fontsize=7.8, color=INK2, weight='bold')
for yy, (lab, lo, hi, c) in enumerate(W):
    if hi > lo:
        ax.plot([lo, hi], [yy, yy], color=c, linewidth=7, solid_capstyle='round', zorder=3)
        ax.text(hi + 0.03, yy, f'{lo:.2f}–{hi:.2f}', va='center', ha='left', fontsize=8.2, color=INK)
    else:
        ax.scatter(lo, yy, s=80, color=c, zorder=3, edgecolor=SURF, linewidth=1.5)
        ax.text(lo + 0.03, yy, f'{lo:.2f}', va='center', ha='left', fontsize=8.2, color=INK)
ax.set_yticks(range(len(W)), [w[0] for w in W], fontsize=8.4)
ax.set_ylim(len(W) + 0.2, -1.3)
ax.set_xlim(0.3, 1.6)
ax.set_xlabel('주말 하루 승차 ÷ 평일 하루 승차', color=INK2, fontsize=8.4)
fig.tight_layout()
save(fig, 'fig3_weekend.png')

# ---------------------------------------------------------------- fig4 : 군집 중심 300 m 인구
POP = [('군집 16 · 유형 1', 3978, ORANGE), ('군집 9 · 유형 2', 818, BLUE), ('군집 28 · 유형 1', 584, ORANGE),
       ('군집 10 · 유형 2', 459, BLUE), ('군집 27 · 유형 1', 26, ORANGE)]
fig, ax = plt.subplots(figsize=(8.6, 3.2), dpi=200)
fig.patch.set_facecolor(SURF)
style(ax)
for yy, (lab, v, c) in enumerate(POP):
    ax.barh(yy, v, height=0.6, color=c, edgecolor=SURF, linewidth=1.2)
    ax.text(v * 1.08, yy, f'{v:,}명', va='center', ha='left', fontsize=8.4, color=INK)
for x, name in [(1755, '하위 10%\n1,755명'), (6548, '중앙값\n6,548명')]:
    ax.axvline(x, color=INK2, linewidth=1, linestyle='--')
    ax.text(x * 1.06, -0.75, name, ha='left', va='center', fontsize=8, color=INK2)
ax.set_xscale('log')
ax.set_xlim(15, 20000)
ax.set_yticks(range(len(POP)), [p[0] for p in POP], fontsize=8.6)
ax.set_ylim(len(POP) - 0.4, -1.2)
ax.set_xlabel('군집 중심 반경 300 m 인구(명, 로그 눈금). 점선은 2022년 4월 서울 마을버스 정류장 5,637곳의 300 m 안 인구', color=INK2, fontsize=8.2)
ax.grid(axis='x', color=GRID, linewidth=0.6)
ax.set_axisbelow(True)
fig.tight_layout()
save(fig, 'fig4_population.png')

# ---------------------------------------------------------------- fig5 : 유형 결정 흐름
fig, ax = plt.subplots(figsize=(9.6, 4.4), dpi=200)
fig.patch.set_facecolor(SURF)
ax.set_axis_off()
ax.set_xlim(0, 100)
ax.set_ylim(0, 50)


def box(x, y, w, h, text, fc, ec, tc=INK, bold=False, fs=8.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=tc, weight='bold' if bold else 'normal', linespacing=1.5)


def arrow(x0, y0, x1, y1, label='', lx=None, ly=None):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1.2))
    if label:
        ax.text(lx if lx is not None else (x0 + x1) / 2 + 1.2, ly if ly is not None else (y0 + y1) / 2 + 0.6, label,
                fontsize=8.2, color=INK2, weight='bold', bbox=dict(fc=SURF, ec='none', pad=1.2))


box(27, 41, 46, 6.5, '① 새 정류장을 둘 언덕 도로에 기존 노선이 닿는가?', '#eaf2fc', BLUE, bold=True)
box(55, 23, 40, 6.5, '② 취약 건물이 100개 이상 모여 있는가?', '#eaf2fc', BLUE, bold=True)
box(1, 1, 33, 16, '유형 1\n언덕 도로에 노선이 없는 곳\n군집 16, 27, 28\n(③ 300 m 인구 1,755명 이상 : 16만)', '#fdf0e9', ORANGE, fs=8.4)
box(36, 1, 30, 16, '유형 2\n버스는 가깝지만\n이용이 적은 산자락 주택지\n군집 9(64), 10(17), 23(13–14)', '#eef4fb', NAVY, fs=8.4)
box(68, 1, 31, 16, '유형 3\n버스는 가깝지만\n골목이 긴 밀집 경사 주거지\n군집 4(151), 19(183)', '#ecf6f0', '#1b8a5a', fs=8.4)
arrow(38, 40.5, 17.5, 17.8, '아니오')
arrow(62, 40.5, 75, 30, '예')
arrow(66, 22.5, 51, 17.8, '아니오', lx=54.5, ly=21.2)
arrow(83, 22.5, 83.5, 17.8, '예', lx=85, ly=19.6)
ax.text(1, 48.8, '괄호는 취약 건물 수', fontsize=7.8, color=INK2)
save(fig, 'fig5_type_flow.png')

# ---------------------------------------------------------------- fig6 : 유형별 개선 전후
PANELS6 = [
    ('걷는 시간(분)', [('[1] 군집 16 · 안 A · 중앙값', 12.2, 1.8, True), ('[1] 군집 27 · 평균', 10.04, 1.68, True),
                   ('[1] 군집 28 · 평균', 6.63, 4.19, True)], '{:.1f}'),
    ('귀가 오르막(m)', [('[1] 군집 16 · 안 A · 중앙값', 35, 6, True), ('[1] 군집 27 · 평균', 49.4, 2.4, True),
                    ('[1] 군집 28 · 평균', 50.7, 21.0, True), ('[2] 군집 9 · A3 · 평균', 37, 8, False),
                    ('[2] 군집 10 · A1 저녁', 67, 17, True)], '{:g}'),
    ('정류장까지 거리(m)', [('[1] 군집 16 · 도로 중앙값', 578, 92, True), ('[2] 군집 9 · A3 · 직선 평균', 337, 227, False),
                       ('[2] 군집 10 · A2 · 직선 평균', 358, 246, False), ('[3] 군집 4 · C015 · 보행망 평균', 491.56, 139.35, True)], '{:g}'),
]
fig, axes = plt.subplots(1, 3, figsize=(11.2, 3.9), dpi=200)
fig.patch.set_facecolor(SURF)
for ax, (title, rows, fmt) in zip(axes, PANELS6):
    style(ax)
    ys = list(range(len(rows)))[::-1]
    vmax = max(r[1] for r in rows)
    for yy, (lab, before, after, rec) in zip(ys, rows):
        ax.plot([after, before], [yy, yy], color=AXIS, linewidth=2, zorder=1)
        ax.scatter(before, yy, s=60, color=MUTED, zorder=2, edgecolor=SURF, linewidth=1.5)
        ax.scatter(after, yy, s=60, zorder=3, linewidth=1.6, facecolor=BLUE if rec else SURF, edgecolor=BLUE)
        ax.text(before + vmax * 0.06, yy, fmt.format(before), va='center', ha='left', fontsize=8, color=INK2)
        ax.text(after - vmax * 0.06, yy, fmt.format(after), va='center', ha='right', fontsize=8, color=INK)
    ax.set_yticks(ys, [r[0] for r in rows], fontsize=8)
    ax.set_xlim(-vmax * 0.22, vmax * 1.25)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_title(title, loc='left', fontsize=9.6, color=INK, weight='bold')
    ax.grid(axis='x', color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
handles = [plt.Line2D([], [], marker='o', linestyle='', color=MUTED, markersize=7, label='2022년 4월 지금'),
           plt.Line2D([], [], marker='o', linestyle='', color=BLUE, markersize=7, label='제안안 적용 후(계산값)'),
           plt.Line2D([], [], marker='o', linestyle='', markerfacecolor=SURF, markeredgecolor=BLUE, markeredgewidth=1.6, markersize=7,
                      label='보고서가 권하지 않은 안')]
fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 1.07), ncol=3, frameon=False, fontsize=8.6)
fig.tight_layout()
save(fig, 'fig6_effect_by_type.png')

# ---------------------------------------------------------------- fig7 : 운송원가 대비 요금 수입
COST, FARE = 457_040, 900
RATIO = (0.021, 0.06, 0.139)
R16 = [3978 * r for r in RATIO]
ROUTES = [  # (이름, 차량, 하루 승차 10/50/90%, 수혜 주민(건물 기준, 300 m 기준))
    ('군집 16 증산역 순환 안 A · 1대', 1.0, R16, None),
    ('군집 16 증산역 순환 안 A · 2대', 2.0, R16, None),
    ('군집 28 사직단 6,385 m · 3.2대', 3.2, [20, 56, 130], (201.7, 933)),
    ('군집 28 경복궁역 5,681 m · 2.8대', 2.8, [20, 56, 130], (201.7, 933)),
    ('군집 27 자하문터널입구 6,230 m · 3.1대', 3.1, [2, 5, 12], (15.1, 84)),
    ('군집 27 경복궁역 10,262 m · 5.1대', 5.1, [2, 5, 12], (15.1, 84)),
]
print(f'손익분기 승차(1대·하루) {COST / FARE:.1f}명')
rows7 = []
for name, veh, rides, res in ROUTES:
    cost = COST * veh
    rec = [r * FARE / cost * 100 for r in rides]
    deficit = (cost - rides[1] * FARE) * 365
    line = f'{name} : 하루 원가 {cost:,.0f}원, 승차 {rides[0]:.0f}/{rides[1]:.0f}/{rides[2]:.0f}, 회수율 {rec[0]:.2f}/{rec[1]:.2f}/{rec[2]:.2f}%, 연 적자(50%) {deficit / 1e8:.2f}억'
    if res:
        line += f', 주민 1명당 {deficit / res[0] / 1e4:,.0f}만원(건물) / {deficit / res[1] / 1e4:,.0f}만원(300 m)'
    else:
        line += f', 300 m 주민 1명당 {deficit / 3978 / 1e4:,.1f}만원'
    print(line)
    rows7.append((name, rec))
ref = 3690 * FARE / (4 * COST) * 100
print(f'참고 성북02 : 하루 3,690명, 4대 → 회수율 {ref:.1f}%')
fig, ax = plt.subplots(figsize=(9.2, 3.8), dpi=200)
fig.patch.set_facecolor(SURF)
style(ax)
ys = list(range(len(rows7) + 1))
for yy, (name, rec) in zip(ys, rows7):
    c = ORANGE if '16' in name else BLUE
    ax.plot([rec[0], rec[2]], [yy, yy], color=c, linewidth=2, alpha=0.5, zorder=2)
    ax.scatter(rec[1], yy, s=70, color=c, zorder=3, edgecolor=SURF, linewidth=1.5)
    ax.text(rec[2] * 1.25, yy, f'{rec[1]:.1f}%  ({rec[0]:.1f}–{rec[2]:.1f})' if rec[1] >= 1 else f'{rec[1]:.2f}%  ({rec[0]:.2f}–{rec[2]:.2f})',
            va='center', ha='left', fontsize=8, color=INK, bbox=dict(fc=SURF, ec='none', pad=1.2), zorder=4)
ax.scatter(ref, ys[-1], s=70, marker='D', color=MUTED, zorder=3)
ax.text(ref * 1.25, ys[-1], f'{ref:.0f}%', va='center', ha='left', fontsize=8, color=INK)
ax.axvline(100, color=INK2, linewidth=1.1, linestyle='--')
ax.text(88, -0.9, '손익분기 100%(1대당 하루 508명)', ha='right', va='center', fontsize=7.8, color=INK2, weight='bold')
ax.set_xscale('log')
ax.set_xlim(0.05, 1200)
ax.set_xticks([0.1, 1, 10, 100, 1000], ['0.1%', '1%', '10%', '100%', '1000%'])
ax.set_yticks(ys, [r[0] for r in rows7] + ['참고 : 성북02 실제(하루 3,690명, 4대)'], fontsize=8.2)
ax.set_ylim(len(ys) - 0.4, -1.5)
ax.set_xlabel('하루 요금 수입 ÷ 하루 운송원가(로그 눈금). 점은 승차 추정 중간값, 선은 10–90% 범위', color=INK2, fontsize=8.2)
ax.grid(axis='x', color=GRID, linewidth=0.6)
ax.set_axisbelow(True)
fig.tight_layout()
save(fig, 'fig7_revenue.png')
print('saved', sorted(p.name for p in OUT.glob('fig*.png')))
