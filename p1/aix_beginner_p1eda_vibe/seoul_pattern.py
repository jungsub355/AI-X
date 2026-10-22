"""서울역 행 패턴 분석 (읽기 전용)
- subway_raw_보정후.csv 는 원본 CARD 파일을 순서대로 이어 붙인 것이라 행 순서 = 원본 파일 순서
- 서울역 각 행의 '파일 안 위치'(앞/뒤 행의 역명)와 크기 순위(승하차총승객수)를 날짜별로 집계
"""
import pandas as pd

pd.set_option('display.width', 220)
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', 20)

df = pd.read_csv('./subway_raw_보정후.csv')
df['앞역'] = df['역명'].shift(1)
df['뒤역'] = df['역명'].shift(-1)
df['앞노선'] = df['노선명'].shift(1)
df['뒤노선'] = df['노선명'].shift(-1)

s = df[df['역명'] == '서울역'].copy()
s['순위'] = s.groupby('사용일자')['승하자총승객수'].rank(ascending=False, method='first').astype(int)
s['행수'] = s.groupby('사용일자')['역명'].transform('size')
s['위치'] = s['앞역'] + ' → 서울역 → ' + s['뒤역']

print('하루 서울역 행 수 :', s.groupby('사용일자').size().value_counts().to_dict())

# [1] 위치별 : 몇 일 나타나는지, 크기 순위 분포, 크기, 지금 노선명
print('\n[1] 위치별 요약 (5일 이상 나타난 위치)')
g = s.groupby('위치')
summary = pd.DataFrame({
    '일수': g.size(),
    '순위분포': g['순위'].apply(lambda x: x.value_counts().sort_index().to_dict()),
    '승차중앙값': g['승차총승객수'].median(),
    '하차중앙값': g['하차총승객수'].median(),
    '승하차최소': g['승하자총승객수'].min(),
    '승하차최대': g['승하자총승객수'].max(),
    '지금노선명': g['노선명'].apply(lambda x: x.value_counts().to_dict()),
}).sort_values('일수', ascending=False)
print(summary[summary['일수'] >= 5].to_string())
print(f'\n5일 미만 위치 : {(summary["일수"] < 5).sum()}개, 합계 {summary.loc[summary["일수"] < 5, "일수"].sum()}행')

# [2] 크기 순위별 : 주로 어느 위치에 있는지
print('\n[2] 크기 순위별 위치 (상위 5개)')
for r, part in s.groupby('순위'):
    top = part['위치'].value_counts().head(5).to_dict()
    print(f'  {r}위 ({len(part)}일) : 승하차 {part["승하자총승객수"].min():,.0f}~{part["승하자총승객수"].max():,.0f} / {top}')

# [3] 자주 나오는 위치 주변 : 표본 하루의 앞뒤 3행
print('\n[3] 주요 위치의 앞뒤 3행 (표본 : 2019-06-28, 없으면 그 위치가 처음 나온 날)')
for pos in summary[summary['일수'] >= 30].index:
    rows = s[s['위치'] == pos]
    pick = rows[rows['사용일자'] == '2019-06-28']
    i = (pick if len(pick) else rows).index[0]
    ctx = df.loc[i - 3:i + 3, ['사용일자', '노선명', '역명', '승차총승객수', '하차총승객수']]
    print(f'\n  ({pos})')
    print(ctx.to_string(header=False))

# [4] 행이 6개인 날 : 추가 행은 어디에 있나
print('\n[4] 행이 6개인 날의 위치별 등장 일수 vs 5개인 날')
print(pd.crosstab(s['위치'], s['행수']).loc[lambda t: t.sum(axis=1) >= 5].to_string())


# [5] 위치 유형으로 묶기 : 서울역이 어느 노선 역 묶음 사이에 끼어 있는지
def pos_type(r):
    nb = {r['앞역'], r['뒤역']}
    if '시청' in nb:
        return '시청쪽(1호선 서울역~청량리 묶음 앞)'
    if nb & {'회현', '숙대입구'}:
        return '회현·숙대입구 사이(4호선 묶음)'
    if nb & {'신논현', '공덕'}:
        return '신논현·공덕 사이(공항철도 묶음 앞)'
    if nb & {'신창', '신촌'}:
        return '신창·신촌 사이(경의선 묶음 앞)'
    if nb & {'남태령', '남영', '용산'}:
        return '남태령·남영 사이(1호선 남영~ 묶음 앞)'
    if '문산' in nb:
        return '문산 뒤(값 1~6)'
    return '기타 위치'


s['유형'] = s.apply(pos_type, axis=1)
s['하차/승차'] = s['하차총승객수'] / s['승차총승객수'].where(s['승차총승객수'] > 0)
s['요일'] = pd.to_datetime(s['사용일자']).dt.dayofweek.map(dict(enumerate('월화수목금토일')))

print('\n[5] 위치 유형별 : 일수, 크기 순위 분포, 하차/승차 비율')
for t, part in s.groupby('유형'):
    q = part['하차/승차'].quantile([0, 0.05, 0.5, 0.95, 1]).round(2).tolist()
    print(f'  {t} : {part["사용일자"].nunique()}일, 순위 {part["순위"].value_counts().sort_index().to_dict()}, '
          f'하차/승차 [최소, 5%, 중앙, 95%, 최대] = {q}')

# [6] 두 번째로 큰 행이 '회현·숙대입구 사이' 행이 아닌 날
sec = s[s['순위'] == 2]
odd = sec[~sec['유형'].str.startswith('회현')]
print(f'\n[6] 2위 행이 4호선 묶음 위치가 아닌 날 : {len(odd)}일, 요일 {odd["요일"].value_counts().to_dict()}')
both = s[s['유형'].str.startswith(('회현', '신논현'))].pivot_table(
    index=['사용일자', '요일'], columns='유형', values='승하자총승객수', aggfunc='sum')
both = both.rename(columns=lambda c: '4호선묶음 행' if c.startswith('회현') else '공항철도묶음 행')
print(both.loc[both.index.get_level_values(0).isin(odd['사용일자'])].to_string())

# [7] 날마다 각 유형이 정확히 1행씩 있는지 + 빠진 날의 '기타 위치' 행
need = ['시청쪽', '회현', '신논현', '신창', '남태령']
cnt = s.assign(k=s['유형'].str.split('(').str[0].str.split('·').str[0]).pivot_table(
    index='사용일자', columns='k', values='역명', aggfunc='size', fill_value=0)
cnt = cnt.reindex(columns=need, fill_value=0)
bad = cnt[(cnt != 1).any(axis=1)]
print(f'\n[7] 다섯 유형이 1행씩 있지 않은 날 : {len(bad)}일')
print(bad.to_string())
etc = s[s['유형'] == '기타 위치']
print(f'\n기타 위치 행 : {len(etc)}행, 순위 {etc["순위"].value_counts().sort_index().to_dict()}')
print(etc.groupby('순위')['하차/승차'].describe()[['count', 'min', '50%', 'max']].round(2).to_string())
