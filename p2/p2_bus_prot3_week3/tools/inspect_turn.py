"""OA-21220 2022년 4월 파일 점검. 파일을 만들지 않는다."""
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
P2 = Path(__file__).resolve().parents[2]
ZIP = P2 / 'rawfiles' / 'tpss_sta_route_hturn_202204.zip'
pd.set_option('display.width', 240)
pd.set_option('display.max_columns', 40)
pd.set_option('display.unicode.east_asian_width', True)

with zipfile.ZipFile(ZIP) as z, z.open(z.infolist()[0]) as f:
    t = pd.read_csv(f, encoding='cp949', dtype=str)
cols = list(t.columns)
print('열 :', cols)
print(t.head(3).to_string())
DATE, RID, RNM, SID, ARS, SNM, TOTAL = cols[:7]
HOURS = cols[7:31]
print(f'시간 열 {len(HOURS)}개 : {HOURS[0]} … {HOURS[-1]} / 나머지 열 {cols[31:]}')
print(f'행 {len(t):,}개, 날짜 {t[DATE].nunique()}개 ({t[DATE].min()}–{t[DATE].max()}), 노선 ID {t[RID].nunique()}개, 노선명 {t[RNM].nunique()}개, 정류장 ID {t[SID].nunique():,}개')
print('날짜별 행 수 (최소, 중앙값, 최대) :', t.groupby(DATE).size().agg(['min', 'median', 'max']).tolist())
num = t[[TOTAL, *HOURS]].apply(pd.to_numeric, errors='coerce')
print(f'값이 비어 있거나 숫자가 아닌 칸 비중 : 합계 열 {num[TOTAL].isna().mean():.2%}, 시간 열 {num[HOURS].isna().to_numpy().mean():.2%}')
print(f'행별 시간 합 = 합계 열 비중 {(num[HOURS].fillna(0).sum(axis=1) == num[TOTAL]).mean():.2%}')
print('합계 열 분포 :', num[TOTAL].describe(percentiles=[.5, .9, .99]).round(1).to_dict())

# 지금 간선과의 연결
oa = pd.read_csv(P2 / 'rawfiles' / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str,
                 usecols=['STDR_DE', 'ROUTE_ID', 'ROUTE_NM', 'STTN_SN', 'NODE_ID', 'STTN_NO'])
oa = oa[oa['STDR_DE'] == '20220401']
print(f"\nOA-1095 ROUTE_ID {oa['ROUTE_ID'].nunique()}개 중 운행횟수에 있는 ID {oa['ROUTE_ID'].isin(set(t[RID])).sum() and oa.loc[oa['ROUTE_ID'].isin(set(t[RID])), 'ROUTE_ID'].nunique()}개")
print(f"OA-1095 NODE_ID {oa['NODE_ID'].nunique():,}개 중 운행횟수에 있는 ID {oa.loc[oa['NODE_ID'].isin(set(t[SID])), 'NODE_ID'].nunique():,}개")
keys = set(zip(t[RID], t[SID]))
hit = np.array([k in keys for k in zip(oa['ROUTE_ID'], oa['NODE_ID'])])
print(f"OA-1095 (ROUTE_ID, NODE_ID) 행 {len(oa):,}개 중 운행횟수에 있는 행 {hit.mean():.2%}")
print('운행횟수에 없는 OA 노선 상위 :', oa[~hit]['ROUTE_NM'].value_counts().head(15).to_dict())

# 규모 점검 : 143번 첫 정류장들의 하루 운행횟수와 시간별
r143 = oa[oa['ROUTE_NM'] == '143'].assign(순번=lambda d: d['STTN_SN'].astype(int)).sort_values('순번')
d = t[t[RID] == r143['ROUTE_ID'].iloc[0]].copy()
d[[TOTAL, *HOURS]] = d[[TOTAL, *HOURS]].apply(pd.to_numeric, errors='coerce').fillna(0)
print(f"\n143번 : 행 {len(d):,}개, 날짜 {d[DATE].nunique()}개")
day = d.groupby([DATE, SID])[TOTAL].sum().unstack(0)
for sn, sid in list(zip(r143['순번'], r143['NODE_ID']))[:3] + list(zip(r143['순번'], r143['NODE_ID']))[50:52]:
    if sid in day.index:
        print(f'  순번 {sn} 정류장 {sid} : 하루 운행횟수 중앙값 {day.loc[sid].median():.0f}, 최소 {day.loc[sid].min():.0f}, 최대 {day.loc[sid].max():.0f}')
one = d[d[SID] == r143['NODE_ID'].iloc[0]]
print('  첫 정류장 시간별 30일 평균 :', one[HOURS].mean().round(1).tolist())

# 승하차가 있는 시간에 운행이 0인지
h = pd.read_csv(P2 / 'rawfiles' / '2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv', encoding='cp949',
                dtype={'노선번호': str, '표준버스정류장ID': str})
month = t[[RID, SID]].join(num[HOURS].fillna(0)).groupby([RID, SID])[HOURS].sum()
route_id = oa.drop_duplicates('ROUTE_ID').set_index('ROUTE_NM')['ROUTE_ID']
h['RID'] = h['노선번호'].map(route_id)
rows = []
for x in range(24):
    on = f'{x:02d}시승차총승객수' if x == 0 else f'{x}시승차총승객수'
    off = f'{x:02d}시하차총승객수' if x == 0 else f'{x}시하차총승객수'
    p = h.groupby(['RID', '표준버스정류장ID'])[[on, off]].sum().sum(axis=1).rename('승하차')
    j = pd.concat([p, month[HOURS[x]].rename('운행')], axis=1, join='inner')
    rows.append({'시': x, '승하차 합(월)': int(j['승하차'].sum()), '운행 합(월)': int(j['운행'].sum()),
                 '승객 있는데 운행 0 행': float(((j['승하차'] > 0) & (j['운행'] == 0)).mean()),
                 '운행당 승하차': j['승하차'].sum() / max(j['운행'].sum(), 1)})
print('\n시간별 승하차와 운행 :')
print(pd.DataFrame(rows).round(3).to_string(index=False))
