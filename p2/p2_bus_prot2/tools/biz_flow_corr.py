"""구별 중점 업종(1.4)과 버스 유동량(1.1)의 상관, 업종끼리의 상관. 결과는 화면에 출력하고, 다음 스크립트가 읽을 구별 표만 p2/tools/_work/biz_flow/에 둔다.
보고서 p2_bus_prot2/reports/md/p2_업종_유동량_상관_보고서 3–5절의 숫자가 여기서 나온다. 다음 순서 : biz_flow_model.py → biz_flow_figs.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 100)
pd.set_option('display.width', 220)

P2 = Path(__file__).resolve().parents[2]
SCHEME = P2 / 'scheme'
OUT = P2 / 'tools' / '_work' / 'biz_flow'
OUT.mkdir(parents=True, exist_ok=True)
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']   # ARS번호 앞 두 자리 01~25 순서
N_DAYS, N_WEEKDAYS = 30, 21
UPJONG = {'한식 일반': '한식 일반 음식점업', '커피': '커피전문점', '주점': '기타주점업', '학원': '일반 교과 학원',
          '육류': '한식 육류요리 전문점', '부동산': '부동산 중개 및 대리업'}
FOCUS = ['한식 일반', '커피', '주점', '학원']    # 사용자가 정한 중점 업종
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))


def title(s):
    print(f'\n=== {s} ===')


# ── 1. 버스 유동량(승차 + 하차) ────────────────────────────
title('1. 버스 유동량 (1.1)')
raw = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  dtype={'버스정류장ARS번호': str, '노선번호': str})
raw['앞두자리'] = pd.to_numeric(raw['버스정류장ARS번호'].str[:2], errors='coerce')
raw['유동량'] = raw['승차총승객수'] + raw['하차총승객수']
in_seoul = raw['앞두자리'].between(1, 25)
print(f'전체 {len(raw):,}행, 일수 {raw["사용일자"].nunique()}, 서울 정류장 {in_seoul.sum():,}행')
print(f"제외 : '~'(가상 기점·종점) {(raw['버스정류장ARS번호'] == '~').sum():,}행, 서울 밖 {(raw['앞두자리'] > 25).sum():,}행")
print(f"제외한 행의 유동량 몫 : {raw.loc[~in_seoul, '유동량'].sum() / raw['유동량'].sum():.2%}")

bus = raw[in_seoul].copy()
bus['자치구'] = bus['앞두자리'].astype(int).map(lambda i: GU[i - 1])
bus['평일'] = pd.to_datetime(bus['사용일자'].astype(str)).dt.dayofweek < 5
assert bus['사용일자'].nunique() == N_DAYS
assert bus.loc[bus['평일'], '사용일자'].nunique() == N_WEEKDAYS

g = bus.groupby('자치구')
gu = pd.DataFrame({
    '승차': g['승차총승객수'].sum() / N_DAYS,
    '하차': g['하차총승객수'].sum() / N_DAYS,
    '유동량': g['유동량'].sum() / N_DAYS,
    '평일 유동량': bus[bus['평일']].groupby('자치구')['유동량'].sum() / N_WEEKDAYS,
    '주말 유동량': bus[~bus['평일']].groupby('자치구')['유동량'].sum() / (N_DAYS - N_WEEKDAYS),
}).reindex(GU)

# ── 2. 정류장 수, 거주인구 ─────────────────────────────────
title('2. 정류장 수 (1.1), 거주인구 (1.3)')
st = pd.read_csv(SCHEME / '1.1 bus_station.csv', encoding='utf-8-sig', dtype={'ARS-ID': str})
st_pre = pd.to_numeric(st['ARS-ID'].str[:2], errors='coerce')
gu['정류장 수'] = st_pre[st_pre.between(1, 25)].astype(int).map(lambda i: GU[i - 1]).value_counts().reindex(GU)
ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
print('주민등록 기간 :', ppl['기간'].iloc[0])
ppl = ppl[ppl['자치구'].isin(GU)].set_index('자치구').reindex(GU)
gu['거주인구'] = num(ppl['계'])
print(f"정류장 {gu['정류장 수'].sum():,}개, 거주인구 {gu['거주인구'].sum():,}명")

# ── 3. 업종 ───────────────────────────────────────────────
title('3. 업종 (1.4)')
b_raw = pd.read_csv(SCHEME / '1.4 business_type.csv', encoding='utf-8-sig', header=None, dtype=str)
biz = b_raw.iloc[3:].set_axis(['자치구', '동'] + [f'{u}_{k}' for u, k in zip(b_raw.iloc[1, 2:], b_raw.iloc[2, 2:])],
                              axis=1).reset_index(drop=True)
BIZ_COLS = list(biz.columns[2:])
biz[BIZ_COLS] = biz[BIZ_COLS].replace('-', '0').apply(num)
dong = biz[(biz['자치구'] != '합계') & (biz['동'] != '소계')]
biz_gu = biz[biz['동'] == '소계'].set_index('자치구')[BIZ_COLS].reindex(GU)
print('구 소계 = 동 합계 :', (dong.groupby('자치구')[BIZ_COLS].sum().reindex(GU) == biz_gu).all().all())
print('합계 행 = 구 소계 합 :', (biz_gu.sum() == biz[biz['자치구'] == '합계'][BIZ_COLS].iloc[0]).all())

X = pd.DataFrame(index=GU)
for k in ['사업체수', '종사자수']:
    for short, name in UPJONG.items():
        X[f'{short}_{k}'] = biz_gu[f'{name}_{k}']
    X[f'한식+육류_{k}'] = X[f'한식 일반_{k}'] + X[f'육류_{k}']
    X[f'중점 4개 합_{k}'] = X[[f'{u}_{k}' for u in FOCUS]].sum(axis=1)
    X[f'중점 4개+부동산 합_{k}'] = X[f'중점 4개 합_{k}'] + X[f'부동산_{k}']
BIZ_N = X.filter(like='_사업체수').rename(columns=lambda c: c.replace('_사업체수', ''))   # 사업체 수만


# ── 4. 상관 계산 도구 ──────────────────────────────────────
def bh(p):
    """Benjamini-Hochberg q값."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    q = p[order] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1].clip(max=1)
    out = np.empty(len(p))
    out[order] = q
    return out


def partial_spearman(x, y, controls):
    """통제 변수를 뺀 순위 편상관."""
    rx, ry = stats.rankdata(x), stats.rankdata(y)
    Z = np.column_stack([np.ones(len(x))] + [stats.rankdata(c) for c in controls])
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    r = np.corrcoef(res(rx), res(ry))[0, 1]
    df = len(x) - 2 - len(controls)
    t = r * np.sqrt(df / (1 - r ** 2))
    return r, 2 * stats.t.sf(abs(t), df)


def corr_row(x, y):
    """두 변수의 Pearson·Spearman과 이상치 영향(구 1개씩 빼기, 중구·강남 빼기)."""
    r, p_r = stats.pearsonr(x, y)
    rho, p_s = stats.spearmanr(x, y)
    loo = pd.Series({g: stats.spearmanr(x.drop(g), y.drop(g))[0] for g in GU})
    keep = ~x.index.isin(['중구', '강남구'])
    return {'Pearson r': r, 'p(r)': p_r, 'Spearman ρ': rho, 'p(ρ)': p_s, '구 1개 뺀 ρ 최소': loo.min(),
            '그때 뺀 구': loo.idxmin(), '구 1개 뺀 ρ 최대': loo.max(), '중구·강남 뺀 ρ': stats.spearmanr(x[keep], y[keep])[0]}


def corr_table(xdf, y, controls=None):
    rows = []
    for c in xdf.columns:
        row = {'변수': c, **corr_row(xdf[c], y)}
        if controls is not None:
            row['편상관 ρ'], row['p(편상관)'] = partial_spearman(xdf[c], y, controls)
        rows.append(row)
    t = pd.DataFrame(rows).set_index('변수')
    t.insert(4, 'q(ρ)', bh(t['p(ρ)']))
    return t.sort_values('Spearman ρ', ascending=False)


# ── 5. 전제 확인 : 인구, 부동산 ────────────────────────────
title('4. 전제 확인 : 거주인구 vs 유동량')
print(pd.DataFrame([corr_row(gu['거주인구'], gu['유동량'])], index=['거주인구 vs 유동량']).round(3).to_string())
no_core = ~gu.index.isin(['종로구', '중구'])    # 기존 보고서의 민감도 분석과 같은 조건
r_nc = stats.pearsonr(gu.loc[no_core, '거주인구'], gu.loc[no_core, '유동량'])
s_nc = stats.spearmanr(gu.loc[no_core, '거주인구'], gu.loc[no_core, '유동량'])
print(f"종로·중구 뺀 거주인구 vs 유동량 : Pearson r = {r_nc[0]:.3f} (p = {r_nc[1]:.3f}), Spearman ρ = {s_nc[0]:.3f} (p = {s_nc[1]:.3f})")
print('\n거주인구·유동량·정류장 수 (Spearman)')
print(gu[['유동량', '거주인구', '정류장 수']].corr(method='spearman').round(3).to_string())

title('5. 전제 확인 : 업종별 사업체 수와 인구·유동량 (Spearman, 인구 통제 편상관)')
rows = []
for c in BIZ_N.columns:
    rho_p = stats.spearmanr(BIZ_N[c], gu['거주인구'])
    rho_f = stats.spearmanr(BIZ_N[c], gu['유동량'])
    pr, pp = partial_spearman(BIZ_N[c], gu['유동량'], [gu['거주인구']])
    rows.append({'업종': c, 'ρ(인구)': rho_p[0], 'p(인구)': rho_p[1], 'ρ(유동량)': rho_f[0], 'p(유동량)': rho_f[1],
                 '인구 통제 ρ(유동량)': pr, 'p(통제)': pp})
print(pd.DataFrame(rows).set_index('업종').round(3).to_string())

# ── 6. 결과 ───────────────────────────────────────────────
title('6. 구별 표 (유동량 순)')
show = pd.concat([gu[['유동량', '거주인구', '정류장 수']], BIZ_N], axis=1)
print(show.round(0).astype(int).sort_values('유동량', ascending=False).to_string())

title('7. 유동량 vs 사업체·종사자 수 (편상관 : 인구·정류장 수 통제)')
main = corr_table(X, gu['유동량'], controls=[gu['거주인구'], gu['정류장 수']])
print(main.round(3).to_string())

title('8. 대상별 Spearman ρ (승차, 하차, 평일, 주말)')
print(pd.DataFrame({t: X.apply(lambda c: stats.spearmanr(c, gu[t])[0])
                    for t in ['승차', '하차', '평일 유동량', '주말 유동량']}).loc[main.index].round(3).to_string())

title('9. 규모를 뺀 비교 : 인구 1인당 유동량 vs 인구 1인당 사업체 수')
per = corr_table(BIZ_N.div(gu['거주인구'], axis=0), gu['유동량'] / gu['거주인구'])
print(per.round(3).to_string())

title('10. 규모를 뺀 비교 : 정류장 1개당 유동량 vs 정류장 1개당 사업체 수')
per_st = corr_table(BIZ_N.div(gu['정류장 수'], axis=0), gu['유동량'] / gu['정류장 수'])
print(per_st.round(3).to_string())

title('11. 업종끼리의 상관 (구별 사업체 수)')
PAIRS = [('한식 일반', '육류'),
         ('커피', '한식 일반'), ('커피', '육류'), ('커피', '한식+육류'),
         ('주점', '한식 일반'), ('주점', '육류'), ('주점', '한식+육류'),
         ('주점', '커피')]
rows = []
for a, b in PAIRS:
    x, y = BIZ_N[a], BIZ_N[b]
    pr, pp = partial_spearman(x, y, [gu['거주인구']])
    rows.append({'쌍': f'{a} vs {b}', **corr_row(x, y), '인구 통제 ρ': pr, 'p(통제)': pp,
                 '인구 1인당 ρ': stats.spearmanr(x / gu['거주인구'], y / gu['거주인구'])[0]})
pairs = pd.DataFrame(rows).set_index('쌍')
pairs.insert(4, 'q(ρ)', bh(pairs['p(ρ)']))
print(pairs.round(3).to_string())

show.to_csv(OUT / 'biz_bus_gu_table.csv', encoding='utf-8-sig')   # biz_flow_model.py·biz_flow_figs.py가 읽는다
print('\n저장 :', OUT)
