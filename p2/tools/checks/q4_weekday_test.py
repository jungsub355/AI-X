"""Q4 지연 지수를 평일(월~금)만으로 다시 계산해, 지금 노트북 값(모든 요일)과 비교한다.

노트북 15-3절과 같은 계산을 두 번 한다 : 모든 요일(30일) / 평일(21일).
생활이동 집계는 _work의 캐시(노트북 10-3절 집계, '*' = 1.5명)를 읽는다. 파일은 쓰지 않는다.
q8_weekday_test.py가 이 파일의 함수를 불러 쓴다.
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

SCR = Path(__file__).resolve().parents[1] / '_work'
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
GU_CODE = {11000 + 10 * (i + 1): g for i, g in enumerate(GU)}
WEEKDAY_N = {'월': 4, '화': 4, '수': 4, '목': 4, '금': 5, '토': 5, '일': 4}   # 2022년 4월의 요일별 날 수
WEEKDAYS = ['월', '화', '수', '목', '금']
ALL_DAYS = list(WEEKDAY_N)


def load_mv_all():
    """노트북 10-3절 생활이동 집계 캐시('*' = 1.5명)의 mv_all을 읽는다."""
    return pickle.loads((SCR / 'cache_10-3a.pkl').read_bytes())['mv_all']


def delay_table(mv_all, days):
    """노트북 15-3절과 같은 계산. days의 요일만 쓰고, 하루 인원은 그 요일들의 날 수로 나눈다."""
    n_days = sum(WEEKDAY_N[d] for d in days)
    od_time = (mv_all[(mv_all['출발'] > 0) & (mv_all['도착'] > 0) & mv_all['요일'].isin(days)]
               .groupby(['출발', '도착', '도착시간'])[['인원', '시간합']].sum())

    def od_band(hours):
        sub = od_time[od_time.index.get_level_values('도착시간').isin(list(hours))].groupby(level=['출발', '도착']).sum()
        return sub['시간합'] / sub['인원'], sub['인원'] / n_days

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
    arr_delay = pd.DataFrame({
        '출근 지연': inter.groupby(level=1).apply(lambda d: np.average(d['출근 지연'], weights=d['출근 하루인원'])),
        '퇴근 지연': inter.groupby(level=1).apply(lambda d: np.average(d['퇴근 지연'], weights=d['퇴근 하루인원'])),
    }).reindex(GU)   # 도착 구별, 인원 가중 평균
    return n_days, inter, intra, arr_delay


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    pd.set_option('display.width', 200)
    pd.set_option('display.unicode.east_asian_width', True)

    mv_all = load_mv_all()
    print('mv_all 열 :', list(mv_all.columns))
    print('요일 값 :', sorted(mv_all['요일'].unique()))

    res = {name: delay_table(mv_all, days) for name, days in [('모든 요일', ALL_DAYS), ('평일', WEEKDAYS)]}
    for name, (n_days, inter, intra, arr_delay) in res.items():
        w_am = stats.wilcoxon(inter['출근 평균시간'], inter['낮 평균시간'])
        w_pm = stats.wilcoxon(inter['퇴근 평균시간'], inter['낮 평균시간'])
        print(f"\n[{name} · {n_days}일] 다른 구로 가는 쌍 {len(inter)}개 : 출근 지연 중앙값 {inter['출근 지연'].median():.3f} "
              f"(Wilcoxon p = {w_am.pvalue:.2e}), 퇴근 지연 중앙값 {inter['퇴근 지연'].median():.3f} (p = {w_pm.pvalue:.2e})")
        print(f"  같은 구 안 이동 {len(intra)}개 : 출근 지연 중앙값 {intra['출근 지연'].median():.3f}, "
              f"퇴근 지연 중앙값 {intra['퇴근 지연'].median():.3f}")
        print(f"  출근 지연 < 1 : {(inter['출근 지연'] < 1).sum()}쌍, 퇴근 지연 < 1 : {(inter['퇴근 지연'] < 1).sum()}쌍")
        for col in ['출근 지연', '퇴근 지연']:
            print(f'  도착 구별 {col} 상위 :', arr_delay[col].nlargest(5).round(3).to_dict())
            print(f'  도착 구별 {col} 하위 :', arr_delay[col].nsmallest(5).round(3).to_dict())
        print('  출근 때 가장 빨라지는 구 쌍 :', inter['출근 지연'].nsmallest(5).round(2).to_dict())

    all_arr, wk_arr = res['모든 요일'][3], res['평일'][3]
    print()
    for col in ['출근 지연', '퇴근 지연']:
        rho, p = stats.spearmanr(all_arr[col], wk_arr[col])
        print(f'도착 구별 {col} 순위 상관(모든 요일 vs 평일) : ρ = {rho:.3f}, p = {p:.2e}')
    cmp = pd.concat({'모든 요일': all_arr, '평일': wk_arr}, axis=1)
    cmp.columns = [f'{a} {b}' for a, b in cmp.columns]
    print(cmp.round(3).sort_values('평일 퇴근 지연', ascending=False).to_string())


if __name__ == '__main__':
    main()
