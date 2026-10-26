# 노트북 01_정류장_유동량_지도.ipynb에 넣을 셀 정의.
# INSERT_AFTER[셀 id] = 그 셀 뒤에 넣을 셀 목록, PATCH[셀 id] = (기준 줄, 그 줄 뒤에 덧붙일 코드)

C, M = 'code', 'markdown'

# ---------------------------------------------------------------- 10절
S10 = [
(M, '10', r'''## 10. 데이터 개요와 품질 점검

- 목적 : 보고서(`reports/p2_버스수요분석_자료분석.md`) 4~7절의 데이터 설명과 품질 점검 숫자를 노트북에서 다시 계산한다.
- 4절은 파일을 있는 그대로 설명하므로, 10-1·10-2의 승하차 숫자는 가상 기점·종점(`~`) 행을 **포함한** 원본 기준으로 센다. 2절 이후 분석은 이 행을 뺀다.
- 10-3의 생활이동 집계(`mv_all`, `mv_type`)는 14절 이후 추가 분석에서도 쓴다. 1.44GB를 300만 행씩 나눠 읽어 몇 분 걸린다.'''),
(M, '10-1md', r'''### 10-1. 버스 승하차 기본 통계 (보고서 4절)'''),
(C, '10-1', r'''GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']   # ARS번호 앞 두 자리 01~25 순서 (11절과 같은 목록)

bus_raw = pd.read_csv(SCHEME / '1.1 BUS_STATION_BOARDING_MONTH_202204.csv', encoding='cp949',
                      dtype={'버스정류장ARS번호': str, '노선번호': str})   # 가상 기점·종점(~) 포함 원본
bus_raw['사용일자'] = pd.to_datetime(bus_raw['사용일자'].astype(str))
print(f"결측(NaN) 칸 : {bus_raw.isna().sum().sum()}개")
print(f"정류장 : ARS번호 {bus_raw['버스정류장ARS번호'].nunique():,}개('~' 포함), 이름 {bus_raw['역명'].nunique():,}개")
print('행(노선×정류장×일)당 승차 :', bus_raw['승차총승객수'].describe()[['50%', 'max']].to_dict())

# 요일 유형별 하루 승차 (2022년 4월에는 공휴일이 없다)
daily_on = bus_raw.groupby('사용일자')['승차총승객수'].sum()
dow = daily_on.index.dayofweek
day_tbl = daily_on.groupby(np.select([dow < 5, dow == 5], ['평일', '토요일'], '일요일')).agg(
    일수='size', 최소='min', 최대='max', 평균='mean')
day_tbl['평일 대비'] = (day_tbl['평균'] / day_tbl.loc['평일', '평균']).round(3)
day_tbl[['최소', '최대', '평균']] = (day_tbl[['최소', '최대', '평균']] / 1e4).round(0)   # 만 명
print('요일 유형별 하루 승차(만 명) :')
print(day_tbl.to_string())

# 승차 기준 상위 노선·정류장 (6절·8절은 승차 + 하차 기준이라 순위가 조금 다르다)
print(bus_raw.groupby('노선번호').agg(노선명=('노선명', 'first'), 월승차=('승차총승객수', 'sum'))
             .nlargest(3, '월승차').to_string())
bus_raw[bus_raw['버스정류장ARS번호'] != '~'].groupby('버스정류장ARS번호').agg(
    정류장명=('역명', 'first'), 월승차=('승차총승객수', 'sum')).nlargest(3, '월승차')'''),
(M, '10-2md', r'''### 10-2. 서울 버스정류장 목록(`1.1 bus_station.csv`)과 서울 밖 정류장 (보고서 4·6절)

- ARS-ID를 숫자로 읽으면 앞의 0이 사라지므로 문자열로 읽는다. 첫 열 이름이 깨지지 않도록 `utf-8-sig`로 읽는다.'''),
(C, '10-2', r'''bus_station = pd.read_csv(SCHEME / '1.1 bus_station.csv', encoding='utf-8-sig', dtype={'ARS-ID': str})
st_ars = bus_station['ARS-ID'].str.zfill(5)
st_gu = st_ars.str[:2].astype(int).map(lambda i: GU[i - 1] if 1 <= i <= 25 else '서울 외').value_counts()
print(f"서울 정류장 목록 : {len(bus_station):,}개. 많은 구 {st_gu.head(3).to_dict()}, 가장 적은 구 {st_gu.tail(1).to_dict()}")
print(f"승하차 행('~' 포함) 중 이 목록과 맞는 비율 : {bus_raw['버스정류장ARS번호'].isin(st_ars).mean():.1%}")
print(f"ARS 앞자리 26 이상(서울 밖) : {(bus['버스정류장ARS번호'].str[:2].astype(int) > 25).sum():,}행")

# ARS 앞 두 자리는 서울 구 번호인데 실제로는 서울 밖에 있는 정류장의 예 (남양주 퇴계원, 앞자리 23 = 강남구)
seoul_no = bus_raw['버스정류장ARS번호'].str[:2].isin([f'{i:02d}' for i in range(1, 26)])
bus_raw[seoul_no & bus_raw['역명'].str.contains('퇴계원')].groupby('버스정류장ARS번호')['역명'].first()'''),
(M, '10-3md', r'''### 10-3. 생활이동 데이터 개요 (보고서 4·6·7절)

- 한 번 읽으면서 두 가지를 모은다.
  - `mv_all` : 요일 × 도착시간 × 출발 구 × 도착 구 × 연령대(19세 이하, 20~34세, 35~64세, 65세 이상)별 이동인구와 평균 이동 시간 합. 서울 밖 지역은 0으로 묶는다.
  - `mv_type` : 도착 구 × 이동유형(HW, WH 등)별 이동인구
- `*`(3명 미만)는 행 수를 따로 세고, 1.5명으로 가정해 `인원`을 만든다(보고서와 같은 가정). 평균 이동 시간은 인원으로 가중해 더한 `시간합`으로 보관한다.'''),
(C, '10-3a', r'''SEOUL = (11010, 11250)                 # 생활이동의 서울 구 코드 범위
GU_CODE = {11000 + 10 * (i + 1): gu for i, gu in enumerate(GU)}
WEEKDAY_N = {'월': 4, '화': 4, '수': 4, '목': 4, '금': 5, '토': 5, '일': 4}   # 2022년 4월의 요일별 날 수
MV_KEYS = ['요일', '도착시간', '출발', '도착', '연령대']
STAR = 1.5

agg_parts, type_parts, n_rows, t_min, t_max = [], [], 0, np.inf, -np.inf
seen = {'지역': set(), '나이': set(), '이동유형': set(), '요일': set()}
for ch in pd.read_csv(SCHEME / '1.2 seoul_moving_month_4.csv', encoding='utf-8', chunksize=3_000_000,
                      usecols=['요일', '도착시간', '출발 시군구 코드', '도착 시군구 코드', '나이', '이동유형',
                               '평균 이동 시간(분)', '이동인구(합)'],
                      dtype={'이동인구(합)': str}):
    n_rows += len(ch)
    seen['지역'] |= set(ch['출발 시군구 코드']) | set(ch['도착 시군구 코드'])
    for col in ['나이', '이동유형', '요일']:
        seen[col] |= set(ch[col])
    t_min, t_max = min(t_min, ch['평균 이동 시간(분)'].min()), max(t_max, ch['평균 이동 시간(분)'].max())
    star = ch['이동인구(합)'].eq('*')
    val = pd.to_numeric(ch['이동인구(합)'].where(~star)).fillna(0)
    t = ch['평균 이동 시간(분)']
    o, d = ch['출발 시군구 코드'], ch['도착 시군구 코드']
    o, d = o.where(o.between(*SEOUL), 0), d.where(d.between(*SEOUL), 0)   # 서울 밖은 0
    age = ch['나이']
    agg_parts.append(pd.DataFrame({
        '요일': ch['요일'], '도착시간': ch['도착시간'], '출발': o, '도착': d,
        '연령대': np.select([age < 20, age < 35, age < 65], ['19세 이하', '20~34세', '35~64세'], '65세 이상'),
        '값': val, '별': star.astype(int), '행': 1, '시간값': t * val, '시간별': t * star,
    }).groupby(MV_KEYS, as_index=False)[['값', '별', '행', '시간값', '시간별']].sum())
    type_parts.append(pd.DataFrame({'도착': d, '이동유형': ch['이동유형'], '값': val, '별': star.astype(int)})
                      .groupby(['도착', '이동유형'], as_index=False)[['값', '별']].sum())
mv_all = pd.concat(agg_parts).groupby(MV_KEYS, as_index=False).sum()
mv_type = pd.concat(type_parts).groupby(['도착', '이동유형'], as_index=False).sum()
mv_all['인원'] = mv_all['값'] + STAR * mv_all['별']
mv_all['시간합'] = mv_all['시간값'] + STAR * mv_all['시간별']   # 평균 이동 시간 × 인원의 합 (가중 평균용)
mv_type['인원'] = mv_type['값'] + STAR * mv_type['별']
print(f'mv_all {len(mv_all):,}행, mv_type {len(mv_type):,}행')'''),
(C, '10-3b', r'''print(f"전체 {n_rows:,}행, '*' {mv_all['별'].sum():,}행({mv_all['별'].sum() / n_rows:.1%})")
print(f"지역 {len(seen['지역'])}개(서울 {sum(SEOUL[0] <= c <= SEOUL[1] for c in seen['지역'])}개), "
      f"나이 {len(seen['나이'])}개, 이동유형 {sorted(seen['이동유형'])}, 요일 {len(seen['요일'])}개, "
      f"평균 이동 시간 {t_min}~{t_max}분")

o_in, d_in = mv_all['출발'] > 0, mv_all['도착'] > 0
kind = np.select([o_in & d_in, o_in & ~d_in, ~o_in & d_in],
                 ['서울→서울', '서울→경기·인천', '경기·인천→서울'], '서울 밖→서울 밖')
in_out = mv_all.groupby(kind)[['행', '인원']].sum()
in_out['이동량 비중'] = (in_out['인원'] / in_out['인원'].sum()).round(3)

to_seoul = mv_all[d_in]
hour_share = to_seoul.groupby('도착시간')['인원'].sum() / to_seoul['인원'].sum()
print('서울 도착 시간대별 비중(%) :', (hour_share * 100).round(1).to_dict())   # 저녁 정점 18시, 아침 정점 8시
day_avg = to_seoul.groupby('요일')['인원'].sum() / pd.Series(WEEKDAY_N)
print('서울 도착 요일별 하루 평균(만 명) :', (day_avg.reindex(list(WEEKDAY_N)) / 1e4).round(0).to_dict())

# 월 단위 유입/유출 : 그 구에 도착한 이동 ÷ 그 구에서 출발한 이동 (같은 구 안 이동 포함)
io_ratio = to_seoul.groupby('도착')['인원'].sum() / mv_all[o_in].groupby('출발')['인원'].sum()
print(f"구별 유입/유출 비율 : {io_ratio.min():.3f} ~ {io_ratio.max():.3f}")
in_out'''),
(M, '10-4md', r'''### 10-4. 주민등록·업종 데이터 개요 (보고서 4절)

- 업종 데이터는 헤더가 3줄(업종 묶음 → 업종명 → 사업체수/종사자수)이고, 숫자에 천 단위 쉼표가 있으며, 해당 업종이 없으면 `-`로 적혀 있다. `-`는 0으로 바꾼다.'''),
(C, '10-4', r'''num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', ''))
ppl = pd.read_csv(SCHEME / '1.3 seoul_people.csv', sep='\t', encoding='cp949', header=2)
for col in ['세대', '계', '계.2', '세대당인구', '65세이상고령자']:
    ppl[col] = num(ppl[col])
ppl = ppl.set_index('자치구')
ppl_tot, ppl_gu = ppl.loc['합계'], ppl.drop('합계')
print(f"주민등록({ppl['기간'].iloc[0]}) 서울 합계 : 인구 {ppl_tot['계']:,}명, {ppl_tot['세대']:,}세대, "
      f"65세 이상 {ppl_tot['65세이상고령자']:,}명")
print(f"인구 최다 {ppl_gu['계'].idxmax()} {ppl_gu['계'].max():,}명, 최소 {ppl_gu['계'].idxmin()} {ppl_gu['계'].min():,}명, "
      f"세대당인구 최저 {ppl_gu['세대당인구'].idxmin()} {ppl_gu['세대당인구'].min()}명")
print('등록외국인 비율 상위(%) :', (ppl_gu['계.2'] / ppl_gu['계'] * 100).nlargest(6).round(1).to_dict())

biz_raw = pd.read_csv(SCHEME / '1.4 business_type.csv', encoding='utf-8-sig', header=None, dtype=str)
biz = biz_raw.iloc[3:].set_axis(['자치구', '동'] + [f'{u}_{k}' for u, k in zip(biz_raw.iloc[1, 2:], biz_raw.iloc[2, 2:])],
                                axis=1).reset_index(drop=True)
BIZ_COLS = biz.columns[2:]
print(f"'-' 칸 : {(biz[BIZ_COLS] == '-').sum().sum()}개")
biz[BIZ_COLS] = biz[BIZ_COLS].replace('-', '0').apply(num)
biz_dong = biz[(biz['자치구'] != '합계') & (biz['동'] != '소계')]
biz_gu = biz[biz['동'] == '소계'].set_index('자치구')[BIZ_COLS]
same_sum = (biz_dong.groupby('자치구')[BIZ_COLS].sum().reindex(biz_gu.index) == biz_gu).all().all()
print(f"동 {len(biz_dong)}행, 구 소계 {len(biz_gu)}행, 구 소계 = 동 합계 : {same_sum}")
print('의류 도매(남녀용 겉옷 및 셔츠) 종사자 상위 :', biz_gu['남녀용 겉옷 및 셔츠 도매업_종사자수'].nlargest(3).to_dict())'''),
(M, '10-5md', r'''### 10-5. 추가 데이터(rawfiles) 개요 (보고서 5절)'''),
(C, '10-5', r'''loc_all = pd.read_csv(RAW / '2022년각월1일기준_서울시버스정류소위치정보.csv', encoding='cp949', dtype={'STTN_NO': str})
loc_apr = loc_all[loc_all['STDR_DE'] == 20220401]
print(f"정류소 위치 : 전체 {len(loc_all):,}행(기준일 {loc_all['STDR_DE'].nunique()}개), 2022-04-01 기준 {len(loc_apr):,}개")
STTN_TYPE = {0: '일반차로', 1: '중앙차로', 2: '일반중앙차로', 3: '가로변전일', 4: '가로변시간', 5: '마을버스', 6: '가상정류장'}
print('정류소 유형 :', loc_apr['STTN_TY'].map(STTN_TYPE).value_counts().to_dict())
route_all = pd.read_csv(RAW / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str)
print(f"노선별 정류소 : 전체 {len(route_all):,}행")
hourly_shape = pd.read_csv(RAW / '2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv', encoding='cp949',
                           dtype=str).shape
print(f"시간대별 승하차(4월) : {hourly_shape[0]:,}행 × {hourly_shape[1]}열")

# 이름에 '장애인'·'택시'가 들어간 정류장도 유형은 일반 버스정류장(0 일반차로, 5 마을버스)이다.
loc_apr.loc[loc_apr['STTN_NM'].str.contains('장애인|택시'), ['STTN_NO', 'STTN_NM', 'STTN_TY']]'''),
(M, '10-6md', r'''### 10-6. 구별 지표와 그 밖의 사실 (보고서 7절, 8-3절)

- 서울 번호대(ARS 01~25) 정류장, 가상 정류장 제외 기준이다.
- 주말/평일 = 주말 하루 평균 승차 ÷ 평일 하루 평균 승차, 상위 10% 정류장 점유율 = 그 구에서 승차 상위 10% 정류장이 차지하는 승차 비율
- 도착 비중은 서울 도착 기준이다. 수도권 유입 비중은 **다른 지역에서 그 구로 들어온 이동** 가운데 경기·인천에서 온 비율이다.'''),
(C, '10-6', r'''from scipy import stats

sb = bus[bus['버스정류장ARS번호'].str[:2].astype(int).between(1, 25)].copy()   # 서울 번호대 정류장
sb['자치구'] = sb['버스정류장ARS번호'].str[:2].astype(int).map(lambda i: GU[i - 1])
sb_stop = (sb.groupby(['자치구', '버스정류장ARS번호'])
             .agg(정류장명=('역명', 'first'), 승차=('승차총승객수', 'sum'), 노선수=('노선번호', 'nunique'))
             .reset_index())
weekday = sb['사용일자'].dt.dayofweek < 5
n_wd, n_we = sb.loc[weekday, '사용일자'].nunique(), sb.loc[~weekday, '사용일자'].nunique()


def top10_share(s):
    """승차 상위 10% 정류장이 그 구 승차에서 차지하는 비율."""
    s = s.sort_values(ascending=False)
    return s.iloc[:max(1, int(len(s) * 0.1))].sum() / s.sum()


arr10 = to_seoul.assign(자치구=to_seoul['도착'].map(GU_CODE))
arr10_sum = arr10.groupby('자치구')['인원'].sum()
share_of = lambda mask: arr10[mask].groupby('자치구')['인원'].sum() / arr10_sum
other_in = arr10['출발'] != arr10['도착']
gu_tbl = pd.DataFrame({
    '월 승차(만 명)': sb_stop.groupby('자치구')['승차'].sum() / 1e4,
    '노선 수': sb.groupby('자치구')['노선번호'].nunique(),
    '정류장 수': sb_stop.groupby('자치구').size(),
    '정류장당 노선 수': sb_stop.groupby('자치구')['노선수'].mean(),
    '주말/평일': (sb[~weekday].groupby('자치구')['승차총승객수'].sum() / n_we)
                / (sb[weekday].groupby('자치구')['승차총승객수'].sum() / n_wd),
    '상위 10% 정류장 점유율': sb_stop.groupby('자치구')['승차'].apply(top10_share),
    '출근(7~9시) 도착 비중': share_of(arr10['도착시간'].between(7, 9)),
    '심야(0~4시) 도착 비중': share_of(arr10['도착시간'].between(0, 4)),
    '65세+ 도착 비중': share_of(arr10['연령대'] == '65세 이상'),
    '수도권 유입 비중': (arr10[arr10['출발'] == 0].groupby('자치구')['인원'].sum()
                      / arr10[other_in].groupby('자치구')['인원'].sum()),
}).reindex(GU)
gu_tbl.insert(1, '인구 1인당 월 승차', gu_tbl['월 승차(만 명)'] * 1e4 / ppl_gu['계'].reindex(GU))

for col, n, big in [('정류장당 노선 수', 3, False), ('주말/평일', 2, False), ('주말/평일', 2, True),
                    ('상위 10% 정류장 점유율', 2, True), ('출근(7~9시) 도착 비중', 3, True),
                    ('심야(0~4시) 도착 비중', 2, True), ('65세+ 도착 비중', 2, True), ('수도권 유입 비중', 5, True)]:
    s = gu_tbl[col].nlargest(n) if big else gu_tbl[col].nsmallest(n)
    print(f"{col} {'상위' if big else '하위'} : {s.round(3).to_dict()}")

for name in ['택시운송업', '용달 화물자동차 운송업']:
    rho, p = stats.spearmanr(biz_gu[f'{name}_종사자수'].reindex(GU), gu_tbl['인구 1인당 월 승차'])
    print(f"{name} 종사자 수 vs 인구 1인당 승차 : Spearman ρ = {rho:.2f}, p = {p:.4f}")
print('강동구 승차 상위 정류장 :')
print(sb_stop[sb_stop['자치구'] == '강동구'].nlargest(10, '승차')[['버스정류장ARS번호', '정류장명', '승차', '노선수']]
      .to_string(index=False))
gu_tbl.sort_values('인구 1인당 월 승차', ascending=False).round(3)'''),
]

# 13-1 덧붙임 : 경유 좌표 비교 출력 뒤에 넣는다.
PATCH = {
    '7db79ef1': ("print('경유 좌표로만 강동구를 지나는 노선 :', ', '.join(sorted(gd_via - gd_ars)) or '없음')",
                 "print('ARS 앞자리는 서울 구인데 좌표는 서울 밖인 정류장 :')\n"
                 "print(one.loc[one['구_좌표'] == '서울 외', ['버스정류장ARS번호', '역명', '구_ARS']].to_string(index=False))"),
}

# ---------------------------------------------------------------- 14~18절
S14 = [
(M, '14', r'''## 14. 추가 분석 준비 : 기본 표 두 개 (Q1, Q16)

- `reports/p2_2026-10-26_작업요약.md` 3절의 질문 가운데 Q1~Q5, Q7~Q13, Q16, Q18, Q20, Q22를 14~17절에서 본다. 18절은 Q1·Q16 → Q10 → Q9 → Q11 → Q13 흐름으로 묶는다.
- 먼저 기본 표 두 개를 만든다. 나머지 질문 대부분이 이 두 표에서 나온다.
  - **Q1 행정동 표** : 정류장 좌표 → 행정동(13-1절과 같은 경계). 동별 정류장 수, 지나는 노선 수, 승하차, 면적, 업종(10-4절)
  - **Q16 연령×시간대 표** : 10-3절 생활이동 집계로 구별 도착 인원을 연령대 4개 × 시간대 6개로 나눈다.
- 생활이동은 4월 한 달 합계라 하루 평균은 30일(평일만 볼 때는 21일)로 나눈다. `*`는 1.5명으로 둔다(10-3절).'''),
(M, '14-1md', r'''### 14-1. Q1 : 행정동 단위 표

- 질문 : 분석 단위를 구(25개)에서 행정동(약 420개)으로 내리면 무엇이 보이는가? n = 25에서는 종로·중구 같은 극단값 한두 개가 결론을 흔든다.
- 면적은 9-2절과 같은 근사(경도 1도 ≈ 88.2km, 위도 1도 ≈ 111km)로 다각형 넓이를 구한다.
- 업종 데이터와는 (자치구, 동 이름)으로 맞춘다. 이름의 `·`, `.`, `,`, 공백은 지우고 비교한다.'''),
(C, '14-1', r'''def build_polys(geo, key):
    """geojson 다각형마다 (이름, 고리 좌표 목록, 경계 상자)를 만든다."""
    polys = []
    for feat in geo['features']:
        geom = feat['geometry']
        for rings in (geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]):
            rings = [np.asarray(ring, dtype=float) for ring in rings]
            pts = np.vstack(rings)
            polys.append((key(feat), rings, (*pts.min(axis=0), *pts.max(axis=0))))
    return polys


def assign_area(lon, lat, polys):
    """좌표마다 polys의 이름을 돌려준다(13-1절 assign_gu와 같은 방식). 어느 영역에도 없으면 '서울 외'."""
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    out = np.full(len(lon), '서울 외', dtype=object)
    for name, rings, (x0, y0, x1, y1) in polys:
        idx = np.where((lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1))[0]
        if len(idx) == 0:
            continue
        px, py = lon[idx, None], lat[idx, None]
        cross = np.zeros(len(idx), dtype=int)
        for ring in rings:
            xi, yi, xj, yj = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
            with np.errstate(divide='ignore', invalid='ignore'):
                cross += (((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi) + xi)).sum(axis=1)
        out[idx[cross % 2 == 1]] = name
    return out


def ring_area_km2(ring):
    x, y = ring[:, 0] * M_PER_LON, ring[:, 1] * M_PER_LAT   # 9-2절의 미터 근사
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2 / 1e6


dong_polys = build_polys(seoul_geo, lambda feat: feat['properties']['adm_nm'])
dong_area = pd.Series([ring_area_km2(rings[0]) - sum(ring_area_km2(h) for h in rings[1:]) for _, rings, _ in dong_polys],
                      index=[name for name, _, _ in dong_polys]).groupby(level=0).sum()
gu_area = dong_area.groupby(dong_area.index.str.split().str[1]).sum().reindex(GU)
print(f"행정동 {len(dong_area)}개, 서울 면적 합 {dong_area.sum():.0f}km²")

stop_dong = stop_flow.merge(loc[['버스정류장ARS번호', '경도', '위도']], on='버스정류장ARS번호')
stop_dong['행정동'] = assign_area(stop_dong['경도'], stop_dong['위도'], dong_polys)
stop_dong = stop_dong[stop_dong['행정동'] != '서울 외'].copy()
stop_dong['자치구'] = stop_dong['행정동'].str.split().str[1]
route_stops['행정동'] = assign_area(route_stops['CRDNT_X'], route_stops['CRDNT_Y'], dong_polys)

dong_tbl = pd.DataFrame({
    '정류장수': stop_dong.groupby('행정동').size(),
    '월승차': stop_dong.groupby('행정동')['승차'].sum(),
    '월하차': stop_dong.groupby('행정동')['하차'].sum(),
    '정류장당노선수': stop_dong.groupby('행정동')['노선수'].mean(),
    '지나는노선수': route_stops[route_stops['행정동'] != '서울 외'].groupby('행정동')['노선번호'].nunique(),
}).reindex(dong_area.index)
dong_tbl[['정류장수', '월승차', '월하차', '지나는노선수']] = dong_tbl[['정류장수', '월승차', '월하차', '지나는노선수']].fillna(0)
dong_tbl['면적km2'] = dong_area
dong_tbl.insert(0, '자치구', dong_tbl.index.str.split().str[1])
dong_tbl.insert(1, '동', dong_tbl.index.str.split().str[2])

# 업종(10-4절 biz_dong)과 동 이름 맞추기
norm_dong = lambda s: s.str.replace(r'[·.,\s]', '', regex=True)
DONG_ALIAS = {'여의동': '여의도동'}   # 경계(2019) 이름 → 업종 데이터 이름
biz_key = biz_dong.assign(키=biz_dong['자치구'] + '_' + norm_dong(biz_dong['동'])).set_index('키')[BIZ_COLS]
biz_key = biz_key[~biz_key.index.duplicated()]
dong_key = dong_tbl['자치구'] + '_' + norm_dong(dong_tbl['동'].replace(DONG_ALIAS))
EMP_COLS = [c for c in BIZ_COLS if c.endswith('종사자수')]
dong_tbl['업종종사자'] = dong_key.map(biz_key[EMP_COLS].sum(axis=1))
print(f"정류장이 있는 동 {(dong_tbl['정류장수'] > 0).sum()}개 / 업종 이름이 맞는 동 {dong_tbl['업종종사자'].notna().sum()}개 "
      f"(업종 쪽 {biz_key.index.isin(dong_key).sum()} / {len(biz_key)}개)")
print('경계 쪽에만 있는 동 :', ', '.join(dong_tbl.loc[dong_tbl['업종종사자'].isna(), '동']))
print('업종 쪽에만 있는 동 :', ', '.join(biz_key.index[~biz_key.index.isin(dong_key)]))

has_stop = dong_tbl[dong_tbl['정류장수'] > 0]
q1 = {}
for name, col in [('정류장 수', '정류장수'), ('지나는 노선 수', '지나는노선수'), ('면적', '면적km2'),
                  ('업종 종사자(상위 10개 업종)', '업종종사자')]:
    sub = has_stop[[col, '월승차']].dropna()
    rho, p = stats.spearmanr(sub[col], sub['월승차'])
    q1[name] = {'동 수': len(sub), 'Spearman ρ': rho, 'p': p}
print('X → 동별 월 버스 승차 (동 단위)')
pd.DataFrame(q1).T.round(4)'''),
(M, '14-2md', r'''### 14-2. Q16 : 구별 연령×시간대 이동 프로필

- 서울 각 구에 **도착한** 인원을 연령대 4개(19세 이하, 20~34세, 35~64세, 65세 이상) × 도착 시간대 6개(심야 0~4시, 새벽 5~6시, 출근 7~9시, 낮 10~16시, 퇴근 17~19시, 저녁 20~23시) = 24칸으로 나누고, 구마다 비율로 바꾼다.
- 서울 전체 분포와의 차이 : 카이제곱 적합도 검정을 하지만 표본이 매우 커서 p는 사실상 0이 된다. 그래서 차이의 크기를 **총변동거리**(TVD, 두 분포 차이 절댓값 합의 절반, 0~1)로 함께 본다.
- 비슷한 구끼리 묶기 : 24칸 비율로 Ward 계층 군집을 하고 4개 군집으로 자른다.'''),
(C, '14-2', r'''from scipy.cluster.hierarchy import linkage, fcluster

TIME_BANDS = [('심야 0~4시', range(0, 5)), ('새벽 5~6시', range(5, 7)), ('출근 7~9시', range(7, 10)),
              ('낮 10~16시', range(10, 17)), ('퇴근 17~19시', range(17, 20)), ('저녁 20~23시', range(20, 24))]
BAND_NAMES = [b for b, _ in TIME_BANDS]
HOUR_BAND = {h: b for b, hours in TIME_BANDS for h in hours}
AGES = ['19세 이하', '20~34세', '35~64세', '65세 이상']

mv_seoul = mv_all[mv_all['도착'] > 0].assign(도착구=lambda d: d['도착'].map(GU_CODE),
                                              시간대=lambda d: d['도착시간'].map(HOUR_BAND))
age_time = (mv_seoul.pivot_table(index='도착구', columns=['연령대', '시간대'], values='인원', aggfunc='sum')
            .reindex(index=GU, columns=pd.MultiIndex.from_product([AGES, BAND_NAMES])))
age_share = age_time.div(age_time.sum(axis=1), axis=0)
seoul_share = age_time.sum() / age_time.sum().sum()

age_tvd = (age_share - seoul_share).abs().sum(axis=1) / 2
chi_p = pd.Series([stats.chisquare(age_time.loc[g].round(), seoul_share * age_time.loc[g].round().sum())[1] for g in GU],
                  index=GU)
age_cluster = pd.Series(fcluster(linkage(age_share.to_numpy(), method='ward'), t=4, criterion='maxclust'), index=GU)

print(f"카이제곱 p 최댓값 : {chi_p.max():.2e} (모든 구가 서울 전체 분포와 다르다 → 크기는 TVD로 본다)")
print('서울 전체 연령대 비중(%) :', (seoul_share.groupby(level=0).sum() * 100).round(1).to_dict())
for c, members in age_cluster.groupby(age_cluster):
    dev = (age_share.loc[members.index].mean() - seoul_share).sort_values(ascending=False).head(3)
    print(f"군집 {c} ({', '.join(members.index)}) : 서울보다 많은 칸 "
          + ', '.join(f'{a} {b} +{v * 100:.1f}%p' for (a, b), v in dev.items()))

profile = pd.DataFrame({
    '20~34세 저녁·심야': age_share[('20~34세', '저녁 20~23시')] + age_share[('20~34세', '심야 0~4시')],
    '35~64세 출근': age_share[('35~64세', '출근 7~9시')],
    '65세 이상 낮': age_share[('65세 이상', '낮 10~16시')],
    '19세 이하 낮': age_share[('19세 이하', '낮 10~16시')],
    'TVD': age_tvd,
    '군집': age_cluster,
})
(profile * [100, 100, 100, 100, 1, 1]).round(2).sort_values('TVD', ascending=False)'''),
(M, '15', r'''## 15. 정량 질문 : 수요와 공급 측정 (Q2, Q3, Q4, Q5, Q7, Q8)'''),
(M, '15-1md', r'''### 15-1. Q2 : 종로·중구를 빼도 7절 상관과 H3가 유지되는가

- 13-3절 `gu_df`로 (1) 한 구씩 빼고 25번 다시 계산(leave-one-out)한 Pearson r의 범위와 가장 큰 p, (2) 종로·중구를 함께 뺀 23개 구의 Pearson·Spearman을 본다.
- H3(노선 수 상위 구의 1인당 승차가 많다)는 23개 구 안에서 중앙값으로 다시 나눠 검정한다(13-4절 `two_group_test`).'''),
(C, '15-1', r'''LOO_X = {'노선 수': '노선수_ARS', '유동인구(도착 합계)': '유동_도착', '정류장 수': '정류장수',
         '수도권에서 들어오는 유동인구': '수도권유입', '거주인구': '거주인구'}
no_center = gu_df.drop(['종로구', '중구'])
loo_rows = {}
for name, col in LOO_X.items():
    loo = [stats.pearsonr(gu_df[col].drop(g), gu_df['승차'].drop(g)) for g in GU]
    r23, p23 = stats.pearsonr(no_center[col], no_center['승차'])
    rho23, prho23 = stats.spearmanr(no_center[col], no_center['승차'])
    loo_rows[name] = {'전체 r': stats.pearsonr(gu_df[col], gu_df['승차'])[0],
                      'LOO r 최소': min(x[0] for x in loo), 'LOO r 최대': max(x[0] for x in loo),
                      'LOO p 최대': max(x[1] for x in loo),
                      '종로·중구 제외 r': r23, 'p': p23, '종로·중구 제외 ρ': rho23, 'p(ρ)': prho23}

h3_23 = two_group_test(no_center['노선수_ARS'], no_center['1인당승차'])
h3_loo = [two_group_test(gu_df['노선수_ARS'].drop(g), gu_df['1인당승차'].drop(g))['Welch p'] for g in GU]
print(f"H3, 종로·중구 제외 : 상위 {h3_23['상위 평균']:.1f}회 vs 하위 {h3_23['하위 평균']:.1f}회, "
      f"Welch p = {h3_23['Welch p']:.4f}, Mann-Whitney p = {h3_23['Mann-Whitney p']:.4f}")
print(f"H3, 한 구씩 뺐을 때 Welch p 최대 : {max(h3_loo):.4f} ({GU[int(np.argmax(h3_loo))]} 제외)")
pd.DataFrame(loo_rows).T.round(4)'''),
(M, '15-2md', r'''### 15-2. Q3 : 시간대별로 보면 어느 구에서 버스가 맡는 몫이 떨어지는가

- 버스 몫 = 그 구·그 시간대의 **버스 하차**(9절 시간대별 데이터) ÷ 같은 구·같은 도착 시간대의 **생활이동 도착 인원**. 둘 다 "그 시간에 그 구에 도착한 사람"을 센다.
- 생활이동에는 도보·지하철·자가용이 모두 들어 있으므로 비율 자체보다 **구끼리, 시간대끼리의 차이**를 본다.
- 출근(7~9시)과 낮(10~16시)의 버스 몫을 구별로 짝지어 Wilcoxon 부호순위 검정을 한다.'''),
(C, '15-2', r'''hourly_pre = pd.to_numeric(hourly_raw['버스정류장ARS번호'].str[:2], errors='coerce')
hourly_gu = hourly_pre.map(lambda i: GU[int(i) - 1] if 1 <= i <= 25 else None).to_numpy()
bus_off_h = pd.DataFrame({h: hourly_raw[off_cols[h]].to_numpy() for h in HOURS}).groupby(hourly_gu).sum().reindex(GU)
bus_on_h = pd.DataFrame({h: hourly_raw[on_cols[h]].to_numpy() for h in HOURS}).groupby(hourly_gu).sum().reindex(GU)
arr_h = mv_seoul.groupby(['도착구', '도착시간'])['인원'].sum().unstack().reindex(index=GU, columns=HOURS)

seoul_bus_share = bus_off_h.sum() / arr_h.sum()
print('서울 전체 시간대별 버스 몫(%) :', (seoul_bus_share * 100).round(1).to_dict())
band_share = pd.DataFrame({b: bus_off_h[list(hours)].sum(axis=1) / arr_h[list(hours)].sum(axis=1) for b, hours in TIME_BANDS})
w = stats.wilcoxon(band_share['출근 7~9시'], band_share['낮 10~16시'])
print(f"출근 vs 낮 버스 몫 : 중앙값 {band_share['출근 7~9시'].median():.3f} vs {band_share['낮 10~16시'].median():.3f}, "
      f"Wilcoxon p = {w.pvalue:.4f}")
(band_share * 100).round(1).assign(**{'출근 ÷ 낮': (band_share['출근 7~9시'] / band_share['낮 10~16시']).round(2)}
                                   ).sort_values('출근 7~9시')'''),
(M, '15-3md', r'''### 15-3. Q4 : 같은 구 쌍인데 출근 시간에 이동 시간이 얼마나 늘어나는가 (지연 지수)

- 생활이동의 평균 이동 시간을 인원으로 가중해 (출발 구, 도착 구, 시간대)별 평균 이동 시간을 만든다(서울 → 서울만).
- 지연 지수 = 출근(7~9시) 평균 이동 시간 ÷ 낮(10~16시) 평균 이동 시간. 퇴근(17~19시)도 같은 방식으로 본다.
- 같은 구 쌍끼리 비교하므로 이동 거리의 영향이 빠진다. 다만 시간대마다 교통수단 구성(출근 때 지하철 비중 증가 등)이 바뀌는 영향은 남는다.
- 출근·낮 모두 하루 100명 이상 이동하는 구 쌍만 쓴다. 다른 구로 가는 쌍과 같은 구 안 이동을 따로 본다.
- 출근·퇴근이 낮보다 빨라지는(지연 지수 < 1) 구 쌍과 도착 구도 함께 본다. 15-6절(Q8)에서 도로 면적과 비교할 때 "도로가 넓은데 지연이 큰 곳"과 "지연이 줄어드는 곳"을 함께 찾기 위해서다.'''),
(C, '15-3', r'''od_time = (mv_all[(mv_all['출발'] > 0) & (mv_all['도착'] > 0)]
           .groupby(['출발', '도착', '도착시간'])[['인원', '시간합']].sum())


def od_band(hours):
    sub = od_time[od_time.index.get_level_values('도착시간').isin(list(hours))].groupby(level=['출발', '도착']).sum()
    return sub['시간합'] / sub['인원'], sub['인원'] / N_DAYS


t_am, n_am = od_band(range(7, 10))
t_mid, n_mid = od_band(range(10, 17))
t_pm, n_pm = od_band(range(17, 20))
delay = pd.DataFrame({'출근 평균시간': t_am, '낮 평균시간': t_mid, '퇴근 평균시간': t_pm,
                      '출근 하루인원': n_am, '낮 하루인원': n_mid, '퇴근 하루인원': n_pm}).dropna()
delay = delay[(delay['출근 하루인원'] >= 100) & (delay['낮 하루인원'] >= 100)].rename(index=GU_CODE)
delay['출근 지연'] = delay['출근 평균시간'] / delay['낮 평균시간']
delay['퇴근 지연'] = delay['퇴근 평균시간'] / delay['낮 평균시간']
same_gu = delay.index.get_level_values(0) == delay.index.get_level_values(1)
inter, intra = delay[~same_gu], delay[same_gu]

w_am, w_pm = stats.wilcoxon(inter['출근 평균시간'], inter['낮 평균시간']), stats.wilcoxon(inter['퇴근 평균시간'], inter['낮 평균시간'])
print(f"다른 구로 가는 쌍 {len(inter)}개 : 출근 지연 중앙값 {inter['출근 지연'].median():.3f} (Wilcoxon p = {w_am.pvalue:.2e}), "
      f"퇴근 지연 중앙값 {inter['퇴근 지연'].median():.3f} (p = {w_pm.pvalue:.2e})")
print(f"같은 구 안 이동 {len(intra)}개 : 출근 지연 중앙값 {intra['출근 지연'].median():.3f}, 퇴근 지연 중앙값 {intra['퇴근 지연'].median():.3f}")
arr_delay = pd.DataFrame({
    '출근 지연': inter.groupby(level=1).apply(lambda d: np.average(d['출근 지연'], weights=d['출근 하루인원'])),
    '퇴근 지연': inter.groupby(level=1).apply(lambda d: np.average(d['퇴근 지연'], weights=d['퇴근 하루인원'])),
})   # 도착 구별, 인원 가중 평균
for col in ['출근 지연', '퇴근 지연']:
    print(f'도착 구별 {col} 상위 :', arr_delay[col].nlargest(5).round(3).to_dict())
    print(f'도착 구별 {col} 하위 :', arr_delay[col].nsmallest(5).round(3).to_dict())
# 출근·퇴근 시간에 오히려 이동 시간이 줄어드는(지연 지수 < 1) 구 쌍
faster = inter[(inter['출근 지연'] < 1) | (inter['퇴근 지연'] < 1)]
print(f"출근 지연 < 1 : {(inter['출근 지연'] < 1).sum()}쌍, 퇴근 지연 < 1 : {(inter['퇴근 지연'] < 1).sum()}쌍 / {len(inter)}쌍")
print('출근 시간에 가장 빨라지는 구 쌍 :')
print(inter.nsmallest(5, '출근 지연').round(2).to_string())
inter.nlargest(10, '출근 지연').round(2)'''),
(M, '15-4md', r'''### 15-4. Q5 : 업무지구형·주거지구형 지수

- 업무지구 지수 = (출근 7~9시 도착 − 퇴근 17~19시 도착) ÷ 둘의 합. 양수면 아침에 사람이 들어오는 업무지구형, 음수면 저녁에 돌아오는 주거지구형이다.
- 도착 ÷ 거주인구 = 하루 평균 도착 인원 ÷ 주민등록 인구(주간 유입 정도)
- 버스 아침/저녁 승차 비 = 7~9시 승차 ÷ 17~19시 승차. 주거지구라면 아침에 집 근처에서 많이 탄다.
- 생활이동으로 만든 지수와 버스 시간대 프로필의 순위가 같은지 Spearman으로 본다.'''),
(C, '15-4', r'''am_arr, pm_arr = arr_h[[7, 8, 9]].sum(axis=1), arr_h[[17, 18, 19]].sum(axis=1)
zone = pd.DataFrame({
    '업무지구 지수': (am_arr - pm_arr) / (am_arr + pm_arr),
    '도착 ÷ 거주인구': arr_h.sum(axis=1) / N_DAYS / people['거주인구'],
    '버스 아침/저녁 승차 비': bus_on_h[[7, 8, 9]].sum(axis=1) / bus_on_h[[17, 18, 19]].sum(axis=1),
})
for other in ['도착 ÷ 거주인구', '버스 아침/저녁 승차 비']:
    rho, p = stats.spearmanr(zone['업무지구 지수'], zone[other])
    print(f"업무지구 지수 vs {other} : Spearman ρ = {rho:.2f}, p = {p:.4f}")
zone.round(3).sort_values('업무지구 지수', ascending=False)'''),
(M, '15-5md', r'''### 15-5. Q7 : 노선 유형별 길이·효율·굴곡도

- 노선 유형 열이 데이터에 없어 **번호 규칙**으로 나눈다 : N으로 시작 = 심야, 한글 + 숫자 = 마을, 세 자리 = 간선, 9로 시작하는 네 자리 = 광역, 그 밖의 네 자리 = 지선, 나머지 = 기타(순환·관광 등). 공항버스·맞춤버스가 지선으로 섞일 수 있으므로 공식 노선 정보로 확인이 필요하다.
- 노선 길이 = 노선 경유 정보(7-1절)의 연속 정류장 사이 직선거리 합. 경유 정보는 기점 → 회차 → 기점 왕복 순서라 왕복 길이다. 직선으로 이어서 실제보다 조금 짧다.
- 굴곡도 = (왕복 길이 ÷ 2) ÷ 기점에서 가장 먼 정류장까지 직선거리. 1에 가까울수록 곧게 간다.
- 효율 = km당 일평균 승차, 정류장당 일평균 승차. 유형별 차이는 Kruskal-Wallis, 굴곡도와 정류장당 승차는 Spearman으로 본다.
- 번호 하나에 경유 정보가 여러 개(ROUTE_ID)면 정류장이 가장 많은 것을 쓴다.'''),
(C, '15-5', r'''def route_type(no):
    if no.startswith('N'):
        return '심야'
    if re.match(r'^[가-힣]+\d+', no):
        return '마을'
    if re.fullmatch(r'\d{3}[A-Z]?', no):
        return '간선'
    if re.fullmatch(r'9\d{3}[A-Z]?', no):
        return '광역'
    if re.fullmatch(r'\d{4}[A-Z]?', no):
        return '지선'
    return '기타'


rs_sorted = route_stops.sort_values(['ROUTE_ID', 'STTN_SN']).reset_index(drop=True)
rx, ry = rs_sorted['CRDNT_X'] * M_PER_LON, rs_sorted['CRDNT_Y'] * M_PER_LAT
same_route = rs_sorted['ROUTE_ID'].eq(rs_sorted['ROUTE_ID'].shift())
first_xy = rs_sorted.groupby('ROUTE_ID')[['CRDNT_X', 'CRDNT_Y']].transform('first')
from_start = np.hypot((rs_sorted['CRDNT_X'] - first_xy['CRDNT_X']) * M_PER_LON,
                      (rs_sorted['CRDNT_Y'] - first_xy['CRDNT_Y']) * M_PER_LAT)
route_geo = pd.DataFrame({
    '노선번호': rs_sorted.groupby('ROUTE_ID')['노선번호'].first(),
    '경유정류장수': rs_sorted.groupby('ROUTE_ID').size(),
    '왕복km': np.hypot(rx.diff(), ry.diff()).where(same_route, 0).groupby(rs_sorted['ROUTE_ID']).sum() / 1000,
    '최원거리km': from_start.groupby(rs_sorted['ROUTE_ID']).max() / 1000,
})
route_geo = route_geo.sort_values('경유정류장수', ascending=False).drop_duplicates('노선번호').set_index('노선번호')
route_geo['굴곡도'] = route_geo['왕복km'] / 2 / route_geo['최원거리km']
route_geo['유형'] = route_geo.index.map(route_type)
route_geo['일평균승차'] = bus.groupby('노선번호')['승차총승객수'].sum() / N_DAYS
route_geo = route_geo.dropna(subset=['일평균승차'])
route_geo['km당 일평균승차'] = route_geo['일평균승차'] / route_geo['왕복km']
route_geo['정류장당 일평균승차'] = route_geo['일평균승차'] / route_geo['경유정류장수']

type_tbl = route_geo.groupby('유형').agg(노선수=('왕복km', 'size'), 왕복km_중앙값=('왕복km', 'median'),
                                         km당승차_중앙값=('km당 일평균승차', 'median'), 굴곡도_중앙값=('굴곡도', 'median'))
type_tbl['가장 긴 노선'] = route_geo.groupby('유형')['왕복km'].idxmax()
type_tbl['가장 긴 왕복km'] = route_geo.groupby('유형')['왕복km'].max()
type_tbl['가장 짧은 노선'] = route_geo.groupby('유형')['왕복km'].idxmin()
type_tbl['가장 짧은 왕복km'] = route_geo.groupby('유형')['왕복km'].min()
main_types = [t for t in ['간선', '지선', '마을', '심야', '광역'] if (route_geo['유형'] == t).sum() >= 5]
kw = stats.kruskal(*[route_geo.loc[route_geo['유형'] == t, 'km당 일평균승차'] for t in main_types])
print(f"km당 일평균승차의 유형별 차이({', '.join(main_types)}) : Kruskal-Wallis p = {kw.pvalue:.2e}")
for t in ['전체', '간선', '지선']:
    sub = route_geo if t == '전체' else route_geo[route_geo['유형'] == t]
    rho, p = stats.spearmanr(sub['굴곡도'], sub['정류장당 일평균승차'])
    print(f"굴곡도 vs 정류장당 일평균승차({t}, {len(sub)}개) : ρ = {rho:.2f}, p = {p:.4f}")
type_tbl.round(2)'''),
(M, '15-6md', r'''### 15-6. Q8 : 도로 면적 대비 지연 (데이터 대기)

- 도로 면적(또는 도로 연장)은 지금 데이터에 없다. 서울 열린데이터광장(.go.kr)에서 받으려면 2차 검증 후 사용자 승인이 필요하다.
- 데이터를 받으면 15-3절의 도착 구별 출근·퇴근 지연(`arr_delay`)과 구별 도로 면적(면적 대비 도로율)을 비교해 "도로가 넓은데 지연이 큰 구", "도로에 비해 지연이 작은 구", "출퇴근 때 오히려 이동 시간이 줄어드는 구"를 함께 찾는다.
- 15-3절 결과처럼 생활이동의 출근 평균 이동 시간은 낮보다 짧다(교통수단 구성이 바뀌는 영향). 그래서 도로 혼잡의 대리 지표로는 퇴근 지연이 더 알맞고, 두 지표를 함께 보고한다.'''),
(M, '16', r'''## 16. 노선 형성 질문 (Q9, Q10, Q11, Q12, Q13)'''),
(M, '16-1md', r'''### 16-1. Q9 : 구 쌍 출근 수요에 비해 두 구를 바로 잇는 노선이 적은 곳

- 출근 수요 = 평일(월~금, 21일) 7~9시에 출발 구 → 도착 구로 이동한 하루 평균 인원(서울 → 서울, 다른 구로 가는 이동만)
- 직결 노선 수 = 노선 경유 좌표(13-1절 `구_경유`)로 두 구를 모두 지나는 노선 수. 방향과 소요 시간은 따지지 않는다.
- 공백 지수 = 출근 수요 ÷ (직결 노선 수 + 1). 구 중심(정류장 좌표 평균) 사이 직선거리도 함께 본다. 이웃한 구 사이 이동은 도보·지하철 비중이 커서 버스 공백으로 바로 읽지 않는다.'''),
(C, '16-1', r'''WEEKDAYS = ['월', '화', '수', '목', '금']
n_weekdays = sum(WEEKDAY_N[d] for d in WEEKDAYS)
od_am = (mv_all[(mv_all['출발'] > 0) & (mv_all['도착'] > 0) & (mv_all['출발'] != mv_all['도착'])
                & mv_all['도착시간'].between(7, 9) & mv_all['요일'].isin(WEEKDAYS)]
         .groupby(['출발', '도착'])['인원'].sum() / n_weekdays).rename(index=GU_CODE)

route_gu = (pd.crosstab(route_stops['노선번호'], route_stops['구_경유'])
              .reindex(columns=GU, fill_value=0).clip(upper=1))
direct = route_gu.T.dot(route_gu)          # 구 × 구 : 두 구를 모두 지나는 노선 수
gu_center = stop_dong.groupby('자치구')[['경도', '위도']].mean()

od_gap = od_am.to_frame('출근 하루인원')
od_gap['직결 노선 수'] = [direct.loc[a, b] for a, b in od_gap.index]
od_gap['공백 지수'] = od_gap['출근 하루인원'] / (od_gap['직결 노선 수'] + 1)
od_gap['중심거리km'] = [np.hypot((gu_center.loc[a, '경도'] - gu_center.loc[b, '경도']) * M_PER_LON,
                                (gu_center.loc[a, '위도'] - gu_center.loc[b, '위도']) * M_PER_LAT) / 1000
                       for a, b in od_gap.index]
print(f"구 쌍 {len(od_gap)}개 중 직결 노선이 없는 쌍 {(od_gap['직결 노선 수'] == 0).sum()}개")
print('직결 노선 없이 출근 인원이 많은 구 쌍 :')
print(od_gap[od_gap['직결 노선 수'] == 0].nlargest(10, '출근 하루인원').round(1).to_string())
rho, p = stats.spearmanr(od_gap['출근 하루인원'], od_gap['직결 노선 수'])
print(f"구 쌍 출근 인원 vs 직결 노선 수 : Spearman ρ = {rho:.2f}, p = {p:.2e}")
od_gap[od_gap['중심거리km'] >= 5].nlargest(15, '공백 지수').round(1)'''),
(M, '16-2md', r'''### 16-2. Q10 : 광진·성동의 낮은 버스 승차는 지하철로 설명되는가

- 지금 쓸 수 있는 것 : p1에서 쓴 지하철역 위경도(`p1/aix_beginner_p1_eda_vibe_final/rawfiles/지하철노선위경도정보2.csv`). **2019년 무렵 기준이라 2020~2021년에 개통한 5호선 하남선 역(강동구 강일역 등)이 없다.** 강동구의 역 접근성은 실제보다 낮게 나온다.
- 정류장마다 가장 가까운 역까지 직선거리를 구해 (1) 거리 구간별 정류장 유동량을 비교(Kruskal-Wallis)하고, (2) 구별 "역 500m 안 정류장 비율"과 13-3절 잔차(유동인구 대비 버스 승차)의 관계를 본다. 지하철이 버스를 대신한다면 역이 가까운 정류장이 많은 구일수록 잔차가 낮아야 한다.
- 2022년 4월 지하철 승하차(서울 열린데이터광장)로 "버스 + 지하철 승차 ÷ 유동인구"를 다시 구하는 것은 데이터를 받은 뒤(승인 후)에 한다.'''),
(C, '16-2', r'''SUBWAY_PATH = BASE.parents[1] / 'p1' / 'aix_beginner_p1_eda_vibe_final' / 'rawfiles' / '지하철노선위경도정보2.csv'
subway_lines = pd.read_csv(SUBWAY_PATH, encoding='utf-8')          # 역 × 호선 한 줄씩
subway_lines['자치구'] = assign_gu(subway_lines['경도'], subway_lines['위도'])
# 환승역은 호선마다 한 줄이다. 이름과 좌표(약 100m)가 같으면 한 역으로 묶는다(이름만 같은 다른 역은 남긴다).
subway = subway_lines.assign(키=subway_lines['역이름'] + subway_lines['위도'].round(3).astype(str)
                                + subway_lines['경도'].round(3).astype(str))
subway = subway.drop_duplicates('키').reset_index(drop=True)
print(f"역 {len(subway)}개 중 서울 안 {(subway['자치구'] != '서울 외').sum()}개")

# 16-1절 구 쌍에 "두 구를 모두 지나는 지하철 호선 수"를 붙인다.
line_gu = pd.crosstab(subway_lines['호선'], subway_lines['자치구']).reindex(columns=GU, fill_value=0).clip(upper=1)
direct_sub = line_gu.T.dot(line_gu)
od_gap['지하철 직결 호선 수'] = [direct_sub.loc[a, b] for a, b in od_gap.index]
no_direct = od_gap[(od_gap['직결 노선 수'] == 0) & (od_gap['지하철 직결 호선 수'] == 0)]
print(f"버스·지하철 모두 직결이 없는 구 쌍 {len(no_direct)}개, 출근 인원 상위 :")
print(no_direct.nlargest(8, '출근 하루인원').round(1).to_string())
print('버스 직결이 없는 출근 상위 구 쌍의 지하철 직결 호선 수 :')
print(od_gap[od_gap['직결 노선 수'] == 0].nlargest(8, '출근 하루인원')[['출근 하루인원', '지하철 직결 호선 수']]
      .round(1).to_string())

dx = stop_dong['경도'].to_numpy()[:, None] - subway['경도'].to_numpy()[None, :]
dy = stop_dong['위도'].to_numpy()[:, None] - subway['위도'].to_numpy()[None, :]
dist = np.hypot(dx * M_PER_LON, dy * M_PER_LAT)
stop_dong['역거리m'] = dist.min(axis=1)
stop_dong['가까운역'] = subway['역이름'].to_numpy()[dist.argmin(axis=1)]

dist_band = pd.cut(stop_dong['역거리m'], [0, 300, 600, 1000, np.inf], labels=['300m 이내', '300~600m', '600m~1km', '1km 넘음'])
by_band = stop_dong.groupby(dist_band, observed=True)['일평균유동량'].agg(정류장수='size', 중앙값='median', 평균='mean')
kw = stats.kruskal(*[g['일평균유동량'] for _, g in stop_dong.groupby(dist_band, observed=True)])
print(f"역까지 거리 구간별 정류장 일평균 유동량 (Kruskal-Wallis p = {kw.pvalue:.2e})")
print(by_band.round(0).to_string())

gu_sub = pd.DataFrame({
    '서울 안 역 수': subway[subway['자치구'].isin(GU)].groupby('자치구').size(),
    '역 500m 안 정류장 비율': stop_dong.groupby('자치구')['역거리m'].apply(lambda s: (s <= 500).mean()),
    '정류장-역 거리 중앙값m': stop_dong.groupby('자치구')['역거리m'].median(),
    '잔차(13-3)': gu_df['잔차'],
}).reindex(GU)
gu_sub['역 수 / km²'] = gu_sub['서울 안 역 수'] / gu_area
for col in ['역 500m 안 정류장 비율', '역 수 / km²']:
    rho, p = stats.spearmanr(gu_sub[col], gu_sub['잔차(13-3)'])
    print(f"{col} vs 잔차 : Spearman ρ = {rho:.2f}, p = {p:.4f}")
gu_sub.round(3).sort_values('잔차(13-3)')'''),
(M, '16-3md', r'''### 16-3. Q11 : 강동구 안에서 노선이 가장 부족한 동

- 14-1절 행정동 표와 16-2절 역 거리를 강동구 동별로 모은다.
- 노선 1개당 일평균 승차 = 동 정류장의 하루 평균 승차 ÷ 그 동을 지나는 노선 수. 높을수록 노선 하나가 많은 사람을 맡는다(공급 부족 후보).
- 비교 기준으로 서울 전체 동의 중앙값을 함께 출력한다.
- 역 좌표에 2021년 개통한 5호선 강일역이 없으므로 **강일동·상일동 쪽의 역 거리는 실제보다 멀게** 나온다.'''),
(C, '16-3', r'''def dong_supply(stops_sub):
    t = stops_sub.groupby('행정동').agg(정류장수=('버스정류장ARS번호', 'size'), 월승차=('승차', 'sum'),
                                       정류장당노선수=('노선수', 'mean'),
                                       역500m비율=('역거리m', lambda s: (s <= 500).mean()),
                                       역거리중앙값m=('역거리m', 'median'))
    t['지나는노선수'] = dong_tbl['지나는노선수']
    t['면적km2'] = dong_tbl['면적km2']
    t['정류장당 일평균승차'] = t['월승차'] / t['정류장수'] / N_DAYS
    t['노선 1개당 일평균승차'] = t['월승차'] / N_DAYS / t['지나는노선수']
    t['정류장/km²'] = t['정류장수'] / t['면적km2']
    return t


all_dong = dong_supply(stop_dong)
print('서울 전체 동 중앙값 :', all_dong[['정류장당노선수', '지나는노선수', '정류장당 일평균승차', '노선 1개당 일평균승차',
                                    '역500m비율']].median().round(2).to_dict())
gd_dong = dong_supply(stop_dong[stop_dong['자치구'] == '강동구'])
gd_dong.index = gd_dong.index.str.split().str[2]
gd_dong['서울 동 중 순위(노선 1개당 승차)'] = all_dong['노선 1개당 일평균승차'].rank(ascending=False).reindex(
    '서울특별시 강동구 ' + gd_dong.index).to_numpy()
gd_dong.drop(columns='월승차').round(2).sort_values('노선 1개당 일평균승차', ascending=False)'''),
(M, '16-4md', r'''### 16-4. Q12 : 노선이 많이 겹치는데 승객이 적은 구간, 노선이 하나뿐인데 붐비는 구간

- 구간 = 노선 경유 정보에서 연속한 두 정류장(방향 무관). 구간마다 지나는 노선 수를 센다.
- 구간 수요 = 양 끝 정류장 일평균 유동량(3절) 가운데 **작은 쪽**. 평균을 쓰면 환승 거점 한쪽만 붐벼도 구간 수요가 커 보이기 때문이다. 서울 번호대(ARS 01~25) 정류장끼리의 구간만 쓴다.
- 차고지 들어가고 나오는 구간은 노선이 겹치는 것이 당연하므로 재배치 후보에서 해석을 조심한다.
- 재배치 후보 : 노선 수 상위 10% 이면서 수요 하위 25%인 구간 / 증편·신설 후보 : 노선 1개 이면서 수요 상위 10%인 구간'''),
(C, '16-4', r'''nxt = rs_sorted.groupby('ROUTE_ID')['ARS'].shift(-1)
seg_all = pd.DataFrame({'a': rs_sorted['ARS'], 'b': nxt, '노선번호': rs_sorted['노선번호']}).dropna()
seg_all = seg_all[seg_all['a'] != seg_all['b']]
seg_all[['a', 'b']] = np.sort(seg_all[['a', 'b']].to_numpy(), axis=1)
seg_all = seg_all[seg_all['a'].str[:2].str.isdigit() & seg_all['b'].str[:2].str.isdigit()]
seg_all = seg_all[seg_all['a'].str[:2].astype(int).between(1, 25) & seg_all['b'].str[:2].astype(int).between(1, 25)]
segs = seg_all.groupby(['a', 'b'])['노선번호'].nunique().rename('노선수').reset_index()
flow_by_ars = stop_flow.set_index('버스정류장ARS번호')['일평균유동량']
name_by_ars = stop_flow.set_index('버스정류장ARS번호')['정류장명']
segs['구간수요'] = np.minimum(segs['a'].map(flow_by_ars), segs['b'].map(flow_by_ars))
segs = segs.dropna(subset=['구간수요'])
segs['구간'] = segs['a'].map(name_by_ars) + ' ↔ ' + segs['b'].map(name_by_ars)
segs['자치구'] = segs['a'].str[:2].astype(int).map(lambda i: GU[i - 1])

many_routes, low_demand, high_demand = segs['노선수'].quantile(0.9), segs['구간수요'].quantile(0.25), segs['구간수요'].quantile(0.9)
relocate = segs[(segs['노선수'] >= many_routes) & (segs['구간수요'] <= low_demand)]
expand = segs[(segs['노선수'] == 1) & (segs['구간수요'] >= high_demand)]
print(f"구간 {len(segs):,}개. 노선 수 상위 10% 기준 {many_routes:.0f}개 이상, 수요 하위 25% {low_demand:.0f}명 이하, "
      f"상위 10% {high_demand:.0f}명 이상")
print(f"재배치 후보 {len(relocate)}개, 증편·신설 후보 {len(expand)}개")
print('재배치 후보 구별 개수 :', relocate['자치구'].value_counts().head(5).to_dict())
print('증편·신설 후보 구별 개수 :', expand['자치구'].value_counts().head(5).to_dict())
print('재배치 후보 (노선 많은 순) :')
print(relocate.nlargest(8, '노선수')[['자치구', '구간', '노선수', '구간수요']].round(0).to_string(index=False))
print('증편·신설 후보 (수요 많은 순) :')
expand.nlargest(10, '구간수요')[['자치구', '구간', '노선수', '구간수요']].round(0)'''),
(M, '16-5md', r'''### 16-5. Q13 : 심야 이동은 많은데 심야(N) 버스가 지나지 않는 구·동

- N으로 시작하는 노선의 경유 정보로 지나는 구·동을 표시한다.
- 구 단위 공백 지수 = 0~4시 생활이동 도착(하루 평균) ÷ (그 구를 지나는 N 노선 수 + 1)
- 동 단위 : 0~4시 버스 하차(일반 노선의 막차 포함, 9절 시간대별 데이터)가 있는데 N 노선이 지나지 않는 동을 찾는다.
- 지도 : 파랑 = N 노선이 지나는 동, 주황 = N 노선이 지나지 않으면서 0~4시 하차가 상위 25%인 동, 회색 = 나머지. 선은 N 노선이다. `outputs/01_심야노선_지도.html`로 저장한다.'''),
(C, '16-5', r'''night = route_stops[route_stops['노선번호'].str.startswith('N')]
print(f"심야(N) 노선 {night['노선번호'].nunique()}개 : {', '.join(sorted(night['노선번호'].unique()))}")
night_gu = night[night['구_경유'].isin(GU)].groupby('구_경유')['노선번호'].nunique().reindex(GU, fill_value=0)
night_dongs = set(night['행정동']) - {'서울 외'}

late_hours = [0, 1, 2, 3, 4]
night_gap = pd.DataFrame({
    '0~4시 도착(하루)': arr_h[late_hours].sum(axis=1) / N_DAYS,
    '0~4시 버스 승차(하루)': bus_on_h[late_hours].sum(axis=1) / N_DAYS,
    'N 노선 수': night_gu,
})
night_gap['공백 지수'] = night_gap['0~4시 도착(하루)'] / (night_gap['N 노선 수'] + 1)
print(f"N 노선이 지나는 동 : {len(night_dongs)} / {len(dong_tbl)}개 ({len(night_dongs) / len(dong_tbl):.0%})")

stop_late = pd.Series(hourly_raw[[off_cols[h] for h in late_hours]].sum(axis=1).to_numpy(),
                      index=hourly_raw['버스정류장ARS번호']).groupby(level=0).sum() / N_DAYS
dong_tbl['0~4시 하차(하루)'] = stop_dong.assign(심야하차=stop_dong['버스정류장ARS번호'].map(stop_late).fillna(0)
                                           ).groupby('행정동')['심야하차'].sum().reindex(dong_tbl.index).fillna(0)
dong_tbl['N 노선 지남'] = dong_tbl.index.isin(night_dongs)
late_cut = dong_tbl.loc[~dong_tbl['N 노선 지남'] & (dong_tbl['0~4시 하차(하루)'] > 0), '0~4시 하차(하루)'].quantile(0.75)
no_night = dong_tbl[~dong_tbl['N 노선 지남']].nlargest(10, '0~4시 하차(하루)')
print('N 노선이 지나지 않는데 0~4시 하차가 많은 동 :')
print(no_night[['자치구', '동', '0~4시 하차(하루)', '지나는노선수', '정류장수']].round(1).to_string(index=False))

for feat in seoul_geo['features']:
    row = dong_tbl.loc[feat['properties']['adm_nm']]
    feat['properties'].update({'N지남': bool(row['N 노선 지남']), '심야하차': round(float(row['0~4시 하차(하루)']), 1),
                               'N표시': '지남' if row['N 노선 지남'] else '안 지남'})
fmap_night = folium.Map(location=[37.5502, 126.982], zoom_start=11, tiles='OpenStreetMap')
folium.GeoJson(
    seoul_geo, name='행정동',
    style_function=lambda f: {'fillColor': '#6baed6' if f['properties']['N지남']
                              else ('#fd8d3c' if f['properties']['심야하차'] >= late_cut else '#dddddd'),
                              'fillOpacity': 0.55, 'color': '#888888', 'weight': 0.3},
    tooltip=folium.GeoJsonTooltip(fields=['adm_nm', 'N표시', '심야하차'],
                                  aliases=['행정동', 'N 노선', '0~4시 하차(하루)']),
).add_to(fmap_night)
night_layer = folium.FeatureGroup(name='심야(N) 노선', show=True)
for (rid, rno), g in night.sort_values('STTN_SN').groupby(['ROUTE_ID', '노선번호']):
    folium.PolyLine(g[['CRDNT_Y', 'CRDNT_X']].to_numpy().tolist(), color='#08306b', weight=2, opacity=0.8,
                    tooltip=rno).add_to(night_layer)
night_layer.add_to(fmap_night)
folium.LayerControl(collapsed=False).add_to(fmap_night)
fmap_night.save(OUT / '01_심야노선_지도.html')
print('지도 저장 :', OUT / '01_심야노선_지도.html')  # 노트북 출력에는 넣지 않는다. 브라우저로 연다.
night_gap.round(1).sort_values('공백 지수', ascending=False)'''),
(M, '17', r'''## 17. 타겟층 질문 (Q18, Q20, Q22)'''),
(M, '17-1md', r'''### 17-1. Q18 : 65세 이상의 구 안 이동

- 서울 각 구에서 **출발한** 65세 이상 이동 가운데 같은 구 안으로 가는 비율과 그 평균 이동 시간(인원 가중)을 본다.
- 정류장 밀도(정류장 수 ÷ 구 면적)와 Spearman으로 비교한다. 구 안 이동이 많고 오래 걸리는데 정류장이 성긴 구가 근거리(마을·순환형) 노선의 타겟이 된다.
- 13-4절 H4는 "정류장 승차" 기준이라 기각하지 못했다. 여기서는 이동 패턴 기준으로 본다.'''),
(C, '17-1', r'''def same_gu_profile(ages):
    d = mv_all[mv_all['연령대'].isin(ages) & (mv_all['출발'] > 0)]
    inside = d['출발'] == d['도착']
    by = lambda x: x.groupby('출발')
    return pd.DataFrame({
        '구 안 이동 비율': by(d[inside])['인원'].sum() / by(d)['인원'].sum(),
        '구 안 평균시간(분)': by(d[inside])['시간합'].sum() / by(d[inside])['인원'].sum(),
        '전체 평균시간(분)': by(d)['시간합'].sum() / by(d)['인원'].sum(),
    }).rename(index=GU_CODE).reindex(GU)


elder = same_gu_profile(['65세 이상'])
working = same_gu_profile(['20~34세', '35~64세'])
elder['20~64세 구 안 비율'] = working['구 안 이동 비율']
elder['정류장/km²'] = gu_df['정류장수'] / gu_area
elder['고령비율'] = people['고령비율']
print(f"서울 구 안 이동 비율 중앙값 : 65세 이상 {elder['구 안 이동 비율'].median():.3f}, 20~64세 {working['구 안 이동 비율'].median():.3f}")
for col in ['구 안 이동 비율', '구 안 평균시간(분)']:
    rho, p = stats.spearmanr(elder[col], elder['정류장/km²'])
    print(f"65세 이상 {col} vs 정류장 밀도 : Spearman ρ = {rho:.2f}, p = {p:.4f}")
elder['타겟 점수'] = (elder['구 안 이동 비율'].rank() + elder['구 안 평균시간(분)'].rank() + (-elder['정류장/km²']).rank())
elder.round(3).sort_values('타겟 점수', ascending=False)'''),
(M, '17-2md', r'''### 17-2. Q20 : 통근 이동과 생활·여가 이동의 비중

- 이동유형(출발지 유형 + 도착지 유형, H 집 · W 직장·학교 · E 기타)을 넷으로 묶는다 : 통근(HW, WH), 생활·여가(HE, EH, EE), 업무 중(WE, EW, WW), 집↔집(HH)
- 서울 각 구에 도착한 이동 기준이다. 통근 비중이 높은 구는 평일형이라 버스 주말/평일 비율(10-6절)이 낮을 것으로 예상하고 Spearman으로 확인한다.'''),
(C, '17-2', r'''TRIP_KIND = {'HW': '통근', 'WH': '통근', 'HE': '생활·여가', 'EH': '생활·여가', 'EE': '생활·여가',
             'WE': '업무 중', 'EW': '업무 중', 'WW': '업무 중', 'HH': '집↔집'}
purpose = (mv_type[mv_type['도착'] > 0]
           .assign(목적=lambda d: d['이동유형'].map(TRIP_KIND), 도착구=lambda d: d['도착'].map(GU_CODE))
           .pivot_table(index='도착구', columns='목적', values='인원', aggfunc='sum').reindex(GU))
purpose = purpose.div(purpose.sum(axis=1), axis=0)[['통근', '생활·여가', '업무 중', '집↔집']]
purpose['버스 주말/평일'] = gu_tbl['주말/평일']
for col in ['통근', '생활·여가']:
    rho, p = stats.spearmanr(purpose[col], purpose['버스 주말/평일'])
    print(f"{col} 비중 vs 버스 주말/평일 : Spearman ρ = {rho:.2f}, p = {p:.4f}")
print('서울 전체 :', (mv_type[mv_type['도착'] > 0].groupby(mv_type['이동유형'].map(TRIP_KIND))['인원'].sum()
                      / mv_type.loc[mv_type['도착'] > 0, '인원'].sum()).round(3).to_dict())
purpose.round(3).sort_values('통근', ascending=False)'''),
(M, '17-3md', r'''### 17-3. Q22 : 동 단위 상권과 저녁 하차

- 상권 종사자 = 업종 데이터(동 단위)의 커피전문점 + 기타주점업 + 한식 일반 음식점업 + 한식 육류요리 전문점 종사자
- 저녁 하차 비중 = 그 동 정류장의 18~22시 하차 ÷ 하루 전체 하차(9절 시간대별 데이터)
- 정류장 3개 이상이고 업종 이름이 맞는 동만 쓴다.
- 상권 종사자 수와 동의 월 승차량·하차량·저녁 하차량, 상권 밀도(÷ 면적)와 저녁 하차 비중의 상관을 Spearman(순위)과 Pearson(로그 변환 뒤)으로 본다. 업무지구는 저녁에 하차보다 승차가 많으므로 해석에 주의한다.'''),
(C, '17-3', r'''COMMERCE = ['커피전문점_종사자수', '기타주점업_종사자수', '한식 일반 음식점업_종사자수', '한식 육류요리 전문점_종사자수']
dong_tbl['상권종사자'] = dong_key.map(biz_key[COMMERCE].sum(axis=1))
eve_hours = [18, 19, 20, 21, 22]
stop_off = pd.DataFrame({'저녁하차': hourly_raw[[off_cols[h] for h in eve_hours]].sum(axis=1).to_numpy(),
                         '전체하차': hourly_raw[off_cols].sum(axis=1).to_numpy()},
                        index=hourly_raw['버스정류장ARS번호']).groupby(level=0).sum()
dong_off = stop_dong.join(stop_off, on='버스정류장ARS번호').groupby('행정동')[['저녁하차', '전체하차']].sum()
dong_tbl['저녁 하차 비중'] = (dong_off['저녁하차'] / dong_off['전체하차']).reindex(dong_tbl.index)
dong_tbl['저녁 하차(하루)'] = (dong_off['저녁하차'] / N_DAYS).reindex(dong_tbl.index)

com = dong_tbl[(dong_tbl['정류장수'] >= 3) & dong_tbl['상권종사자'].notna()].copy()
com['상권 밀도(명/km²)'] = com['상권종사자'] / com['면적km2']
q22 = {}
for x, y in [('상권종사자', '월승차'), ('상권종사자', '월하차'), ('상권종사자', '저녁 하차(하루)'),
             ('상권 밀도(명/km²)', '저녁 하차 비중')]:
    rho, p = stats.spearmanr(com[x], com[y])
    r, pr = stats.pearsonr(np.log1p(com[x]), np.log1p(com[y]) if y != '저녁 하차 비중' else com[y])
    q22[f'{x} vs {y}'] = {'동 수': len(com), 'Spearman ρ': rho, 'p': p, 'Pearson r(로그)': r, 'p(r)': pr}
print(pd.DataFrame(q22).T.round(4).to_string())
com.nlargest(10, '상권종사자')[['자치구', '동', '상권종사자', '월승차', '월하차', '저녁 하차(하루)', '저녁 하차 비중']].round(3)'''),
(M, '18', r'''## 18. 흐름 정리 : Q1·Q16 → Q10 → Q9 → Q11 → Q13

- 13절 잔차로 고른 후보 구(유동인구에 비해 버스 승차가 적은 강동·광진·성동, 많은 관악·성북·서대문)를 14~17절 결과와 한 표로 모은다.
- 읽는 순서 : 기본 표(Q1 동 단위, Q16 연령×시간대) → Q10 지하철 접근성으로 "지하철 대체"와 "버스 공급 부족"을 가른다 → Q9 그 구로 가는 출근 수요에 직결 노선이 있는지 → Q11 강동구 안에서 어느 동인지 → Q13 심야 공백이 겹치는지'''),
(C, '18', r'''cand = ['강동구', '광진구', '성동구', '관악구', '성북구', '서대문구']
top_gap = od_gap[od_gap['중심거리km'] >= 5].nlargest(30, '공백 지수')
flow_tbl = pd.DataFrame({
    '잔차(13-3)': gu_df['잔차'],
    '노선 수': gu_df['노선수_ARS'],
    '역 500m 안 정류장 비율(Q10)': gu_sub['역 500m 안 정류장 비율'],
    '출근 공백 상위 30쌍 중 도착지(Q9)': top_gap.index.get_level_values(1).value_counts(),
    '출근 공백 상위 30쌍 중 출발지(Q9)': top_gap.index.get_level_values(0).value_counts(),
    '심야 공백 지수 순위(Q13)': night_gap['공백 지수'].rank(ascending=False),
    '연령×시간 군집(Q16)': age_cluster,
    '20~34세 저녁·심야 %(Q16)': profile['20~34세 저녁·심야'] * 100,
    '65세 이상 낮 %(Q16)': profile['65세 이상 낮'] * 100,
}).reindex(GU)
flow_tbl[['출근 공백 상위 30쌍 중 도착지(Q9)', '출근 공백 상위 30쌍 중 출발지(Q9)']] = flow_tbl[
    ['출근 공백 상위 30쌍 중 도착지(Q9)', '출근 공백 상위 30쌍 중 출발지(Q9)']].fillna(0)
print('서울 25개 구 중앙값 :', flow_tbl.drop(columns='연령×시간 군집(Q16)').median().round(3).to_dict())
flow_tbl.loc[cand].round(3)'''),
(M, '19', r'''## 19. 행정동별 시간대 승하차 지도

- 생활이동은 구 단위까지만 있어 동 단위로 나눌 수 없다. 버스 승하차(9절 시간대별 데이터)는 정류장 좌표로 행정동에 배정할 수 있으므로 **동 단위**로 그린다.
- 값 : 동 안 정류장들의 시간대별 일평균 승차·하차·승하차 합계(명/시간). 화면 아래 버튼으로 승차/하차/합계를 바꾸고, 슬라이드 바로 0~23시를 넘긴다.
- 색 기준 : 항목마다 모든 동·시간대 값의 분위수로 7단계 구간을 정하고 모든 시간대에 똑같이 쓴다. 0인 동은 옅은 회색이다. 동에 마우스를 올리면 그 시간의 승차·하차·합계가 함께 보인다.
- `outputs/01_행정동_시간대별_승하차지도.html`로 저장한다.'''),
(C, '19', r'''stop_on_h = pd.DataFrame({h: hourly_raw[on_cols[h]].to_numpy() for h in HOURS},
                         index=hourly_raw['버스정류장ARS번호']).groupby(level=0).sum() / N_DAYS
stop_off_h = pd.DataFrame({h: hourly_raw[off_cols[h]].to_numpy() for h in HOURS},
                          index=hourly_raw['버스정류장ARS번호']).groupby(level=0).sum() / N_DAYS
ars_dong = stop_dong.set_index('버스정류장ARS번호')['행정동']
dong_on_h = stop_on_h.groupby(stop_on_h.index.map(ars_dong)).sum().reindex(dong_tbl.index, fill_value=0)
dong_off_h = stop_off_h.groupby(stop_off_h.index.map(ars_dong)).sum().reindex(dong_tbl.index, fill_value=0)
dong_tot_h = dong_on_h + dong_off_h
print(f"동 {len(dong_tot_h)}개, 시간대 합계가 가장 큰 동·시간 : "
      f"{dong_tot_h.stack().idxmax()} {dong_tot_h.stack().max():,.0f}명/시간")

DONG_COLORS = ['#ffffcc', '#ffeda0', '#fed976', '#feb24c', '#fd8d3c', '#e31a1c', '#800026']


def nice_bins(df):
    """0보다 큰 값의 분위수(25·50·75·90·97·99.5%)로 7단계 구간 시작값을 만든다(유효숫자 2자리)."""
    v = df.to_numpy().ravel()
    q = np.percentile(v[v > 0], [25, 50, 75, 90, 97, 99.5])
    q = [int(float(f'{x:.2g}')) for x in q]
    return sorted(set([1] + [x for x in q if x > 1]))


DONG_MEASURES = {'tot': ('승하차 합계', dong_tot_h), 'on': ('승차', dong_on_h), 'off': ('하차', dong_off_h)}
dong_bins = {k: nice_bins(df) for k, (_, df) in DONG_MEASURES.items()}
print('색 구간 시작값(명/시간) :', dong_bins)

for feat in seoul_geo['features']:
    nm = feat['properties']['adm_nm']
    feat['properties'].update({'name': nm.split(' ', 1)[1],
                               **{k: [int(round(x)) for x in df.loc[nm]] for k, (_, df) in DONG_MEASURES.items()}})

fmap_dong = folium.Map(location=[37.5502, 126.982], zoom_start=11, tiles='OpenStreetMap')
dong_layer = folium.GeoJson(seoul_geo, name='행정동 시간대별 승하차',
                            style_function=lambda f: {'fillOpacity': 0, 'opacity': 0, 'weight': 0.3}).add_to(fmap_dong)
fmap_dong.get_root().html.add_child(folium.Element(
    '<div id="dongLegend" style="position:fixed; top:12px; right:12px; z-index:9999; background:white; padding:8px 12px;'
    'border:1px solid #999; border-radius:4px; font-size:12px;"></div>'
    '<div style="position:fixed; bottom:24px; left:50%; transform:translateX(-50%); z-index:9999; background:white;'
    'padding:8px 14px; border:1px solid #999; border-radius:6px; font-size:13px; width:min(620px, 88vw);">'
    '<div style="margin-bottom:6px;"><b>항목</b> '
    '<label><input type="radio" name="measure" value="tot" checked> 승하차 합계</label> '
    '<label><input type="radio" name="measure" value="on"> 승차</label> '
    '<label><input type="radio" name="measure" value="off"> 하차</label></div>'
    '<div style="display:flex; align-items:center; gap:10px;">'
    '<button id="dongPlay" style="width:34px;">▶</button><b id="dongHour" style="width:42px;"></b>'
    '<input id="dongSlider" type="range" min="0" max="23" step="1" style="flex:1;"></div></div>'))

dong_js = """
document.addEventListener('DOMContentLoaded', function () {
  var layer = __LAYER__, bins = __BINS__, labels = __LABELS__, colors = __COLORS__;
  var hour = 8, measure = 'tot', timer = null;
  var slider = document.getElementById('dongSlider'), hourLabel = document.getElementById('dongHour'),
      play = document.getElementById('dongPlay'), legend = document.getElementById('dongLegend');
  function pad(h) { return (h < 10 ? '0' : '') + h + '시'; }
  function colorOf(v) { var b = bins[measure]; if (v < b[0]) return null;
    for (var i = b.length - 1; i >= 0; i--) if (v >= b[i]) return colors[i]; }
  function renderLegend() {
    var b = bins[measure], html = '<b>행정동 ' + labels[measure] + '</b><br>2022년 4월 일평균, 명/시간<br>';
    for (var i = 0; i < b.length; i++) {
      html += '<div><span style="display:inline-block; width:14px; height:10px; margin-right:6px; background:' + colors[i] + ';"></span>'
           + (i == b.length - 1 ? b[i].toLocaleString() + '명 이상' : b[i].toLocaleString() + ' ~ ' + (b[i + 1] - 1).toLocaleString() + '명')
           + '</div>';
    }
    legend.innerHTML = html;
  }
  function render() {
    hourLabel.textContent = pad(hour); slider.value = hour;
    layer.eachLayer(function (l) {
      var c = colorOf(l.feature.properties[measure][hour]);
      l.setStyle(c ? {fillColor: c, fillOpacity: 0.75, color: '#666', weight: 0.3, opacity: 0.6}
                   : {fillColor: '#cccccc', fillOpacity: 0.15, color: '#999', weight: 0.2, opacity: 0.4});
    });
  }
  layer.eachLayer(function (l) {
    l.bindTooltip(function () {
      var p = l.feature.properties;
      return '<b>' + p.name + '</b><br>' + pad(hour) + ' 승차 ' + p.on[hour].toLocaleString() + '명 · 하차 '
             + p.off[hour].toLocaleString() + '명 · 합계 ' + p.tot[hour].toLocaleString() + '명';
    }, {sticky: true});
  });
  document.querySelectorAll('input[name=measure]').forEach(function (r) {
    r.addEventListener('change', function () { measure = this.value; renderLegend(); render(); });
  });
  slider.addEventListener('input', function () { hour = +slider.value; render(); });
  play.addEventListener('click', function () {
    if (timer) { clearInterval(timer); timer = null; play.textContent = '▶'; return; }
    play.textContent = '❚❚';
    timer = setInterval(function () { hour = (hour + 1) % 24; render(); }, 1000);
  });
  renderLegend(); render();
});
"""
dong_js = (dong_js.replace('__LAYER__', dong_layer.get_name()).replace('__BINS__', json.dumps(dong_bins))
                  .replace('__LABELS__', json.dumps({k: v[0] for k, v in DONG_MEASURES.items()}, ensure_ascii=False))
                  .replace('__COLORS__', json.dumps(DONG_COLORS)))
fmap_dong.get_root().script.add_child(folium.Element(dong_js))
fmap_dong.save(OUT / '01_행정동_시간대별_승하차지도.html')
print('지도 저장 :', OUT / '01_행정동_시간대별_승하차지도.html')  # 노트북 출력에는 넣지 않는다. 브라우저로 연다.
peak = pd.DataFrame({'승차 정점': dong_on_h.sum().idxmax(), '하차 정점': dong_off_h.sum().idxmax(),
                     '합계 정점': dong_tot_h.sum().idxmax()}, index=['시'])
peak'''),
(M, '20', r'''## 20. 14~19절 정리 (2026-10-26)

- **Q1 동 단위** : 행정동 424개 모두 정류장이 있다. 동별 월 승차는 지나는 노선 수(Spearman ρ = 0.75), 정류장 수(0.57), 업종 종사자(0.55)와 관련이 크다. 업종 데이터와 이름이 맞는 동 423개(둔촌1동만 업종 데이터에 없다).
- **Q16 연령×시간대** : 네 군집으로 나뉜다. ① 업무지구형(종로·중구·금천·영등포·서초·강남 : 35~64세 출근이 많음), ② 외곽 주거형(중랑·강북·도봉·노원·은평·양천·강동 : 65세 이상 낮이 많음), ③ 청년 낮 활동형(용산·성동·서대문·마포 : 20~34세 낮·퇴근), ④ 청년 저녁형(광진·동대문·성북·강서·구로·동작·관악·송파 : 20~34세 저녁). 20~34세 저녁·심야 비중은 관악구가 10.8%로 가장 높다.
- **Q2** : 종로·중구를 빼도 노선 수 상관(r = 0.76)과 H3(Welch p = 0.006)는 유지된다. 유동인구 상관은 한 구를 빼면 p가 0.059까지 올라 덜 튼튼하고, 수도권 유입·거주인구 상관은 유지되지 않는다.
- **Q3** : 버스 몫은 출근 시간(중앙값 28.9%)이 낮(18.8%)보다 크다(Wilcoxon p < 0.001). 출근 버스 몫이 가장 낮은 구는 중구(15.2%)·강남·강동(16.7%)·성동·송파·광진, 가장 높은 구는 관악(63.5%)·강북·은평·성북이다.
- **Q4** : 출근 시간 평균 이동 시간은 낮보다 짧고(지연 지수 중앙값 0.93), 퇴근 시간은 길다(1.09). 생활이동 이동 시간은 교통수단 구성의 영향을 받아 도로 혼잡의 직접 지표가 아니다. 퇴근 지연이 큰 도착 구는 양천·서대문·동작·강동·은평, 작은 구는 성동·강남·영등포·용산·중구다.
- **Q5** : 업무지구 지수와 버스 아침/저녁 승차 비는 반대로 움직인다(ρ = -0.71). 업무지구형은 중구·종로·강남·금천이다.
- **Q7** : km당 일평균 승차 중앙값은 마을 438명 > 간선 300명 > 지선 258명 > 광역 44명 > 심야 17명(Kruskal-Wallis p < 0.001). 굴곡도와 정류장당 승차는 관계가 없다. 가장 긴 노선은 간선 773(왕복 72.6km), 광역 9408(80.3km), 심야 N61(84.7km)이다.
- **Q8** : 도로 면적 데이터를 받은 뒤(승인 후) 진행한다.
- **Q9** : 버스 직결 노선이 없는 출근 수요 1위는 강동 → 영등포(하루 2,550명)지만 지하철 2개 호선이 두 구를 잇는다. 버스·지하철 모두 직결이 없는 쌍은 강동 → 용산(1,347명), 노원 → 강동(1,323명), 도봉 → 송파, 강북 → 송파 순이다.
- **Q10** : 역 500m 안 정류장 비율이 높은 구일수록 잔차가 낮은 경향이 있지만 유의하지 않다(ρ = -0.36, p = 0.08). 성동(72%)은 지하철 대체로 설명될 여지가 크고, 강동(46%)은 서울 중앙값(50%)보다 낮다. 다만 2019년 역 좌표라 강일역이 빠져 강동은 실제보다 낮게 나온다.
- **Q11** : 강동구에서 노선 1개당 일평균 승차가 가장 큰 동은 천호2동(1,319명, 서울 424개 동 중 4위)이고, 천호1동·상일동·강일동·암사3동·길동이 서울 69~84위로 뒤를 잇는다.
- **Q12** : 단순 2×2 분류로는 차고지 진입 구간(재배치 후보)과 도심의 노선별 정류장 순서 차이(증편 후보)가 주로 걸린다. 도로 축 단위로 구간을 묶는 방법이 필요하다.
- **Q13** : N 노선 9개가 서울 행정동의 58%를 지난다. 심야 공백 지수 1위는 강동(0~4시 도착 하루 35,075명, N 노선 1개), 2위는 송파다. N 노선이 지나지 않는데 0~4시 하차가 많은 동은 연희동·종암동·압구정동·상암동이다.
- **Q18** : 65세 이상은 구 안 이동 비율(중앙값 45%)이 20~64세(39%)보다 높다. 정류장 밀도와의 상관은 유의하지 않다. 타겟 점수 상위는 강서·강동·노원·송파·은평이다.
- **Q20** : 통근 비중과 버스 주말/평일 비율은 관계가 없다(ρ = -0.16, p = 0.45).
- **Q22** : 상권 종사자가 많은 동일수록 승차(ρ = 0.58)·하차(0.59)·저녁 하차(0.49)가 많다. 상권 밀도와 저녁 하차 비중은 음의 관계(ρ = -0.32)다. 상권이 밀집한 업무지구는 저녁에 하차보다 승차가 많기 때문이다.
- **19절 지도** : 승차·하차·합계 모두 8시가 정점이고, 동·시간 최댓값은 여의동 18시(시간당 9,871명)다.'''),
]

INSERT_AFTER = {'35fd4f94': S10, '64ce0e4e': S14}
HEAVY = {'10-3a': ('agg_parts, type_parts', ['mv_all', 'mv_type', 'n_rows', 't_min', 't_max', 'seen'])}
