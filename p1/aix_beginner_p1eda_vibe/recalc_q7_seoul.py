"""7번 인사이트 재작성용 : '서울역에서 가장 큰 행 = 1호선 서울역' 가정 적용 후 수치 (읽기 전용)
- 가정 적용 방식은 노트북 [추가 검정 7-2] 셀과 동일
  (서울역에서 날마다 승차가 가장 큰 행을 1호선 서울역으로 보고, 1호선 서울역 값을 그 행으로 교체)
"""
import pandas as pd

pd.set_option('display.width', 200)

raw = pd.read_csv('./subway_raw.csv', parse_dates=['사용일자'])
print('8호선 잠실 행 수(보정 후 파일인지 확인) :', ((raw['노선명'] == '8호선') & (raw['역명'] == '잠실')).sum())

line1 = raw[raw['노선명'] == '1호선']
cols = ['승차총승객수', '하차총승객수']
l1 = line1.groupby(['사용일자', '요일', '역명'], as_index=False)[cols].sum()

# 가정 적용 : 1호선 서울역 행을 서울역의 '가장 큰 행'으로 교체
seoul = raw[raw['역명'] == '서울역']
big = seoul.loc[seoul.groupby('사용일자')['승차총승객수'].idxmax()]
alt = pd.concat([l1[l1['역명'] != '서울역'], big[['사용일자', '요일', '역명'] + cols]], ignore_index=True)

print('\n[원래] 1호선 서울역 하차 합계 :', f"{l1.loc[l1['역명'] == '서울역', '하차총승객수'].sum():,.0f}")

for name, df in [('원래', l1), ('가정 적용', alt)]:
    tot = df.groupby('역명')[cols].sum()
    tot['하차/승차'] = tot['하차총승객수'] / tot['승차총승객수']
    tot = tot.sort_values('하차총승객수', ascending=False)
    top10 = tot.head(10)
    print(f'\n===== {name} : 1호선 하차 상위 10 =====')
    print(top10[['하차총승객수', '하차/승차']].round(2).to_string())
    print(f'역 수 {len(tot)}, 1호선 전체 하차 {tot["하차총승객수"].sum():,.0f}, '
          f'상위10 비중 {top10["하차총승객수"].sum() / tot["하차총승객수"].sum() * 100:.1f}%, '
          f'1-2위 차이 {(top10["하차총승객수"].iloc[0] - top10["하차총승객수"].iloc[1]) / top10["하차총승객수"].iloc[1] * 100:.1f}%')

# 가정 적용 후 평일/주말 하루 평균 (상위 5개 역)
alt['주말'] = alt['요일'].isin(['토', '일']).map({False: '평일', True: '주말'})
top5 = alt.groupby('역명')['하차총승객수'].sum().nlargest(5).index
wk = alt[alt['역명'].isin(top5)].pivot_table(index='역명', columns='주말', values='하차총승객수', aggfunc='mean')
wk['주말/평일'] = wk['주말'] / wk['평일']
print('\n[가정 적용] 상위 5개 역 하루 평균 하차\n', wk.loc[top5, ['평일', '주말', '주말/평일']].round(2).to_string())

# 가정 적용 후 서울역 하차 : 하루 값의 범위 (튀는 값이 사라졌는지)
s = alt[alt['역명'] == '서울역']['하차총승객수']
o = l1[l1['역명'] == '서울역']['하차총승객수']
print(f'\n[원래] 1호선 서울역 하루 하차 : 최소 {o.min():,.0f}, 중앙값 {o.median():,.0f}, 최대 {o.max():,.0f}')
print(f'[가정 적용] 서울역 하루 하차 : 최소 {s.min():,.0f}, 중앙값 {s.median():,.0f}, 최대 {s.max():,.0f}')
