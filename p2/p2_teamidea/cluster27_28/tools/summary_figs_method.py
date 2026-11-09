"""총정리 v2 부록 그림 2장을 그린다. 값은 서울비교 보고서 v3 결론 장의 표에서 그대로 읽는다(새 계산 없음).

사용 : python summary_figs_method.py [출력 폴더] (기본 : 총정리 v3 그림 폴더)
"""
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
TOOLS = Path(__file__).resolve().parent
REP = TOOLS.parents[1] / 'reports'
SRC = REP / 'md' / 'p2_군집27_28_서울비교_통계분석_보고서_v3_유효결론_2026-11-10.md'
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REP / 'images' / 'p2_군집27_28_총정리_보고서_v3_지표별그림_2026-11-10'
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE = '#2a78d6', '#eb6834'
INK, INK2, GRID, BAND, SURF = '#0b0b0b', '#52514e', '#e5e4e0', '#f0efec', '#ffffff'
plt.rcParams.update({'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 9, 'text.hinting': 'no_hinting', 'text.hinting_factor': 1,
                     'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK})


def num(s):
    return float(s.replace(',', '').replace('+', '').replace('<', ''))


rows = {}
for line in SRC.read_text(encoding='utf-8').splitlines():
    c = [x.strip() for x in line.strip().strip('|').split('|')]
    if len(c) == 9 and re.match(r'^[+-]\d\.\d{3}$', c[1]) and ' – ' in c[2]:
        lo, hi = c[2].split(' – ')
        rows[c[0]] = dict(rho=num(c[1]), lo=num(lo), hi=num(hi), high=num(c[4]), rest=num(c[5]), within=num(c[7]), q=c[3], twoq=c[6], withinq=c[8])

VALID = ['밤 65세 이상 비율', '낮 65세 이상 비율', '정류장 수', '마을 정류장 수', '노선 수',
         '정류장 300 m 밖 비율(생활권 격자)', '마을버스 300 m 밖 비율(주거 건물)',
         '공급 잔차 : 정류장(밤 인구 대비)', '공급 잔차 : 마을 정류장(낮 65세 이상 대비)', '공급 잔차 : 정류장(낮 인구 대비)']
SMALL = ['밤 65세 이상 수', '승하차 합']
for k in VALID + SMALL:
    if k not in rows:
        sys.exit(f'표에서 찾지 못함 : {k}')


def clean(ax):
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color(GRID)
    ax.tick_params(axis='both', length=0)
    ax.grid(axis='x', color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def side(ax, x, y, s, **kw):
    t = ax.text(x, y, s, transform=ax.get_yaxis_transform(), va=kw.pop('va', 'center'), ha='left', fontsize=7.8, clip_on=False, **kw)
    t.set_in_layout(False)


# ---------- 그림 1 : 상관계수와 95% 구간 ----------
fig, ax = plt.subplots(figsize=(7.2, 3.95), dpi=300)
labels, ys = [], []
y = 0
for name in VALID:
    labels.append(name); ys.append(y); y += 1
small_top = y + 0.55
y = small_top + 0.75
small_ys = []
for name in SMALL:
    labels.append(name); ys.append(y); small_ys.append(y); y += 1
ax.add_patch(Rectangle((-0.2, small_ys[0] - 0.5), 0.4, len(SMALL), color=BAND, lw=0, zorder=0))
ax.axvline(0, color=INK2, lw=0.9, zorder=1)
for name, yy in zip(VALID + SMALL, ys):
    r = rows[name]
    ax.plot([r['lo'], r['hi']], [yy - 0.13] * 2, color=BLUE, lw=2, solid_capstyle='round', zorder=2)
    ax.plot(r['rho'], yy - 0.13, 'o', color=BLUE, ms=6.5, mec=SURF, mew=1, zorder=3)
    ax.plot(r['within'], yy + 0.2, 'D', color=ORANGE, ms=5.2, mec=SURF, mew=1, zorder=3)
    side(ax, 1.02, yy, r['q'], color=INK)
    side(ax, 1.16, yy, r['withinq'], color=INK)
ax.set_yticks(ys, labels, fontsize=8.6)
ax.set_ylim(y - 0.4, -1.55)
ax.set_xlim(-0.36, 0.46)
ax.set_xticks([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3, 0.4])
ax.set_xlabel('고지대 비율과의 Spearman 상관(ρ)', fontsize=8.6)
clean(ax)
side(ax, 1.02, -0.82, '상관 q', color=INK2, weight='bold')
side(ax, 1.16, -0.82, '구 안 q', color=INK2, weight='bold')
tr = ax.get_yaxis_transform()
ax.text(-0.012, -0.82, '유효한 검정 10개', transform=tr, ha='right', fontsize=8.6, weight='bold', va='center', color=INK2)
ax.text(-0.012, small_top + 0.02, '관계가 작은 검정 2개(회색 띠 : ρ ±0.2)', transform=tr, ha='right', fontsize=8.6, weight='bold', va='center', color=INK2)
ax.legend(handles=[Line2D([], [], color=BLUE, marker='o', ms=6.5, mec=SURF, lw=2, label='전체 ρ와 95% 구간'),
                   Line2D([], [], color=ORANGE, marker='D', ms=5.2, mec=SURF, lw=0, label='같은 구 안 ρ')],
          loc='lower center', bbox_to_anchor=(0.32, 1.0), ncol=2, frameon=False, fontsize=8.6, handletextpad=0.5, columnspacing=1.8)
fig.suptitle('Spearman 상관 검정과 구 안 순열 검정 : 동의 고지대 비율 vs 각 지표', x=0.01, y=0.99, ha='left', fontsize=9.8, weight='bold')
fig.tight_layout(pad=0.4, rect=(0, 0, 0.84, 0.965))
fig.savefig(OUT / 'figA1_rho_forest.png', facecolor=SURF)
plt.close(fig)

# ---------- 그림 2 : 고지대 동과 나머지 동의 중앙값 ----------
PANELS = [
    ('비율(%)', 100, '{:.1f}', [('밤 65세 이상 비율', '밤 65세 이상 비율'), ('낮 65세 이상 비율', '낮 65세 이상 비율'),
                               ('정류장 300 m 밖 비율(생활권 격자)', '정류장 300 m 밖(생활권 격자)'), ('마을버스 300 m 밖 비율(주거 건물)', '마을버스 300 m 밖(주거 건물)')], (0, 22)),
    ('개수(동 중앙값)', 1, '{:.0f}', [('정류장 수', '정류장 수'), ('마을 정류장 수', '마을 정류장 수'), ('노선 수', '노선 수')], (0, 36)),
    ('공급 잔차(양수 : 수요보다 공급이 많음)', 1, '{:+.3f}', [('공급 잔차 : 정류장(밤 인구 대비)', '정류장(밤 인구 대비)'), ('공급 잔차 : 마을 정류장(낮 65세 이상 대비)', '마을 정류장(낮 65세 이상 대비)'),
                                                          ('공급 잔차 : 정류장(낮 인구 대비)', '정류장(낮 인구 대비)')], (-0.25, 0.92)),
]
fig, axes = plt.subplots(3, 1, figsize=(7.2, 4.05), dpi=300, gridspec_kw=dict(height_ratios=[4, 3, 3]))
for ax, (title, mult, fmt, items, xlim) in zip(axes, PANELS):
    span = xlim[1] - xlim[0]
    for i, (key, lab) in enumerate(items):
        h, r = rows[key]['high'] * mult, rows[key]['rest'] * mult
        ax.plot([h, r], [i, i], color='#c9c7c0', lw=2, solid_capstyle='round', zorder=1)
        ax.plot(r, i, 'o', color=ORANGE, ms=6.5, mec=SURF, mew=1, zorder=2)
        ax.plot(h, i, 'o', color=BLUE, ms=6.5, mec=SURF, mew=1, zorder=3)
        pad = span * 0.018
        ax.text(h + (pad if h >= r else -pad), i, fmt.format(h), va='center', ha='left' if h >= r else 'right', fontsize=8)
        ax.text(r + (-pad if h >= r else pad), i, fmt.format(r), va='center', ha='right' if h >= r else 'left', fontsize=8, color=INK2)
        side(ax, 1.02, i, rows[key]['twoq'], color=INK)
    ax.set_yticks(range(len(items)), [x[1] for x in items], fontsize=8.6)
    ax.set_ylim(len(items) - 0.45, -0.6)
    ax.set_xlim(*xlim)
    if mult == 100:
        ax.set_xticks(range(0, 25, 5))
    ax.set_title(title, loc='left', fontsize=8.8, weight='bold', color=INK2, pad=3)
    side(ax, 1.02, -0.62, '두 집단 q', color=INK2, weight='bold', va='bottom')
    clean(ax)
    if xlim[0] < 0:
        ax.axvline(0, color=INK2, lw=0.9, zorder=0)
axes[0].legend(handles=[Line2D([], [], color=BLUE, marker='o', ms=6.5, mec=SURF, lw=0, label='고지대 동 중앙값'),
                        Line2D([], [], color=ORANGE, marker='o', ms=6.5, mec=SURF, lw=0, label='나머지 동 중앙값')],
               loc='lower right', bbox_to_anchor=(1.0, 1.0), ncol=2, frameon=False, fontsize=8.6, handletextpad=0.3, columnspacing=1.6)
fig.align_ylabels(axes)
fig.suptitle('Mann-Whitney U 양측 검정 : 고지대 동 vs 나머지 동(점은 각 집단의 중앙값)', x=0.01, y=0.99, ha='left', fontsize=9.8, weight='bold')
fig.tight_layout(pad=0.4, h_pad=0.5, rect=(0, 0, 0.9, 0.965))
fig.savefig(OUT / 'figA2_median_dumbbell.png', facecolor=SURF)
plt.close(fig)
print('그림 저장 :', OUT)
