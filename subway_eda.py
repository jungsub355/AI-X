# %% [markdown]
# 지하철 이용승객 분석 EDA - 8개 질문 풀이
# - 데이터: rawfiles/CARD_SUBWAY_MONTH_2019*.csv (2019.01 ~ 2019.06), 지하철노선위경도정보2.csv
# - VS Code에서 '# %%' 단위로 셀처럼 실행할 수 있습니다.

# %%
# 필요한 라이브러리를 불러옵니다.
import os
import re

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import folium

# 한글 폰트 / 마이너스 기호 깨짐 방지 (Windows: 맑은 고딕)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# 그래프/지도를 저장할 폴더
outdir = './outputs/'
os.makedirs(outdir, exist_ok=True)

# %%
# raw 파일 불러오기
# - rawfiles 폴더에는 위경도 파일도 있으므로 CARD_SUBWAY_MONTH 파일만 골라서 합칩니다.
dirpath = './rawfiles/'
files = [f for f in os.listdir(dirpath) if f.startswith('CARD_SUBWAY_MONTH')]
print(files)

raw = pd.concat([pd.read_csv(dirpath + f) for f in files], axis=0, ignore_index=True)
raw.info()

# %%
# Feature Engineering : 요일, 연월, 월일, 승하차총승객수 컬럼 추가
raw['사용일자'] = pd.to_datetime(raw['사용일자'], format='%Y%m%d')

# dt.dayofweek 는 Monday=0, Sunday=6
conv = {0: '월', 1: '화', 2: '수', 3: '목', 4: '금', 5: '토', 6: '일'}
week_order = ['월', '화', '수', '목', '금', '토', '일']
raw['요일'] = raw['사용일자'].dt.dayofweek.map(conv)
raw['연월'] = raw['사용일자'].dt.strftime('%Y-%m')
raw['월일'] = raw['사용일자'].dt.strftime('%m-%d')

# 결측치(빈 칸)는 0명으로 보고 계산합니다.
raw[['승차총승객수', '하차총승객수']] = raw[['승차총승객수', '하차총승객수']].fillna(0)
raw['승하차총승객수'] = raw['승차총승객수'] + raw['하차총승객수']

raw = raw[['사용일자', '요일', '노선명', '역명', '승차총승객수', '하차총승객수', '승하차총승객수', '연월', '월일', '등록일자']]
print(raw['노선명'].unique())
raw.head()

# %% [markdown]
# ## Q1. 2019.01~06 중에 언제 지하철을 가장 많이 이용했을까? (기준: 승하차총승객수)

# %%
daily = raw.groupby('사용일자')['승하차총승객수'].sum()
print('가장 많이 이용한 날 :', daily.idxmax().date(), conv[daily.idxmax().dayofweek], f'{daily.max():,.0f}명')
print('가장 적게 이용한 날 :', daily.idxmin().date(), conv[daily.idxmin().dayofweek], f'{daily.min():,.0f}명')
daily.sort_values(ascending=False).head(10)

# %% [markdown]
# ## Q2. 1월~6월 중에 5월에 지하철 승객수가 많다? (기준: 승하차총승객수)
# - 달마다 일수가 달라서(2월 28일) 합계와 함께 하루 평균도 비교합니다.

# %%
monthly = raw.groupby('연월').agg(
    월합계=('승하차총승객수', 'sum'),
    일수=('사용일자', 'nunique'),
)
monthly['일평균'] = monthly['월합계'] / monthly['일수']
print(monthly.round(0))
print('월 합계 1위 :', monthly['월합계'].idxmax(), '/ 일평균 1위 :', monthly['일평균'].idxmax())

fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(monthly.index, monthly['월합계'] / 1e6)
ax.set_title('월별 승하차총승객수')
ax.set_ylabel('승객수 (백만 명)')
plt.tight_layout()
plt.savefig(outdir + 'q2_monthly.png', dpi=120)
plt.show()

# %% [markdown]
# ## Q3. 요일 중에서 목요일에 지하철 승객수가 많다? (기준: 승하차총승객수)
# - 요일마다 등장 횟수가 달라서 날짜별 합계를 먼저 구한 뒤 요일별 평균으로 비교합니다.

# %%
daily_df = raw.groupby(['사용일자', '요일'], as_index=False)['승하차총승객수'].sum()
weekday = daily_df.groupby('요일')['승하차총승객수'].agg(['sum', 'mean', 'count']).reindex(week_order)
print(weekday.round(0))
print('요일 합계 1위 :', weekday['sum'].idxmax(), '/ 요일 일평균 1위 :', weekday['mean'].idxmax())

fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(weekday.index, weekday['mean'] / 1e6)
ax.set_title('요일별 하루 평균 승하차총승객수')
ax.set_ylabel('승객수 (백만 명)')
plt.tight_layout()
plt.savefig(outdir + 'q3_weekday.png', dpi=120)
plt.show()

# %% [markdown]
# ## Q4. 일자별(월일별) 승하차승객수 그래프 그려 볼까요? (기준: 승하차총승객수)

# %%
by_md = raw.groupby('월일')['승하차총승객수'].sum()

fig, ax = plt.subplots(figsize=(16, 5))
ax.plot(by_md.index, by_md.values / 1e6, marker='.')
ax.set_title('일자별 승하차총승객수 (2019.01 ~ 2019.06)')
ax.set_ylabel('승객수 (백만 명)')
ax.set_xticks(by_md.index[::7])      # 7일 간격으로 눈금 표시
ax.tick_params(axis='x', rotation=90)
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(outdir + 'q4_daily.png', dpi=120)
plt.show()

# %% [markdown]
# ## Q5. 가장 승객이 많이 타는 승차역은?
# - 같은 역명이 여러 노선에 있으므로(예: 환승역) 역명 기준 합계와 노선+역명 기준 합계를 모두 봅니다.

# %%
top_station = raw.groupby('역명')['승차총승객수'].sum().sort_values(ascending=False)
print('역명 기준 승차 1위 :', top_station.index[0], f'{top_station.iloc[0]:,.0f}명')
print(top_station.head(10))

top_line_station = raw.groupby(['노선명', '역명'])['승차총승객수'].sum().sort_values(ascending=False)
print(top_line_station.head(10))

# %% [markdown]
# ## Q6. 노선별로 역별/요일별 승차승객수를 비교해 볼 수 있을까? (1~9호선, 역별/요일별 heatmap)
# - 역 x 요일 표에 하루 평균 승차승객수를 넣어 heatmap으로 그립니다.

# %%
def draw_heatmap(line):
    df = raw[raw['노선명'] == line]
    # 같은 날짜/역이 여러 행으로 나뉜 경우가 있어(예: 2호선 잠실) 날짜별로 먼저 합칩니다.
    df = df.groupby(['사용일자', '요일', '역명'], as_index=False)['승차총승객수'].sum()
    pivot = df.pivot_table(index='역명', columns='요일', values='승차총승객수', aggfunc='mean')
    pivot = pivot[week_order]
    pivot = pivot.loc[pivot.mean(axis=1).sort_values(ascending=False).index]   # 승객 많은 역이 위로

    fig, ax = plt.subplots(figsize=(8, max(4, len(pivot) * 0.25)))
    sns.heatmap(pivot, cmap='YlOrRd', ax=ax, cbar_kws={'label': '하루 평균 승차승객수'})
    ax.set_title(f'{line} 역별/요일별 하루 평균 승차승객수')
    plt.tight_layout()
    plt.savefig(outdir + f'q6_heatmap_{line}.png', dpi=120)
    plt.show()


lines = [f'{i}호선' for i in range(1, 10)]
for line in lines:
    if line in raw['노선명'].values:
        draw_heatmap(line)
    else:
        print(line, ': 데이터에 없음')

# %% [markdown]
# ## Q7. 1호선에서 가장 하차를 많이 하는 역은? (groupby)

# %%
line1 = raw[raw['노선명'] == '1호선']
line1_off = line1.groupby('역명')['하차총승객수'].sum().sort_values(ascending=False)
print('1호선 하차 1위 :', line1_off.index[0], f'{line1_off.iloc[0]:,.0f}명')
line1_off.head(10)

# %% [markdown]
# ## Q8. 2호선 중에서 어느 역에서 승차가 가장 많이 발생할까? (Folium 역 표시)

# %%
line2_on = (raw[raw['노선명'] == '2호선']
            .groupby('역명', as_index=False)['승차총승객수'].sum()
            .sort_values('승차총승객수', ascending=False))
print('2호선 승차 1위 :', line2_on.iloc[0]['역명'], f"{line2_on.iloc[0]['승차총승객수']:,.0f}명")
print(line2_on.head(10))

# 위경도 정보 불러오기 (2호선만)
geo = pd.read_csv(dirpath + '지하철노선위경도정보2.csv')
geo2 = geo[geo['호선'] == '2호선'][['역이름', '위도', '경도']].drop_duplicates('역이름')

# 역명 뒤 괄호 부분 제거 후 병합. 예) '서울대입구(관악구청)' -> '서울대입구'
line2_on['역이름'] = line2_on['역명'].apply(lambda s: re.sub(r'\(.*\)', '', s).strip())
line2_map = line2_on.merge(geo2, on='역이름', how='left')
print('위경도 매칭 안 된 역 :', line2_map[line2_map['위도'].isna()]['역명'].tolist())
line2_map = line2_map.dropna(subset=['위도', '경도'])

# %%
m = folium.Map(location=[line2_map['위도'].mean(), line2_map['경도'].mean()], zoom_start=12)
max_on = line2_map['승차총승객수'].max()

for rank, row in enumerate(line2_map.itertuples(), start=1):
    folium.CircleMarker(
        location=[row.위도, row.경도],
        radius=3 + 20 * row.승차총승객수 / max_on,   # 승차가 많을수록 큰 원
        color='red' if rank <= 10 else 'green',       # 상위 10개 역은 빨간색
        fill=True,
        fill_opacity=0.6,
        tooltip=f'{rank}위 {row.역명} : {row.승차총승객수:,.0f}명',
    ).add_to(m)

m.save(outdir + 'q8_line2_map.html')
m
