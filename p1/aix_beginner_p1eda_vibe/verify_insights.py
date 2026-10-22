"""인사이트 문장 검증용 수치 (읽기 전용)"""
import pandas as pd

raw = pd.read_csv('./subway_raw.csv', parse_dates=['사용일자'])
daily = raw.groupby(['사용일자', '요일'], as_index=False)['승하자총승객수'].sum().set_index('사용일자')

# 공휴일 vs 일요일
print(daily.loc[['2019-03-01', '2019-05-01', '2019-05-06', '2019-06-06']])
print('일요일 하루 평균 :', round(daily[daily['요일'] == '일']['승하자총승객수'].mean()))
print('일요일 범위 :', daily[daily['요일'] == '일']['승하자총승객수'].describe().round(0).to_dict())
wed = daily[(daily['요일'] == '수') & (daily.index != '2019-05-01') & (daily.index != '2019-02-06')]
print('수요일(5/1, 2/6 제외) 평균 :', round(wed['승하자총승객수'].mean()))

# 쉬는 월요일 제외 시 월/화 평균
holidays = pd.to_datetime(['2019-01-01', '2019-02-04', '2019-02-05', '2019-02-06', '2019-03-01', '2019-05-06', '2019-06-06'])
wk = daily[~daily.index.isin(holidays)].groupby('요일')['승하자총승객수'].mean()
print('공휴일 제외 요일 평균 :', wk.round(0).to_dict())

# 여의도 두 역 4/7 실제 인원 vs 평소 일요일
st = raw[raw['역명'].isin(['여의나루', '국회의사당'])].groupby(['사용일자', '요일'])['승하자총승객수'].sum().reset_index().set_index('사용일자')
base = st[((st.index >= '2019-03-16') & (st.index <= '2019-03-31')) | ((st.index >= '2019-04-20') & (st.index <= '2019-05-05'))]
sun = base[base['요일'] == '일']['승하자총승객수'].mean()
print(f'여의도 4/7 : {st.loc["2019-04-07", "승하자총승객수"]:,.0f} / 평소 일요일 평균 {sun:,.0f} = {st.loc["2019-04-07", "승하자총승객수"] / sun:.2f}배')
