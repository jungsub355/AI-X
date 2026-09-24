# CARD_SUBWAY_MONTH_*.csv(승하차)와 지하철노선위경도정보2.csv(위경도)를
# 어떤 키로 합칠 수 있는지 확인하는 스크립트

import glob
import sys

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

# 1. 데이터 불러오기
files = sorted(glob.glob('./rawfiles/CARD_SUBWAY_MONTH_*.csv'))
raw = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
subway = pd.read_csv('./지하철노선위경도정보2.csv')

print('=== 위경도 데이터 미리보기 ===')
print(subway.head(3))
print()
print('=== 역지역 분포 ===')
print(subway['역지역'].value_counts())
print()

# 2. 노선 이름 표기 비교
print('=== raw 노선명 ===')
print(sorted(raw['노선명'].unique()))
print('=== subway 호선 ===')
print(sorted(subway['호선'].unique()))
print()

# 3. 위경도 데이터의 키 중복 확인
print('subway (호선, 역이름) 중복 수:', subway.duplicated(['호선', '역이름']).sum())
print()

# 4. 역 목록끼리 병합해서 매칭 결과 확인
stations = raw[['노선명', '역명']].drop_duplicates()

m = stations.merge(subway, left_on=['노선명', '역명'], right_on=['호선', '역이름'],
                   how='left', indicator=True)
fail = m[m['_merge'] == 'left_only']
print(f'[노선명+역명 기준] 역 수: {len(stations)}, 매칭: {len(stations) - len(fail)}, 실패: {len(fail)}')
print('실패 노선별 개수:')
print(fail['노선명'].value_counts())
print('실패 예시:')
print(fail[['노선명', '역명']].head(40).to_string(index=False))
print()

m2 = stations.merge(subway.drop_duplicates('역이름'), left_on='역명', right_on='역이름',
                    how='left', indicator=True)
print('[역명만 기준] 실패:', (m2['_merge'] == 'left_only').sum())
