import sys, time, pickle
from pathlib import Path
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
SCHEME = Path(__file__).resolve().parents[2] / 'scheme'
WORK = Path(__file__).resolve().parents[2] / 'tools' / '_work'   # p2/tools/_work (gitignore 대상)
SEOUL = (11010, 11250)
t0 = time.time()
arr_parts, od_parts, n, n_seoul = [], [], 0, 0
for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                      usecols=['요일', '도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동유형',
                               '평균 이동 시간(분)', '이동인구(합)'], dtype={'이동인구(합)': str}):
    n += len(ch)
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
    arr_parts.append(a.groupby(['요일', '도착시간', '도착', '출발구분', '나이', '이동유형'], as_index=False)
                     [['값', '별', '시간값', '시간별']].sum())
    od = base.assign(출발=o.where(o_in, 0), 도착=d.where(d_in, 0))
    od_parts.append(od.groupby(['요일', '도착시간', '출발', '도착'], as_index=False)[['값', '별', '시간값', '시간별']].sum())
    print(f'{n:,}행 {time.time() - t0:.0f}s', flush=True)
arr = pd.concat(arr_parts).groupby(['요일', '도착시간', '도착', '출발구분', '나이', '이동유형'], as_index=False).sum()
od = pd.concat(od_parts).groupby(['요일', '도착시간', '출발', '도착'], as_index=False).sum()
print('arr', arr.shape, 'od', od.shape, '나이', sorted(arr['나이'].unique()), '유형', sorted(arr['이동유형'].unique()),
      '요일', arr['요일'].unique().tolist(), '시간', arr['도착시간'].min(), arr['도착시간'].max())
pickle.dump({'arr': arr, 'od': od, 'n': n, 'n_seoul': n_seoul}, open(WORK / 'prot2_mv_cache.pkl', 'wb'))
print(f'완료 {time.time() - t0:.0f}s')
