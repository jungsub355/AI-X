"""Q4 지연 지수를 평일(월~금, 21일)만으로 계산하도록 바꾼다 (2026-10-28).

- 15-3절 설명·코드 : 평일 조건 추가, 하루 인원은 21일로 나눔. WEEKDAYS·n_weekdays 정의를 16-1절에서 15-3절로 옮김
- 15-6절 설명 : 평일 지연과 비교한다고 적음
- 20절 요약 : Q4·Q8 줄의 숫자 (tools/checks/q4_weekday_test.py, q8_weekday_test.py 결과)
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NB = Path(__file__).resolve().parents[2] / 'p2_bus_prototype' / '01_정류장_유동량_지도.ipynb'

REPL = [
    # 15-3 설명
    ('- 출근·낮 모두 하루 100명 이상 이동하는 구 쌍만 쓴다. 다른 구로 가는 쌍과 같은 구 안 이동을 따로 본다.\n',
     '- 출근·낮 모두 하루 100명 이상 이동하는 구 쌍만 쓴다. 다른 구로 가는 쌍과 같은 구 안 이동을 따로 본다.\n'
     '- **평일(월~금, 21일)만 쓰고, 하루 인원은 21일로 나눈다.** 주말을 섞으면 출근·퇴근 시간대에 통근이 아닌 이동이 섞이기 때문이다'
     '(2026-10-28 변경. 그 전에는 모든 요일 30일이었고, 도착 구 순위는 거의 같다 : 출근 ρ = 0.96, 퇴근 ρ = 0.99).\n'),
    # 15-3 코드
    ("od_time = (mv_all[(mv_all['출발'] > 0) & (mv_all['도착'] > 0)]\n",
     "WEEKDAYS = ['월', '화', '수', '목', '금']\n"
     "n_weekdays = sum(WEEKDAY_N[d] for d in WEEKDAYS)   # 2022년 4월 평일 21일\n"
     "od_time = (mv_all[(mv_all['출발'] > 0) & (mv_all['도착'] > 0) & mv_all['요일'].isin(WEEKDAYS)]\n"),
    ("    return sub['시간합'] / sub['인원'], sub['인원'] / N_DAYS\n",
     "    return sub['시간합'] / sub['인원'], sub['인원'] / n_weekdays\n"),
    # 16-1 코드 : 15-3절로 옮긴 정의를 지운다
    ("WEEKDAYS = ['월', '화', '수', '목', '금']\nn_weekdays = sum(WEEKDAY_N[d] for d in WEEKDAYS)\nod_am = ",
     "od_am = "),
    # 15-6 설명
    ('- 15-3절의 도착 구별 출근·퇴근 지연과 비교한다.',
     '- 15-3절의 도착 구별 평일 출근·퇴근 지연과 비교한다.'),
    # 20절 요약
    ('- **Q4** : 출근 시간 평균 이동 시간은 낮보다 짧고(지연 지수 중앙값 0.93), 퇴근 시간은 길다(1.09). '
     '생활이동 이동 시간은 교통수단 구성의 영향을 받아 도로 혼잡의 직접 지표가 아니다. '
     '퇴근 지연이 큰 도착 구는 양천·서대문·동작·강동·은평, 작은 구는 성동·강남·영등포·용산·중구다.',
     '- **Q4** (평일 기준) : 출근 시간 평균 이동 시간은 낮보다 짧고(지연 지수 중앙값 0.95), 퇴근 시간은 길다(1.09). '
     '생활이동 이동 시간은 교통수단 구성의 영향을 받아 도로 혼잡의 직접 지표가 아니다. '
     '퇴근 지연이 큰 도착 구는 서대문·양천·동작·관악·강동, 작은 구는 성동·강남·중구·용산·영등포다.'),
    ('출근·퇴근 지연 사이에는 관계가 없다(ρ = 0.10, 0.07).',
     '평일 출근·퇴근 지연 사이에는 관계가 없다(ρ = 0.06, 0.07).'),
    ('출근 때 이동 시간이 가장 많이 줄어드는 구는 도봉·광진·강북·노원·강동(0.89~0.91)이다.',
     '출근 때 이동 시간이 가장 많이 줄어드는 구는 도봉·강북·광진·노원·강동(0.899~0.925)이다.'),
]

nb = json.loads(NB.read_text(encoding='utf-8'))
count = [0] * len(REPL)
for cell in nb['cells']:
    text = ''.join(cell['source'])
    new = text
    for i, (old, rep) in enumerate(REPL):
        if old in new:
            new, count[i] = new.replace(old, rep), count[i] + new.count(old)
    if new != text:
        parts = new.split('\n')
        cell['source'] = [p + '\n' for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
assert count == [1] * len(REPL), f'바꾼 횟수 {count}'
NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'{len(REPL)}곳 갱신')
