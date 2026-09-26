"""노트북 가설검정 셀에 넣을 코드 검증용 (셀 코드와 동일, raw만 csv에서 읽음)"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False
week_order = ['월', '화', '수', '목', '금', '토', '일']
raw = pd.read_csv('./subway_raw.csv', parse_dates=['사용일자'])

# ===== 셀 1 : 공통 =====
# 가설검정 공통 : 통계 검정 라이브러리와 비교 지표 함수
from scipy import stats

# 역명 기준 하루 승하차 합계 (환승역은 여러 노선을 합쳐 역 전체 유동인구로 봄)
st_day = raw.groupby(['사용일자', '요일', '역명'], as_index=False)['승하자총승객수'].sum()
total_day = st_day.groupby('사용일자')['승하자총승객수'].sum()


def share_index(stations, period, base):
    """대상 역들이 하루 전체 승하차에서 차지하는 비중(%)과 지수(= 비중 / 평소 같은 요일 평균 비중)
    - 지수 1 = 평소와 같음. 전체 이용량 변화와 요일 효과를 함께 걸러냄
    """
    grp = st_day[st_day['역명'].isin(stations)].groupby('사용일자')['승하자총승객수'].sum()
    df = pd.DataFrame({'대상승하차': grp, '전체승하차': total_day})
    df['요일'] = df.index.dayofweek.map(dict(enumerate(week_order)))
    df['비중'] = df['대상승하차'] / df['전체승하차'] * 100
    df['구분'] = '그 외'
    df.loc[base(df.index), '구분'] = '평소'
    df.loc[period(df.index), '구분'] = '기간'
    base_share = df[df['구분'] == '평소'].groupby('요일')['비중'].mean()
    df['지수'] = df['비중'] / df['요일'].map(base_share)
    return df


def run_test(df):
    """기간 vs 평소 지수 비교 (단측 : 기간이 더 크다)"""
    a = df.loc[df['구분'] == '기간', '지수']
    b = df.loc[df['구분'] == '평소', '지수']
    t = stats.ttest_ind(a, b, equal_var=False, alternative='greater')
    u = stats.mannwhitneyu(a, b, alternative='greater')
    print(f'기간 {len(a)}일 지수 평균 {a.mean():.3f} / 평소 {len(b)}일 지수 평균 {b.mean():.3f}')
    print(f'Welch t-검정 : t={t.statistic:.2f}, p={t.pvalue:.4f}')
    print(f'Mann-Whitney U 검정 : U={u.statistic:.0f}, p={u.pvalue:.6f}')


def station_change(stations, period, base):
    """역별 실제 승하차 변화율 = 기간 합계 / 평소 같은 요일 평균으로 만든 기대값 (1보다 크면 실제로 늘어남)"""
    b = st_day[base(st_day['사용일자'])].groupby(['역명', '요일'])['승하자총승객수'].mean().rename('기대')
    p = st_day[period(st_day['사용일자'])].join(b, on=['역명', '요일']).dropna(subset=['기대'])
    r = p.groupby('역명')[['승하자총승객수', '기대']].sum()
    r['변화율'] = r['승하자총승객수'] / r['기대']
    r['전체역중_백분위'] = r['변화율'].rank(pct=True) * 100
    print(f'전체 {len(r)}개 역 변화율 중앙값 : {r["변화율"].median():.3f}')
    return r.loc[stations, ['승하자총승객수', '기대', '변화율', '전체역중_백분위']].round(3)


def plot_index(dfs, start, end, span, title):
    """하루 지수 추이 + 기간 음영"""
    fig, ax = plt.subplots(figsize=(14, 4))
    for name, df in dfs.items():
        d = df[(df.index >= start) & (df.index <= end)]
        ax.plot(d.index, d['지수'], marker='o', label=name)
    ax.axhline(1, color='gray', ls='--')
    ax.axvspan(pd.Timestamp(span[0]) - pd.Timedelta(hours=12), pd.Timestamp(span[1]) + pd.Timedelta(hours=12),
               color='orange', alpha=0.2, label='기간')
    ax.set_title(title)
    ax.set_ylabel('지수 (평소 같은 요일 = 1)')
    ax.legend()
    ax.grid(alpha=0.3)
    plt.show()


# ===== 셀 2 : 가설1 =====
# 대상 : 서울 주요 버스터미널이 연결된 역 (강변 = 동서울터미널 / 상봉터미널은 2015년 폐업이라 제외)
terminal = ['고속터미널', '남부터미널', '강변']
seol = lambda d: (d >= '2019-02-02') & (d <= '2019-02-06')          # 설 연휴 (주말 포함 5일)
seol_base = lambda d: (((d >= '2019-01-12') & (d <= '2019-01-31'))  # 평소 : 연휴 앞뒤 3주 정도 (귀성/귀경일 2/1, 2/7~2/8 제외)
                       | ((d >= '2019-02-09') & (d <= '2019-02-28')))

h1 = share_index(terminal, seol, seol_base)
print('[1] 비중 지수 검정 (H0 : 연휴 지수 <= 평소 지수)')
run_test(h1)

print('\n[2] 역별 실제 승하차 변화율 (연휴 / 평소 같은 요일)')
print(station_change(terminal, seol, seol_base))

plot_index({'터미널 3역': h1}, '2019-01-19', '2019-02-16', ('2019-02-02', '2019-02-06'),
           '버스터미널 역 비중 지수 (설 연휴 전후)')
print(h1.loc['2019-01-31':'2019-02-08', ['요일', '대상승하차', '비중', '지수']].round(3))

# ===== 셀 3 : 가설2 =====
# 대상 : 2019 벚꽃축제 명소 인근 역 (축제 기간은 각 축제 공식 발표 기준)
spots = {
    '여의도 봄꽃축제': (['여의나루', '국회의사당'], ('2019-04-05', '2019-04-11')),
    '석촌호수 벚꽃축제': (['잠실', '석촌', '송파나루'], ('2019-04-05', '2019-04-12')),
}
spring_base = lambda d: (((d >= '2019-03-16') & (d <= '2019-03-31'))   # 평소 : 축제 앞뒤 2주 정도 (개화 직전·직후 주간 제외)
                         | ((d >= '2019-04-20') & (d <= '2019-05-05')))

h2 = {}
for name, (sts, (s, e)) in spots.items():
    fest = lambda d, s=s, e=e: (d >= s) & (d <= e)
    h2[name] = share_index(sts, fest, spring_base)
    print(f'===== {name} {s} ~ {e} : {sts} =====')
    print('[1] 비중 지수 검정 (H0 : 축제 기간 지수 <= 평소 지수)')
    run_test(h2[name])
    print('\n[2] 역별 실제 승하차 변화율 (축제 기간 / 평소 같은 요일)')
    print(station_change(sts, fest, spring_base), '\n')

plot_index(h2, '2019-03-16', '2019-05-05', ('2019-04-05', '2019-04-12'),
           '벚꽃 명소 역 비중 지수 (3/16 ~ 5/5)')
print(h2['여의도 봄꽃축제'].loc['2019-04-01':'2019-04-14', ['요일', '대상승하차', '지수']].round(3))
