import pandas as pd

#작업할 데이터베이스 호출
file = r'.\database\CARD_SUBWAY_MONTH_201901.csv'
pd.read_csv(file)
raw = pd.read_csv(file)
raw.head()
raw.info()

# 이번에 여러 파일을 불러오겠습니다.
# 2개 파일 불러와서 합치기
raw = pd.DataFrame()
raw.head()

file1 = r'.\rawfiles\CARD_SUBWAY_MONTH_201901.csv'
file2 = r'.\rawfiles\CARD_SUBWAY_MONTH_201902.csv'

temp1 = pd.read_csv(file1)
temp2 = pd.read_csv(file2)

# pandas concat 합치때, 인덱스 번호 그래로 간다. 옵션 ignore_index=True 사용하면 인덱스 새로 생성
raw = pd.concat([temp1, temp2], axis=0)