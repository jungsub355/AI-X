"""구간 가중치 보고서 md를 만든다. 본문의 주요 수치와 부록 표는 ../outputs의 csv에서 읽어 넣는다.

사용 : python build_report.py <출력 md 경로>
점검 수치(조인 비중, 음수 비율, 1단계 비교)는 스크립트 실행 출력에서 옮긴 값이고 본문에 직접 적었다.
"""
import sys
from pathlib import Path

import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
WEEK = Path(__file__).resolve().parents[1]
OUTS = WEEK / 'outputs'
IMG = '../images/p2_버스구간_가중치_보고서_v1_2026-11-03'
BANDS = ['하루 전체', '06–09시', '10–15시', '16–19시']
SUB = BANDS[1:]
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
MIN_TRIPS, TOP = 10, 20

base = pd.read_csv(OUTS / '간선가중치_실측_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
turn = pd.read_csv(OUTS / '간선가중치_운행횟수_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
e = base.merge(turn[['출발ID', '도착ID', *[f'운행 {b}' for b in BANDS]]], on=['출발ID', '도착ID'], how='left')
all_edges = e.copy()
e = e[(e['출발 구'] != '서울 밖') & (e['도착 구'] != '서울 밖')].copy()
for b in BANDS:
    ok = e[f'운행 {b}'] >= MIN_TRIPS
    for k, col in [('승차', '승차÷운행'), ('하차', '하차÷운행'), ('누적', '누적÷운행')]:
        e[f'{col} {b}'] = (e[f'{k} {b}'] / e[f'운행 {b}']).where(ok)

short = lambda g: g if g == '중구' else g[:-1]
n0 = lambda v: f'{v:,.0f}'
n1 = lambda v: f'{v:,.1f}'


def top1(col):
    r = e.loc[e[col].idxmax()]
    return r['출발 정류장'], r['도착 정류장'], r[col], r


def gu_mean(col, side, b):
    return e[f'{col} {b}'].rank(ascending=False, method='average').groupby(e[f'{side} 구']).mean().reindex(GU)


def top_gu(col, side, b, n=3):
    return ', '.join(short(g) for g in gu_mean(col, side, b).nsmallest(n).index)


def table(head, rows, right):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '|'.join('---:' if i in right else '---' for i in range(len(head))) + '|']
    out += ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]
    return '\n'.join(out)


def gu_table(col, side):
    t = pd.DataFrame({'간선 수': e[e[f'{col} 하루 전체'].notna()].groupby(f'{side} 구').size().reindex(GU, fill_value=0)})
    for b in BANDS:
        rank = e[f'{col} {b}'].rank(ascending=False, method='average')
        t[f'합 {b}'] = rank.groupby(e[f'{side} 구']).sum().reindex(GU)
        t[f'평균 {b}'] = rank.groupby(e[f'{side} 구']).mean().reindex(GU)
    t = t.sort_values('평균 하루 전체')
    rows = [[g, n0(r['간선 수']), *[n0(r[f'합 {b}']) for b in BANDS], *[n0(r[f'평균 {b}']) for b in BANDS]] for g, r in t.iterrows()]
    return table([f'{side} 구', '간선 수', *[f'합 {b}' for b in BANDS], *[f'평균 {b}' for b in BANDS]], rows, set(range(1, 10)))


def edge_table(col, b, shown, digits):
    d = e.nlargest(TOP, f'{col} {b}')
    rows = []
    for i, (_, r) in enumerate(d.iterrows(), 1):
        vals = [(n1 if digits.get(k) else n0)(r[f'{k} {b}']) for k in shown]
        rows.append([i, r['출발 정류장'], r['도착 정류장'], r['출발 구'], n0(r['노선 수']), *vals])
    names = [{'운행': '운행횟수', '누적÷운행': '한 대당 인원', '승차÷운행': '승차 ÷ 운행', '하차÷운행': '하차 ÷ 운행'}.get(k, k) for k in shown]
    return table(['순위', '출발', '도착', '출발 구', '노선 수', *names], rows, {0, 4, *range(5, 5 + len(shown))})


# ---------------- 본문 수치
load_day = top1('누적 하루 전체')
load_am, load_mid, load_pm = top1('누적 06–09시'), top1('누적 10–15시'), top1('누적 16–19시')
on_day, off_day = top1('승차 하루 전체'), top1('하차 하루 전체')
per_day, per_am, per_mid, per_pm = top1('누적÷운행 하루 전체'), top1('누적÷운행 06–09시'), top1('누적÷운행 10–15시'), top1('누적÷운행 16–19시')
turn_day = top1('운행 하루 전체')
whole = {b: all_edges[f'누적 {b}'][all_edges[f'운행 {b}'].notna()].sum() / all_edges[f'운행 {b}'].sum() for b in BANDS}
hours = {'하루 전체': 24, '06–09시': 4, '10–15시': 6, '16–19시': 4}
per_hour = {b: all_edges[f'누적 {b}'].sum() / hours[b] for b in BANDS}
median_per = {b: (turn[f'누적 {b}'] / turn[f'운행 {b}'].where(turn[f'운행 {b}'] > 0)).median() for b in BANDS}
pairs = set(zip(e['출발ID'], e['도착ID']))
rev_id = sum((b, a) in pairs for a, b in zip(e['출발ID'], e['도착ID']))
names = set(zip(e['출발 정류장'], e['도착 정류장']))
rev_name = sum((b, a) in names for a, b in zip(e['출발 정류장'], e['도착 정류장']))
rho_on_turn = stats.spearmanr(gu_mean('승차', '출발', BANDS[0]), gu_mean('운행', '출발', BANDS[0]))[0]
rho_on_ratio = stats.spearmanr(gu_mean('승차', '출발', BANDS[0]), gu_mean('승차÷운행', '출발', BANDS[0]))[0]
n_ok = {b: int(e[f'승차÷운행 {b}'].notna().sum()) for b in BANDS}
jung_am, jung_pm = gu_mean('승차', '출발', '06–09시')['중구'], gu_mean('승차', '출발', '16–19시')['중구']
jung_off_am, jung_off_pm = gu_mean('하차', '도착', '06–09시')['중구'], gu_mean('하차', '도착', '16–19시')['중구']

md = f"""# 서울 버스 구간별 승객 수와 운행횟수 분석

**정류장 사이 구간을 간선으로 본 하루·시간대별 가중치와 구별 순위**

- 데이터 기준 : 2022년 4월 (30일 평균, 주말 포함)
- 작성일 : 2026-11-03
- 분석 코드 : `p2_bus_prot3_week3/tools`, 결과 파일 : `p2_bus_prot3_week3/outputs`

> **한눈에 보기**
>
> - 구간을 지나는 승객(누적)이 가장 많은 간선은 {load_day[0]} → {load_day[1]}이다. 하루 {n0(load_day[2])}명으로 추정된다.
> - 방향이 시간대에 따라 바뀐다. 06–09시 1위는 {load_am[0]} → {load_am[1]}({n0(load_am[2])}명), 16–19시 1위는 {load_pm[0]} → {load_pm[1]}({n0(load_pm[2])}명)이다.
> - 승객이 많다고 버스 한 대가 붐비는 것은 아니다. 누적 1위 간선은 하루 {n0(load_day[3]['운행 하루 전체'])}회 운행해 한 대당 {n1(load_day[2] / load_day[3]['운행 하루 전체'])}명이고, 한 대당 인원 상위에는 운행이 적은 구간이 많다.
> - 전체 합 기준 한 대당 인원은 16–19시 {n1(whole['16–19시'])}명, 06–09시 {n1(whole['06–09시'])}명, 10–15시 {n1(whole['10–15시'])}명이다.
> - 구별 평균 순위는 승차 기준 {top_gu('승차', '출발', BANDS[0])}, 운행횟수로 나눈 누적 기준 {top_gu('누적÷운행', '출발', BANDS[0])} 순으로 앞선다. 06–09시 누적 ÷ 운행에서는 강동이 1위다.
> - 교재 데이터만으로는 믿을 수 있는 간선 가중치를 만들 수 없었다. 결과는 외부 데이터(OA-1095, OA-12913, OA-21220) 기준이다.

## 1. 분석 목적

서울 버스 노선망을 그래프로 본다. 정류장은 노드이고, 같은 노선에서 연속한 두 정류장 사이 구간은 방향이 있는 간선이다. 다음을 확인했다.

- 각 간선을 지나는 승객 수가 하루와 시간대에 따라 어떻게 다른가
- 운행횟수를 함께 보면 혼잡한 구간이 어떻게 달라지는가
- 간선 순위를 구별로 모으면 어떤 구가 앞서는가

시간대는 06–09시(출근), 10–15시(낮), 16–19시(퇴근·하교)다. 끝 시각을 포함해 각각 4시간, 6시간, 4시간이다.

## 2. 데이터

- **교재 승하차(1.1) :** 노선·정류장·일별 승차와 하차. 시간과 순번 열이 없다.
- **교재 생활이동(1.2) :** 구 간 이동과 도착 시간. 1단계 시간대 추정에만 썼다.
- **OA-1095 노선별 정류소(2022-04-01) :** 노선별 정류장 순번과 좌표. 간선을 만드는 기준이다.
- **OA-12913 시간대별 승하차(2022년 4월) :** 노선·정류장별 0–23시 승차와 하차.
- **OA-21220 운행횟수(2022년 4월) :** 노선·정류장별 일별·시간별 운행횟수와 정류장 순서.

## 3. 방법

간선 A → B의 값은 다음과 같다. 같은 구간을 지나는 노선은 더한다.

- **승차 :** A에서 탄 인원
- **하차 :** B에서 내린 인원
- **승하차 :** 승차 + 하차
- **구간 차이 :** 승차 − 하차
- **누적 :** 노선 첫 정류장부터 A까지 누적한 (승차 − 하차). 구간을 지나는 인원의 추정값이다.
- **운행횟수 :** 그 노선이 A를 지난 횟수의 30일 평균
- **한 대당 인원 :** 누적 ÷ 운행횟수

승하차 값은 보정하지 않았다. 누적이 음수로 나와도 0으로 바꾸지 않았다. 하차 합을 승차 합에 맞추는 보정은 `--alight-fix` 옵션으로 남겨 두었다. 한 노선이 같은 정류장을 두 번 지나면, 첫 순번과 마지막 순번이 같을 때는 승차를 처음에, 하차를 끝에 두고 그 밖에는 똑같이 나눴다.

**구별 순위 합**은 양 끝이 서울 안인 간선 {n0(len(e))}개에 시간대별 순위를 매긴 뒤(1위 = 가장 많음, 같은 값은 평균 순위) 간선의 구로 더한 값이다. 승차는 출발 구로, 하차는 도착 구로 묶었다. 운행으로 나눈 값은 그 시간대 운행이 하루 평균 {MIN_TRIPS}회 이상인 간선만 순위에 넣었다. 분모가 작으면 값이 튀기 때문이며, 기준은 분석자가 정했다.

같은 구간의 반대 방향은 대개 정류장 ID가 달라 별개의 간선이 된다. 정류장 ID가 정확히 B → A인 간선은 {n0(rev_id)}개뿐이고, 이름 기준으로는 {n0(rev_name)}개({rev_name / len(e):.1%})다.

## 4. 교재 데이터만으로 시도한 결과

교재 자료에는 경유 순서와 시간대가 없다. 파일의 행 순서를 경유 순서로 보고, 시간대는 생활이동의 구별 비중으로 나눠 추정했다. **대조 가능한 간선의 95%가 OA-1095와 연속이어야 인정한다는 기준을 먼저 정했는데, 통과하지 못했다.**

- 연속인 간선은 80.4%였다. 떨어져 있는 행을 처리하도록 고친 뒤에도 81.4%에서 나아지지 않았고, `그 밖` 15.8%의 원인은 확인하지 못했다.
- 1단계 간선 22,941개 중 실제 간선은 65.1%였다.
- 시간대 추정은 실측과 크게 달랐다. 06–09시 값은 실측의 중앙값 0.52배이고, 67.6%의 간선이 1.5배 넘게 어긋났다.

따라서 1단계 값은 분석 결과로 쓰지 않고, 비교 기준으로만 남겼다.

## 5. 승객 수 결과

외부 데이터 결합은 미리 정한 기준을 모두 통과했다. 승차의 99.82%가 노선 순번에 연결됐고(기준 98%), 교재 자료와의 노선·정류장별 승차 상관은 r = 0.9971이다(기준 0.99). 누적의 음수 크기는 양수 크기의 0.93–1.81%다(기준 5%). 간선은 {n0(len(all_edges))}개이고 그중 {n0(len(e))}개가 양 끝 서울 안이다.

- **누적 :** 10–15시 1위는 {load_mid[0]} → {load_mid[1]}({n0(load_mid[2])}명)이다. 상위 간선은 미아리고개–돈암사거리, 종로 축에 몰려 있다.
- **승차와 하차 :** 하루 승차 1위는 {on_day[0]} → {on_day[1]}({n0(on_day[2])}명), 하차 1위는 {off_day[0]} → {off_day[1]}({n0(off_day[2])}명)이다. 타고 내리는 곳과 많이 지나는 곳은 다르다.
- **시간당 규모 :** 누적의 시간당 합은 06–09시 {n0(per_hour['06–09시'])}, 16–19시 {n0(per_hour['16–19시'])}, 10–15시 {n0(per_hour['10–15시'])}로 낮이 가장 작다. 시간대 합은 길이가 달라 10–15시가 크게 나오므로, 시간대끼리는 시간당으로 비교해야 한다.

![누적, 06–09시. 색 기준은 전체 간선과 세 시간대 공통이고 값에 비례하지 않는 구간 색이다](fig_load_am)

![누적, 16–19시. 위 그림과 같은 색 기준이다](fig_load_pm)

## 6. 운행횟수를 더한 결과

운행횟수는 노선별 간선의 99.99%에 순번까지 맞게 연결됐다.

- **운행횟수 :** 하루 운행이 가장 많은 간선은 {turn_day[0]} → {turn_day[1]}({n0(turn_day[2])}회)이다.
- **한 대당 인원 :** 간선 중앙값은 하루 {n1(median_per['하루 전체'])}명, 06–09시 {n1(median_per['06–09시'])}명, 10–15시 {n1(median_per['10–15시'])}명, 16–19시 {n1(median_per['16–19시'])}명이다.
- **한 대당 인원 1위 :** 하루 {per_day[0]} → {per_day[1]}({n1(per_day[2])}명, 운행 {n0(per_day[3]['운행 하루 전체'])}회), 06–09시 {per_am[0]} → {per_am[1]}({n1(per_am[2])}명), 10–15시 {per_mid[0]} → {per_mid[1]}({n1(per_mid[2])}명), 16–19시 {per_pm[0]} → {per_pm[1]}({n1(per_pm[2])}명)이다.

한 대당 인원은 시간대 전체 평균이므로 가장 붐비는 한 대의 인원이 아니다. 좌석·정원과도 비교하지 않았다.

![한 대당 인원, 하루 전체. 파랑은 음수, 회색은 운행이 없거나 0에 가까운 간선이다](fig_per_bus)

## 7. 구별 순위

순위 **합**은 간선 수의 영향을 크게 받는다. 승차 기준 합과 간선 수의 순위 상관이 0.948이어서, 간선이 적은 구일수록 합이 작다. 구끼리 비교할 때는 간선당 **평균 순위**를 봤다.

- **승차·하차 :** 평균 순위가 앞선 구는 출발 기준 {top_gu('승차', '출발', BANDS[0])}, 도착 기준 {top_gu('하차', '도착', BANDS[0])}이다.
- **업무지구의 방향 차이 :** 중구의 평균 순위는 승차가 06–09시 {n0(jung_am)}에서 16–19시 {n0(jung_pm)}으로 앞서고, 하차는 {n0(jung_off_am)}에서 {n0(jung_off_pm)}으로 뒤처진다. 아침에 내리고 저녁에 타는 흐름과 맞다.
- **운행으로 나눈 값 :** 승차 ÷ 운행은 {top_gu('승차÷운행', '출발', BANDS[0])}, 누적 ÷ 운행은 {top_gu('누적÷운행', '출발', BANDS[0])} 순이다.
- **06–09시 :** 승차 ÷ 운행은 {top_gu('승차÷운행', '출발', '06–09시')}, 누적 ÷ 운행은 {top_gu('누적÷운행', '출발', '06–09시')} 순이다. 승차만 볼 때는 상위 5위 안에 없던 강동이 올라온다.
- **운행횟수 :** {top_gu('운행', '출발', BANDS[0])} 순이다. 구별 평균 순위의 순위 상관은 승차와 운행횟수 사이가 {rho_on_turn:.3f}, 승차와 승차 ÷ 운행 사이가 {rho_on_ratio:.3f}로, 운행횟수는 승객과 다른 구를 가리킨다.

## 8. 해석할 때 주의할 점

- **누적은 추정값이다.** 승하차 인원으로 계산했고 실제 재차 인원과 대조하지 않았다. 노선 끝에 남는 값이 승차 합의 1.44–4.58%(06–09시가 가장 큼)이고, 음수 간선은 2.9–4.7%다.
- **시간대 경계 :** 승차와 하차가 다른 시간대에 걸친 승객을 구분하지 못한다. 1시간 단위로 나누면 19시 22.1%, 23시와 00–02시 35.3–63.1%까지 어긋나서, 누적과 운행횟수는 하루와 세 시간대로만 계산했다.
- **평균이다 :** 30일 평균이라 주말이 포함되고, 승하차 자료가 월 합계여서 평일만 따로 낼 수 없다.
- **운행횟수의 정의 :** 자료 페이지에 정의가 없다. 파일 크기(47.86MB)도 페이지 표기(24.77MB)와 다른데, 이유는 확인하지 못했다.
- **빠진 자료 :** 관광, 공항 등 12개 노선은 승하차 자료에 없고, `~` 행(ARS 번호 없는 기점·종점)은 노선 순번에 없어 넣지 않았다. 그 행이 있는 노선은 누적이 조금 낮게 나올 수 있다.
- **합쳐진 노선 :** `2312`, `4318`, N13 등 13개 번호는 승하차 자료에 노선명이 2개인데 번호 하나로 계산했다. 다른 노선인지는 확인하지 않았다.
- **두 번 지나는 정류장 :** 전체 행의 2.62%(승차 1.79%)이고, 배분은 가정이다.
- **지도 :** 정류장 사이를 직선으로 이어 실제 도로와 다르다. 색은 분위수 구간이라 값에 비례하지 않는다.
- **순위 합 :** 간선 수와 합의 순위 상관이 0.892–0.956이다. 나눈 값의 순위에는 운행 조건을 넘는 간선 {n0(min(n_ok.values()))}–{n0(max(n_ok.values()))}개만 들어갔다.

## 9. 남은 일

- 교재 데이터를 조합한 상관 분석 후보를 표로 제시한다.
- 노선명이 2개인 13개 번호가 실제로 같은 노선인지 확인한다.
- OA-21219 승객 수 자료가 재차 인원이라면 누적 값을 검증한다. 정의는 아직 확인하지 못했다.

<!-- pagebreak -->

## 부록. 표

간선 표는 양 끝이 서울 안인 간선 기준이다. 값은 명/일(운행횟수는 회/일)이고, 시간대 값은 그 시간대 전체의 합이다. 승차·하차·승하차·구간 차이의 시간대별 표는 `outputs/간선가중치_실측_상위20표.html`에 있다.

### A1. 방식·시간대별 요약

{table(['값', '시간대', '중앙값', '상위 1%', '최대', '최소', '시간당 합'], [[m, b, n0(all_edges[f'{m} {b}'].median()), n0(all_edges[f'{m} {b}'].quantile(.99)), n0(all_edges[f'{m} {b}'].max()), n0(all_edges[f'{m} {b}'].min()), n0(all_edges[f'{m} {b}'].sum() / hours[b])] for m in ['승차', '하차', '승하차', '구간 차이', '누적', '운행'] for b in BANDS], {2, 3, 4, 5, 6})}

### A2. 구별 순위 합 : 승차 → 출발 구

{gu_table('승차', '출발')}

### A3. 구별 순위 합 : 하차 → 도착 구

{gu_table('하차', '도착')}

### A4. 구별 순위 합 : 승차 ÷ 운행 → 출발 구

{gu_table('승차÷운행', '출발')}

### A5. 구별 순위 합 : 하차 ÷ 운행 → 도착 구

{gu_table('하차÷운행', '도착')}

### A6. 구별 순위 합 : 누적 ÷ 운행 → 출발 구

{gu_table('누적÷운행', '출발')}

### A7. 구별 순위 합 : 누적 ÷ 운행 → 도착 구

{gu_table('누적÷운행', '도착')}

### A8. 구별 순위 합 : 운행횟수 → 출발 구

{gu_table('운행', '출발')}

### A9. 구별 순위 합 : 운행횟수 → 도착 구

{gu_table('운행', '도착')}
"""
sections = []
n = 10
PER = {'누적÷운행': True, '운행': True}
for col, label in [('누적', '누적'), ('운행', '운행횟수'), ('누적÷운행', '한 대당 인원')]:
    for b in BANDS:
        sections.append(f"### A{n}. 간선 상위 {TOP}개 : {label}, {b}\n\n{edge_table(col, b, ['누적', '운행', '누적÷운행'], PER)}\n")
        n += 1
for col in ['승차', '하차', '승하차', '구간 차이']:
    sections.append(f"### A{n}. 간선 상위 {TOP}개 : {col}, 하루 전체\n\n{edge_table(col, '하루 전체', ['승차', '하차', '승하차', '구간 차이', '누적'], {})}\n")
    n += 1
for col in ['승차÷운행', '하차÷운행']:
    sections.append(f"### A{n}. 간선 상위 {TOP}개 : {col.replace('÷', ' ÷ ')}, 하루 전체\n\n{edge_table(col, '하루 전체', ['운행', col], {'운행': True, col: True})}\n")
    n += 1
md += '\n' + '\n'.join(sections)
for tag, name in [('fig_load_am', 'fig_load_am.png'), ('fig_load_pm', 'fig_load_pm.png'), ('fig_per_bus', 'fig_per_bus.png')]:
    md = md.replace(f']({tag})', f']({IMG}/{name})')
path = Path(sys.argv[1])
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(md, encoding='utf-8')
print(f'저장 : {path} ({len(md):,}자, 표 A{n - 1}까지)')
print('본문 주요 수치 :', {'누적 1위': (load_day[0], load_day[1], round(load_day[2])), '전체 합 대당': {k: round(v, 1) for k, v in whole.items()},
                     '시간당 누적': {k: round(v) for k, v in per_hour.items()}, '중앙값 대당': {k: round(v, 1) for k, v in median_per.items()},
                     '반대 방향': (rev_id, rev_name), 'ρ': (round(rho_on_turn, 3), round(rho_on_ratio, 3))})
