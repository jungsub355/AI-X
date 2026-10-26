"""p2_버스수요분석_자료분석.pdf 재검증 (2026-10-26)

1. 구별 노선 수 : ARS 앞 두 자리(보고서 방식) vs 정류장 좌표로 구 판정 vs 노선 경유 정보(OA-1095) 좌표
2. 보고서 7절 상관표 재현 (* = 1.5명)
3. 유동인구 '*'(3명 미만) 대체값 민감도 : 0, 1, 1.5, 2, 2.9 → 상관과 잔차 순위(승차가 적은/많은 구)
4. 8-2절 '(계산 필요)' 가설 3개 검정 + Holm 보정

데이터는 읽기만 한다. 결과는 화면에만 출력하고 파일은 만들지 않는다.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
pd.set_option('display.max_columns', 30)
pd.set_option('display.unicode.east_asian_width', True)

BASE = Path(__file__).resolve().parent
SCHEME, RAW = BASE.parent / 'scheme', BASE.parent / 'rawfiles'   # p2/ 아래로 옮김(2026-10-27)
FILES = {
    'bus': SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv',
    'moving': SCHEME / '1.2 seoul_moving_month_4.csv',
    'people': SCHEME / '1.3 seoul_people.csv',
    'loc': RAW / '2022년각월1일기준_서울시버스정류소위치정보.csv',
    'route': RAW / '2022년각월1일기준_서울시노선별정류소정보.csv',
    'geo': BASE.parents[1] / 'p1' / 'aix_beginner_p1_eda_vibe_final' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson',
}
missing = [f'{k}: {p}' for k, p in FILES.items() if not p.exists()]
if missing:
    print('없는 파일 :', *missing, sep='\n  ')
    sys.exit(1)

GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
GU_CODE = {11000 + 10 * (i + 1): g for i, g in enumerate(GU)}   # 생활이동 데이터의 구 코드 11010~11250
N_DAYS = 30
STARS = [0, 1, 1.5, 2, 2.9]


def section(title):
    print(f'\n{"=" * 80}\n{title}\n{"=" * 80}')


# ---------------------------------------------------------------- 구 경계(행정동 geojson) 판정
geo = json.loads(FILES['geo'].read_text(encoding='utf-8'))
polys = []   # (자치구, [ring 배열...], bbox)
for f in geo['features']:
    gu = f['properties']['adm_nm'].split()[1]
    g = f['geometry']
    parts = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for rings in parts:
        rings = [np.asarray(r, dtype=float) for r in rings]
        allpt = np.vstack(rings)
        polys.append((gu, rings, (*allpt.min(axis=0), *allpt.max(axis=0))))


def assign_gu(lon, lat):
    """좌표마다 자치구 이름을 돌려준다(짝홀 규칙 광선 투사). 어느 구에도 없으면 '서울 외'."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    out = np.full(len(lon), '서울 외', dtype=object)
    for gu, rings, (x0, y0, x1, y1) in polys:
        idx = np.where((lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1))[0]
        if len(idx) == 0:
            continue
        px, py = lon[idx, None], lat[idx, None]
        cross = np.zeros(len(idx), dtype=int)
        for r in rings:
            xi, yi, xj, yj = r[:-1, 0], r[:-1, 1], r[1:, 0], r[1:, 1]
            with np.errstate(divide='ignore', invalid='ignore'):
                c = ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi) + xi)
            cross += c.sum(axis=1)
        out[idx[cross % 2 == 1]] = gu
    return out


# ---------------------------------------------------------------- 버스 승하차
bus = pd.read_csv(FILES['bus'], encoding='cp949',
                  usecols=['노선번호', '버스정류장ARS번호', '승차총승객수', '하차총승객수'],
                  dtype={'노선번호': str, '버스정류장ARS번호': str})
bus = bus[bus['버스정류장ARS번호'] != '~'].copy()
pre = bus['버스정류장ARS번호'].str[:2].astype(int)
bus['구_ARS'] = pre.map(lambda i: GU[i - 1] if 1 <= i <= 25 else '서울 외')

loc = pd.read_csv(FILES['loc'], encoding='cp949', dtype={'STTN_NO': str})
loc = loc[loc['STDR_DE'] == 20220401].copy()
loc['버스정류장ARS번호'] = loc['STTN_NO'].str.zfill(5)
loc = loc.groupby('버스정류장ARS번호').agg(경도=('CRDNT_X', 'mean'), 위도=('CRDNT_Y', 'mean')).reset_index()
loc['구_좌표'] = assign_gu(loc['경도'], loc['위도'])
bus = bus.merge(loc[['버스정류장ARS번호', '구_좌표']], on='버스정류장ARS번호', how='left')
bus['구_좌표'] = bus['구_좌표'].fillna('좌표 없음')

# 노선 경유 정보(OA-1095) : 노선이 실제로 지나는 정류장 좌표로 구 판정
rs = pd.read_csv(FILES['route'], encoding='cp949', dtype=str)
rs = rs[rs['STDR_DE'] == '20220401'].copy()
shifted = rs['Unnamed: 9'].notna()   # 정류장 이름의 쉼표 때문에 열이 밀린 행 바로잡기 (노트북 7-1절과 같은 처리)
rs.loc[shifted, 'CRDNT_X'] = rs.loc[shifted, 'CRDNT_Y']
rs.loc[shifted, 'CRDNT_Y'] = rs.loc[shifted, 'Unnamed: 9']
rs[['CRDNT_X', 'CRDNT_Y']] = rs[['CRDNT_X', 'CRDNT_Y']].astype(float)
rs['노선번호'] = rs['ROUTE_NM'].map(lambda s: re.sub(r'(?<=[0-9A-Z])[가-힣]+$', '', s))
rs['구_경유'] = assign_gu(rs['CRDNT_X'], rs['CRDNT_Y'])

# ---------------------------------------------------------------- 1. 구별 노선 수 세 가지 방법
section('1. 구별 노선 수 : ARS 앞자리(보고서) vs 정류장 좌표 vs 노선 경유 좌표')
seoul = bus[bus['구_ARS'] != '서울 외']
print(f"승하차 데이터 노선 {bus['노선번호'].nunique()}개 / 경유 정보 노선 {rs['노선번호'].nunique()}개")
print(f"서울 번호대(01~25) 정류장 승차 중 좌표가 붙은 비율 : "
      f"{seoul.loc[seoul['구_좌표'] != '좌표 없음', '승차총승객수'].sum() / seoul['승차총승객수'].sum():.1%}")

stop_gu = bus.drop_duplicates('버스정류장ARS번호')
both = stop_gu[(stop_gu['구_ARS'] != '서울 외') & (~stop_gu['구_좌표'].isin(['좌표 없음']))]
diff = both[both['구_ARS'] != both['구_좌표']]
print(f"ARS 앞자리 구 ≠ 좌표 구 : {len(diff):,} / {len(both):,}개 정류장 ({len(diff) / len(both):.1%})")
print('어긋나는 조합 상위 10 :')
print(diff.groupby(['구_ARS', '구_좌표']).size().sort_values(ascending=False).head(10).to_string())

routes = pd.DataFrame({
    '노선수_ARS': seoul.groupby('구_ARS')['노선번호'].nunique(),
    '노선수_좌표': bus[bus['구_좌표'].isin(GU)].groupby('구_좌표')['노선번호'].nunique(),
    '노선수_경유': rs[rs['구_경유'].isin(GU)].groupby('구_경유')['노선번호'].nunique(),
}).reindex(GU)
print('\n구별 노선 수 (노선수_ARS 오름차순) :')
print(routes.sort_values('노선수_ARS').to_string())

a = set(seoul.loc[seoul['구_ARS'] == '강동구', '노선번호'])
c = set(rs.loc[rs['구_경유'] == '강동구', '노선번호'])
print(f'\n강동구 노선(ARS 방식, {len(a)}개) :', ', '.join(sorted(a)))
print(f'경유 좌표로는 강동구를 지나지만 ARS 방식에서 빠진 노선({len(c - a)}개) :', ', '.join(sorted(c - a)))

# ---------------------------------------------------------------- 생활이동(유동인구) 한 번에 집계
section('생활이동 데이터 집계 (1.44GB, 나눠 읽기)')
KEYS = ['도착코드', '외부출발', '심야', '출근', '고령']
parts, n_rows, n_star, n_bad = [], 0, 0, 0
for ch in pd.read_csv(FILES['moving'], encoding='utf-8', chunksize=3_000_000,
                      usecols=['도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동인구(합)'],
                      dtype={'이동인구(합)': str}):
    n_rows += len(ch)
    ch = ch[ch['도착 시군구 코드'].between(11010, 11250)]
    raw = ch['이동인구(합)']
    star = raw.eq('*')
    val = pd.to_numeric(raw.where(~star), errors='coerce')
    n_star += int(star.sum())
    n_bad += int((val.isna() & ~star).sum())
    h = ch['도착시간']
    key = pd.DataFrame({'도착코드': ch['도착 시군구 코드'],
                        '외부출발': ~ch['출발 시군구 코드'].between(11010, 11250),
                        '심야': h.between(0, 4), '출근': h.between(7, 9), '고령': ch['나이'] >= 65,
                        '값': val.fillna(0), '별': star.astype(int)})
    parts.append(key.groupby(KEYS, as_index=False)[['값', '별']].sum())
    print(f'  {n_rows:,}행 읽음', flush=True)
mv = pd.concat(parts).groupby(KEYS, as_index=False).sum()
print(f"전체 {n_rows:,}행 / 서울 도착 행 중 '*' {n_star:,}행 / 숫자도 '*'도 아닌 값 {n_bad:,}행")


def moving_gu(k):
    """'*'을 k명으로 바꿨을 때 구별 도착 유동인구와 비중."""
    d = mv.assign(인원=mv['값'] + k * mv['별'])
    g = d.groupby('도착코드')
    out = pd.DataFrame({
        '유동_도착': g['인원'].sum(),
        '수도권유입': d[d['외부출발']].groupby('도착코드')['인원'].sum(),
        '심야비중': d[d['심야']].groupby('도착코드')['인원'].sum(),
        '출근비중': d[d['출근']].groupby('도착코드')['인원'].sum(),
        '고령도착비중': d[d['고령']].groupby('도착코드')['인원'].sum(),
    })
    for col in ['심야비중', '출근비중', '고령도착비중']:
        out[col] = out[col] / out['유동_도착']
    out.index = out.index.map(GU_CODE)
    return out.reindex(GU)


# ---------------------------------------------------------------- 주민등록
people = pd.read_csv(FILES['people'], sep='\t', encoding='cp949', header=2)
people = people[people['자치구'].isin(GU)].set_index('자치구').reindex(GU)
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''), errors='coerce')
people = pd.DataFrame({'거주인구': num(people['계']), '세대당인구': num(people['세대당인구']),
                       '고령자': num(people['65세이상고령자'])}, index=GU)
people['고령비율'] = people['고령자'] / people['거주인구']

# ---------------------------------------------------------------- 구 단위 표
df = pd.DataFrame({
    '승차_ARS': seoul.groupby('구_ARS')['승차총승객수'].sum(),
    '승차_좌표': bus[bus['구_좌표'].isin(GU)].groupby('구_좌표')['승차총승객수'].sum(),
    '정류장수': seoul.groupby('구_ARS')['버스정류장ARS번호'].nunique(),
}).reindex(GU).join(routes).join(people)
df['1인당승차'] = df['승차_ARS'] / df['거주인구']
df['정류장일평균승차'] = df['승차_ARS'] / df['정류장수'] / N_DAYS


def corr(x, y):
    r, p = stats.pearsonr(x, y)
    rho, ps = stats.spearmanr(x, y)
    return {'Pearson r': round(r, 3), 'p': round(p, 4), 'Spearman ρ': round(rho, 3), 'p(ρ)': round(ps, 4)}


def resid(y, x):
    b1, b0 = np.polyfit(np.log(x), np.log(y), 1)
    return np.log(y) - (b0 + b1 * np.log(x))


# ---------------------------------------------------------------- 2. 보고서 7절 재현
section("2. 보고서 7절 상관표 재현 (X → 구별 월 버스 승차, '*' = 1.5명, n = 25)")
m15 = moving_gu(1.5)
d = df.join(m15)
rows = {
    '노선 수 (ARS 방식, 보고서)': corr(d['노선수_ARS'], d['승차_ARS']),
    '노선 수 (정류장 좌표 방식)': corr(d['노선수_좌표'], d['승차_좌표']),
    '노선 수 (경유 좌표 방식)': corr(d['노선수_경유'], d['승차_좌표']),
    '유동인구(도착 합계)': corr(d['유동_도착'], d['승차_ARS']),
    '정류장 수': corr(d['정류장수'], d['승차_ARS']),
    '수도권에서 들어오는 유동인구': corr(d['수도권유입'], d['승차_ARS']),
    '거주인구': corr(d['거주인구'], d['승차_ARS']),
}
print(pd.DataFrame(rows).T.to_string())
print('\n보고서 값 : 노선 0.67/<0.001/0.67, 유동 0.57/0.003/0.43, 정류장 0.56/0.004/0.57, 수도권 0.48/0.016/0.26, 거주 0.37/0.073/0.37')

# ---------------------------------------------------------------- 3. '*' 민감도
section("3. '*' 대체값 민감도 : log(승차) ~ log(유동) 잔차")
summary, res_tbl = [], {}
for k in STARS:
    mk = moving_gu(k)
    e = pd.Series(resid(df['승차_ARS'], mk['유동_도착']), index=GU)
    res_tbl[f'*={k}'] = e.round(2)
    c = corr(mk['유동_도착'], df['승차_ARS'])
    summary.append({'*': k, 'Pearson r': c['Pearson r'], 'p': c['p'], 'Spearman ρ': c['Spearman ρ'],
                    '승차 적은 3구': ', '.join(e.nsmallest(3).index), '승차 많은 3구': ', '.join(e.nlargest(3).index)})
print(pd.DataFrame(summary).to_string(index=False))
print('\n구별 잔차 (*=1.5 기준 오름차순) :')
print(pd.DataFrame(res_tbl).sort_values('*=1.5').to_string())

e_xy = pd.Series(resid(df['승차_좌표'], m15['유동_도착']), index=GU)
print("\n(참고) 승차를 정류장 좌표로 구 판정했을 때 :",
      '적은 3구 =', ', '.join(e_xy.nsmallest(3).index), '/ 많은 3구 =', ', '.join(e_xy.nlargest(3).index))

# ---------------------------------------------------------------- 4. 8-2절 가설 검정
section("4. 8-2절 '(계산 필요)' 가설 검정 (유의수준 5%, '*' = 1.5명)")


def two_group(label, x, y):
    """x의 중앙값보다 큰 구(상위) vs 나머지(하위)로 나눠 y를 비교한다."""
    hi = x > x.median()
    a, b = y[hi], y[~hi]
    t = stats.ttest_ind(a, b, equal_var=False)
    u = stats.mannwhitneyu(a, b, alternative='two-sided')
    print(f'{label}\n  상위 {hi.sum()}구 평균 {a.mean():.2f} / 하위 {(~hi).sum()}구 평균 {b.mean():.2f}'
          f'\n  Welch t = {t.statistic:.2f}, p = {t.pvalue:.4f} / Mann-Whitney U = {u.statistic:.0f}, p = {u.pvalue:.4f}')
    print('  상위 구 :', ', '.join(x[hi].index))
    return t.pvalue


tests = {}
tests['H3 노선 수(ARS) 상위 → 1인당 승차'] = two_group('H3. 노선 수(ARS 방식) 상위 구는 하위 구보다 1인당 승차가 많다',
                                                    d['노선수_ARS'], d['1인당승차'])
p_h3b = two_group('H3-보조. 노선 수를 경유 좌표 방식으로 셌을 때', d['노선수_경유'], d['1인당승차'])
tests['H4 고령비율 상위 → 정류장 일평균 승차'] = two_group('H4. 고령 비율(65세+/거주인구) 상위 구는 정류장 일평균 승차가 많다',
                                                     d['고령비율'], d['정류장일평균승차'])
c5 = corr(d['심야비중'], d['세대당인구'])
print(f"H5. 심야(0~4시) 도착 비중이 높은 구는 세대당인구가 낮다\n  {c5}")
tests['H5 심야 비중 ↔ 세대당인구 (Pearson)'] = c5['p']

ps = pd.Series(tests).sort_values()
holm = (ps * np.arange(len(ps), 0, -1)).cummax().clip(upper=1)
print('\nHolm 보정 (가설 3개) :')
print(pd.DataFrame({'p': ps.round(4), 'Holm p': holm.round(4), '5% 기각': holm < 0.05}).to_string())

section('참고 : 구별 지표')
show = d[['승차_ARS', '노선수_ARS', '노선수_경유', '정류장수', '1인당승차', '정류장일평균승차',
          '고령비율', '세대당인구', '심야비중', '출근비중', '고령도착비중']].copy()
show['승차_ARS'] = (show['승차_ARS'] / 1e4).round(0)
print(show.rename(columns={'승차_ARS': '승차(만명)'}).round(3).sort_values('1인당승차').to_string())
