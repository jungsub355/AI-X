"""업종·유동량 상관 보고서 그림. biz_flow_corr.py·biz_flow_model.py의 CSV를 읽는다. 사용법 : biz_flow_figs.py <그림 폴더>"""
import os
import sys
from pathlib import Path

P2 = Path(__file__).resolve().parents[2]
WORK = P2 / 'tools' / '_work' / 'biz_flow'
os.environ.setdefault('MPLCONFIGDIR', str(P2 / 'tools' / '_work' / 'mplconfig'))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

INK, MUTED, GRID, SURFACE = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
BLUE, ORANGE = '#2a78d6', '#eb6834'
plt.rcParams.update({'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 10.5, 'axes.edgecolor': GRID,
                     'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': INK, 'axes.titlesize': 12.5,
                     'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 150, 'savefig.bbox': 'tight'})

df = pd.read_csv(WORK / 'biz_bus_gu_table.csv', index_col=0, encoding='utf-8-sig')
SHOPS = ['한식 일반', '커피', '주점', '육류', '부동산', '학원']
NAMES = {'한식 일반': '한식 일반', '커피': '커피전문점', '주점': '기타주점', '육류': '한식 육류', '부동산': '부동산 중개', '학원': '일반 교과 학원'}

# ① 업종별 : 유동량과의 상관 vs 인구와의 상관
rho = pd.DataFrame({'유동량': [stats.spearmanr(df[s], df['유동량'])[0] for s in SHOPS],
                    '거주인구': [stats.spearmanr(df[s], df['거주인구'])[0] for s in SHOPS]}, index=SHOPS)
fig, ax = plt.subplots(figsize=(7.4, 3.5))
ys = np.arange(len(SHOPS))[::-1]
for yy, s in zip(ys, SHOPS):
    ax.plot(rho.loc[s], [yy, yy], color=GRID, lw=2, zorder=1)
ax.scatter(rho['유동량'], ys, s=70, color=BLUE, edgecolor=SURFACE, lw=1.5, zorder=3, label='버스 유동량과의 ρ')
ax.scatter(rho['거주인구'], ys, s=70, color=ORANGE, marker='s', edgecolor=SURFACE, lw=1.5, zorder=3, label='거주인구와의 ρ')
for yy, s in zip(ys, SHOPS):
    a, b = rho.loc[s, '유동량'], rho.loc[s, '거주인구']
    ax.text(a + (0.025 if a >= b else -0.025), yy, f'{a:.2f}', va='center', ha='left' if a >= b else 'right', color=INK, fontsize=9.5)
    ax.text(b + (0.025 if b > a else -0.025), yy, f'{b:.2f}', va='center', ha='left' if b > a else 'right', color=INK, fontsize=9.5)
ax.set_yticks(ys, [NAMES[s] for s in SHOPS])
ax.set_xlim(0, 1)
ax.set_xlabel('구별 사업체 수와의 Spearman ρ (구 25개)')
ax.grid(axis='x', color=GRID, lw=.8)
ax.tick_params(length=0)
ax.spines['left'].set_visible(False)
ax.legend(loc='upper right', frameon=False)
ax.set_title('한식 일반·커피는 유동량과, 부동산·학원은 인구와 더 가깝다')
fig.savefig(OUT / '01_업종별_유동량_인구_상관.png')
plt.close(fig)

# ② 중점 4개 업종 산점도
FOCUS = ['한식 일반', '커피', '주점', '학원']
LABELS = {'강남구', '관악구', '강동구', '중구', '마포구', '양천구'}
SHIFT = {('주점', '관악구'): (-34, 3), ('주점', '중구'): (-24, -3), ('주점', '양천구'): (6, -12), ('학원', '중구'): (-6, 7),
         ('한식 일반', '강동구'): (6, -3), ('한식 일반', '마포구'): (6, -12), ('한식 일반', '양천구'): (-36, 3)}
fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.4), sharey=True)
for ax, s in zip(axes.flat, FOCUS):
    x, y = df[s], df['유동량'] / 10000
    ax.scatter(x, y, s=48, color=BLUE, edgecolor=SURFACE, lw=1.2, zorder=3)
    b, a = np.polyfit(x, y, 1)
    xx = np.array([x.min(), x.max()])
    ax.plot(xx, a + b * xx, color=MUTED, lw=1.2, ls='--', zorder=2)
    for g in LABELS:
        ax.annotate(g, (x[g], y[g]), xytext=SHIFT.get((s, g), (5, 4)), textcoords='offset points', fontsize=8.5, color=INK)
    r_s, p_s = stats.spearmanr(x, y)
    ax.set_title(f'{NAMES[s]}  (ρ = {r_s:.2f}, p = {p_s:.3f})', fontsize=11, fontweight='bold')
    ax.set_xlabel('사업체 수')
    ax.grid(color=GRID, lw=.8)
    ax.tick_params(length=0)
for ax in axes[:, 0]:
    ax.set_ylabel('하루 유동량 (승차+하차, 만 회)')
fig.tight_layout()
fig.savefig(OUT / '02_중점업종_산점도.png')
plt.close(fig)

# ③ 업종끼리의 상관
order = ['한식 일반', '육류', '커피', '주점', '부동산', '학원']
m = df[order].corr(method='spearman').iloc[1:, :-1]
fig, ax = plt.subplots(figsize=(5.2, 4.2))
mask = np.triu(np.ones_like(m, bool), k=1)
ax.imshow(np.ma.array(m, mask=mask), cmap='Blues', vmin=0, vmax=1)
ax.set_xticks(range(5), [NAMES[s] for s in order[:-1]], rotation=35, ha='right')
ax.set_yticks(range(5), [NAMES[s] for s in order[1:]])
for i in range(5):
    for j in range(i + 1):
        ax.text(j, i, f'{m.iloc[i, j]:.2f}', ha='center', va='center', fontsize=10, color='white' if m.iloc[i, j] > .6 else INK)
ax.tick_params(length=0)
for sp in ax.spines.values():
    sp.set_visible(False)
ax.set_xticks(np.arange(-.5, 5), minor=True)
ax.set_yticks(np.arange(-.5, 5), minor=True)
ax.grid(which='minor', color=SURFACE, lw=2)
ax.tick_params(which='minor', length=0)
ax.set_title('구별 사업체 수의 업종 간 Spearman ρ')
fig.savefig(OUT / '03_업종간_상관.png')
plt.close(fig)

# ④ 모델 비교
s = pd.read_csv(WORK / 'biz_model_summary.csv', index_col=0, encoding='utf-8-sig')
pick = {'1 인구': '인구', '2 인구+지수4': '인구 + 지수(4개 업종)', '2b 인구+지수3': '인구 + 지수(학원 제외 3개)',
        '3 인구+지수4+부동산잔차': '인구 + 지수(4개) + 부동산 잔차', 'S1 정류장': '정류장 수', 'S3 정류장+지수3': '정류장 수 + 지수(3개)',
        'S4 인구+정류장+지수3': '인구 + 정류장 수 + 지수(3개)'}
t = s.loc[list(pick)]
fig, ax = plt.subplots(figsize=(7.4, 3.6))
ys = np.arange(len(t))[::-1]
for yy, (_, row) in zip(ys, t.iterrows()):
    ax.plot([row['LOO R²'], row['R²']], [yy, yy], color=GRID, lw=2, zorder=1)
ax.scatter(t['R²'], ys, s=70, color=BLUE, edgecolor=SURFACE, lw=1.5, zorder=3, label='R² (맞춘 자료 그대로)')
ax.scatter(t['LOO R²'], ys, s=70, color=ORANGE, marker='s', edgecolor=SURFACE, lw=1.5, zorder=3, label='LOO R² (구를 빼고 예측)')
for yy, (_, row) in zip(ys, t.iterrows()):
    ax.text(row['R²'] + .012, yy, f"{row['R²']:.2f}", va='center', color=INK, fontsize=9.5)
    ax.text(row['LOO R²'] - .012, yy, f"{row['LOO R²']:.2f}", va='center', ha='right', color=INK, fontsize=9.5)
ax.axvline(0, color=MUTED, lw=1)
ax.set_yticks(ys, list(pick.values()))
ax.set_xlim(-.14, .56)
ax.grid(axis='x', color=GRID, lw=.8)
ax.tick_params(length=0)
ax.spines['left'].set_visible(False)
ax.legend(loc='upper right', frameon=False, fontsize=9.5)
ax.set_title('log 유동량 설명력 : 인구보다 상권 지수와 정류장 수')
fig.savefig(OUT / '04_모델_비교.png')
plt.close(fig)

# ⑤ 구별 잔차
res = pd.read_csv(WORK / 'biz_model_residuals.csv', index_col=0, encoding='utf-8-sig')['S3 잔차'].sort_values()
pct = (np.exp(res) - 1) * 100
fig, ax = plt.subplots(figsize=(7.0, 6.4))
ax.barh(pct.index, pct, height=.72, color=[BLUE if v >= 0 else ORANGE for v in pct], edgecolor=SURFACE, lw=1)
for i, v in enumerate(pct):
    ax.text(v + (1.2 if v >= 0 else -1.2), i, f'{v:+.0f}%', va='center', ha='left' if v >= 0 else 'right', fontsize=9, color=INK)
ax.axvline(0, color=MUTED, lw=1)
ax.set_xlim(pct.min() - 11, pct.max() + 11)
ax.set_ylim(-.7, len(pct) - .3)
ax.set_xlabel('모델(정류장 수 + 상권 지수) 예측과 실제 유동량의 차이')
ax.grid(axis='x', color=GRID, lw=.8)
ax.set_axisbelow(True)
ax.tick_params(length=0)
ax.spines['left'].set_visible(False)
ax.set_title('예측보다 유동량이 많은 구, 적은 구')
fig.savefig(OUT / '05_구별_잔차.png')
plt.close(fig)
print('저장 :', OUT)
