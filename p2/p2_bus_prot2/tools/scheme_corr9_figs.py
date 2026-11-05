"""교재 데이터 상관 분석 보고서 그림 6개. scheme_corr9.py를 그대로 실행해 같은 값을 쓴다(숫자도 함께 출력된다).
사용법 : scheme_corr9_figs.py <그림 폴더>"""
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P2 = HERE.parents[1]
os.environ.setdefault('MPLCONFIGDIR', str(P2 / 'tools' / '_work' / 'mplconfig'))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
V = runpy.run_path(str(HERE / 'scheme_corr9.py'))

INK, MUTED, GRID, SURFACE = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
BLUE, ORANGE, GRAY = '#2a78d6', '#eb6834', '#9a9994'
plt.rcParams.update({'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 10.5, 'axes.edgecolor': GRID,
                     'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED, 'axes.titlesize': 12.5,
                     'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 150, 'savefig.bbox': 'tight'})
FOCUS_GU = ['중구', '강남구']


def tidy(ax, grid='both'):
    ax.grid(axis=grid, color=GRID, lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


# ① 9개 대표 값
m = V['m'].copy()
NAMES = ['1 유동 → 승차 (구×요일, r)', '2 업종 종사자 → 평일 출근 도착', '3 학원 수 → 10대 저녁 도착', '4 주점 수 → 심야 도착',
         '5 거주 인구 → 승차', '6 고령 비율 → 마을버스 승차 비율', '7 출퇴근 지수 → 승차÷하차', '8 이동 시간 → 이동 인구 (구 쌍)',
         '9 정류장 수 → 정류장당 승차 (노선)']
ys = np.arange(len(m))[::-1]
sig = m['q'] < .05
fig, ax = plt.subplots(figsize=(8.2, 4.3))
ax.axvline(0, color=MUTED, lw=1)
for yy, v in zip(ys, m['값']):
    ax.plot([0, v], [yy, yy], color=GRID, lw=2, zorder=1)
ax.scatter(m.loc[sig, '값'], ys[sig], s=75, color=BLUE, edgecolor=SURFACE, lw=1.5, zorder=3, label='보정 뒤 유의 (q < 0.05)')
ax.scatter(m.loc[~sig, '값'], ys[~sig], s=75, color=GRAY, marker='s', edgecolor=SURFACE, lw=1.5, zorder=3, label='유의하지 않음')
for yy, v in zip(ys, m['값']):
    ax.text(v + (.04 if v >= 0 else -.04), yy, f'{v:.2f}', va='center', ha='left' if v >= 0 else 'right', color=INK, fontsize=9.5)
ax.set_yticks(ys, NAMES, color=INK)
ax.set_xlim(-1, 1)
ax.set_xlabel('대표 상관 (1번은 구·요일 평균을 뺀 r, 나머지는 Spearman ρ)')
tidy(ax, 'x')
ax.spines['left'].set_visible(False)
ax.legend(loc='upper left', frameon=False)
ax.set_title('9개 중 7개가 보정 뒤에도 유의하지만, 7번은 폭이 좁고 9번은 예상과 반대다')
fig.savefig(OUT / '01_9개_대표값.png')
plt.close(fig)

# ② 분석 1
flow, board, wf2, wb2 = V['flow'], V['board'], V['wf2'], V['wb2']
WEEK = V['WEEK']
fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), gridspec_kw={'width_ratios': [1.05, 1]})
ax = axes[0]
fi, bi = flow.sum() / flow.sum()['월'], board.sum() / board.sum()['월']
ax.plot(WEEK, fi, color=BLUE, lw=2, marker='o', ms=7, mec=SURFACE, label='도착 유동')
ax.plot(WEEK, bi, color=ORANGE, lw=2, marker='s', ms=7, mec=SURFACE, label='버스 승차')
ax.text(6.2, fi['일'], f"유동 {fi['일']:.2f}", va='center', color=INK, fontsize=9.5)
ax.text(6.2, bi['일'], f"승차 {bi['일']:.2f}", va='center', color=INK, fontsize=9.5)
ax.set_xlim(-.3, 7.3)
ax.set_ylim(.5, 1.1)
ax.set_ylabel('월요일 = 1')
tidy(ax, 'y')
ax.legend(loc='lower left', frameon=False)
ax.set_title('서울 합계 : 주말에 승차가 더 크게 준다', fontsize=11)
ax = axes[1]
ax.axhline(0, color=GRID, lw=1)
ax.axvline(0, color=GRID, lw=1)
ax.scatter(wf2.values.ravel(), wb2.values.ravel(), s=26, color=BLUE, alpha=.65, edgecolor=SURFACE, lw=.5)
ax.set_xlabel('구·요일 평균을 뺀 log 도착 유동')
ax.set_ylabel('구·요일 평균을 뺀 log 승차')
tidy(ax)
ax.set_title(f"구 고유의 요일 변화 175점 : r = {V['r2']:.2f}", fontsize=11)
fig.tight_layout()
fig.savefig(OUT / '02_분석1_요일별_유동_승차.png')
plt.close(fig)

# ③ 구 단위 6개
t = V['t']
PANELS = [('2 종사자 → 평일 출근 도착', V['x2'], V['y2'], '업종 종사자 수(10개 업종, 천 명)', '평일 7–9시 W 도착(천 명)', 1e3, 1e3,
           '2 업종 종사자(10개) → 평일 7–9시 W 도착', {'영등포구', '서초구'}),
          ('3 학원 수 → 10대 저녁 도착', V['x3'], V['y3'], '일반 교과 학원 수', '10대 평일 16–22시 E 도착(천 명)', 1, 1e3,
           '3 학원 수 → 10대 평일 16–22시 E 도착', {'양천구', '송파구'}),
          ('4 주점 수 → 심야 도착', V['x4'], V['y4'], '기타주점 수', '23–4시 도착(천 명)', 1, 1e3,
           '4 주점 수 → 23–4시 도착', {'마포구', '송파구'}),
          ('5 거주 인구 → 승차', V['pop'], V['gu_tbl']['승차'], '거주 인구(만 명)', '하루 승차(천 명)', 1e4, 1e3,
           '5 거주 인구 → 승차', {'송파구', '성동구'}),
          ('6 고령 비율 → 마을버스 비율', V['gu_tbl']['고령 비율'] * 100, V['y6'] * 100, '65세 이상 비율(%)', '승차 중 마을버스 비율(%)', 1, 1,
           '6 65세 이상 비율 → 마을버스 승차 비율', {'송파구', '도봉구', '강북구'}),
          ('7 출퇴근 지수 → 승차÷하차', V['x7'], V['y7'], '출퇴근 지수', '승차 ÷ 하차', 1, 1,
           '7 출퇴근 지수 → 승차÷하차', {'관악구', '금천구'})]
SHIFT = {('2', '영등포구'): (-46, -2), ('4', '송파구'): (-36, 4), ('6', '강남구'): (-12, -15), ('7', '금천구'): (-34, 2)}
fig, axes = plt.subplots(2, 3, figsize=(11.4, 6.8))
for ax, (name, x, y, xl, yl, xs, ys_, key, extra) in zip(axes.ravel(), PANELS):
    x, y = x / xs, y / ys_
    other = ~x.index.isin(FOCUS_GU)
    ax.scatter(x[other], y[other], s=34, color=BLUE, edgecolor=SURFACE, lw=.8, zorder=3, label='다른 구')
    ax.scatter(x[~other], y[~other], s=46, color=ORANGE, marker='s', edgecolor=SURFACE, lw=.8, zorder=4, label='중구·강남구')
    for g in {*FOCUS_GU, *extra}:
        ax.annotate(g, (x[g], y[g]), xytext=SHIFT.get((name[0], g), (5, 4)), textcoords='offset points', fontsize=8.5, color=INK)
    ax.set_xlabel(xl, fontsize=9.5)
    ax.set_ylabel(yl, fontsize=9.5)
    ax.margins(.12)
    tidy(ax)
    ax.set_title(f"{name}\nρ = {t.loc[key, 'ρ']:.2f}, 중구·강남 뺀 ρ = {t.loc[key, '중구·강남 뺀 ρ']:.2f}", fontsize=10.5)
axes[0, 0].legend(loc='lower right', frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig(OUT / '03_구단위_분석2-7_산점도.png')
plt.close(fig)

# ④ 분석 4 : 심야 몫
x4, y4c, y4d = V['x4'], V['y4c'], V['y4d']
fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
for ax, y, name, rho, lab in [(axes[0], y4c, '심야 도착 ÷ 전체 도착', V['t'].loc['4-보조 주점 수 → 23–4시 몫(야간÷전체)', 'ρ'], {'관악구', '마포구', '종로구'}),
                              (axes[1], y4d, '집 뺀 심야 도착 ÷ 전체 도착', V['rho4d'], {'관악구', '마포구', '금천구'})]:
    other = ~x4.index.isin(FOCUS_GU)
    ax.scatter(x4[other], y[other] * 100, s=36, color=BLUE, edgecolor=SURFACE, lw=.8, zorder=3, label='다른 구')
    ax.scatter(x4[~other], y[~other] * 100, s=46, color=ORANGE, marker='s', edgecolor=SURFACE, lw=.8, zorder=4, label='중구·강남구')
    for g in {*FOCUS_GU, *lab}:
        ax.annotate(g, (x4[g], y[g] * 100), xytext=(5, 4), textcoords='offset points', fontsize=8.5, color=INK)
    ax.set_xlabel('기타주점 수')
    ax.set_ylabel(f'{name} (%)')
    ax.margins(.12)
    tidy(ax)
    ax.set_title(f'{name} : ρ = {rho:.2f}', fontsize=11)
axes[0].legend(loc='lower right', frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig(OUT / '04_분석4_주점_심야_몫.png')
plt.close(fig)

# ⑤ 분석 8
g = V['g']
fig, ax = plt.subplots(figsize=(7.4, 4))
ax.scatter(g['평균 시간'], g['하루 인원'], s=18, color=BLUE, alpha=.55, edgecolor=SURFACE, lw=.4, label='구 쌍(출발 → 도착) 600개')
xs_ = np.linspace(g['평균 시간'].min(), g['평균 시간'].max(), 50)
a, b = np.polyfit(np.log(g['평균 시간']), np.log(g['하루 인원']), 1)
ax.plot(xs_, np.exp(b) * xs_ ** a, color=ORANGE, lw=2, label=f'log–log 직선 (기울기 {a:.2f})')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xticks([15, 20, 25, 30, 35], ['15', '20', '25', '30', '35'])
ax.minorticks_off()
ax.set_yticks([100, 1000, 10000, 100000], ['100', '1,000', '10,000', '100,000'])
ax.set_xlabel('평균 이동 시간(분, 모든 교통수단, 로그 눈금)')
ax.set_ylabel('하루 이동 인구(명, 로그 눈금)')
tidy(ax)
ax.legend(loc='lower left', frameon=False)
ax.set_title(f"평균 이동 시간이 긴 구 쌍은 이동 인구가 크게 적다 (ρ = {V['obs8']:.2f})")
fig.savefig(OUT / '05_분석8_구쌍_이동시간.png')
plt.close(fig)

# ⑥ 분석 9
rt = V['rt']
q = pd.qcut(rt['정류장수'], 5)
med = rt.groupby(q, observed=True).agg(x=('정류장수', 'median'), y=('정류장당 승차', 'median'))
fig, ax = plt.subplots(figsize=(7.4, 4))
ax.scatter(rt['정류장수'], rt['정류장당 승차'], s=16, color=BLUE, alpha=.45, edgecolor=SURFACE, lw=.3, label='노선 607개')
ax.plot(med['x'], med['y'], color=ORANGE, lw=2, marker='s', ms=7, mec=SURFACE, label='정류장 수 5등분의 중앙값')
for xx, yy in zip(med['x'], med['y']):
    ax.annotate(f'{yy:.0f}', (xx, yy), xytext=(0, 9), textcoords='offset points', ha='center', fontsize=9, color=INK,
                bbox=dict(boxstyle='round,pad=0.15', fc=SURFACE, ec='none', alpha=.9))
ax.set_yscale('log')
ax.set_yticks([10, 100, 1000], ['10', '100', '1,000'])
ax.minorticks_off()
ax.set_xlabel('노선의 정류장 수(고유 ARS 번호)')
ax.set_ylabel('정류장당 하루 승차(명, 로그 눈금)')
tidy(ax)
ax.legend(loc='upper right', frameon=False)
ax.set_title(f"긴 노선이라고 정류장당 승차가 줄지 않는다 (ρ = {V['rrt'].loc['전체', 'ρ']:.2f})")
fig.savefig(OUT / '06_분석9_노선_정류장당_승차.png')
plt.close(fig)
print('그림 :', OUT)
