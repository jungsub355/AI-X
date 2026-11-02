"""노트북 코드 셀 모음. 키 = 셀 이름, 값 = 소스. 마크다운은 cells_md.py, 순서는 build_nb.py."""

C = {}


def cell_label(kind, src, n):
    """노트북에 넣을 때 셀 맨 위에 셀 번호(1부터, VS Code 순서)를 단다. 코드 = 주석 '# [셀 n]', 마크다운 = 글 '[셀 n]'.
    셀 정의(C·M)에는 번호를 넣지 않고 빌드할 때 붙인다(셀을 넣거나 빼도 번호가 저절로 맞는다). build_nb.py·build_nb02.py·verify_nb.py가 쓴다."""
    return f'# [셀 {n}]\n{src}' if kind == 'code' else f'[셀 {n}]\n\n{src}'

C['setup'] = r'''from pathlib import Path
import re

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

plt.rc('font', family='Malgun Gothic')
plt.rc('axes', unicode_minus=False)
sns.set_theme(font='Malgun Gothic', rc={'axes.unicode_minus': False}, style='whitegrid')
pd.set_option('display.max_columns', 30)
pd.set_option('display.width', 200)

BASE = Path.cwd()
SCHEME = BASE.parent / 'scheme'      # 교재 자료만 쓴다 (p2/rawfiles의 외부 자료는 읽지 않는다)

GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']   # ARS번호 앞 두 자리 01~25 순서
GU_CODE = {11000 + 10 * (i + 1): gu for i, gu in enumerate(GU)}   # 생활이동 구 코드 11010~11250
N_DAYS, N_WEEKDAYS = 30, 21          # 2022년 4월 : 30일, 평일 21일 (공휴일 없음)
WEEKDAYS = ['월', '화', '수', '목', '금']
STAR = 1.5                           # 생활이동 '*'(3명 미만)는 1.5명으로 둔다
TOP_N = 5                            # 주제마다 선별하는 구 수'''

C['bus'] = r'''bus_all = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                      dtype={'버스정류장ARS번호': str, '노선번호': str})
bus_all = bus_all[bus_all['버스정류장ARS번호'] != '~'].copy()     # '~' = 가상 기점·종점(차고지)
bus_all['앞두자리'] = bus_all['버스정류장ARS번호'].str[:2].astype(int)
assert bus_all['사용일자'].nunique() == N_DAYS


def route_type(no):
    """노선번호 규칙으로 유형을 나눈다(데이터에 유형 열이 없다)."""
    if no.startswith('N'):
        return '심야'
    if re.match(r'^[가-힣]+\d+', no):
        return '마을'
    if re.fullmatch(r'\d{3}[A-Z]?', no):
        return '간선'
    if re.fullmatch(r'9\d{3}[A-Z]?', no):
        return '광역'
    if re.fullmatch(r'\d{4}[A-Z]?', no):
        return '지선'
    return '기타'


bus_all['유형'] = bus_all['노선번호'].map(route_type)
# 서울 밖(ARS 앞 두 자리 26 이상) 정류장에도 서는 노선 : 주제 8에서 쓴다
outside_routes = set(bus_all.loc[bus_all['앞두자리'] > 25, '노선번호'])

bus = bus_all[bus_all['앞두자리'].between(1, 25)].copy()       # 서울 정류장만
bus['자치구'] = bus['앞두자리'].map(lambda i: GU[i - 1])
stop_route = bus.drop_duplicates(['버스정류장ARS번호', '노선번호'])[['자치구', '버스정류장ARS번호', '노선번호', '유형']]

print(f"서울 정류장 행 {len(bus):,}개 (서울 밖 정류장 행 {(bus_all['앞두자리'] > 25).sum():,}개 제외)")
print('노선 유형별 노선 수 :', stop_route.drop_duplicates('노선번호')['유형'].value_counts().to_dict())
print('심야(N) 노선 :', ', '.join(sorted(stop_route.loc[stop_route['유형'] == '심야', '노선번호'].unique())))'''

C['supply'] = r'''station_list = pd.read_csv(SCHEME / '1.1 bus_station.csv', encoding='utf-8-sig', dtype={'ARS-ID': str})
st_pre = station_list['ARS-ID'].str[:2].astype(int)
print(f"정류장 목록(1.1 bus_station.csv) {len(station_list):,}개, ARS 앞 두 자리 {st_pre.min():02d}~{st_pre.max():02d}")
station_list['자치구'] = st_pre.map(lambda i: GU[i - 1] if 1 <= i <= 25 else None)

supply = pd.DataFrame({
    '정류장 수': station_list.groupby('자치구').size(),                         # 교재 정류장 목록 기준
    '운행 정류장 수': stop_route.groupby('자치구')['버스정류장ARS번호'].nunique(),  # 4월 승하차 기록이 있는 정류장
    '노선 수': stop_route.groupby('자치구')['노선번호'].nunique(),
    '하루 승차': bus.groupby('자치구')['승차총승객수'].sum() / N_DAYS,
}).reindex(GU)
for t in ['심야', '마을', '간선', '지선', '광역']:
    s = stop_route[stop_route['유형'] == t]
    supply[f'{t} 노선 수'] = s.groupby('자치구')['노선번호'].nunique().reindex(GU, fill_value=0)
    supply[f'{t} 정류장 수'] = s.groupby('자치구')['버스정류장ARS번호'].nunique().reindex(GU, fill_value=0)

rho, _ = stats.spearmanr(supply['정류장 수'], supply['운행 정류장 수'])
print(f"정류장 목록 vs 운행 정류장 : 합계 {supply['정류장 수'].sum():,} vs {supply['운행 정류장 수'].sum():,}, 구 순위 ρ = {rho:.3f}")
supply.astype(int).sort_values('노선 수')'''

C['mv'] = r'''# 1.44GB를 한 번만 읽으며 두 가지를 모은다(약 1~2분).
#   arr : 서울 구에 도착한 이동 (요일 × 도착시간 × 도착 구 × 출발 구분 × 나이 × 이동유형)
#   od  : 출발 구 × 도착 구 × 요일 × 도착시간의 인원과 이동 시간 합 (서울 밖은 0)
SEOUL = (11010, 11250)
ARR_KEYS = ['요일', '도착시간', '도착', '출발구분', '나이', '이동유형']
OD_KEYS = ['요일', '도착시간', '출발', '도착']
SUMS = ['값', '별', '시간값', '시간별']
arr_parts, od_parts, n_rows, n_seoul = [], [], 0, 0    # n_seoul : 서울 구에 도착한 행 수('*' 행 비중의 분모)
for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                      usecols=['요일', '도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동유형',
                               '평균 이동 시간(분)', '이동인구(합)'], dtype={'이동인구(합)': str}):
    n_rows += len(ch)
    star = ch['이동인구(합)'].eq('*')
    val = pd.to_numeric(ch['이동인구(합)'].where(~star)).fillna(0)
    o, d = ch['출발 시군구 코드'], ch['도착 시군구 코드']
    o_in, d_in = o.between(*SEOUL), d.between(*SEOUL)
    n_seoul += int(d_in.sum())
    t = ch['평균 이동 시간(분)']
    base = pd.DataFrame({'요일': ch['요일'], '도착시간': ch['도착시간'], '값': val, '별': star.astype(int),
                         '시간값': t * val, '시간별': t * star})
    a = base[d_in].assign(도착=d[d_in], 나이=ch['나이'][d_in], 이동유형=ch['이동유형'][d_in],
                          출발구분=np.select([o[d_in] == d[d_in], o_in[d_in]], ['같은 구', '서울 다른 구'], '서울 밖'))
    arr_parts.append(a.groupby(ARR_KEYS, as_index=False)[SUMS].sum())
    od_parts.append(base.assign(출발=o.where(o_in, 0), 도착=d.where(d_in, 0))
                    .groupby(OD_KEYS, as_index=False)[SUMS].sum())
arr = pd.concat(arr_parts).groupby(ARR_KEYS, as_index=False).sum()
od = pd.concat(od_parts).groupby(OD_KEYS, as_index=False).sum()
del arr_parts, od_parts, ch, star, val, o, d, o_in, d_in, t, base, a   # 마지막 청크(약 190만 행)를 메모리에서 내린다
print(f'생활이동 {n_rows:,}행 → arr {len(arr):,}행, od {len(od):,}행')'''

C['mv_post'] = r'''for df in (arr, od):
    df['인원'] = df['값'] + STAR * df['별']
    df['시간합'] = df['시간값'] + STAR * df['시간별']    # 평균 이동 시간 × 인원 (가중 평균용)
    df['평일'] = df['요일'].isin(WEEKDAYS)
arr['자치구'] = arr['도착'].map(GU_CODE)


def arrivals(mask=None, days=N_DAYS):
    """조건(mask)에 맞는 생활이동 도착 인원의 구별 하루 평균. 평일만 볼 때는 days=N_WEEKDAYS."""
    d = arr if mask is None else arr[mask]
    return d.groupby('자치구')['인원'].sum().reindex(GU, fill_value=0) / days


# '*' 행 비중 : 분자(서울 도착 '*' 행)와 분모(서울 도착 행)를 같은 범위로 센다. '*'를 STAR명으로 둔 인원의 몫도 함께 본다
print(f"서울 도착 하루 평균 {arrivals().sum():,.0f}명, '*' 행 비중 {arr['별'].sum() / n_seoul:.1%}"
      f" (서울 도착 {n_seoul:,}행 중 {int(arr['별'].sum()):,}행), '*' 인원 몫 {STAR * arr['별'].sum() / arr['인원'].sum():.2%}")
print('출발 구분별 비중 :', (arr.groupby('출발구분')['인원'].sum() / arr['인원'].sum()).round(3).to_dict())'''

C['people'] = r'''num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))
ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
ppl = ppl[ppl['자치구'].isin(GU)].set_index('자치구').reindex(GU)
people = pd.DataFrame({'거주인구': num(ppl['계']), '세대당인구': num(ppl['세대당인구']),
                       '65세 이상': num(ppl['65세이상고령자'])})
people['고령 비율'] = people['65세 이상'] / people['거주인구']

# 업종 : 헤더 3줄(업종 묶음 → 업종명 → 사업체수/종사자수), 천 단위 쉼표, 없으면 '-'
biz_raw = pd.read_csv(SCHEME / '1.4 business_type.csv', encoding='utf-8-sig', header=None, dtype=str)
biz = biz_raw.iloc[3:].set_axis(['자치구', '동'] + [f'{u}_{k}' for u, k in zip(biz_raw.iloc[1, 2:], biz_raw.iloc[2, 2:])],
                                axis=1).reset_index(drop=True)
BIZ_COLS = biz.columns[2:]
biz[BIZ_COLS] = biz[BIZ_COLS].replace('-', '0').apply(num)
biz_gu = biz[biz['동'] == '소계'].set_index('자치구')[BIZ_COLS].reindex(GU)
print(f"주민등록 {ppl['기간'].iloc[0]} : 25개 구 인구 {people['거주인구'].sum():,}명, 65세 이상 {people['65세 이상'].sum():,}명")
print('업종 :', ', '.join(dict.fromkeys(c.rsplit('_', 1)[0] for c in BIZ_COLS)))'''

C['helpers'] = r'''picked = {}   # 주제별 결과 : {주제: (점수, 선별된 구)}. 점수는 클수록 '더 필요한 구'


def pick(topic, score, chosen):
    """주제의 점수와 선별된 구를 21절 종합에 쓰도록 모아 둔다."""
    picked[topic] = (score.reindex(GU), list(chosen))
    print(f'[{topic}] 선별 : {", ".join(chosen)}')


def bar(series, chosen, title, xlabel, ref=None, ref_label=None, xmax=None):
    """구별 값을 가로 막대로 그리고 선별된 구를 빨강으로 칠한다. xmax보다 큰 값은 잘라 그리고 숫자를 적는다."""
    s = series.sort_values()
    fig, ax = plt.subplots(figsize=(8, 6.5))
    ax.barh(s.index, s.clip(upper=xmax).values if xmax else s.values,
            color=['#d62728' if g in chosen else '#9ecae1' for g in s.index])
    if xmax:
        for i, v in enumerate(s.values):
            if v > xmax:
                ax.text(xmax, i, f' {v:.1f} →', va='center', fontsize=9)
        ax.set_xlim(0, xmax * 1.15)
    if ref is not None:
        ax.axvline(ref, color='#555555', ls='--', lw=1, label=ref_label)
        ax.legend(loc='lower right')
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    plt.tight_layout()
    plt.show()


def raw_pick(demand, *supply):
    """나누지 않고 고른다 : 수요(원자료)가 25개 구 중앙값 이상인 구 가운데 공급(원자료)이 적은 순서로 TOP_N개.
    공급이 같으면 다음 공급 열, 그래도 같으면 수요가 많은 구를 먼저 고른다."""
    t = pd.concat([*supply, -demand], axis=1, keys=range(len(supply) + 1))[demand >= demand.median()]
    return t.sort_values(list(t.columns)).index[:TOP_N].tolist()


def raw_compare(old, new):
    """기존 지표의 선별과 원자료 선별을 비교해 출력한다."""
    print(f'기존 지표 선별 : {", ".join(old)}')
    print(f'원자료 선별   : {", ".join(new)}')
    print(f'같은 구 {len(set(old) & set(new))}개 / 빠진 구 : {", ".join(g for g in old if g not in new) or "없음"}'
          f' / 들어온 구 : {", ".join(g for g in new if g not in old) or "없음"}')


def raw_plot(demand, supply, chosen, old, title, xlabel, ylabel):
    """수요와 공급을 나누지 않고 두 축에 그대로 찍는다. 점선 오른쪽이 수요 중앙값 이상인 구다."""
    fig, ax = plt.subplots(figsize=(8, 6))
    for g in GU:
        ax.scatter(demand[g], supply[g], s=60, color='#d62728' if g in chosen else '#9ecae1', zorder=3,
                   edgecolor='black' if g in old else 'white', linewidth=1.8 if g in old else 0.8)
        ax.annotate(short(g), (demand[g], supply[g]), fontsize=8, xytext=(4, 4), textcoords='offset points')
    ax.axvline(demand.median(), color='#555555', ls='--', lw=1)
    mk = lambda c, ec, lw: Line2D([], [], marker='o', ls='', ms=8, color=c, markeredgecolor=ec, markeredgewidth=lw)
    ax.legend(handles=[mk('#d62728', 'white', 0.8), mk('#9ecae1', 'black', 1.8), Line2D([], [], color='#555555', ls='--', lw=1)],
              labels=['빨강 = 원자료 선별', '검은 테두리 = 기존 지표 선별', '수요 중앙값'], fontsize=8)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v / 1e4:,.1f}만'))
    ax.set_title(title, fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    plt.tight_layout()
    plt.show()'''

# ---------------- 통계 검정 도구 (01·02 노트북 공통 : build_nb02.py도 이 셀을 그대로 넣는다)
C['stat_helpers'] = r'''import matplotlib.ticker as mticker
from matplotlib.lines import Line2D

SIG = 0.05                                                # 유의수준
tests = {}                                                # 검정 결과 모음 {항목: (구별 표, 전체 검정)}. 마지막 '한눈에 보기'에 쓴다
C_SEL, C_OTHER, C_OFF = '#d62728', '#3182bd', '#bdbdbd'   # 선별된 구 / 선별되지 않은 구 / 검정 대상이 아닌 구


def holm(p):
    """Holm 보정 p값. 여러 구를 한꺼번에 검정하면 우연히 유의하게 나오는 구가 생기므로, 검정 수만큼 기준을 엄격하게 한다."""
    p = pd.Series(p, dtype=float)
    ok = p.dropna().sort_values()
    m = len(ok)
    adj = np.minimum(np.maximum.accumulate(ok.values * (m - np.arange(m))), 1)
    return pd.Series(adj, index=ok.index).reindex(p.index)


def supply_test(name, demand, supply, chosen, eval_gu=None, side='less', xlabel='수요', ylabel='공급'):
    """회귀 잔차 검정 : 수요를 감안하고도 공급이 적은(side='less') / 많은(side='greater') 구를 찾는다.

    지수(수요 ÷ 공급)는 "공급이 수요에 정비례해야 한다(기울기 1)"는 가정이다. 회귀 log(공급) = a + b·log(수요)는
    기울기를 데이터에서 추정하므로, 지수로 뽑은 구가 서울 전체 관계에서 벗어난 정도를 확률로 잴 수 있다.
    (1) 전체 : 기울기 b의 t검정, Spearman ρ → 수요가 많은 구에 공급도 많은가
    (2) 구별 : H0 '그 구의 공급은 회귀선 예상과 같다' / H1 '예상보다 적다(많다)'.
        외부 스튜던트화 잔차(그 구를 빼고 맞춘 회귀의 잔차 표준편차로 나눈 값)의 한쪽 t검정(자유도 n − 3).
        검정 대상 구(eval_gu, 주지 않으면 25개 구)끼리 Holm 보정한다. 회귀는 늘 25개 구 전체로 맞춘다.
    """
    d, s = demand.astype(float), supply.astype(float)
    x, y = np.log(d.values), np.log(s.values)
    n = len(x)
    X = np.column_stack([np.ones(n), x])
    inv = np.linalg.inv(X.T @ X)
    beta = inv @ X.T @ y
    e = y - X @ beta
    h = np.einsum('ij,jk,ik->i', X, inv, X)                # 지렛값
    sse = float(e @ e)
    t = e / (np.sqrt((sse - e ** 2 / (1 - h)) / (n - 3)) * np.sqrt(1 - h))
    p = stats.t.cdf(t, n - 3) if side == 'less' else stats.t.sf(t, n - 3)
    target = list(eval_gu) if eval_gu is not None else list(d.index)
    tbl = pd.DataFrame({xlabel: d, ylabel: s, '실제 ÷ 예상': np.exp(e), '스튜던트화 잔차': t, 'p(한쪽)': p}, index=d.index)
    tbl['검정 대상'] = tbl.index.isin(target)
    tbl.loc[~tbl['검정 대상'], 'p(한쪽)'] = np.nan
    tbl['Holm p'] = holm(tbl['p(한쪽)'])
    tbl['선별'] = tbl.index.isin(chosen)
    lr = stats.linregress(x, y)
    rho, p_rho = stats.spearmanr(d, s)
    tests[name] = (tbl, dict(kind='reg', side=side, n=n, slope=lr.slope, slope_p=lr.pvalue, rho=rho, rho_p=p_rho,
                             beta=beta, inv=inv, s=np.sqrt(sse / (n - 2)), xlabel=xlabel, ylabel=ylabel,
                             word=f"'{ylabel} : 예상보다 {'적음' if side == 'less' else '많음'}'"))
    report(name)
    return tbl


def group_test(name, values, groups, chosen, eval_gu=None, side='greater', what='값', unit='동'):
    """구 안에 단위(동·구 쌍 등)가 여러 개 있을 때 : 그 구 단위들의 값이 다른 구 단위들보다 큰가(작은가).

    (1) 전체 : Kruskal-Wallis 검정 → 구마다 값의 분포가 다른가
    (2) 구별 : H0 '그 구 단위와 나머지 단위의 분포가 같다' / H1 '그 구 쪽이 크다(side='greater')'.
        Mann-Whitney U 한쪽 검정, 검정 대상 구끼리 Holm 보정한다. 단위가 3개보다 적은 구는 검정하지 않는다.
    """
    df = pd.DataFrame({'값': np.asarray(values, float), '구': np.asarray(groups)}).dropna()
    target = list(eval_gu) if eval_gu is not None else list(GU)
    rows = {}
    for g in GU:
        a, b = df.loc[df['구'] == g, '값'], df.loc[df['구'] != g, '값']
        p = stats.mannwhitneyu(a, b, alternative=side).pvalue if len(a) >= 3 and g in target else np.nan
        rows[g] = {'중앙값': a.median(), f'{unit} 수': len(a), 'p(한쪽)': p}
    tbl = pd.DataFrame(rows).T.astype({f'{unit} 수': int})
    tbl['검정 대상'] = tbl.index.isin(target)
    tbl['Holm p'] = holm(tbl['p(한쪽)'])
    tbl['선별'] = tbl.index.isin(chosen)
    H, H_p = stats.kruskal(*[grp['값'].values for _, grp in df.groupby('구') if len(grp) >= 3])
    tests[name] = (tbl, dict(kind='grp', side=side, H=H, H_p=H_p, what=what, unit=unit, data=df,
                             word=f"'{what} : 다른 구보다 {'큼' if side == 'greater' else '작음'}'"))
    report(name)
    return tbl


def report(name):
    """검정 결과를 몇 줄로 출력한다."""
    tbl, ov = tests[name]
    if ov['kind'] == 'reg':
        if ov['slope_p'] >= SIG:
            rel = '관계가 유의하지 않다(공급이 수요를 따라간다고 할 수 없다)'
        elif ov['slope'] > 0:
            rel = '관계가 유의하다(수요가 많은 구에 공급도 많다)'
        else:
            rel = '유의한 역관계다(수요가 많은 구일수록 공급이 적다)'
        print(f"[검정 : {name}] 전체 : log({ov['ylabel']}) = a + b·log({ov['xlabel']}), b = {ov['slope']:.2f} "
              f"(p = {ov['slope_p']:.4f}), Spearman ρ = {ov['rho']:.2f} (p = {ov['rho_p']:.4f}) → {rel}")
    else:
        rel = '다르다' if ov['H_p'] < SIG else '다르다고 할 수 없다'
        print(f"[검정 : {name}] 전체 : Kruskal-Wallis H = {ov['H']:.1f} (p = {ov['H_p']:.4g}) → 구마다 {ov['what']} 분포가 {rel}")
    sel = tbl[tbl['선별'] & tbl['검정 대상']]
    raw = sel.index[sel['p(한쪽)'] < SIG].tolist()
    adj = sel.index[sel['Holm p'] < SIG].tolist()
    print(f"  선별 {len(sel)}개 중 {ov['word']}이 유의한 구 : p < 0.05 → {len(raw)}개({', '.join(raw) or '없음'}), "
          f"Holm 보정 뒤 → {len(adj)}개({', '.join(adj) or '없음'})")
    extra = tbl.index[~tbl['선별'] & (tbl['Holm p'] < SIG)].tolist()
    if extra:
        print(f"  선별되지 않았지만 Holm 보정 뒤에도 유의한 구 : {', '.join(extra)}")


def _status(r):
    """(색, 테두리 색, 테두리 굵기) : 색 = 선별 여부, 검은 테두리 = Holm 보정 뒤에도 유의."""
    color = C_SEL if r['선별'] else (C_OTHER if r['검정 대상'] else C_OFF)
    strong = r['Holm p'] < SIG
    return color, ('black' if strong else 'white'), (1.8 if strong else 0.8)


def _legend(fig, ref_label):
    """두 칸에 공통인 범례를 그림 아래에 한 줄로 둔다(점을 가리지 않게)."""
    mk = lambda c, ec='white', lw=0.8: Line2D([], [], marker='o', ls='', ms=8, color=c, markeredgecolor=ec, markeredgewidth=lw)
    fig.legend(handles=[mk(C_SEL), mk(C_OTHER), mk(C_OFF), mk('white', 'black', 1.8), Line2D([], [], color='#444444', ls='--', lw=1)],
               labels=['선별된 구', '선별되지 않은 구', '검정 대상 아님', 'Holm 보정 뒤에도 유의', ref_label], fontsize=9,
               loc='lower center', ncol=5, frameon=False)


short = lambda g: g.removesuffix('구')      # 그림용 구 이름(끝의 '구'만 뗀다 : 구로구 → 구로)


def _log_axis(axis):
    axis.set_major_locator(mticker.LogLocator(base=10, subs=(1, 2, 5)))
    axis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f'{v / 1e4:,.0f}만' if v >= 1e5 else f'{v:,.0f}'))
    axis.set_minor_formatter(mticker.NullFormatter())


def plot_test(name, title):
    """왼쪽 : 근거 자료(회귀선·95% 예측구간 / 구별 상자 그림), 오른쪽 : 구별 검정 결과(스튜던트화 잔차 / −log10 p)."""
    tbl, ov = tests[name]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.2), gridspec_kw={'width_ratios': [1.2, 1]})
    if ov['kind'] == 'reg':
        d, s = tbl[ov['xlabel']], tbl[ov['ylabel']]
        xs = np.linspace(np.log(d.min()) - 0.05, np.log(d.max()) + 0.05, 120)
        Xg = np.column_stack([np.ones_like(xs), xs])
        yh = Xg @ ov['beta']
        half = stats.t.ppf(0.975, ov['n'] - 2) * ov['s'] * np.sqrt(1 + np.einsum('ij,jk,ik->i', Xg, ov['inv'], Xg))
        ax1.fill_between(np.exp(xs), np.exp(yh - half), np.exp(yh + half), color='#e5e5e5', lw=0, label='95% 예측구간')
        ax1.plot(np.exp(xs), np.exp(yh), color='#636363', lw=1.5, label=f"회귀선 (기울기 {ov['slope']:.2f})")
        for g, r in tbl.iterrows():
            c, ec, lw = _status(r)
            ax1.scatter(r[ov['xlabel']], r[ov['ylabel']], s=55, color=c, edgecolor=ec, linewidth=lw, zorder=3)
        named = tbl[tbl['선별'] | (tbl['p(한쪽)'] < SIG)].sort_values(ov['xlabel'])
        for i, (g, r) in enumerate(named.iterrows()):          # 선별·유의한 구만 이름을 붙이고, 겹치지 않게 위아래로 엇갈린다
            ax1.annotate(short(g), (r[ov['xlabel']], r[ov['ylabel']]), fontsize=8,
                         xytext=(5, 4 if i % 2 == 0 else -11), textcoords='offset points')
        ax1.set_xscale('log')
        ax1.set_yscale('log')
        _log_axis(ax1.xaxis)
        _log_axis(ax1.yaxis)
        ax1.set_xlabel(f"{ov['xlabel']} (로그 눈금)")
        ax1.set_ylabel(f"{ov['ylabel']} (로그 눈금)")
        ax1.set_title('수요와 공급 : 회귀선과 95% 예측구간', fontsize=10)
        ax1.legend(fontsize=8, loc='upper left')
        r2 = tbl.sort_values('스튜던트화 잔차', ascending=ov['side'] != 'less')
        val, xlab = r2['스튜던트화 잔차'], '스튜던트화 잔차 (0 = 회귀선 예상과 같음)'
        crit = stats.t.ppf(SIG if ov['side'] == 'less' else 1 - SIG, ov['n'] - 3)
        ref_label = f'한쪽 p = 0.05 경계 (t = {crit:.2f})'
        ax2.axvline(0, color='#636363', lw=1)
    else:
        df = ov['data']
        order = tbl.sort_values('중앙값').index.tolist()
        box = ax1.boxplot([df.loc[df['구'] == g, '값'].values for g in order], orientation='horizontal', widths=0.6,
                          patch_artist=True, showfliers=True, flierprops={'markersize': 2, 'alpha': 0.4})
        for patch, g in zip(box['boxes'], order):
            c, ec, lw = _status(tbl.loc[g])
            patch.set(facecolor=c, alpha=0.75, edgecolor=ec if ec == 'black' else '#555555', linewidth=lw)
        for med in box['medians']:
            med.set(color='black', lw=1.2)
        ax1.set_yticks(range(1, len(order) + 1), order, fontsize=8)
        ax1.axvline(df['값'].median(), color='#636363', ls='--', lw=1, label='서울 전체 중앙값')
        ax1.set_xlabel(f"{ov['what']} ({ov['unit']} 단위)")
        ax1.set_title(f"구별 {ov['what']} 분포 ({ov['unit']} {len(df):,}개)", fontsize=10)
        ax1.legend(fontsize=8, loc='lower right')
        r2 = tbl.sort_values('p(한쪽)', ascending=False, na_position='first')
        val, xlab = -np.log10(r2['p(한쪽)'].clip(lower=1e-12)), '-log10(한쪽 p)  (클수록 유의)'
        crit, ref_label = -np.log10(SIG), '한쪽 p = 0.05 경계'
    ypos = np.arange(len(r2))
    for i, (g, r) in enumerate(r2.iterrows()):
        c, ec, lw = _status(r)
        v = val[g]
        if np.isnan(v):
            continue
        ax2.hlines(i, 0, v, color=c, lw=1.5, alpha=0.6)
        ax2.scatter(v, i, s=55, color=c, edgecolor=ec, linewidth=lw, zorder=3)
    ax2.axvline(crit, color='#444444', ls='--', lw=1)
    ax2.set_yticks(ypos, r2.index, fontsize=8)
    ax2.set_xlabel(xlab)
    ax2.set_title('구별 검정 결과', fontsize=10)
    fig.suptitle(title, fontsize=12)
    plt.tight_layout(rect=(0, 0.05, 1, 1))
    _legend(fig, ref_label)
    plt.show()


def test_table():
    """검정 항목별 전체 검정과 선별된 구의 유의 개수를 한 표로 모은다."""
    rows = []
    for name, (tbl, ov) in tests.items():
        sel = tbl[tbl['선별'] & tbl['검정 대상']]
        stat = (f"기울기 b = {ov['slope']:.2f}, ρ = {ov['rho']:.2f}" if ov['kind'] == 'reg' else f"Kruskal H = {ov['H']:.1f}")
        rows.append({'항목': name, '전체 검정': stat, '전체 p': ov['slope_p'] if ov['kind'] == 'reg' else ov['H_p'],
                     '검정 대상 구': int(tbl['검정 대상'].sum()), '선별': len(sel),
                     '선별 중 p<0.05': int((sel['p(한쪽)'] < SIG).sum()), '선별 중 Holm<0.05': int((sel['Holm p'] < SIG).sum()),
                     '유의한 선별 구(p<0.05)': ', '.join(short(g) for g in sel.index[sel['p(한쪽)'] < SIG]) or '-'})
    return pd.DataFrame(rows).set_index('항목')


def plot_test_summary(order=None, title='검정 한눈에 보기'):
    """행 = 검정 항목, 열 = 구. 색 = -log10(한쪽 p)(진할수록 유의), ● = 선별, ★ = p < 0.05, ★★ = Holm 보정 뒤에도 p < 0.05, 회색 = 검정 대상 아님."""
    gu = order or list(GU)
    P = pd.DataFrame({n: t[0]['p(한쪽)'] for n, t in tests.items()}).T.reindex(columns=gu)
    Hp = pd.DataFrame({n: t[0]['Holm p'] for n, t in tests.items()}).T.reindex(columns=gu)
    S = pd.DataFrame({n: t[0]['선별'] for n, t in tests.items()}).T.reindex(columns=gu).fillna(False).astype(bool)
    val = -np.log10(P.clip(lower=1e-6))
    lab = pd.DataFrame('', index=P.index, columns=gu)
    lab = lab.mask(S, '●')
    lab = lab + pd.DataFrame(np.where(Hp < SIG, '★★', np.where(P < SIG, '★', '')), index=P.index, columns=gu)
    fig, ax = plt.subplots(figsize=(max(11, 0.5 * len(gu) + 4), 0.6 * len(P) + 2.6))
    ax.set_facecolor('#f2f2f2')
    ax.grid(False)
    sns.heatmap(val, mask=val.isna(), cmap='Blues', vmin=0, vmax=3, annot=lab, fmt='',
                annot_kws={'fontsize': 9, 'color': '#222222'}, linewidths=2, linecolor='white',
                cbar_kws={'label': '-log10(한쪽 p)  (1.3 = p 0.05)'}, ax=ax)
    for txt in ax.texts:                       # 진한 칸 위의 기호는 흰색으로(읽히게)
        x, y = txt.get_position()
        if val.iloc[int(y), int(x)] > 2:
            txt.set_color('white')
    ax.set_xticklabels([short(g) for g in gu], rotation=0, fontsize=9)
    ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=9)
    ax.set_xlabel('')
    ax.set_ylabel('')
    ax.set_title(f'{title}\n● = 선별된 구, ★ = 한쪽 p < 0.05, ★★ = Holm 보정 뒤에도 p < 0.05, 회색 = 검정 대상 아님', fontsize=11)
    plt.tight_layout()
    plt.show()'''

# ---------------- 주제 1
C['t1'] = r'''NIGHT = [23, 0, 1, 2, 3, 4]      # 야간~새벽 : 23시~4시 도착
night = pd.DataFrame({
    '야간 도착(하루)': arrivals(arr['도착시간'].isin(NIGHT)),
    '0~4시 도착(하루)': arrivals(arr['도착시간'].between(0, 4)),
    'N 노선 수': supply['심야 노선 수'],
    'N 정류장 수': supply['심야 정류장 수'],
    '운행 정류장 수': supply['운행 정류장 수'],
    'N 하루 승차': bus[bus['유형'] == '심야'].groupby('자치구')['승차총승객수'].sum().reindex(GU, fill_value=0) / N_DAYS,
})
night['N 정류장 비율'] = night['N 정류장 수'] / night['운행 정류장 수']
# 공백 지수 = 야간 도착 ÷ N 노선 수. N 노선이 0개인 구는 나눌 수 없으므로 지수를 무한대(가장 필요)로 두고,
# 아래에서 지수와 관계없이 먼저 선별한다. (지난 분석의 ÷(N 노선 수 + 1)은 노선이 적은 구의 지수를 더 크게 깎는다)
nightly_gap = lambda demand: (demand / night['N 노선 수'].replace(0, np.nan)).fillna(np.inf)
night['공백 지수'] = nightly_gap(night['야간 도착(하루)'])
night['N 정류장 1곳당 야간 도착'] = night['야간 도착(하루)'] / night['N 정류장 수'].replace(0, np.nan)

no_n = night.index[night['N 노선 수'] == 0].tolist()
print('N 노선이 하나도 지나지 않는 구 :', no_n or '없음')
print('N 노선이 1개뿐인 구 :', night.index[night['N 노선 수'] == 1].tolist())
chosen1 = no_n + [g for g in night['공백 지수'].sort_values(ascending=False).index if g not in no_n]
chosen1 = chosen1[:max(TOP_N, len(no_n))]

alt = nightly_gap(night['0~4시 도착(하루)']).nlargest(TOP_N).index
rho, _ = stats.spearmanr(night['공백 지수'], nightly_gap(night['0~4시 도착(하루)']))
print(f'민감도 : 0~4시만 쓰면 상위 {TOP_N}개 = {", ".join(alt)} (23~4시 기준과 순위 ρ = {rho:.3f})')
pick('1 야간 N버스 공백', night['공백 지수'], chosen1)
night.round({'야간 도착(하루)': 0, '0~4시 도착(하루)': 0, 'N 하루 승차': 0, 'N 정류장 비율': 3, '공백 지수': 0,
             'N 정류장 1곳당 야간 도착': 0}).sort_values('공백 지수', ascending=False)'''

C['t1_plot'] = r'''bar(night['공백 지수'], chosen1, '주제 1 : 야간~새벽(23~4시) 도착 ÷ N 노선 수', '공백 지수 (명/노선)',
    ref=night['공백 지수'].median(), ref_label='25개 구 중앙값')'''

C['t1_raw'] = r'''raw1 = night[['야간 도착(하루)', 'N 노선 수', 'N 정류장 수', 'N 하루 승차', '공백 지수']].copy()
chosen1_raw = raw_pick(raw1['야간 도착(하루)'], raw1['N 노선 수'], raw1['N 정류장 수'])
raw_compare(chosen1, chosen1_raw)
raw_plot(raw1['야간 도착(하루)'], raw1['N 정류장 수'], chosen1_raw, chosen1, '주제 1 원자료 : 야간 도착과 N 정류장 수',
         '야간(23–4시) 도착(하루, 명)', 'N 노선이 서는 정류장 수')
raw1.assign(기존선별=raw1.index.isin(chosen1), 원자료선별=raw1.index.isin(chosen1_raw)).round(0) \
    .sort_values(['N 노선 수', 'N 정류장 수'])'''

# ---------------- 주제 2
C['t2'] =r'''flow = pd.DataFrame({'하루 유동(도착)': arrivals(), '정류장 수': supply['정류장 수'], '거주인구': people['거주인구']})
flow['유동 지수'] = flow['하루 유동(도착)'] / flow['하루 유동(도착)'].mean()
flow['정류장 지수'] = flow['정류장 수'] / flow['정류장 수'].mean()
flow['부족 지수'] = flow['유동 지수'] / flow['정류장 지수']
flow['정류장 1곳당 하루 유동'] = flow['하루 유동(도착)'] / flow['정류장 수']

fit2 = stats.linregress(np.log(flow['하루 유동(도착)']), np.log(flow['정류장 수']))
flow['정류장 잔차'] = np.log(flow['정류장 수']) - (fit2.intercept + fit2.slope * np.log(flow['하루 유동(도착)']))
print(f'log(정류장 수) = {fit2.intercept:.2f} + {fit2.slope:.2f} × log(하루 유동), r = {fit2.rvalue:.2f}, p = {fit2.pvalue:.4f}')
print(f"서울 평균 정류장 1곳당 하루 유동 {flow['하루 유동(도착)'].sum() / flow['정류장 수'].sum():,.0f}명")

chosen2 = flow['부족 지수'].nlargest(TOP_N).index.tolist()
by_res = flow['정류장 잔차'].nsmallest(TOP_N).index.tolist()
print(f'잔차 기준 하위 {TOP_N}개 : {", ".join(by_res)} (부족 지수와 겹침 {len(set(chosen2) & set(by_res))}개)')
no_center = flow.drop(['종로구', '중구'])['부족 지수'].nlargest(TOP_N).index.tolist()
print(f'종로·중구를 빼면 : {", ".join(no_center)}')
pick('2 유동 대비 정류장', flow['부족 지수'], chosen2)
flow.round({'하루 유동(도착)': 0, '유동 지수': 2, '정류장 지수': 2, '부족 지수': 2, '정류장 1곳당 하루 유동': 0,
            '정류장 잔차': 2}).sort_values('부족 지수', ascending=False)'''

C['t2_plot'] = r'''fig, ax = plt.subplots(figsize=(8, 6))
ax.scatter(flow['하루 유동(도착)'], flow['정류장 수'], c=['#d62728' if g in chosen2 else '#3182bd' for g in GU])
xs = np.linspace(flow['하루 유동(도착)'].min(), flow['하루 유동(도착)'].max(), 50)
ax.plot(xs, np.exp(fit2.intercept) * xs ** fit2.slope, color='#888888', ls='--', lw=1, label='log-log 회귀선')
for g, r in flow.iterrows():
    ax.annotate(short(g), (r['하루 유동(도착)'], r['정류장 수']), fontsize=8, xytext=(3, 3),
                textcoords='offset points')
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v / 1e4:,.0f}만'))
ax.set_xlabel('하루 유동(생활이동 도착, 명)')
ax.set_ylabel('정류장 수')
ax.set_title('주제 2 : 유동인구와 정류장 수 (빨강 = 부족 지수 상위 5)')
ax.legend()
plt.tight_layout()
plt.show()'''

C['t2_raw'] = r'''raw2 = flow[['하루 유동(도착)', '정류장 수', '부족 지수']].copy()
raw2['노선 수'] = supply['노선 수']
raw2['정차 쌍'] = stop_route.groupby('자치구').size().reindex(GU)     # (정류장, 노선) 쌍 = 정류장마다 서는 노선 수의 합
chosen2_raw = raw_pick(raw2['하루 유동(도착)'], raw2['정차 쌍'])
raw_compare(chosen2, chosen2_raw)
raw_plot(raw2['하루 유동(도착)'], raw2['정차 쌍'], chosen2_raw, chosen2, '주제 2 원자료 : 하루 유동과 정차 쌍',
         '하루 유동(생활이동 도착, 명)', '정차 쌍 (정류장마다 서는 노선 수의 합)')
raw2.assign(기존선별=raw2.index.isin(chosen2), 원자료선별=raw2.index.isin(chosen2_raw)).round({'하루 유동(도착)': 0, '부족 지수': 2}) \
    .sort_values('정차 쌍')'''

# ---------------- 주제 3
C['t3'] =r'''DAY = range(10, 16)                # 낮 : 10~15시 도착
old_day = arr['도착시간'].isin(DAY) & (arr['나이'] >= 65)
senior = pd.DataFrame({
    '65세+ 낮 도착(하루)': arrivals(old_day),
    '65세+ 인구': people['65세 이상'],
    '마을 노선 수': supply['마을 노선 수'],
    '마을 정류장 수': supply['마을 정류장 수'],
    '운행 정류장 수': supply['운행 정류장 수'],
})
senior['1인당 낮 이동'] = senior['65세+ 낮 도착(하루)'] / senior['65세+ 인구']
senior['구 안 이동 비율'] = arrivals(old_day & (arr['출발구분'] == '같은 구')) / senior['65세+ 낮 도착(하루)']
seoul_rate = senior['65세+ 낮 도착(하루)'].sum() / senior['마을 정류장 수'].sum()
senior['마을 공백 지수'] = senior['65세+ 낮 도착(하루)'] / senior['마을 정류장 수'] / seoul_rate
senior['정류장 공백 지수'] = (senior['65세+ 낮 도착(하루)'] / senior['운행 정류장 수']
                          / (senior['65세+ 낮 도착(하루)'].sum() / senior['운행 정류장 수'].sum()))
senior['마을 노선 1개당 낮 도착'] = senior['65세+ 낮 도착(하루)'] / senior['마을 노선 수']

rho, p = stats.spearmanr(senior['65세+ 낮 도착(하루)'], senior['65세+ 인구'])
print(f'65세+ 낮 도착 vs 65세+ 주민 수 : ρ = {rho:.2f} (p = {p:.4f})')
print(f"65세+ 낮 이동 중 같은 구 안 이동 : 서울 {arrivals(old_day & (arr['출발구분'] == '같은 구')).sum() / senior['65세+ 낮 도착(하루)'].sum():.1%}"
      f" (전 연령 낮 {arrivals(arr['도착시간'].isin(DAY) & (arr['출발구분'] == '같은 구')).sum() / arrivals(arr['도착시간'].isin(DAY)).sum():.1%})")
busy = senior['65세+ 낮 도착(하루)'] >= senior['65세+ 낮 도착(하루)'].median()   # 이동이 잦은 구 = 중앙값 이상
chosen3 = senior[busy]['마을 공백 지수'].nlargest(TOP_N).index.tolist()
print(f'65세+ 낮 도착이 중앙값 이상인 구 {busy.sum()}개 중 마을 공백 지수 상위 {TOP_N}개')
both = set(senior[busy]['정류장 공백 지수'].nlargest(TOP_N).index) & set(chosen3)
print(f'전체 정류장 기준으로 바꿔도 남는 구 : {", ".join(g for g in chosen3 if g in both) or "없음"}')
pick('3 고령 낮 이동·마을버스', senior['마을 공백 지수'].where(busy), chosen3)
senior.round({'65세+ 낮 도착(하루)': 0, '1인당 낮 이동': 3, '구 안 이동 비율': 3, '마을 공백 지수': 2,
              '정류장 공백 지수': 2, '마을 노선 1개당 낮 도착': 0}).sort_values('마을 공백 지수', ascending=False)'''

C['t3_plot'] = r'''bar(senior['마을 공백 지수'], chosen3, '주제 3 : 마을버스 정류장 1곳당 65세 이상 낮(10~15시) 도착 (서울 = 1)',
    '마을 공백 지수', ref=1, ref_label='서울 전체 = 1', xmax=10)'''

C['t3_raw'] = r'''raw3 = senior[['65세+ 낮 도착(하루)', '마을 정류장 수', '마을 노선 수', '운행 정류장 수', '마을 공백 지수']].copy()
raw3.insert(1, '65세+ 낮 구 안 도착(하루)', arrivals(old_day & (arr['출발구분'] == '같은 구')))
chosen3_raw = raw_pick(raw3['65세+ 낮 구 안 도착(하루)'], raw3['마을 정류장 수'])
raw_compare(chosen3, chosen3_raw)
raw_plot(raw3['65세+ 낮 구 안 도착(하루)'], raw3['마을 정류장 수'], chosen3_raw, chosen3, '주제 3 원자료 : 65세 이상 낮 구 안 도착과 마을 정류장 수',
         '65세 이상 낮(10–15시) 같은 구 안 도착(하루, 명)', '마을 정류장 수')
raw3.assign(기존선별=raw3.index.isin(chosen3), 원자료선별=raw3.index.isin(chosen3_raw)) \
    .round({'65세+ 낮 도착(하루)': 0, '65세+ 낮 구 안 도착(하루)': 0, '마을 공백 지수': 2}).sort_values('마을 정류장 수')'''

# ---------------- 주제 4
C['t4'] =r'''work_in = arr['이동유형'].str.endswith('W') & arr['평일']          # 도착지가 직장·학교(W)인 평일 이동
work = pd.DataFrame({
    '평일 W 도착(하루)': arrivals(work_in, N_WEEKDAYS),
    '평일 출근 W 도착(하루)': arrivals(work_in & arr['도착시간'].between(7, 9), N_WEEKDAYS),
    '거주인구': people['거주인구'],
    '정류장 수': supply['정류장 수'],
    '노선 수': supply['노선 수'],
})
work['업무 지수'] = work['평일 W 도착(하루)'] / work['거주인구']
seoul_work = work['평일 W 도착(하루)'].sum() / work['거주인구'].sum()
am, pm = arrivals(arr['도착시간'].between(7, 9)), arrivals(arr['도착시간'].between(17, 19))
work['출퇴근 지수'] = (am - pm) / (am + pm)         # prototype 노트북 Q5(15-4절)의 업무지구 지수
rho, p = stats.spearmanr(work['업무 지수'], work['출퇴근 지수'])
print(f'업무 지수 vs 출퇴근 지수(prototype Q5) : ρ = {rho:.2f} (p = {p:.4f})')

# 업무지구를 정하는 두 버전 (2026-10-29 : 둘 다 계산하고 결과를 보고 고른다)
#   A : 업무 지수(평일 직장·학교 도착 ÷ 거주인구) > 서울 전체 값            ← 이 노트북의 처음 정의(일하러 들어오는 양)
#   B : 출퇴근 지수((7~9시 도착 − 17~19시 도착) ÷ 합, 모든 이동·모든 요일) > 0 ← prototype Q5의 업무지구형(아침 유입 방향)
WORK_VERSION = 'A'     # 종합(범주 G)에 넣는 버전. 'B'로 바꾸면 종합도 B 버전으로 계산한다
zones = {'A': work.index[work['업무 지수'] > seoul_work].tolist(),
         'B': work.index[work['출퇴근 지수'] > 0].tolist()}
ZONE_RULE = {'A': f'업무 지수 > 서울 전체 {seoul_work:.3f}', 'B': '출퇴근 지수 > 0'}
work['정류장 1곳당 출근 도착'] = work['평일 출근 W 도착(하루)'] / work['정류장 수']
work['노선 1개당 출근 도착'] = work['평일 출근 W 도착(하루)'] / work['노선 수']
zone_med_by, chosen4_by = {}, {}
for v, zone in zones.items():
    zone_med_by[v] = work.loc[zone, '정류장 1곳당 출근 도착'].median()
    work[f'업무지구 대비({v})'] = (work['정류장 1곳당 출근 도착'] / zone_med_by[v]).where(work.index.isin(zone))
    s = work[f'업무지구 대비({v})']
    chosen4_by[v] = s[s > 1].nlargest(TOP_N).index.tolist()
    print(f"버전 {v} : 업무지구({ZONE_RULE[v]}) {len(zone)}개 {', '.join(zone)} → 선별 {', '.join(chosen4_by[v]) or '없음'}")
zone_gu, zone_med, chosen4 = zones[WORK_VERSION], zone_med_by[WORK_VERSION], chosen4_by[WORK_VERSION]
print(f'종합(범주 G)에 쓰는 버전 : {WORK_VERSION}')
pick('4 업무지구 정류장', work[f'업무지구 대비({WORK_VERSION})'], chosen4)
work.round({'평일 W 도착(하루)': 0, '평일 출근 W 도착(하루)': 0, '업무 지수': 3, '출퇴근 지수': 3,
            '정류장 1곳당 출근 도착': 1, '노선 1개당 출근 도착': 0, '업무지구 대비(A)': 2, '업무지구 대비(B)': 2}
           ).sort_values('업무 지수', ascending=False)'''

C['t4_plot'] = r'''fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)
for ax, v, xcol, xcut, xlab in [(axes[0], 'A', '업무 지수', seoul_work, '업무 지수 = 평일 직장·학교 도착 ÷ 거주인구'),
                                 (axes[1], 'B', '출퇴근 지수', 0, '출퇴근 지수 = (7~9시 도착 - 17~19시 도착) ÷ 합')]:
    color = ['#d62728' if g in chosen4_by[v] else ('#fd8d3c' if g in zones[v] else '#9ecae1') for g in GU]
    ax.scatter(work[xcol], work['정류장 1곳당 출근 도착'], c=color, s=50)
    for g, r in work.iterrows():      # 업무지구와 정류장 부담이 업무지구 중앙값보다 큰 구만 이름을 붙인다
        if g in zones[v] or r['정류장 1곳당 출근 도착'] > zone_med_by[v]:
            ax.annotate(short(g), (r[xcol], r['정류장 1곳당 출근 도착']), fontsize=8, xytext=(3, 3),
                        textcoords='offset points')
    ax.axvline(xcut, color='#888888', ls='--', lw=1, label=f'업무지구 기준 : {ZONE_RULE[v]}')
    ax.axhline(zone_med_by[v], color='#fd8d3c', ls=':', lw=1, label='업무지구 정류장 부담 중앙값')
    ax.set_xlabel(xlab)
    ax.set_title(f"버전 {v}{' (종합에 사용)' if v == WORK_VERSION else ''} : 업무지구 {len(zones[v])}개(주황·빨강), 선별 {len(chosen4_by[v])}개(빨강)",
                 fontsize=10)
    ax.legend(fontsize=8)
axes[0].set_ylabel('정류장 1곳당 평일 출근(7~9시) 직장·학교 도착')
fig.suptitle('주제 4 : 업무지구의 정류장 부담 (두 버전)', fontsize=12)
plt.tight_layout()
plt.show()'''

# ---------------- 주제 5
C['t5'] = r'''res = pd.DataFrame({'월 버스 승차': bus.groupby('자치구')['승차총승객수'].sum().reindex(GU),
                    '월 유동(도착)': arrivals() * N_DAYS})
fit5 = stats.linregress(np.log(res['월 유동(도착)']), np.log(res['월 버스 승차']))
res['잔차'] = np.log(res['월 버스 승차']) - (fit5.intercept + fit5.slope * np.log(res['월 유동(도착)']))
res['예상 대비 승차'] = np.exp(res['잔차'])
r, p = stats.pearsonr(res['월 유동(도착)'], res['월 버스 승차'])
print(f'버스 승차 vs 유동 : Pearson r = {r:.3f} (p = {p:.4f}), log-log 기울기 {fit5.slope:.2f}')
chosen5 = res['잔차'].nsmallest(TOP_N).index.tolist()
pick('5 유동 대비 버스 이용', -res['잔차'], chosen5)
res.round({'월 유동(도착)': 0, '잔차': 2, '예상 대비 승차': 2}).sort_values('잔차')'''

# ---------------- 주제 6
C['t6'] = r'''load = pd.DataFrame({
    '하루 승차': supply['하루 승차'],
    '운행 정류장 수': supply['운행 정류장 수'],
    '노선 수': supply['노선 수'],
    '정차 쌍': stop_route.groupby('자치구').size().reindex(GU),     # (정류장, 노선) 쌍 = 정류장마다 서는 노선 수의 합
})
load['정류장당 노선 수'] = load['정차 쌍'] / load['운행 정류장 수']
load['정차 쌍당 하루 승차'] = load['하루 승차'] / load['정차 쌍']
load['정류장당 하루 승차'] = load['하루 승차'] / load['운행 정류장 수']
rho, p = stats.spearmanr(load['정류장당 노선 수'], load['정차 쌍당 하루 승차'])
print(f'정류장당 노선 수 vs 정차 쌍당 승차 : ρ = {rho:.2f} (p = {p:.4f})')
chosen6 = load['정차 쌍당 하루 승차'].nlargest(TOP_N).index.tolist()
pick('6 노선 승차 부담', load['정차 쌍당 하루 승차'], chosen6)
load.round(1).sort_values('정차 쌍당 하루 승차', ascending=False)'''

# ---------------- 주제 7
C['t7'] = r'''TEEN = [10, 15]                   # 나이 10 = 10~14세, 15 = 15~19세
teen_eve = arr['나이'].isin(TEEN) & arr['평일'] & arr['도착시간'].between(16, 22) & arr['이동유형'].str.endswith('E')
youth = pd.DataFrame({
    '10대 저녁 기타 도착(평일 하루)': arrivals(teen_eve, N_WEEKDAYS),
    '10대 저녁 전체 도착(평일 하루)': arrivals(arr['나이'].isin(TEEN) & arr['평일'] & arr['도착시간'].between(16, 22),
                                     N_WEEKDAYS),
    '학원 종사자': biz_gu['일반 교과 학원_종사자수'],
    '학원 사업체': biz_gu['일반 교과 학원_사업체수'],
    '운행 정류장 수': supply['운행 정류장 수'],
    '지선·마을 노선 수': supply['지선 노선 수'] + supply['마을 노선 수'],
})
for col in ['10대 저녁 기타 도착(평일 하루)', '10대 저녁 전체 도착(평일 하루)']:
    rho, p = stats.spearmanr(youth['학원 종사자'], youth[col])
    print(f'학원 종사자 vs {col} : ρ = {rho:.2f} (p = {p:.4f})')
seoul_rate7 = youth['10대 저녁 기타 도착(평일 하루)'].sum() / youth['운행 정류장 수'].sum()
youth['학원 공백 지수'] = youth['10대 저녁 기타 도착(평일 하루)'] / youth['운행 정류장 수'] / seoul_rate7
busy7 = youth['학원 종사자'] >= youth['학원 종사자'].median()              # 학원 밀집 구 = 학원 종사자 중앙값 이상
chosen7 = youth[busy7]['학원 공백 지수'].nlargest(TOP_N).index.tolist()
print(f'학원 종사자 상위 5 : {", ".join(youth["학원 종사자"].nlargest(5).index)}')
pick('7 10대 학원 수요', youth['학원 공백 지수'].where(busy7), chosen7)
youth.round({'10대 저녁 기타 도착(평일 하루)': 0, '10대 저녁 전체 도착(평일 하루)': 0, '학원 공백 지수': 2}
            ).sort_values('학원 공백 지수', ascending=False)'''

# ---------------- 주제 8
C['t8'] = r'''metro = pd.DataFrame({
    '서울 밖 유입(평일 하루)': arrivals(arr['출발구분'].eq('서울 밖') & arr['평일'], N_WEEKDAYS),
    '서울 다른 구 유입(평일 하루)': arrivals(arr['출발구분'].eq('서울 다른 구') & arr['평일'], N_WEEKDAYS),
    '경기 연결 노선 수': stop_route[stop_route['노선번호'].isin(outside_routes)].groupby('자치구')['노선번호']
                       .nunique().reindex(GU, fill_value=0),
    '노선 수': supply['노선 수'],
})
metro['서울 밖 유입 비중'] = metro['서울 밖 유입(평일 하루)'] / (metro['서울 밖 유입(평일 하루)']
                                                      + metro['서울 다른 구 유입(평일 하루)'])
# 공백 지수 = 서울 밖 유입 ÷ 경기 연결 노선 수(주제 1과 같게 +1 없이 나눈다). 0개인 구는 나눌 수 없으므로 무한대(가장 필요)로 둔다
metro['경기 연결 공백 지수'] = (metro['서울 밖 유입(평일 하루)'] / metro['경기 연결 노선 수'].replace(0, np.nan)).fillna(np.inf)
print(f'서울 밖 정류장에도 서는 서울 버스 노선 {len(outside_routes)}개')
chosen8 = metro['경기 연결 공백 지수'].nlargest(TOP_N).index.tolist()
pick('8 수도권 유입·경기 연결', metro['경기 연결 공백 지수'], chosen8)
metro.round({'서울 밖 유입(평일 하루)': 0, '서울 다른 구 유입(평일 하루)': 0, '서울 밖 유입 비중': 3,
             '경기 연결 공백 지수': 0}).sort_values('경기 연결 공백 지수', ascending=False)'''

C['t8_raw'] = r'''raw8 = metro[['서울 밖 유입(평일 하루)', '경기 연결 노선 수', '경기 연결 공백 지수']].copy()
chosen8_raw = raw_pick(raw8['서울 밖 유입(평일 하루)'], raw8['경기 연결 노선 수'])
raw_compare(chosen8, chosen8_raw)
raw_plot(raw8['서울 밖 유입(평일 하루)'], raw8['경기 연결 노선 수'], chosen8_raw, chosen8, '주제 8 원자료 : 서울 밖 유입과 경기 연결 노선 수',
         '서울 밖 유입(평일 하루, 명)', '경기 연결 노선 수')
raw8.assign(기존선별=raw8.index.isin(chosen8), 원자료선별=raw8.index.isin(chosen8_raw)).round(0) \
    .sort_values('경기 연결 노선 수')'''

# ---------------- 주제 9
C['t9'] =r'''wd = od[od['평일'] & (od['출발'] > 0) & (od['도착'] > 0)]           # 평일, 서울 → 서울


def od_band(hours):
    """(출발 구, 도착 구)별 인원과 인원 가중 평균 이동 시간."""
    g = wd[wd['도착시간'].isin(hours)].groupby(['출발', '도착'])[['인원', '시간합']].sum()
    return g.assign(평균=g['시간합'] / g['인원'])


mid = od_band(range(10, 16))


def delay_index(peak_hours):
    """도착 구별 지연 지수 = Σ 피크 인원 × 피크 평균 시간 ÷ Σ 피크 인원 × 낮 평균 시간 (구 쌍 구성을 피크 인원으로 고정)."""
    j = od_band(peak_hours).join(mid['평균'].rename('낮'), how='inner')
    j = j[j['인원'] >= 30 * N_WEEKDAYS]                # 피크에 하루 30명 이상 오가는 구 쌍만
    g = j.assign(피크=j['인원'] * j['평균'], 기준=j['인원'] * j['낮']).groupby(level='도착')[['피크', '기준']].sum()
    return (g['피크'] / g['기준']).rename(index=GU_CODE).reindex(GU)


delay = pd.DataFrame({'출근 지연(7~9시 도착)': delay_index(range(7, 10)),
                      '퇴근 지연(17~19시 도착)': delay_index(range(17, 20))})
delay['퇴근 평균 이동 시간(분)'] = (lambda b: (b['시간합'].groupby(level='도착').sum() / b['인원'].groupby(level='도착').sum())
                                 .rename(index=GU_CODE).reindex(GU))(od_band(range(17, 20)))
rho, p = stats.spearmanr(delay['출근 지연(7~9시 도착)'], delay['퇴근 지연(17~19시 도착)'])
print(f"서울 중앙값 : 출근 {delay['출근 지연(7~9시 도착)'].median():.3f}, 퇴근 {delay['퇴근 지연(17~19시 도착)'].median():.3f}"
      f" / 출근·퇴근 순위 ρ = {rho:.2f} (p = {p:.4f})")
chosen9 = delay['퇴근 지연(17~19시 도착)'].nlargest(TOP_N).index.tolist()
pick('9 퇴근 지연', delay['퇴근 지연(17~19시 도착)'], chosen9)
delay.round(3).sort_values('퇴근 지연(17~19시 도착)', ascending=False)'''

# ---------------- 주제별 통계 검정 (각 주제 결과 아래에 둔다)
C['t1_test'] = r'''supply_test('1 야간 N버스 공백', night['야간 도착(하루)'], night['N 노선 수'], chosen1,
            xlabel='야간(23~4시) 도착(하루)', ylabel='N 노선 수')
plot_test('1 야간 N버스 공백', '주제 1 검정 : 야간 도착에 비해 N 노선이 적은 구')'''

C['t2_test'] = r'''supply_test('2 유동 대비 정류장', flow['하루 유동(도착)'], flow['정류장 수'], chosen2,
            xlabel='하루 유동(도착)', ylabel='정류장 수')
plot_test('2 유동 대비 정류장', '주제 2 검정 : 유동인구에 비해 정류장이 적은 구')'''

C['t3_test'] = r'''supply_test('3 고령 낮 이동·마을버스', senior['65세+ 낮 도착(하루)'], senior['마을 정류장 수'], chosen3,
            eval_gu=senior.index[busy], xlabel='65세 이상 낮(10~15시) 도착(하루)', ylabel='마을 정류장 수')
plot_test('3 고령 낮 이동·마을버스', '주제 3 검정 : 65세 이상 낮 이동에 비해 마을버스 정류장이 적은 구 (검정 대상 = 이동이 잦은 13개 구)')'''

C['t4_test'] = r'''for v in ['A', 'B']:
    supply_test(f'4 업무지구 정류장({v})', work['평일 출근 W 도착(하루)'], work['정류장 수'], chosen4_by[v],
                eval_gu=zones[v], xlabel='평일 출근(7~9시) 직장·학교 도착(하루)', ylabel='정류장 수')
    zone = zones[v]
    u = stats.mannwhitneyu(work.loc[zone, '정류장 1곳당 출근 도착'], work.drop(zone)['정류장 1곳당 출근 도착'],
                           alternative='greater')
    print(f'  버전 {v} : 업무지구 {len(zone)}개의 정류장 부담이 나머지 구보다 큰가(Mann-Whitney, 한쪽) : '
          f'U = {u.statistic:.0f}, p = {u.pvalue:.4f}\n')
for v in ['A', 'B']:
    plot_test(f'4 업무지구 정류장({v})', f"주제 4 검정 (버전 {v}{', 종합에 사용' if v == WORK_VERSION else ''}) : "
              f'출근 도착에 비해 정류장이 적은 업무지구 (검정 대상 = 업무지구 {len(zones[v])}개)')'''

C['t4_rank'] = r'''V = 'A'                                              # 이 셀은 버전 A만 본다
G4 = '중구'                                          # 별표를 붙이는 구(② 검정에서 Holm 보정 뒤에도 유의한 유일한 업무지구)
tbl4 = tests[f'4 업무지구 정류장({V})'][0]


def p_to_star(p):
    """p1 최종발표용 노트북과 같은 별표 단계(statannotations 형식)."""
    return '****' if p <= 1e-4 else '***' if p <= 1e-3 else '**' if p <= 1e-2 else '*' if p <= 0.05 else 'ns'


print(f'② 구별 이상치 검정(한쪽 t-test, 자유도 {len(tbl4) - 3}, 업무지구 {len(zones[V])}개 Holm 보정) : 버전 {V}의 {G4}')
print(tbl4.loc[[G4], ['실제 ÷ 예상', '스튜던트화 잔차', 'p(한쪽)', 'Holm p']].round(4).to_string())
print('별표(Holm p 기준) : ns p > 0.05, * p <= 0.05, ** p <= 0.01, *** p <= 0.001, **** p <= 0.0001')

rank4 = work.loc[zones[V], f'업무지구 대비({V})'].sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.bar([short(g) for g in rank4.index], rank4.values,
       color=['#d62728' if g in chosen4_by[V] else '#fd8d3c' for g in rank4.index])
pad = rank4.max() * 0.01
for i, (g, v) in enumerate(rank4.items()):
    ax.text(i, v + pad, f'{v:.2f}', ha='center', va='bottom', fontsize=8)
    if g == G4:                                      # p1처럼 막대 위에 별표
        ax.text(i, v + pad * 6, p_to_star(tbl4.loc[g, 'Holm p']), ha='center', va='bottom', fontsize=13)
ax.axhline(1, color='#888888', ls='--', lw=1, label='업무지구 중앙값 (= 1)')
ax.set_ylim(0, rank4.max() * 1.18)
ax.set_ylabel(f'업무지구 대비 (중앙값 {zone_med_by[V]:.0f}명 = 1)')
ax.set_title(f"주제 4 버전 {V} : 업무지구 대비 순위 (빨강 = 선별, 별표 = {G4}의 ② 한쪽 t-test, "
             f"Holm 보정 p = {tbl4.loc[G4, 'Holm p']:.4f})", fontsize=10)
ax.legend(fontsize=8, loc='upper right')
plt.tight_layout()
plt.show()'''

C['t5_test'] = r'''supply_test('5 유동 대비 버스 이용', res['월 유동(도착)'], res['월 버스 승차'], chosen5,
            xlabel='월 유동(도착)', ylabel='월 버스 승차')
plot_test('5 유동 대비 버스 이용', '주제 5 검정 : 유동인구에 비해 버스를 덜 타는 구')'''

C['t6_test'] = r'''supply_test('6 노선 승차 부담', load['정차 쌍'], load['하루 승차'], chosen6, side='greater',
            xlabel='정차 쌍(정류장 × 노선)', ylabel='하루 승차')
plot_test('6 노선 승차 부담', '주제 6 검정 : 정차 쌍(공급)에 비해 승차가 많은 구 (증편 후보)')'''

C['t7_test'] = r'''supply_test('7 10대 학원 수요', youth['10대 저녁 기타 도착(평일 하루)'], youth['운행 정류장 수'], chosen7,
            eval_gu=youth.index[busy7], xlabel='10대 평일 저녁(16~22시) 기타 도착(하루)', ylabel='운행 정류장 수')
plot_test('7 10대 학원 수요', '주제 7 검정 : 10대 저녁 이동에 비해 정류장이 적은 구 (검정 대상 = 학원 밀집 13개 구)')'''

C['t8_test'] = r'''supply_test('8 수도권 유입·경기 연결', metro['서울 밖 유입(평일 하루)'], metro['경기 연결 노선 수'], chosen8,
            xlabel='서울 밖 유입(평일 하루)', ylabel='경기 연결 노선 수')
plot_test('8 수도권 유입·경기 연결', '주제 8 검정 : 서울 밖 유입에 비해 경기 연결 노선이 적은 구')'''

C['t9_test'] = r'''# 지연 지수의 바탕인 구 쌍(출발 구 → 도착 구, 평일 퇴근 시간에 하루 30명 이상)마다 퇴근 ÷ 낮 평균 이동 시간을 본다
pairs = od_band(range(17, 20)).join(mid['평균'].rename('낮'), how='inner')
pairs = pairs[pairs['인원'] >= 30 * N_WEEKDAYS].assign(비=lambda d: d['평균'] / d['낮'])
w = stats.wilcoxon(np.log(pairs['비']), alternative='greater')
print(f"퇴근 시간 이동 시간이 낮보다 긴가(구 쌍 {len(pairs)}개, Wilcoxon 부호순위, 한쪽) : 중앙값 {pairs['비'].median():.3f}, "
      f"1보다 긴 쌍 {(pairs['비'] > 1).mean():.0%}, p = {w.pvalue:.3g}")
group_test('9 퇴근 지연', pairs['비'].values, pairs.index.get_level_values('도착').map(GU_CODE), chosen9,
           side='greater', what='퇴근 ÷ 낮 이동 시간', unit='구 쌍')
plot_test('9 퇴근 지연', '주제 9 검정 : 퇴근 시간 이동 시간이 다른 구보다 많이 늘어나는 구 (도착 구 기준)')'''

# ---------------- 종합
C['sum_tbl'] = r'''# 주제별 백분위 (1 = 가장 필요)
#   pct_in  (메인) : 그 주제에 점수가 있는 구끼리 순위를 매긴다. 주제 3·4·7처럼 조건이 있는 주제는 조건에 맞지 않는 구
#                    (점수 없음)를 순위에 포함하지 않았다. 그 구는 그 주제 칸이 빈칸이고, 평균 백분위에서도 빠진다.
#   pct_all (참고) : 25개 구 전체 기준. 점수 없는 구를 맨 아래 순위로 두고 매긴 뒤, 그 구의 칸은 다시 빈칸으로 둔다.
PCT_ALL_GU = False    # True로 바꾸면 종합 표 정렬·히트맵·상관을 25개 구 기준(pct_all)으로 계산한다
ref_col = '참고 : 평균 백분위(전체, ' + ('점수 있는 구끼리' if PCT_ALL_GU else '25개 구 기준') + ')'
USER_TOPICS = [t for t in TOPICS if t[0] in '1234']


def make_total(pk):
    """주제별 결과(pk = picked 꼴)로 선별 표시·백분위·종합 표를 만든다. 주제 4 버전 비교에도 쓴다."""
    flag = pd.DataFrame({t: pd.Series(GU, index=GU).isin(pk[t][1]) for t in TOPICS})
    pct_in = pd.DataFrame({t: pk[t][0].rank(pct=True) for t in TOPICS})
    pct_all = pd.DataFrame({t: pk[t][0].fillna(-np.inf).rank(pct=True).where(pk[t][0].notna()) for t in TOPICS})
    pct, pct_ref = (pct_all, pct_in) if PCT_ALL_GU else (pct_in, pct_all)
    total = pd.DataFrame({
        '선별 횟수(주제 1~4)': flag[USER_TOPICS].sum(axis=1),
        '선별 횟수(전체)': flag.sum(axis=1),
        '평균 백분위(주제 1~4)': pct[USER_TOPICS].mean(axis=1),
        '평균 백분위(전체)': pct.mean(axis=1),
        ref_col: pct_ref.mean(axis=1),
        '선별된 주제': flag.apply(lambda r: ', '.join(t.split()[0] for t in flag.columns if r[t]), axis=1),
    }).sort_values(['선별 횟수(전체)', '평균 백분위(전체)'], ascending=False)
    return flag, pct_in, pct_all, pct, total


flag, pct_in, pct_all, pct, total = make_total(picked)
print('백분위 기준 :', '25개 구 전체' if PCT_ALL_GU else '주제마다 점수가 있는 구끼리 (점수 없는 구는 포함하지 않음)')
print(f'주제 4 업무지구 버전 : {WORK_VERSION}')
total.round(2)'''

C['sum_work'] = r'''# 주제 4를 다른 버전으로 바꾸면 종합이 어떻게 달라지는가
T4 = next(t for t in TOPICS if t.startswith('4 '))
alt_v = 'B' if WORK_VERSION == 'A' else 'A'
picked_alt = dict(picked)
picked_alt[T4] = (work[f'업무지구 대비({alt_v})'].reindex(GU), chosen4_by[alt_v])
total_alt = make_total(picked_alt)[-1]
cmp = pd.DataFrame({f'순위({WORK_VERSION})': pd.Series(range(1, len(GU) + 1), index=total.index),
                    f'선별 횟수({WORK_VERSION})': total['선별 횟수(전체)'],
                    f'순위({alt_v})': pd.Series(range(1, len(GU) + 1), index=total_alt.index),
                    f'선별 횟수({alt_v})': total_alt['선별 횟수(전체)']}).loc[total.index]
changed = cmp.index[cmp[f'선별 횟수({WORK_VERSION})'] != cmp[f'선별 횟수({alt_v})']].tolist()
print(f'주제 4 선별 : 버전 {WORK_VERSION} = {", ".join(chosen4_by[WORK_VERSION])} / 버전 {alt_v} = {", ".join(chosen4_by[alt_v])}')
print(f'선별 횟수가 바뀌는 구 : {", ".join(changed) or "없음"}')
print(f'상위 {TOP_N} : 버전 {WORK_VERSION} = {", ".join(total.index[:TOP_N])} / 버전 {alt_v} = {", ".join(total_alt.index[:TOP_N])}')
cmp.head(10)'''

C['sum_test'] = r'''test_table().round(4)'''

C['sum_test_plot'] = r'''plot_test_summary(order=total.index.tolist(), title='주제별 검정 한눈에 보기 (열 = 종합 순위 순)')'''

C['sum_plot'] = r'''order = total.index
fig, ax = plt.subplots(figsize=(11, 9))
sns.heatmap(pct.loc[order], cmap='Reds', vmin=0, vmax=1, ax=ax, cbar_kws={'label': '백분위 (1 = 가장 필요)'},
            annot=flag.loc[order].replace({True: '●', False: ''}), fmt='', annot_kws={'color': 'black', 'fontsize': 10})
ax.grid(False)
ax.set_title('주제별 필요도 백분위 (' + ('25개 구 기준' if PCT_ALL_GU else '점수 있는 구끼리') +
             ', ● = 그 주제에서 선별, 빈칸 = 해당 없음)')
ax.set_xlabel('')
ax.set_ylabel('')
plt.xticks(rotation=35, ha='right')
plt.tight_layout()
plt.show()'''

C['sum_corr'] = r'''# 주제끼리 같은 구를 고르는지 : 점수의 Spearman 순위 상관 (해당 없음인 구는 그 쌍에서 뺀다)
pct.corr(method='spearman', min_periods=8).round(2)'''

C['sum_list'] = r'''TOPICS = sorted(picked, key=lambda t: int(t.split()[0]))    # 주제 번호 순
pd.DataFrame({'선별된 구': {t: ', '.join(picked[t][1]) for t in TOPICS},
              '선별 수': {t: len(picked[t][1]) for t in TOPICS}})'''
