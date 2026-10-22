"""subway_raw_보정후.csv 의 서울역 노선명 보정
- 날마다 서울역 행 중 승하자총승객수가 가장 큰 행        -> 1호선
- 나머지 행은 원본 파일 안 위치(앞/뒤 행의 역명)로 정함
    회현·숙대입구 사이 (4호선 역 묶음)                  -> 4호선
    신논현·공덕 사이 (뒤에 공항철도 공덕·홍대입구)       -> 공항철도
    신창·신촌 사이 (뒤에 경의선 신촌)                    -> 경의선
    남태령·남영 사이, 문산 뒤, 그 밖의 위치              -> 서울역_미확정
- 날마다 1호선·4호선·공항철도·경의선이 정확히 1행씩 나오는지 확인하고, 하나라도 어긋나면 저장하지 않음
- subway_raw_보정후.csv 는 원본 CARD 파일을 순서대로 이어 붙인 것이라 행 순서 = 원본 파일 순서
"""
import pandas as pd

FILE = './subway_raw_보정후.csv'
UNKNOWN = '서울역_미확정'

pd.set_option('display.width', 200)

df = pd.read_csv(FILE, encoding='utf-8-sig', dtype={'사용일자': str, '월일': str, '연월': str})
prev_st, next_st = df['역명'].shift(1), df['역명'].shift(-1)


def by_position(i):
    nb = {prev_st[i], next_st[i]}
    if nb & {'회현', '숙대입구'}:
        return '4호선'
    if nb & {'신논현', '공덕'}:
        return '공항철도'
    if nb & {'신창', '신촌'}:
        return '경의선'
    return UNKNOWN


seoul = df[df['역명'] == '서울역']
before = seoul['노선명'].value_counts().to_dict()

new_line = {}
for day, g in seoul.groupby('사용일자'):
    top = g['승하자총승객수'].idxmax()
    for i in g.index:
        new_line[i] = '1호선' if i == top else by_position(i)
new_line = pd.Series(new_line)

# 확인 : 날마다 네 노선이 1행씩
check = (pd.DataFrame({'사용일자': df.loc[new_line.index, '사용일자'], '노선명': new_line})
         .pivot_table(index='사용일자', columns='노선명', aggfunc='size', fill_value=0))
need = ['1호선', '4호선', '공항철도', '경의선']
bad = check[(check.reindex(columns=need, fill_value=0) != 1).any(axis=1)]

print('서울역 행 :', len(seoul), '/ 날짜 :', seoul['사용일자'].nunique())
print('[보정 전] 노선명별 행 수 :', before)
print('[보정 후] 노선명별 행 수 :', new_line.value_counts().to_dict())
print(f'네 노선이 1행씩이 아닌 날 : {len(bad)}일')
if len(bad):
    print(bad.to_string())
    raise SystemExit('확인 실패 -> 파일을 저장하지 않았습니다.')

after = df.copy()
after.loc[new_line.index, '노선명'] = new_line
s_after = after[after['역명'] == '서울역']
print('\n[보정 후] 노선별 서울역 하루 평균 (승차 / 하차 / 승하차)')
print(s_after.groupby('노선명')[['승차총승객수', '하차총승객수', '승하자총승객수']].mean().round(0).to_string())
for day in ['2019-01-07', '2019-05-17', '2019-06-28']:
    print(f'\n[보정 후] {day}')
    print(s_after[s_after['사용일자'] == day][['노선명', '승차총승객수', '하차총승객수', '승하자총승객수']].to_string())

# 서울역 외 행은 그대로인지 확인한 뒤 저장
assert (after.drop(index=new_line.index) == df.drop(index=new_line.index)).all().all()
after.to_csv(FILE, index=False, encoding='utf-8-sig')
print(f'\n저장 완료 : {FILE} ({len(after):,}행)')
