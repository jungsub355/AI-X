"""노트북에 단계별 안내 markdown 셀을 넣는다 : 제목 아래 '이 노트북 읽는 법' 1개 + 단계 머리 셀 5개."""
import json
import sys
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NB = Path(__file__).resolve().parents[2] / 'p2_bus_prototype' / '01_정류장_유동량_지도.ipynb'

GUIDE = '''## 이 노트북 읽는 법 (단계별 안내)

| 단계 | 절 | 내용 | 결과물(`outputs/`) |
|---|---|---|---|
| **1단계 데이터 준비** | 1~5 | 라이브러리·경로, 버스 승하차 불러오기와 검증, 정류장별 일평균 유동량, 정류장 좌표, 분포 | |
| **2단계 정류장·노선 지도** | 6~9 | 전체 정류장 지도, 상위 20% 정류장 연결(노선 순서·MST), 상위 20% 노선, 시간대별 히트맵·500m 격자 | 정류장·노선·시간대 지도 6개 |
| **3단계 데이터 점검과 1차 보고서 재검증** | 10~13 | 10 데이터 개요와 품질 점검(보고서 4~7절 숫자) · 11~12 구별 요약과 정리 · 13 보고서 수치 재검증(노선 수 세 방법, 상관 재현, `*` 민감도, 가설 검정) | `01_구별_유동대비승차_잔차지도.html` |
| **4단계 추가 분석** | 14~17 | 14 기본 표(Q1 행정동, Q16 연령×시간대) · 15 정량(Q2 민감도, Q3 버스 몫, Q4 지연 지수, Q5 업무·주거, Q7 노선 유형, Q8 대기) · 16 노선 형성(Q9 구 쌍 직결, Q10 지하철, Q11 강동 동 단위, Q12 구간, Q13 심야) · 17 타겟층(Q18 고령, Q20 이동 목적, Q22 상권) | `01_심야노선_지도.html` |
| **5단계 정리와 지도** | 18~20 | 18 흐름 정리(Q1·Q16 → Q10 → Q9 → Q11 → Q13 후보 구 비교) · 19 행정동 시간대별 승차·하차·합계 지도 · 20 결과 요약 | `01_행정동_시간대별_승하차지도.html` |

- 질문 번호(Q1~Q22)는 `reports/p2_2026-10-26_작업요약.md` 3절의 번호다.
- 보고서 : 1차 `reports/p2_버스수요분석_자료분석.md`(1~13절 결과), 2차 `reports/p2_버스수요분석_2차보고서.md`(14~20절 결과). 같은 이름의 PDF가 있다.
- 실행 : 처음부터 차례로 실행한다(OMEN 16 기준 약 1~2분). 생활이동 CSV(1.44GB)를 10-3절과 13-2절에서 한 번씩 나눠 읽는다. 지도는 노트북 출력에 넣지 않고 `outputs/`에 HTML로만 저장한다.
- 데이터 : `scheme/`(교재 CSV 5개), `rawfiles/`(추가 CSV 3개), p1의 행정동 경계·지하철역 좌표. CSV와 지도 HTML은 git에서 제외되어 있다(`p2/.gitignore`).'''

STAGES = [   # (이 문장으로 시작하는 셀 앞에 넣는다, 단계 머리 내용)
    ('## 1. 준비', '# 1단계 : 데이터 준비 (1~5절)\n\n버스 승하차 데이터를 불러와 검증하고, 정류장별 일평균 유동량과 좌표를 만든다. 이후 모든 절이 여기서 만든 `bus`, `stop_flow`, `loc`을 쓴다.'),
    ('## 6. 지도에 표시', '# 2단계 : 정류장·노선 지도 (6~9절)\n\n정류장 유동량, 상위 정류장 연결, 상위 노선, 시간대별 변화를 지도로 본다. 지도는 `outputs/`에 HTML로 저장한다.'),
    ('## 10. 데이터 개요와 품질 점검', '# 3단계 : 데이터 점검과 1차 보고서 재검증 (10~13절)\n\n1차 보고서(`reports/p2_버스수요분석_자료분석.md`)의 데이터 설명·품질 숫자(10절)와 분석 수치(13절)를 원본 CSV로 다시 계산한다.'),
    ('## 14. 추가 분석 준비', '# 4단계 : 추가 분석 (14~17절)\n\n기본 표 두 개(Q1 행정동, Q16 연령×시간대)를 만들고 정량(15절), 노선 형성(16절), 타겟층(17절) 질문을 차례로 본다. 결과는 2차 보고서(`reports/p2_버스수요분석_2차보고서.md`)에 정리했다.'),
    ('## 18. 흐름 정리', '# 5단계 : 정리와 지도 (18~20절)\n\n후보 구를 Q1·Q16 → Q10 → Q9 → Q11 → Q13 흐름으로 비교하고, 행정동별 시간대 승하차 지도를 만든 뒤 결과를 요약한다.'),
]

nb = json.loads(NB.read_text(encoding='utf-8'))
texts = [''.join(c['source']) for c in nb['cells']]
assert not any(t.startswith('## 이 노트북 읽는 법') for t in texts), '이미 들어 있음'


def md(src):
    lines = src.split('\n')
    return {'cell_type': 'markdown', 'id': uuid.uuid4().hex[:8], 'metadata': {},
            'source': [l + '\n' for l in lines[:-1]] + [lines[-1]]}


out = []
for i, (cell, text) in enumerate(zip(nb['cells'], texts)):
    for prefix, stage in STAGES:
        if cell['cell_type'] == 'markdown' and text.startswith(prefix):
            out.append(md(stage))
    out.append(cell)
    if i == 0:                      # 제목 셀 바로 아래
        out.append(md(GUIDE))
added = len(out) - len(nb['cells'])
assert added == 1 + len(STAGES), f'넣은 셀 수가 다름 : {added}'
nb['cells'] = out
NB.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(f'안내 셀 {added}개 추가, 전체 셀 {len(out)}개')
