# 최종발표용 노트북 맨 아래 '추가 분석들' 셀에 붙여넣을 코드
# - 이 파일은 단독 실행용이 아님. 노트북 커널에 이미 있는 변수/모듈을 그대로 사용함
#   (merge_fixed, holidays, CARTO_KEY, pd, np, plt, sb, fo, stats, Annotator)
# - '# %%' 한 덩어리 = 코드 셀 하나. 각 마크다운 셀 바로 아래에 새 코드 셀로 붙여넣기
# - 셀 번호 = 각 코드가 들어갈 '마크다운 셀'의 현재 노트북 번호 (1부터, 마크다운 포함)


# %% [셀 184 '전체 호선 중 승하자총승객수 top 5역' 아래]
# top5 역 비교 함수 (아래 세 셀에서도 사용 -> 이 셀을 먼저 실행해야 함)
# 방식: 5번 문항과 같음. 같은 날짜에 5개 역이 함께 관측되는 '대응 설계'
#   -> Shapiro(날짜별 차이) -> Friedman -> 1위 vs 나머지 Wilcoxon 부호순위(단측) + Bonferroni
# 공휴일은 이상치라 제외, 환승역은 같은 역명의 노선을 합산
station_lines = merge_fixed.groupby('역명')['노선명'].unique()   # 역별 지나가는 노선 (환승역 표시용)

def top5_test(df, value_col, title, top_k=5):
    daysum = df.groupby(['역명', '사용일자'])[value_col].sum().unstack('역명')   # 행=날짜, 열=역
    daysum = daysum[~daysum.index.isin(holidays)]
    topk = daysum.mean().nlargest(top_k)                       # 일평균 상위 k개 역
    top_df = daysum[topk.index].dropna()
    top1, others = topk.index[0], list(topk.index[1:])

    print(f"[{title}] 일평균 {value_col} 상위 {top_k}개 역 (공휴일 제외, 비교 날짜 {len(top_df)}일)")
    for s, v in topk.items():
        lines = ', '.join(sorted(station_lines[s]))
        print(f"  {s} ({lines}): {v:,.0f}명")

    # 정규성 검정: 대응 설계라 '같은 날짜끼리의 차이'를 봄
    print()
    for s in others:
        r = stats.shapiro(top_df[top1] - top_df[s])
        print(f"Shapiro {top1}-{s} -> W: {r.statistic:.6f}, p-value: {r.pvalue:.6f} {'정규성 O' if r.pvalue >= 0.05 else '정규성 X'}")

    # 본 검정: Friedman
    fr = stats.friedmanchisquare(*[top_df[s] for s in topk.index])
    print(f"\nFriedman -> chi2: {fr.statistic:.3f}, p-value: {fr.pvalue:.4g}\n")

    # 사후검정: 1위 vs 나머지 (Wilcoxon 단측 + Bonferroni)
    n_cmp = len(others)
    plist = []
    for s in others:
        _, prob = stats.wilcoxon(top_df[top1], top_df[s], alternative='greater')   # H1: 1위 역 > 해당 역
        prob_adj = min(prob * n_cmp, 1.0)
        marked = '차이 있음' if prob_adj < 0.05 else ''
        print(f"{top1} > {s}: p={prob:.4f}, 보정 p={prob_adj:.4f} {marked}")
        plist.append(prob_adj)

    # 그래프: 일평균 + 표준편차, 1위 vs 나머지 유의성 (ns도 표시)
    long = top_df.reset_index().melt(id_vars='사용일자', var_name='역명', value_name=value_col)
    order = list(topk.index)
    plt.figure(figsize=(10, 5))
    ax = sb.barplot(data=long, x='역명', y=value_col, order=order,
                    estimator='mean', errorbar='sd', capsize=0.2)
    annot = Annotator(ax, [(top1, s) for s in others], data=long, x='역명', y=value_col, order=order)
    annot.configure(text_format='star', loc='inside', hide_non_significant=False)
    annot.set_pvalues(plist)   # 이미 Bonferroni 보정한 값
    annot.annotate()
    plt.title(f'{title}: 일평균 {value_col} 상위 {top_k}개 역')
    plt.show()

    # 결과 해석
    print('[결과 해석]')
    gap = (topk.iloc[0] / topk.iloc[1] - 1) * 100
    print(f"- 수치상 1위: {top1} (일평균 {topk.iloc[0]:,.0f}명), 2위 {others[0]}보다 {gap:.1f}% 많음")
    if fr.pvalue < 0.05:
        print(f"- Friedman: 상위 {top_k}개 역 사이에 유의한 차이가 있음 (p={fr.pvalue:.4g})")
    else:
        print(f"- Friedman: 상위 {top_k}개 역 사이에 유의한 차이를 확인하지 못함 (p={fr.pvalue:.4g})")
    not_sig = [s for s, p in zip(others, plist) if p >= 0.05]
    if not_sig:
        print(f"- {top1}보다 유의하게 적다고 할 수 없는 역: {', '.join(not_sig)} "
              f"-> {top1}을 단독 1위로 단정하기 어려움 (통계적으로는 공동 상위권)")
    else:
        print(f"- {top1}은 나머지 {len(others)}개 역 모두보다 유의하게 많음 -> 단독 1위로 볼 수 있음")
    transfer = [s for s in topk.index if len(station_lines[s]) > 1]
    if transfer:
        print(f"- 참고: 환승역({', '.join(transfer)})은 여러 노선의 기록을 합친 값")

    return {'topk': topk, 'top1': top1, 'others': others, 'plist': plist, 'friedman': fr}


res_total = top5_test(merge_fixed, '승하자총승객수', '전체 역')


# %% [셀 186 '전체 역 중 가장 승객이 많이 타는 승차역' 아래]
# 승차만 고려한 top5 역 비교 (top5_test는 셀 185 코드에서 정의)
res_on = top5_test(merge_fixed, '승차총승객수', '전체 역 승차')


# %% [셀 188 '2호선 역 중 가장 승객이 많이 타는 승차역' 아래]
# 2호선 기록만 사용한 승차 top5 역 비교 (top5_test는 셀 185 코드에서 정의)
# - 환승역은 2호선으로 기록된 승하차만 포함됨 (다른 노선으로 기록된 분은 빠짐)
# - 8번 문항처럼 2호선'만' 지나가는 역으로 좁히고 싶으면 아래 주석 두 줄을 사용
line2 = merge_fixed[merge_fixed['노선명'] == '2호선']
# transfer_2 = [s for s in line2['역명'].unique() if len(station_lines[s]) > 1]
# line2 = line2[~line2['역명'].isin(transfer_2)]
res_on2 = top5_test(line2, '승차총승객수', '2호선 승차')


# %% [셀 189 '1호선 중 하차를 가장 많이 하는 역' 아래]
# 1호선 기록만 사용한 하차 top5 역 비교 (top5_test는 셀 185 코드에서 정의)
# - 환승역은 1호선으로 기록된 승하차만 포함됨 (다른 노선으로 기록된 분은 빠짐)
# - 7번 문항 셀 129처럼 환승역을 아예 빼고 보고 싶으면 아래 주석 두 줄을 사용
line1 = merge_fixed[merge_fixed['노선명'] == '1호선']
# transfer_1 = [s for s in line1['역명'].unique() if len(station_lines[s]) > 1]
# line1 = line1[~line1['역명'].isin(transfer_1)]
res_off1 = top5_test(line1, '하차총승객수', '1호선 하차')


# %% [셀 191 '공휴일 앞 뒤 날짜' 아래]
# 연휴 전날·다음날의 이용객은 같은 요일의 평소 날과 다를까?
# 비교 기준 '요일비' = 그날 승하자총승객수 / 같은 요일 평소 평일의 평균
#   -> 요일 효과(금요일이 원래 많은 것 등)를 빼고 비교하기 위함
day_h = merge_fixed.groupby(['사용일자', '요일'], as_index=False)['승하자총승객수'].sum()

off_h = set(holidays)
is_off = lambda d: d.dayofweek >= 5 or d in off_h      # 주말 또는 공휴일
one = pd.Timedelta(days=1)

before_h, after_h = set(), set()
for h in holidays:
    if h.dayofweek >= 5:                 # 주말 공휴일은 평일 휴무가 늘지 않으므로 제외
        continue
    s = e = h
    while is_off(s - one): s -= one      # 이어진 휴무의 첫날
    while is_off(e + one): e += one      # 이어진 휴무의 마지막 날
    before_h.add(s - one)                # 휴무 직전 평일
    after_h.add(e + one)                 # 휴무 직후 평일

day_h['구분'] = '평소'
day_h.loc[day_h['사용일자'].isin(holidays), '구분'] = '공휴일'
day_h.loc[day_h['사용일자'].isin(list(before_h)), '구분'] = '연휴 전날'
day_h.loc[day_h['사용일자'].isin(list(after_h)), '구분'] = '연휴 다음날'

weekday_h = day_h['사용일자'].dt.dayofweek < 5          # 평일만 비교 (주말 공휴일 5/12 제외)
base_h = day_h[(day_h['구분'] == '평소') & weekday_h].groupby('요일')['승하자총승객수'].mean()
day_h['요일비'] = day_h['승하자총승객수'] / day_h['요일'].map(base_h)

# 해당 날짜 확인
h_table = day_h[day_h['구분'] != '평소'].sort_values('사용일자')[['사용일자', '요일', '구분', '요일비']]
print(h_table.round({'요일비': 3}).to_string(index=False))

# 검정: 전날/다음날 vs 평소 평일 (Mann-Whitney 양측, Bonferroni 2회)
ref_h = day_h.loc[(day_h['구분'] == '평소') & weekday_h, '요일비']
h_groups = ['연휴 전날', '연휴 다음날']
h_plist = []
for g in h_groups:
    x = day_h.loc[day_h['구분'] == g, '요일비']
    _, p = stats.mannwhitneyu(x, ref_h, alternative='two-sided')
    p_adj = min(p * len(h_groups), 1.0)
    mark = '차이 있음' if p_adj < 0.05 else ''
    print(f"{g} (n={len(x)}) vs 평소 (n={len(ref_h)}): 중앙값 {x.median():.3f} vs {ref_h.median():.3f}, p={p:.4f}, 보정 p={p_adj:.4f} {mark}")
    h_plist.append(p_adj)

# 그래프: 평소 / 전날 / 다음날 / 공휴일(참고용) 요일비
h_order = ['평소', '연휴 전날', '연휴 다음날', '공휴일']
h_plot = day_h[weekday_h]

plt.figure(figsize=(10, 6))
hplot = sb.barplot(data=h_plot, x='구분', y='요일비', order=h_order,
                   estimator='mean', errorbar='sd', capsize=0.2)
sb.stripplot(data=h_plot, x='구분', y='요일비', order=h_order, color='black', size=4, ax=hplot)   # 표본이 적어 점도 함께 표시
hplot.axhline(1, color='gray', linestyle='--', linewidth=1)   # 1 = 같은 요일 평소 수준

annot = Annotator(hplot, [('평소', g) for g in h_groups], data=h_plot, x='구분', y='요일비', order=h_order)
annot.configure(text_format='star', loc='inside', hide_non_significant=False)   # ns도 표시
annot.set_pvalues(h_plist)
annot.annotate()
plt.title('연휴 전날·다음날의 요일비 (같은 요일 평소 평일 = 1)')
plt.show()

# 결과 해석
print('[결과 해석]')
for g, p_adj in zip(h_groups, h_plist):
    x = day_h.loc[day_h['구분'] == g, '요일비']
    diff = (x.median() - 1) * 100
    direction = '많았음' if diff > 0 else '적었음'
    if p_adj < 0.05:
        print(f"- {g}: 같은 요일 평소 평균보다 중앙값 기준 {abs(diff):.1f}% {direction}. "
              f"통계적으로 유의함 (보정 p={p_adj:.4f})")
    else:
        print(f"- {g}: 같은 요일 평소 평균보다 중앙값 기준 {abs(diff):.1f}% {direction}. "
              f"하지만 유의하지 않음 (보정 p={p_adj:.4f}, n={len(x)}) -> 평소와 다르다고 말할 근거 부족")
hol_ratio = day_h.loc[(day_h['구분'] == '공휴일') & weekday_h, '요일비']
print(f"- 참고: 평일 공휴일은 같은 요일 평소의 약 {hol_ratio.median() * 100:.0f}% 수준 (중앙값, n={len(hol_ratio)})")
if all(p >= 0.05 for p in h_plist):
    print("- 정리: 연휴 전날·다음날은 평소와 유의한 차이를 확인하지 못함 (표본이 작아 검정력이 낮다는 점도 함께 언급할 것)")


# %% [셀 193 '각 호선별 이용량 비교' 아래]
# merge_fixed의 전체 노선별 하루 승하자총승객수 비교 (공휴일 제외)
# 같은 날짜에 모든 노선이 함께 관측되므로 '대응 설계' -> Friedman + Wilcoxon (5번 문항 역 비교와 같은 방식)
mf_lines = merge_fixed
line_day = mf_lines.groupby(['사용일자', '노선명'])['승하자총승객수'].sum().unstack('노선명')   # 행=날짜, 열=노선
line_day = line_day[~line_day.index.isin(holidays)]

# 기록이 빠진 날이 있는 노선 확인 (Friedman은 모든 노선의 값이 있는 날만 쓸 수 있음)
missing = line_day.isna().sum()
if missing.any():
    print('기록이 빠진 날 수:\n', missing[missing > 0], '\n')
line_day = line_day.dropna()
print(f'비교에 쓴 날짜: {len(line_day)}일, 노선: {line_day.shape[1]}개\n')

n_station = mf_lines.groupby('노선명')['역명'].nunique()
line_summary = pd.DataFrame({
    '역 수': n_station,
    '일평균 승하자총승객수': line_day.mean(),
}).dropna()
line_summary['역당 일평균'] = line_summary['일평균 승하자총승객수'] / line_summary['역 수']   # 역이 많은 호선이 유리한 점 보정
line_summary = line_summary.sort_values('일평균 승하자총승객수', ascending=False)
print(line_summary.round(0), '\n')

order_l = list(line_summary.index)
top_l, others_l = order_l[0], order_l[1:]

# 정규성 검정: 대응 설계라 '같은 날짜끼리의 차이'를 봄 (노선이 많아 불합격 쌍만 출력)
shapiro_fail = []
for l in others_l:
    r = stats.shapiro(line_day[top_l] - line_day[l])
    if r.pvalue < 0.05:
        shapiro_fail.append(l)
print(f"Shapiro: {top_l}과의 차이가 정규성 불합격인 노선 {len(shapiro_fail)}/{len(others_l)}개 -> {shapiro_fail}")
print("-> 하나라도 불합격이면 비모수 검정(Friedman) 사용")

# 본 검정: Friedman
fr_l = stats.friedmanchisquare(*[line_day[l] for l in order_l])
print(f"\nFriedman -> chi2: {fr_l.statistic:.3f}, p-value: {fr_l.pvalue:.4g}\n")

# 사후검정: 1위 호선 vs 나머지 (Wilcoxon 부호순위, 단측 + Bonferroni)
n_cmp = len(others_l)
line_plist = []
for l in others_l:
    _, prob = stats.wilcoxon(line_day[top_l], line_day[l], alternative='greater')   # H1: 1위 호선 > 해당 호선
    prob_adj = min(prob * n_cmp, 1.0)
    marked = '차이 있음' if prob_adj < 0.05 else ''
    print(f"{top_l} > {l}: p={prob:.4f}, 보정 p={prob_adj:.4f} {marked}")
    line_plist.append(prob_adj)

# 그래프: 위 = 노선 전체 일평균(+1위 대비 유의성), 아래 = 역당 일평균
# 노선이 많아 괄호(Annotator) 대신 각 막대 위에 '1위 노선보다 유의하게 적은지'를 별표로 표시
def p_to_star(p):
    return '****' if p <= 1e-4 else '***' if p <= 1e-3 else '**' if p <= 1e-2 else '*' if p <= 0.05 else 'ns'

line_long = line_day.reset_index().melt(id_vars='사용일자', var_name='노선명', value_name='승하자총승객수')
per_station = line_summary['역당 일평균'].sort_values(ascending=False)
line_p = dict(zip(others_l, line_plist))

fig_l, axes_l = plt.subplots(2, 1, figsize=(max(12, len(order_l) * 0.8), 12))
sb.barplot(data=line_long, x='노선명', y='승하자총승객수', order=order_l,
           estimator='mean', errorbar='sd', capsize=0.2, ax=axes_l[0])
top_y = line_day[order_l].mean() + line_day[order_l].std()      # 막대 + 표준편차 끝
pad = top_y.max() * 0.01
for i, l in enumerate(order_l):
    label = '1위' if l == top_l else p_to_star(line_p[l])
    axes_l[0].text(i, top_y[l] + pad, label, ha='center', va='bottom', fontsize=9)
axes_l[0].set_title(f'노선별 일평균 승하자총승객수 (공휴일 제외, 별표 = {top_l} 대비 유의하게 적음)')
axes_l[0].tick_params(axis='x', rotation=45)

sb.barplot(x=per_station.index, y=per_station.values, order=per_station.index, ax=axes_l[1])
axes_l[1].set_title('노선별 역당 일평균 승하자총승객수')
axes_l[1].set_xlabel('노선명')
axes_l[1].set_ylabel('역당 승하자총승객수')
axes_l[1].tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.show()

# 결과 해석
print('[결과 해석]')
total = line_summary['일평균 승하자총승객수']
print(f"- 일평균 승하자총승객수 상위 3개 노선: "
      + ', '.join(f"{l} ({total[l]:,.0f}명)" for l in order_l[:3]))
print(f"- 하위 3개 노선: " + ', '.join(f"{l} ({total[l]:,.0f}명)" for l in order_l[-3:]))
if fr_l.pvalue < 0.05:
    print(f"- Friedman: 노선 간 일별 이용객 차이가 유의함 (p={fr_l.pvalue:.4g})")
else:
    print(f"- Friedman: 노선 간 유의한 차이를 확인하지 못함 (p={fr_l.pvalue:.4g})")
not_sig = [l for l in others_l if line_p[l] >= 0.05]
if not_sig:
    print(f"- {top_l}보다 유의하게 적다고 할 수 없는 노선: {', '.join(not_sig)} -> {top_l}을 단독 1위로 단정하기 어려움")
else:
    print(f"- {top_l}은 나머지 {len(others_l)}개 노선 모두보다 유의하게 많음 -> 단독 1위로 볼 수 있음")
print(f"- 역당 일평균 상위 3개 노선: "
      + ', '.join(f"{l} ({per_station[l]:,.0f}명/역, {int(line_summary.loc[l, '역 수'])}개 역)" for l in per_station.index[:3]))
if per_station.index[0] != top_l:
    print(f"- 합계 1위({top_l})와 역당 1위({per_station.index[0]})가 다름 -> 합계 순위에는 노선의 역 수 차이가 크게 작용함")
print("- 주의: 환승역 승하차는 기록된 노선명 기준으로 합산되며, 지하철 안에서 갈아탄 이동은 데이터에 없음 "
      "-> '노선 이용량'이 아니라 '해당 노선 역들의 승하차 합계'로 표현할 것")


# %% [셀 195 'folium 지도' 아래]
# merge_fixed의 모든 역을 지도에 표시하고, 역별 일평균 승하자총승객수를 색으로 표시
import branca.colormap as cm   # folium 설치 시 함께 설치되는 패키지

# 1) 같은 이름인데 실제로는 다른 곳에 있는 역 찾기 (노선별 좌표가 약 1km 이상 차이)
#    -> 이런 역은 '역명(노선명)'으로 나눠서 표시. 나머지 역은 환승역이어도 하나로 합침
st_line = merge_fixed.groupby(['역명', '노선명'], as_index=False)[['위도', '경도']].first()
spread = st_line.groupby('역명')[['위도', '경도']].agg(lambda s: s.max() - s.min())
far = spread[(spread['위도'] > 0.01) | (spread['경도'] > 0.01)].index
print('이름이 같지만 위치가 다른 역:', list(far))

mf_map = merge_fixed[['역명', '노선명', '사용일자', '승하자총승객수', '위도', '경도']].copy()
mf_map['지점'] = mf_map['역명']
mf_map.loc[mf_map['역명'].isin(far), '지점'] = mf_map['역명'] + '(' + mf_map['노선명'] + ')'

# 2) 지점별 일평균 승하자총승객수 (환승역은 노선 합산 후 날짜별 평균), 좌표는 노선별 좌표의 평균
st_map = mf_map.groupby(['지점', '사용일자'])['승하자총승객수'].sum().groupby('지점').mean().rename('일평균').to_frame()
st_info = mf_map.groupby('지점').agg(위도=('위도', 'mean'), 경도=('경도', 'mean'),
                                     노선=('노선명', lambda s: ', '.join(sorted(s.unique()))))
st_map = st_map.join(st_info).sort_values('일평균')   # 작은 값부터 그려서 큰 역이 위에 보이도록
print(f'표시할 역(지점) 수: {len(st_map)}')

# 3) 색 구간: 이용객 분포가 한쪽으로 크게 치우쳐 있어 분위수(하위 20%씩 + 상위 10%)로 나눔
bins = st_map['일평균'].quantile([0, .2, .4, .6, .8, .9, 1]).tolist()
colormap = cm.StepColormap(['#ffffb2', '#fed976', '#feb24c', '#fd8d3c', '#f03b20', '#bd0026'],
                           index=bins, vmin=bins[0], vmax=bins[-1],
                           caption='역별 일평균 승하자총승객수 (분위수 구간)')

# 4) 지도 (8번 문항과 같은 CARTO 타일 + 내 API 키. CARTO_KEY는 8번 문항 셀에서 load_dotenv로 읽어 둔 값)
m_all = fo.Map(
    location=[37.5665, 126.9780],
    zoom_start=11,
    tiles=f'https://basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={CARTO_KEY}',
    attr='&copy; OpenStreetMap contributors &copy; CARTO'   # 직접 URL을 넣을 때는 필수
)
for name, r in st_map.iterrows():
    c = colormap(r['일평균'])
    fo.CircleMarker(
        location=[r['위도'], r['경도']],
        radius=5,
        color=c, weight=1,
        fill=True, fill_color=c, fill_opacity=0.9,
        tooltip=f"{name} ({r['노선']})",                                  # 마우스를 올리면 나오는 글자
        popup=f"{name}<br>{r['노선']}<br>일평균 {r['일평균']:,.0f}명",     # 클릭하면 나오는 말풍선
    ).add_to(m_all)
colormap.add_to(m_all)
m_all.fit_bounds([[st_map['위도'].min(), st_map['경도'].min()],
                  [st_map['위도'].max(), st_map['경도'].max()]])   # 모든 역이 보이게 범위 조정

# 결과 해석 (지도는 셀 맨 아래에 표시됨)
print('[결과 해석]')
top10 = st_map.sort_values('일평균', ascending=False).head(10)
print('- 일평균 승하자총승객수 상위 10개 역:')
for name, r in top10.iterrows():
    print(f"    {name} ({r['노선']}): {r['일평균']:,.0f}명")
print(f"- 상위 10% 기준선: 일평균 {bins[-2]:,.0f}명 이상 (가장 진한 색, {(st_map['일평균'] >= bins[-2]).sum()}개 역)")
med, mx = st_map['일평균'].median(), st_map['일평균'].max()
print(f"- 중앙값 역은 일평균 {med:,.0f}명, 1위 역은 그 약 {mx / med:.0f}배")
top10_share = top10['일평균'].sum() / st_map['일평균'].sum() * 100
print(f"- 상위 10개 역({10 / len(st_map) * 100:.1f}%)이 전체 역 일평균 합계의 {top10_share:.1f}%를 차지")
print("- 진한 색 역이 지도에서 어디에 모여 있는지는 지도를 보고 직접 확인할 것")

# m_all.save('subway_all_stations.html')   # 파일로 저장하려면 주석 해제
m_all
