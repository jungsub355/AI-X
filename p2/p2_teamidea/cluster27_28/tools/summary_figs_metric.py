"""유효한 검정 10개의 지표별 그림 2장(그림 A3, A4)을 그린다.

사용 : python summary_figs_metric.py [출력 폴더] (기본 : 총정리 v3 그림 폴더)
동별 값은 summary_extract_dong.py가 저장한 것이고, q값은 서울비교 v3 결론 장의 표에서 읽는다.
"""
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
TOOLS = Path(__file__).resolve().parent
REP = TOOLS.parents[1] / 'reports'
PKL = TOOLS.parents[2] / 'tools' / '_work' / 'cluster2728_dong_table.pkl'
V3 = REP / 'md' / 'p2_군집27_28_서울비교_통계분석_보고서_v3_유효결론_2026-11-10.md'
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REP / 'images' / 'p2_군집27_28_총정리_보고서_v3_지표별그림_2026-11-10'
OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_pickle(PKL)

BLUE, ORANGE = '#2a78d6', '#eb6834'
INK, INK2, GRID, SURF = '#0b0b0b', '#52514e', '#e5e4e0', '#ffffff'
plt.rcParams.update({'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 8.4, 'text.hinting': 'no_hinting', 'text.hinting_factor': 1,
                     'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2})

table = {}
for line in V3.read_text(encoding='utf-8').splitlines():
    c = [x.strip() for x in line.strip().strip('|').split('|')]
    if len(c) == 9 and re.match(r'^[+-]\d\.\d{3}$', c[1]) and ' – ' in c[2]:
        table[c[0]] = c

ITEMS = [('밤 65세 이상 비율', '밤65비율', 100, '비율(%)', '{:.1f}%'), ('낮 65세 이상 비율', '낮65비율', 100, '비율(%)', '{:.1f}%'),
         ('정류장 수', '정류장수', 1, '정류장(곳)', '{:.0f}곳'), ('마을 정류장 수', '마을정류장수', 1, '마을 정류장(곳)', '{:.0f}곳'), ('노선 수', '노선수', 1, '노선(개)', '{:.0f}개'),
         ('정류장 300 m 밖 비율(생활권 격자)', '정류장300밖', 100, '비율(%)', '{:.1f}%'), ('마을버스 300 m 밖 비율(주거 건물)', '주거마을300밖', 100, '비율(%)', '{:.1f}%'),
         ('공급 잔차 : 정류장(밤 인구 대비)', '잔차 정류장(밤 인구 대비)', 1, '잔차', '{:+.3f}'), ('공급 잔차 : 마을 정류장(낮 65세 이상 대비)', '잔차 마을 정류장(낮 65세 이상 대비)', 1, '잔차', '{:+.3f}'),
         ('공급 잔차 : 정류장(낮 인구 대비)', '잔차 정류장(낮 인구 대비)', 1, '잔차', '{:+.3f}')]
BUAM = '종로구 부암동'
rng = np.random.default_rng(20220401)


def q_text(s):
    return f'q{s}' if s.startswith('<') else f'q={s}'


def clean(ax):
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color(GRID)
    ax.tick_params(axis='both', length=0, labelsize=7.8)
    ax.grid(axis='y', color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def draw(start, items, title, fname):
    fig, axes = plt.subplots(len(items), 2, figsize=(7.2, 8.45), dpi=220, gridspec_kw=dict(width_ratios=[3.1, 2]))
    for r, (name, col, mult, ylab, fmt) in enumerate(items):
        axl, axr = axes[r]
        t = d[[col, '고지대비율', '고지대동']].dropna()
        y = t[col] * mult
        hi = t['고지대동'].astype(bool)
        c = table[name]
        axl.scatter(t.loc[~hi, '고지대비율'], y[~hi], s=8, color=ORANGE, alpha=0.45, lw=0, zorder=2)
        axl.scatter(t.loc[hi, '고지대비율'], y[hi], s=8, color=BLUE, alpha=0.45, lw=0, zorder=2)
        axl.axvline(0.25, color=INK2, lw=0.8, ls=(0, (3, 3)), zorder=1)
        if BUAM in t.index:
            axl.scatter(t.loc[BUAM, '고지대비율'], t.loc[BUAM, col] * mult, s=34, facecolor='none', edgecolor=INK, lw=1.2, zorder=4)
        axl.set_xlim(-0.03, 1.03)
        axl.set_ylabel(ylab, fontsize=7.8)
        clean(axl)
        axl.set_title(f'{start + r}. {name}', loc='left', fontsize=9.2, weight='bold', pad=15)
        axl.text(0, 1.03, f'Spearman 상관 검정 : ρ={c[1]}, {q_text(c[3])} / 구 안 순열 검정 : 구 안 ρ={c[7]}, {q_text(c[8])}', transform=axl.transAxes, fontsize=7.4, color=INK2, va='bottom')
        if r == len(items) - 1:
            axl.set_xlabel('동의 고지대 비율', fontsize=8)

        for x, mask, col_ in ((0, hi, BLUE), (1, ~hi, ORANGE)):
            v = y[mask].to_numpy()
            axr.scatter(x + rng.uniform(-0.17, 0.17, len(v)), v, s=7, color=col_, alpha=0.4, lw=0, zorder=2)
            m = float(np.median(v))
            axr.plot([x - 0.28, x + 0.28], [m, m], color=INK, lw=2, solid_capstyle='round', zorder=3)
            axr.text(x + 0.31, m, fmt.format(m), va='center', ha='left', fontsize=7.6, zorder=4, bbox=dict(fc=SURF, ec='none', pad=0.6, alpha=0.8))
        axr.set_xlim(-0.5, 1.75)
        axr.set_xticks([0, 1], [f'고지대 동(n={int(hi.sum())})', f'나머지 동(n={int((~hi).sum())})'])
        axr.set_ylim(axl.get_ylim())
        clean(axr)
        axr.text(0, 1.03, f'Mann-Whitney U 검정 : 두 집단 {q_text(c[6])}', transform=axr.transAxes, fontsize=7.4, color=INK2, va='bottom')
    fig.suptitle(title, x=0.012, y=0.995, ha='left', fontsize=10, weight='bold')
    fig.legend(handles=[Line2D([], [], color=BLUE, marker='o', ms=5, lw=0, label='고지대 동'), Line2D([], [], color=ORANGE, marker='o', ms=5, lw=0, label='나머지 동'),
                        Line2D([], [], color='none', marker='o', ms=7, mfc='none', mec=INK, mew=1.2, label='부암동'), Line2D([], [], color=INK, lw=2, label='집단 중앙값'),
                        Line2D([], [], color=INK2, lw=0.8, ls=(0, (3, 3)), label='고지대 동 기준(25%)')],
               loc='upper left', bbox_to_anchor=(0.008, 0.975), ncol=5, frameon=False, fontsize=8, handletextpad=0.4, columnspacing=1.5)
    fig.tight_layout(pad=0.4, h_pad=1.25, w_pad=1.6, rect=(0, 0, 1, 0.95))
    fig.savefig(OUT / fname, facecolor=SURF)
    plt.close(fig)


draw(1, ITEMS[:5], '지표별 그림 (1/2) : 고령 비율과 공급', 'figA3_metrics_1to5.png')
draw(6, ITEMS[5:], '지표별 그림 (2/2) : 접근과 수요 대비 공급', 'figA4_metrics_6to10.png')
print('그림 저장 :', OUT)
