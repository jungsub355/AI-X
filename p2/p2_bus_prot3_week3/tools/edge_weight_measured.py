"""구간(간선) 가중치 2단계 : 승객 수 5가지 방식. 노트북과 보고서는 건드리지 않는다.

간선 A → B = OA-1095(2022-04-01)의 노선별 순번에서 연속한 두 정류장(방향 있음). 승하차는 OA-12913 시간대별 실측, 명/일(30일 평균).
  승차 = A에서 탄 인원 / 하차 = B에서 내린 인원 / 승하차 = 승차 + 하차
  구간 차이 = 승차 − 하차 / 누적 = 첫 정류장부터 A까지 누적한 (승차 − 하차) = 구간을 지나는 인원 추정
기본은 승하차 값을 보정하지 않는다. 누적값이 음수여도 0으로 바꾸지 않는다.
  --alight-fix : 하차 보정을 켠다. 노선의 하루 전체 승차 ÷ 하차 비를 모든 시간대의 하차에 곱한다(승차와 하차의 차이가 하차 미태그 때문이라는 가정).
                 결과 파일 이름에 _하차보정이 붙어 기본 결과를 덮어쓰지 않는다.
한 노선이 같은 정류장을 두 번 지날 때 : 첫 순번 = 마지막 순번이면 승차는 처음, 하차는 끝에 둔다(가정). 그 밖에는 똑같이 나눈다.
결과 : ../outputs/ (csv, 상위 20개 html 표, git 무시)
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
ALIGHT_FIX = '--alight-fix' in sys.argv
SUFFIX = '_하차보정' if ALIGHT_FIX else ''
P2 = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1] / 'outputs'
OUT.mkdir(exist_ok=True)
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
N_DAYS, TOP_TABLE = 30, 20
M_PER_LON, M_PER_LAT = 88_200, 111_000       # prototype 노트북 9-2절과 같은 근사
BANDS = {'06–09시': range(6, 10), '10–15시': range(10, 16), '16–19시': range(16, 20)}
ALL = '하루 전체'
COLS = {ALL: range(24), **BANDS}
MEASURES = ['승차', '하차', '승하차', '구간 차이', '누적']
pd.set_option('display.width', 240)
pd.set_option('display.max_columns', 40)
pd.set_option('display.unicode.east_asian_width', True)
print(f"하차 보정 : {'켬' if ALIGHT_FIX else '끔'}")

# ---------------- 1. 노선 순번 (OA-1095)
oa = pd.read_csv(P2 / 'rawfiles' / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str,
                 usecols=['STDR_DE', 'ROUTE_ID', 'ROUTE_NM', 'STTN_SN', 'NODE_ID', 'STTN_NO', 'NODE_NM', 'CRDNT_X', 'CRDNT_Y'])
oa = oa[oa['STDR_DE'] == '20220401'].copy()
oa['STTN_SN'] = oa['STTN_SN'].astype(int)
oa['경도'], oa['위도'] = pd.to_numeric(oa['CRDNT_X'], errors='coerce'), pd.to_numeric(oa['CRDNT_Y'], errors='coerce')
oa = oa.sort_values(['ROUTE_ID', 'STTN_SN']).reset_index(drop=True)
print(f"OA-1095 : {len(oa):,}행, ROUTE_ID {oa['ROUTE_ID'].nunique()}개, 노선명 {oa['ROUTE_NM'].nunique()}개, 정류장 {oa['NODE_ID'].nunique():,}개, "
      f"좌표 없는 행 {oa['경도'].isna().sum()}개, 순번이 1부터 빠짐없는 ROUTE_ID 비중 "
      f"{oa.groupby('ROUTE_ID')['STTN_SN'].apply(lambda s: list(s) == list(range(1, len(s) + 1))).mean():.1%}")
name_ids = oa.groupby('ROUTE_NM')['ROUTE_ID'].nunique()
print(f"같은 노선명에 ROUTE_ID가 둘 이상인 노선 {(name_ids > 1).sum()}개 : {name_ids[name_ids > 1].index.tolist()[:20]}")

# ---------------- 2. 시간대별 승하차 (OA-12913)
h = pd.read_csv(P2 / 'rawfiles' / '2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv', encoding='cp949',
                dtype={'버스정류장ARS번호': str, '노선번호': str, '표준버스정류장ID': str})
on = lambda x: f'{x:02d}시승차총승객수' if x == 0 else f'{x}시승차총승객수'
off = lambda x: f'{x:02d}시하차총승객수' if x == 0 else f'{x}시하차총승객수'
HOURLY = {f'{x:02d}시': [x] for x in range(24)}     # 1시간 단위 지도용
for c, hours in {**COLS, **HOURLY}.items():
    h[f'승차 {c}'] = h[[on(x) for x in hours]].sum(axis=1) / N_DAYS
    h[f'하차 {c}'] = h[[off(x) for x in hours]].sum(axis=1) / N_DAYS
VALS = [f'{k} {c}' for c in {**COLS, **HOURLY} for k in ('승차', '하차')]
TILDE = h['버스정류장ARS번호'] == '~'
print(f"\nOA-12913 : {len(h):,}행, 노선번호 {h['노선번호'].nunique()}개, 하루 승차 {h[f'승차 {ALL}'].sum():,.0f}명, 하차 {h[f'하차 {ALL}'].sum():,.0f}명, "
      f"'~' 행 {TILDE.sum()}개 (승차 {h.loc[TILDE, f'승차 {ALL}'].sum():,.0f}명)")

# 교재 일별 자료와 대조
daily = pd.read_csv(P2 / 'scheme' / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                    dtype={'버스정류장ARS번호': str, '노선번호': str})
d_key = daily.groupby(['노선번호', '버스정류장ARS번호'])['승차총승객수'].sum() / N_DAYS
h_key = h.groupby(['노선번호', '버스정류장ARS번호'])[f'승차 {ALL}'].sum()
both = pd.concat([d_key, h_key], axis=1, keys=['교재', '시간대']).dropna()
print(f"[기준 r ≥ 0.99] 교재 하루 승차 {d_key.sum():,.0f}명 vs OA-12913 {h_key.sum():,.0f}명, 노선·정류장 쌍 공통 {len(both):,}개 "
      f"(교재 {len(d_key):,}, OA-12913 {len(h_key):,}), Pearson r = {stats.pearsonr(both['교재'], both['시간대'])[0]:.4f}")

# ---------------- 3. 노선 이름 맞추기 : 서로 다른 노선을 합치지 않는다
# 이름이 그대로 같으면 그대로 쓴다. 안 맞는 이름만 뒤 한글(행선지)을 떼어 보고, 뗀 결과가 다른 노선과 겹치면 맞추지 않고 목록으로 낸다.
h_nos = set(h['노선번호'])
h_names = h.groupby('노선번호')['노선명'].nunique()
print(f"\nOA-12913에서 노선번호 하나에 노선명이 둘 이상인 노선 {(h_names > 1).sum()}개 : {h_names[h_names > 1].index.tolist()[:20]}")
oa_names = oa['ROUTE_NM'].unique().tolist()
name_map = {n: n for n in oa_names if n in h_nos}
stripped = {n: re.sub(r'(?<=[0-9A-Z])[가-힣]+$', '', n) for n in oa_names if n not in h_nos}
stripped = {n: s for n, s in stripped.items() if s != n and s in h_nos}
counts = pd.Series(list(stripped.values()), dtype=str).value_counts()
clash = {n: s for n, s in stripped.items() if s in name_map or counts[s] > 1}
exact_n = len(name_map)
kept = {n: s for n, s in stripped.items() if n not in clash}
name_map.update(kept)
# 앞자리 0만 다른 이름 : OA 2 = OA-12913 02. 후보가 하나일 때만 맞춘다
used = set(name_map.values())
zero = {}
for n in oa_names:
    if n in h_nos or n in stripped:
        continue
    cand = [x for x in h_nos - used if x.lstrip('0') == n]
    if len(cand) == 1:
        zero[n] = cand[0]
name_map.update(zero)
# 겹친 노선 : OA-12913의 노선명별 정류장 집합을 OA 노선의 정류장 집합과 비교해 일대일로 맞을 때만 나눈다
split = {}
for no in sorted(set(clash.values())):
    cands = [n for n, s in clash.items() if s == no]
    groups = {nm: set(g['표준버스정류장ID']) for nm, g in h[h['노선번호'] == no].groupby('노선명')}
    stops = {n: set(oa.loc[oa['ROUTE_NM'] == n, 'NODE_ID']) for n in cands}
    jac = {nm: {n: len(ids & stops[n]) / len(ids | stops[n]) for n in cands} for nm, ids in groups.items()}
    pick = {nm: max(score, key=score.get) for nm, score in jac.items()}
    ok = len(groups) == len(cands) and len(set(pick.values())) == len(cands)
    print(f"  {no} 나누기 {'성공' if ok else '실패'} : { {nm: {n: round(v, 3) for n, v in score.items()} for nm, score in jac.items()} }")
    if ok:
        for nm, n in pick.items():
            h.loc[(h['노선번호'] == no) & (h['노선명'] == nm), '노선번호'] = n
            name_map[n] = n
            split[n] = nm
oa['노선번호'] = oa['ROUTE_NM'].map(name_map)
none_left = [n for n in oa_names if n not in name_map]
print(f"OA 노선명 {len(oa_names)}개 : 그대로 일치 {exact_n}개, 행선지를 떼서 일치 {len(kept)}개, 앞자리 0만 달라 일치 {len(zero)}개, "
      f"겹쳐서 노선명으로 나눔 {len(split)}개, 맞추지 못함 {len(none_left)}개")
print(f"  행선지를 뗀 노선 : {kept}")
print(f"  앞자리 0 노선 : {zero}")
print(f"  노선명으로 나눈 노선 : {split}")
print(f"  맞추지 못한 OA 노선 : {none_left}")
unmapped_rows = oa['노선번호'].isna()
print(f"  맞추지 못한 OA 행 {unmapped_rows.sum():,}개는 간선 계산에서 뺀다")
oa = oa[~unmapped_rows].reset_index(drop=True)

# ---------------- 4. 조인 : (노선번호, NODE_ID) = (노선번호, 표준버스정류장ID)
h_sum =h.groupby(['노선번호', '표준버스정류장ID'])[VALS].sum().reset_index()
print(f"\n같은 (노선번호, 표준ID)로 합친 행 {len(h) - len(h_sum)}개")
oa_keys = set(zip(oa['노선번호'], oa['NODE_ID']))
matched = np.array([k in oa_keys for k in zip(h_sum['노선번호'], h_sum['표준버스정류장ID'])])
in_routes = h_sum['노선번호'].isin(set(oa['노선번호'])).to_numpy()
tot = h_sum[f'승차 {ALL}'].sum()
print(f"[기준 ≥ 98%] 승차 비중 : 조인됨 {h_sum.loc[matched, f'승차 {ALL}'].sum() / tot:.2%}, "
      f"노선은 있는데 정류장 없음 {h_sum.loc[in_routes & ~matched, f'승차 {ALL}'].sum() / tot:.2%}, "
      f"노선이 OA에 없음 {h_sum.loc[~in_routes, f'승차 {ALL}'].sum() / tot:.2%}")
missing = h_sum[~in_routes].groupby('노선번호')[f'승차 {ALL}'].sum().sort_values(ascending=False)
print(f"OA에 없는 노선 {len(missing)}개, 승차 상위 : {missing.head(20).round(0).to_dict()}")
print('이름을 고쳐 맞춘 노선의 조인 점검 :')
for n in [*kept, *zero, *split]:
    key = name_map[n]
    k = h_sum['노선번호'] == key
    print(f"  {n} → {key} : 하루 승차 {h_sum.loc[k, f'승차 {ALL}'].sum():,.0f}명, 조인된 승차 비중 "
          f"{h_sum.loc[k & matched, f'승차 {ALL}'].sum() / max(h_sum.loc[k, f'승차 {ALL}'].sum(), 1e-9):.1%}, "
          f"OA 정류장 {oa.loc[oa['노선번호'] == key, 'NODE_ID'].nunique()}개, 승하차 정류장 {k.sum()}개")

# ---------------- 5. 한 정류장을 두 번 지나는 경우의 배분
g = oa.groupby(['노선번호', 'NODE_ID'])
oa['방문수'] = g['NODE_ID'].transform('size')
oa['ID수'] = g['ROUTE_ID'].transform('nunique')
oa['첫'] = oa['STTN_SN'] == oa.groupby('ROUTE_ID')['STTN_SN'].transform('min')
oa['끝'] = oa['STTN_SN'] == oa.groupby('ROUTE_ID')['STTN_SN'].transform('max')
g = oa.groupby(['노선번호', 'NODE_ID'])
loop = (oa['방문수'] == 2) & (oa['ID수'] == 1) & g['첫'].transform('any') & g['끝'].transform('any')
oa['승차몫'] = 1 / oa['방문수']
oa['하차몫'] = 1 / oa['방문수']
oa.loc[loop, '승차몫'] = oa.loc[loop, '첫'].astype(float)     # 첫 순번 = 마지막 순번 : 승차는 처음, 하차는 끝에 둔다
oa.loc[loop, '하차몫'] = oa.loc[loop, '끝'].astype(float)
seq = oa.merge(h_sum, how='left', left_on=['노선번호', 'NODE_ID'], right_on=['노선번호', '표준버스정류장ID'])
for c in {**COLS, **HOURLY}:
    seq[f'승차 {c}'] = seq[f'승차 {c}'].fillna(0) * seq['승차몫']
    seq[f'하차 {c}'] = seq[f'하차 {c}'].fillna(0) * seq['하차몫']
many = seq['방문수'] > 1
same_id = many & (seq['ID수'] == 1) & ~loop.to_numpy()
print(f"두 번 이상 나오는 (노선번호, 정류장) 행 비중 {many.mean():.2%}, 그 행의 승차 비중 {seq.loc[many, f'승차 {ALL}'].sum() / seq[f'승차 {ALL}'].sum():.2%}")
print(f"  첫 순번 = 마지막 순번 {loop.sum():,}행 / 같은 ROUTE_ID 안 그 밖의 반복 {same_id.sum():,}행 / 여러 ROUTE_ID가 공유 {(seq['ID수'] > 1).sum():,}행")
print(f"배분 뒤 승차 합 {seq[f'승차 {ALL}'].sum():,.0f}명, 하차 합 {seq[f'하차 {ALL}'].sum():,.0f}명")

# ---------------- 6. 노선별 간선
rows, resid = [], []
for rid, r in seq.groupby('ROUTE_ID', sort=False):
    if len(r) < 2:
        continue
    b_all, a_all = r[f'승차 {ALL}'].to_numpy(), r[f'하차 {ALL}'].to_numpy()
    factor = b_all.sum() / a_all.sum() if ALIGHT_FIX and a_all.sum() > 0 else 1.0
    x, y = r['경도'].to_numpy(), r['위도'].to_numpy()
    e = pd.DataFrame({'ROUTE_ID': rid, '노선번호': r['노선번호'].iloc[0], '순번': r['STTN_SN'].to_numpy()[:-1],
                      '출발ID': r['NODE_ID'].to_numpy()[:-1], '도착ID': r['NODE_ID'].to_numpy()[1:],
                      '구간m': np.hypot(np.diff(x) * M_PER_LON, np.diff(y) * M_PER_LAT)})
    for c in COLS:
        b, a = r[f'승차 {c}'].to_numpy(), r[f'하차 {c}'].to_numpy() * factor
        load = np.cumsum(b - a)
        e[f'승차 {c}'], e[f'하차 {c}'] = b[:-1], a[1:]
        e[f'승하차 {c}'] = b[:-1] + a[1:]
        e[f'구간 차이 {c}'] = b[:-1] - a[1:]
        e[f'누적 {c}'] = load[:-1]
        resid.append({'ROUTE_ID': rid, '시간대': c, '끝값': load[-1], '승차': b.sum()})
    rows.append(e)
route_edge = pd.concat(rows, ignore_index=True)
self_loop = route_edge['출발ID'] == route_edge['도착ID']
print(f"\n노선별 간선 {len(route_edge):,}개 (출발 = 도착 {self_loop.sum()}개 제외)")
route_edge = route_edge[~self_loop]
resid = pd.DataFrame(resid)
print('누적 방식 점검 [기준 : 음수 크기 ÷ 양수 크기 ≤ 5%] :')
for c in COLS:
    v, q = route_edge[f'누적 {c}'], resid[resid['시간대'] == c]
    print(f"  {c} : 음수 간선 {(v < 0).mean():.1%}, 음수 크기 ÷ 양수 크기 {-v[v < 0].sum() / v[v > 0].sum():.2%}, "
          f"노선 끝 잔차 합 ÷ 승차 합 {q['끝값'].abs().sum() / q['승차'].sum():.2%}")
print(f"  승차 ÷ 하차 서울 전체 {seq[f'승차 {ALL}'].sum() / seq[f'하차 {ALL}'].sum():.3f}")
for c in COLS:
    pkm = route_edge[f'누적 {c}'].mul(route_edge['구간m']).sum() / 1000
    print(f"  {c} : 승객·km {pkm:,.0f}, 승차 1건당 평균 거리 {pkm / seq[f'승차 {c}'].sum():.2f}km")
print(f"  구간 길이 중앙값 {route_edge['구간m'].median():.0f}m, 3km 초과 {(route_edge['구간m'] > 3000).sum()}개, 좌표 없음 {route_edge['구간m'].isna().sum()}개")

# 직접 계산 대조용 (OA-12913 30일 평균이라 앞서 든 4월 1일 숫자와는 다르다)
sample = seq[seq['노선번호'] == '143'].head(6)[['STTN_SN', 'STTN_NO', 'NODE_NM', f'승차 {ALL}', f'하차 {ALL}']]
print('\n143번 앞 6개 정류장 :')
print(sample.round(1).to_string(index=False))
print(route_edge[route_edge['노선번호'] == '143'].head(5)[['순번', *[f'{m} {ALL}' for m in MEASURES]]].round(1).to_string(index=False))

# ---------------- 6. 정류장 쌍으로 합치기
EDGE_VALS = [f'{m} {c}' for c in COLS for m in MEASURES]
edge = route_edge.groupby(['출발ID', '도착ID']).agg(**{'노선 수': ('노선번호', 'nunique'), '구간m': ('구간m', 'median'),
                                                     **{c: (c, 'sum') for c in EDGE_VALS}}).reset_index()
node = oa.drop_duplicates('NODE_ID').set_index('NODE_ID')
ars = node['STTN_NO'].str.zfill(5)
pre = pd.to_numeric(ars.str[:2], errors='coerce')
gu = pd.Series([GU[int(i) - 1] if pd.notna(i) and 1 <= i <= 25 else '서울 밖' for i in pre], index=node.index)
for side, col in [('출발', '출발ID'), ('도착', '도착ID')]:
    edge[f'{side} ARS'] = edge[col].map(ars)
    edge[f'{side} 정류장'] = edge[col].map(node['NODE_NM'])
    edge[f'{side} 구'] = edge[col].map(gu)
    edge[f'{side} 경도'] = edge[col].map(node['경도'])
    edge[f'{side} 위도'] = edge[col].map(node['위도'])
edge = edge.sort_values(f'누적 {ALL}', ascending=False)
inner = edge[(edge['출발 구'] != '서울 밖') & (edge['도착 구'] != '서울 밖')]
print(f"\n정류장 쌍 간선 {len(edge):,}개 (양 끝 서울 안 {len(inner):,}개), 정류장 {pd.concat([edge['출발ID'], edge['도착ID']]).nunique():,}개")
route_edge.to_csv(OUT / f'간선가중치_실측_노선별{SUFFIX}.csv', index=False, encoding='utf-8-sig')
edge.to_csv(OUT / f'간선가중치_실측_전체{SUFFIX}.csv', index=False, encoding='utf-8-sig')

# ---------------- 7. 결과 요약
print('\n===== 방식·시간대별 요약 (정류장 쌍 간선, 명/일)')
rows = []
for m in MEASURES:
    for c in COLS:
        s = edge[f'{m} {c}']
        rows.append({'방식': m, '시간대': c, '중앙값': s.median(), '상위 1%': s.quantile(.99), '최대': s.max(), '최소': s.min(),
                     '시간당 합': s.sum() / len(COLS[c])})
print(pd.DataFrame(rows).round(0).to_string(index=False))
print('\n시간대 간 순위 상관 (Spearman) :')
for m in MEASURES:
    corr = edge[[f'{m} {b}' for b in BANDS]].corr(method='spearman').to_numpy()
    print(f"  {m} : 06–09 vs 10–15 {corr[0, 1]:.3f}, 10–15 vs 16–19 {corr[1, 2]:.3f}, 06–09 vs 16–19 {corr[0, 2]:.3f}")
print(f'\n방식·시간대별 1위 간선 (양 끝 서울 안, 상위 {TOP_TABLE}개는 html 표) :')
for m in MEASURES:
    for b in BANDS:
        t = inner.loc[inner[f'{m} {b}'].idxmax()]
        print(f"  {m} {b} : {t['출발 정류장']} → {t['도착 정류장']} ({t['출발 구']}, 노선 {t['노선 수']}개) {t[f'{m} {b}']:,.0f}")

# ---------------- 8. 상위 20개 표 (라디오 버튼으로 방식·시간대를 고른다)
tables = {}
for m in MEASURES:
    for c in COLS:
        top = inner.nlargest(TOP_TABLE, f'{m} {c}')
        tables[f'{m}|{c}'] = [[r['출발 정류장'], r['도착 정류장'], r['출발 구'], int(r['노선 수']), None if pd.isna(r['구간m']) else round(r['구간m']),
                               *[round(r[f'{x} {c}']) for x in MEASURES]] for _, r in top.iterrows()]
radio = lambda name, items: ' '.join(
    f'<label><input type="radio" name="{name}" value="{x}"{" checked" if i == 0 else ""}> {x}</label>' for i, x in enumerate(items))
html = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>간선 가중치 상위 {TOP_TABLE}개</title>
<style>
:root {{ --fg: #1f2933; --bg: #ffffff; --line: #d8dee4; --mark: #fdecea; --muted: #52606d; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg: #e4e7eb; --bg: #1f2933; --line: #3e4c59; --mark: #5c2b29; --muted: #9aa5b1; }} }}
body {{ font-family: 'Malgun Gothic', sans-serif; color: var(--fg); background: var(--bg); margin: 16px; }}
.controls {{ margin: 8px 0; }} label {{ margin-right: 12px; white-space: nowrap; }}
.wrap {{ overflow-x: auto; }} table {{ border-collapse: collapse; font-size: 14px; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 5px 8px; }} td.n, th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.on {{ background: var(--mark); font-weight: 700; }} p {{ color: var(--muted); font-size: 13px; }}
</style></head><body>
<h2>간선 가중치 상위 {TOP_TABLE}개</h2>
<div class="controls"><b>방식</b> {radio('m', MEASURES)}</div>
<div class="controls"><b>시간대</b> {radio('b', list(COLS))}</div>
<div class="wrap"><table id="t"></table></div>
<p>2022년 4월 30일 평균, 명/일. 양 끝이 서울 안인 간선. 승하차는 OA-12913 실측, 순번은 OA-1095. 하차 보정 {'켬' if ALIGHT_FIX else '끔'}.
승차 = 출발 정류장에서 탄 인원, 하차 = 도착 정류장에서 내린 인원, 구간 차이 = 승차 − 하차, 누적 = 노선 첫 정류장부터 누적한 (승차 − 하차).
같은 구간을 지나는 노선은 더했다. 시간대 값은 그 시간대 전체의 합이고, 06–09시·16–19시는 4시간, 10–15시는 6시간이다.
승하차 자료의 '~' 행(ARS 번호 없는 기점·종점, 전체 승차의 약 0.1%)은 노선 순번에 없어 넣지 않았다. 그 행이 있는 노선은 누적이 조금 낮게 나올 수 있다.</p>
<script>
var D = {json.dumps(tables, ensure_ascii=False)}, M = {json.dumps(MEASURES, ensure_ascii=False)};
function val(n) {{ return document.querySelector('input[name=' + n + ']:checked').value; }}
function render() {{
  var m = val('m'), rows = D[m + '|' + val('b')], h = '<tr><th class="n">순위</th><th>출발</th><th>도착</th><th>출발 구</th><th class="n">노선 수</th><th class="n">구간 m</th>';
  M.forEach(function (x) {{ h += '<th class="n' + (x === m ? ' on' : '') + '">' + x + '</th>'; }});
  h += '</tr>';
  rows.forEach(function (r, i) {{
    h += '<tr><td class="n">' + (i + 1) + '</td><td>' + r[0] + '</td><td>' + r[1] + '</td><td>' + r[2] + '</td><td class="n">' + r[3] + '</td><td class="n">' + (r[4] === null ? '' : r[4].toLocaleString()) + '</td>';
    M.forEach(function (x, j) {{ h += '<td class="n' + (x === m ? ' on' : '') + '">' + r[5 + j].toLocaleString() + '</td>'; }});
    h += '</tr>';
  }});
  document.getElementById('t').innerHTML = h;
}}
document.querySelectorAll('input[type=radio]').forEach(function (e) {{ e.addEventListener('change', render); }});
render();
</script></body></html>
'''
(OUT / f'간선가중치_실측_상위{TOP_TABLE}표{SUFFIX}.html').write_text(html, encoding='utf-8')

# ---------------- 1시간 단위 : 지도용 csv. 승하차와 구간 차이는 승차·하차에서 바로 나오므로 넣지 않는다
hour_rows = []
for rid, r in seq.groupby('ROUTE_ID', sort=False):
    if len(r) < 2:
        continue
    a_all = r[f'하차 {ALL}'].to_numpy().sum()
    factor = r[f'승차 {ALL}'].to_numpy().sum() / a_all if ALIGHT_FIX and a_all > 0 else 1.0
    e = {'출발ID': r['NODE_ID'].to_numpy()[:-1], '도착ID': r['NODE_ID'].to_numpy()[1:]}
    for c in HOURLY:
        b, a = r[f'승차 {c}'].to_numpy(), r[f'하차 {c}'].to_numpy() * factor
        e[f'승차 {c}'], e[f'하차 {c}'], e[f'누적 {c}'] = b[:-1], a[1:], np.cumsum(b - a)[:-1]
    hour_rows.append(pd.DataFrame(e))
hour_edge = pd.concat(hour_rows, ignore_index=True)
hour_edge = hour_edge[hour_edge['출발ID'] != hour_edge['도착ID']]
print('\n===== 1시간 단위 누적 점검')
for c in HOURLY:
    v = hour_edge[f'누적 {c}']
    print(f"  {c} : 승차 {seq[f'승차 {c}'].sum():>9,.0f}, 음수 간선 {(v < 0).mean():>5.1%}, 음수 크기 ÷ 양수 크기 {-v[v < 0].sum() / max(v[v > 0].sum(), 1e-9):>7.1%}")
hour_edge = hour_edge.groupby(['출발ID', '도착ID']).sum().reset_index()
hour_edge.to_csv(OUT / f'간선가중치_실측_시간별{SUFFIX}.csv', index=False, encoding='utf-8-sig')

# ---------------- 9. 1단계(교재만) 추정과 비교 : 누적 방식끼리
s1 = pd.read_csv(OUT / '간선가중치_교재만_전체.csv', encoding='utf-8-sig', dtype={'출발': str, '도착': str})
cmp = edge.merge(s1, left_on=['출발 ARS', '도착 ARS'], right_on=['출발', '도착'], suffixes=('', ' 교재'))
print(f"\n===== 1단계 비교 : 1단계 간선 {len(s1):,}개 중 실제 간선 {len(cmp):,}개 ({len(cmp) / len(s1):.1%}), "
      f"2단계 누적 합 중 겹치는 비중 {cmp[f'누적 {ALL}'].sum() / edge[f'누적 {ALL}'].sum():.1%}")
print('(1단계 값은 하차 보정과 음수 0 처리가 들어간 값이다)')
for c in COLS:
    real, est = cmp[f'누적 {c}'], cmp[c]
    ratio = est / real.where(real > 0)
    print(f"  {c} : ρ = {stats.spearmanr(real, est)[0]:.3f}, 교재 ÷ 실측 중앙값 {ratio.median():.2f}, "
          f"1.5배 넘게 어긋난 간선 {((ratio > 1.5) | (ratio < 1 / 1.5)).mean():.1%}, 평균 절대 오차 {(real - est).abs().mean():.0f}명")
print(f'\n결과 폴더 : {OUT}')
