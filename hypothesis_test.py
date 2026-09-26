"""가설검정 2개 + 인사이트 보강용 수치 확인 (읽기 전용)
- subway_raw.csv (노트북에서 노선명 보정 후 저장한 파일)를 사용
- 비교 방법 : 대상 역들이 전체 승하차에서 차지하는 '하루 비중'을 요일별 평소 비중으로 나눈 지수(1이면 평소와 같음)
  -> 전체 이용량 변화, 요일 효과를 함께 제거한 뒤 기간 안/밖을 비교
"""
import pandas as pd
from scipy import stats

pd.set_option('display.width', 200)
pd.set_option('display.max_rows', 200)

raw = pd.read_csv('./subway_raw.csv', parse_dates=['사용일자'])
week_order = ['월', '화', '수', '목', '금', '토', '일']

# 보정 여부 확인 : 8호선 잠실이 있으면 보정 후 파일
print('8호선 잠실 행 수 :', ((raw['노선명'] == '8호선') & (raw['역명'] == '잠실')).sum())

# ---------------- 인사이트 보강용 수치 ----------------
monthly = raw.groupby('연월').agg(월합계=('승하자총승객수', 'sum'), 일수=('사용일자', 'nunique'))
monthly['일평균'] = monthly['월합계'] / monthly['일수']
print('\n[2] 월별\n', monthly.round(0).to_string())

daily = raw.groupby(['사용일자', '요일'], as_index=False)['승하자총승객수'].sum()
wk = daily.groupby('요일')['승하자총승객수'].agg(['sum', 'mean', 'count']).reindex(week_order)
print('\n[3] 요일별\n', wk.round(0).to_string())
print('\n[4] 하위 10일\n', daily.sort_values('승하자총승객수').head(10).to_string())

# ---------------- 가설검정 공통 ----------------
# 역명별 하루 승하차 합 (환승역은 노선 합산 = 역 전체 유동인구)
st_day = raw.groupby(['사용일자', '요일', '역명'], as_index=False)['승하자총승객수'].sum()
total_day = st_day.groupby('사용일자')['승하자총승객수'].sum()


def find(keyword):
    return sorted(n for n in st_day['역명'].unique() if keyword in n)


def share_index(stations, in_period, base_period):
    """대상 역 하루 비중 / 기준기간 같은 요일 평균 비중"""
    grp = st_day[st_day['역명'].isin(stations)].groupby('사용일자')['승하자총승객수'].sum()
    df = pd.DataFrame({'대상': grp, '전체': total_day})
    df['요일'] = df.index.dayofweek.map(dict(enumerate(week_order)))
    df['비중'] = df['대상'] / df['전체'] * 100
    df['구분'] = None
    df.loc[base_period(df.index), '구분'] = '평소'
    df.loc[in_period(df.index), '구분'] = '기간'
    df = df.dropna(subset=['구분'])
    base_share = df[df['구분'] == '평소'].groupby('요일')['비중'].mean()
    df['지수'] = df['비중'] / df['요일'].map(base_share)
    return df


def test(df, title):
    a = df.loc[df['구분'] == '기간', '지수']
    b = df.loc[df['구분'] == '평소', '지수']
    t = stats.ttest_ind(a, b, equal_var=False, alternative='greater')
    u = stats.mannwhitneyu(a, b, alternative='greater')
    print(f'\n--- {title} ---')
    print(f'기간 {len(a)}일 지수 평균 {a.mean():.3f} / 평소 {len(b)}일 지수 평균 {b.mean():.3f} (sd {b.std():.3f})')
    print(f'Welch t={t.statistic:.2f}, p={t.pvalue:.2e} / Mann-Whitney U={u.statistic:.0f}, p={u.pvalue:.2e}')


def station_ratio(stations, in_period, base_period):
    """역별 : 기간 하루 평균 / 기준기간 같은 요일 평균 (요일 구성 맞춤), 그리고 전체 역 같은 값"""
    d = st_day.copy()
    d['구분'] = None
    d.loc[base_period(d['사용일자']), '구분'] = '평소'
    d.loc[in_period(d['사용일자']), '구분'] = '기간'
    d = d.dropna(subset=['구분'])
    base = d[d['구분'] == '평소'].groupby(['역명', '요일'])['승하자총승객수'].mean()
    per = d[d['구분'] == '기간'].copy()
    per['기대'] = [base.get((s, w)) for s, w in zip(per['역명'], per['요일'])]
    r = per.groupby('역명')[['승하자총승객수', '기대']].sum()
    r['비율'] = r['승하자총승객수'] / r['기대']
    target = r.loc[r.index.isin(stations), '비율']
    others = r.loc[~r.index.isin(stations), '비율'].dropna()
    print('대상 역별 비율(기간/평소 같은요일):', target.round(3).to_dict())
    print(f'전체 {len(others)}개 다른 역 비율 : 중앙값 {others.median():.3f}, 평균 {others.mean():.3f}')
    print('대상 역의 전체 역 중 백분위:', {s: round((others < v).mean() * 100, 1) for s, v in target.items()})
    return r


# ---------------- 가설 1 : 버스터미널 역 x 설 연휴 ----------------
print('\n==== 가설1 ====')
print('역명 후보 :', find('터미널'), find('강변'), find('상봉'))
terminal = ['고속터미널', '남부터미널', '강변']   # 강변 = 동서울터미널 (상봉터미널은 2015년 폐업)
print('사용 역 :', terminal)

seol = lambda idx: (idx >= '2019-02-02') & (idx <= '2019-02-06')        # 설 연휴(주말 포함)
seol_base = lambda idx: ((idx >= '2019-01-12') & (idx <= '2019-01-31')) | ((idx >= '2019-02-09') & (idx <= '2019-02-28'))

# 연휴 앞뒤(2/1, 2/7, 2/8)도 보이도록 표시용은 기간 밖도 포함
show = lambda idx: (idx >= '2019-01-26') & (idx <= '2019-02-12')
h1_show = share_index(terminal, show, seol_base)
print(h1_show[['요일', '대상', '비중', '지수']].round(3).to_string())

h1 = share_index(terminal, seol, seol_base)
test(h1, '가설1(상대) : 설 연휴 vs 평소(1/12~1/31, 2/9~2/28)')
r = station_ratio(terminal, seol, seol_base)

# 절대 승객수 : 연휴 하루 승하차 vs 평소 같은 요일 평균 (역별 합산)
grp = st_day[st_day['역명'].isin(terminal)].groupby(['사용일자', '요일'])['승하자총승객수'].sum().reset_index()
base = grp[seol_base(grp['사용일자'])].groupby('요일')['승하자총승객수'].mean()
hol = grp[seol(grp['사용일자'])].copy()
hol['평소같은요일'] = hol['요일'].map(base)
hol['비율'] = hol['승하자총승객수'] / hol['평소같은요일']
print('\n[절대] 터미널 3역 합산\n', hol.round(3).to_string())
t_abs = stats.ttest_1samp(hol['비율'], 1, alternative='greater')
print(f'[절대] 연휴 비율 평균 {hol["비율"].mean():.3f}, one-sample t={t_abs.statistic:.2f}, p={t_abs.pvalue:.3f}')

# ---------------- 가설 2 : 벚꽃 명소 역 x 축제 기간 ----------------
print('\n==== 가설2 ====')
print('역명 후보 :', find('여의'), find('국회'), find('잠실'), find('석촌'), find('송파나루'))
spots = {
    '여의도(윤중로)': (['여의나루', '국회의사당'], ('2019-04-05', '2019-04-11')),
    '석촌호수': (['잠실', '석촌', '송파나루'], ('2019-04-05', '2019-04-12')),
}
spring_base = lambda idx: ((idx >= '2019-03-16') & (idx <= '2019-03-31')) | ((idx >= '2019-04-20') & (idx <= '2019-05-05'))

all_spots = []
for name, (sts, (s, e)) in spots.items():
    sts = [x for x in sts if x in st_day['역명'].unique()]
    all_spots += sts
    fest = lambda idx, s=s, e=e: (idx >= s) & (idx <= e)
    df = share_index(sts, fest, spring_base)
    print(f'\n[{name}] 역 : {sts}, 기간 {s}~{e}')
    print(df[df['구분'] == '기간'][['요일', '비중', '지수']].round(3).to_string())
    test(df, f'가설2 {name} : 축제 vs 평소(3/16~3/31, 4/20~5/5)')
    station_ratio(sts, fest, spring_base)

fest_all = lambda idx: (idx >= '2019-04-05') & (idx <= '2019-04-12')
df = share_index(all_spots, fest_all, spring_base)
test(df, '가설2 전체 명소 역 합산 : 4/5~4/12')
