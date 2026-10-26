"""귀가(~H로 끝나는) 도착 비중이 '유동인구 대비 버스 승차' 잔차를 설명하는지 확인.

1) 구별 ~H(EH·WH·HH) 도착 비중 vs 잔차 : Spearman, Pearson
2) log(승차) ~ log(도착) + ~H 비중 으로 회귀했을 때 잔차 순위
3) 도착 대신 출발 합계를 쓴 잔차
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)
pd.set_option('display.unicode.east_asian_width', True)

SCR = Path(__file__).resolve().parents[1] / '_work'
BASE = Path(r'D:\1_workspace\0.python\AI-X\p2\p2_bus_prototype')
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
GU_CODE = {11000 + 10 * (i + 1): g for i, g in enumerate(GU)}

cache = pickle.loads((SCR / 'cache_10-3a.pkl').read_bytes())     # 노트북 10-3절 집계 ('*' = 1.5명)
mv_all, mv_type = cache['mv_all'], cache['mv_type']

bus = pd.read_csv(BASE.parent / 'scheme' / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                  usecols=['버스정류장ARS번호', '승차총승객수'], dtype={'버스정류장ARS번호': str})
bus = bus[bus['버스정류장ARS번호'] != '~']
pre = bus['버스정류장ARS번호'].str[:2].astype(int)
board = bus[pre.between(1, 25)].groupby(pre[pre.between(1, 25)].map(lambda i: GU[i - 1]))['승차총승객수'].sum().reindex(GU)

arrive = mv_all[mv_all['도착'] > 0].groupby('도착')['인원'].sum().rename(index=GU_CODE).reindex(GU)
depart = mv_all[mv_all['출발'] > 0].groupby('출발')['인원'].sum().rename(index=GU_CODE).reindex(GU)
t = mv_type[mv_type['도착'] > 0]
home = t[t['이동유형'].str.endswith('H')].groupby('도착')['인원'].sum() / t.groupby('도착')['인원'].sum()
home = home.rename(index=GU_CODE).reindex(GU)


def resid(y, x, extra=None):
    """log(y)를 log(x)(와 extra)로 최소제곱 회귀한 잔차."""
    X = np.column_stack([np.ones(len(x)), np.log(x)] + ([extra.to_numpy()] if extra is not None else []))
    coef, *_ = np.linalg.lstsq(X, np.log(y.to_numpy()), rcond=None)
    return pd.Series(np.log(y.to_numpy()) - X @ coef, index=y.index), coef


tbl = pd.DataFrame({'~H 도착 비중': home, '버스 승차(만)': board / 1e4, '도착(만)': arrive / 1e4, '출발/도착': depart / arrive})
tbl['잔차(도착 기준)'], c1 = resid(board, arrive)
tbl['잔차(~H 비중 통제)'], c2 = resid(board, arrive, home)
tbl['잔차(출발 기준)'], _ = resid(board, depart)

print(f"서울 전체 ~H 도착 비중 : {(t[t['이동유형'].str.endswith('H')]['인원'].sum() / t['인원'].sum()):.3f}, "
      f"구별 범위 {home.min():.3f} ~ {home.max():.3f}")
for name, f in [('Spearman', stats.spearmanr), ('Pearson', stats.pearsonr)]:
    r, p = f(tbl['~H 도착 비중'], tbl['잔차(도착 기준)'])
    print(f"~H 도착 비중 vs 잔차(도착 기준) : {name} = {r:.2f}, p = {p:.3f}")
print(f"~H 비중을 넣은 회귀의 ~H 계수 : {c2[2]:.2f} (log 승차 단위, 비중 1.0 = 100%p당)")
for col in ['잔차(도착 기준)', '잔차(~H 비중 통제)', '잔차(출발 기준)']:
    s = tbl[col]
    print(f"{col} 낮은 3구 : {s.nsmallest(3).round(2).to_dict()} / 강동 순위 {int(s.rank().loc['강동구'])}위(낮은 순)")
print()
print(tbl.round(3).sort_values('잔차(도착 기준)').to_string())
