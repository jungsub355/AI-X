# p2 작업환경 빌드 인계 (LG gram → HP OMEN 16)

<sub>2026-10-26 KST, AI+X 프로젝트 스레드에서 작성. 출처: gram 로컬 세션 아카이브(`archive/2026-10-25_서울 버스 승하차 히트맵_로컬세션 전체.md`)와 GitHub `jungsub355/AI-X` main(dc8c228, 2026-10-26 00:43 KST "p1 통합, p2 시작")을 직접 확인함.</sub>

## 받는 쪽
- 세션: "p2 프로젝트 동기화" (OMEN 16 = DESKTOP-5FIKM03 추정, Windows 사용자 `jsgold`, 작업 폴더 `D:\1_workspace\0.python`)
- gram 쪽 경로는 `d:\1.workspace\0.python\AI-X`(점), OMEN 쪽은 `D:\1_workspace\0.python`(밑줄)이다. 경로를 그대로 복사하지 말 것.

## 규칙 (사용자 지정, 꼭 지킬 것)
- 명시적 허가 없이 git commit/push 금지, force push 금지.
- 지정된 리포 밖에서 작업할 때는 먼저 물어볼 것.
- .go.kr 데이터 다운로드는 2차 검증(최종 호스트가 정확히 .go.kr, HTTPS 인증서 유효, 공식 포털에서 교차 확인) 후 URL·파일명·저장 위치·검증 결과를 보여주고 승인받은 뒤에만.
- 답변은 한국어. 근거·출처는 답변 맨 아래 작은 글씨(<sub>)로.

## 1. 리포 받기
1. `D:\1_workspace\0.python\AI-X`가 이미 있는지 확인. 없으면 `git clone https://github.com/jungsub355/AI-X` (private 리포, 사용자 GitHub 로그인 필요).
2. 기준 커밋: main `dc8c228`.

## 2. p2 공용 uv 환경
- 위치: `AI-X\p2` (pyproject 이름 `aix-p2`, Python >= 3.14). 세부 프로젝트는 폴더로 나눈다(사용자 결정).
- `cd AI-X\p2` → `uv sync` → VS Code 노트북 커널을 `p2\.venv`로 선택.
- 의존성: pandas, numpy, matplotlib, seaborn, scipy, folium, branca, ipykernel, python-dotenv.
- 주의: 셸에 옛 `VIRTUAL_ENV`(p1_eda .venv)가 켜져 있으면 경고가 난다. 비활성화하고 진행.

## 3. git에 없는 파일 (직접 옮기거나 다시 받아야 함)
| 파일 | 위치 | 얻는 방법 |
|---|---|---|
| `.env` (`CARTO_KEYS=...`) | `AI-X\p2\.env` | 사용자가 직접 만든다. gitignore 대상 |
| `1.1 BUS_STATION_BOARDING_MONTH_202204.csv` 외 교재 CSV 4개 | `p2_bus_prototype\scheme\` | 교재 제공 자료. gram에서 복사 |
| `2022년각월1일기준_서울시버스정류소위치정보.csv` | `p2_bus_prototype\rawfiles\` | gram에서 복사, 또는 서울 열린데이터광장 OA-15067 (승인 후) |
| `2022년각월1일기준_서울시노선별정류소정보.csv` | 〃 | gram에서 복사, 또는 OA-1095 (승인 후) |
| `2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv` | 〃 | 리포에 있는 `bus_hourly_2022.zip`에서 4월분 압축 해제 |

리포에 있는 것: 노트북 `01_정류장_유동량_지도.ipynb`, `outputs\*.html` 6개, `reports\p2_버스수요분석_자료분석.pdf`, `scheme\` 노트북 7개와 교재 PDF, `rawfiles\bus_hourly_2022.zip`.

## 4. 확인 순서
1. `uv sync` 성공, 커널 선택.
2. 3번 파일이 모두 있는지 확인(없으면 목록만 보고하고 멈춤).
3. 노트북을 처음부터 실행해 오류가 없는지 확인. 지도는 `outputs\*.html`로만 저장한다(노트북 출력에 넣지 않음, 노트북 약 119KB 유지).
4. 결과를 사용자에게 보고. commit은 하지 않는다.

## 5. 로컬 메모리 (선택, 사용자 승인 후)
- gram에서는 `C:\Users\jsgol\.claude\projects\d--1-workspace-0-python-AI-X\memory`를 0.python 메모리로 향하는 정션으로 묶었다(첫 항목 `memory-sync-ai-x`).
- OMEN에서도 같은 구조를 원하면 `C:\Users\jsgold\.claude\projects\d--1-workspace-0-python-AI-X\memory` → `...\d--1-workspace-0-python\memory` 정션을 만든다. 로컬 메모리는 PC 사이에 자동으로 옮겨지지 않는다.

## 6. 주의
- `outputs\01_시간대별_히트맵.html`에 CARTO 키가 그대로 들어 있고, 이 파일이 이미 GitHub(private)에 올라가 있다. 리포를 공유하거나 public으로 바꾸기 전에 키 재발급 또는 파일 정리가 필요하다.
- p1 노트북 `..._최종발표용.ipynb` 출력에도 키 값이 들어 있다고 gram 세션이 알렸다.
- 남은 작업: 7-1 선 색, 8절 범례 겹침, 6절 원 크기, 나머지 지도 5개 CartoDB 통일 여부, `outputs/` git 제외 여부. gram 세션의 결과물 2건(10-23 04:17, 04:52 답변)은 통과/탈락 판정을 아직 기다리는 중.

---

## 2026-10-26 진행 기록 (OMEN 16, 세션 `0-python-33`)

### 한 일
1. **세션 연결 확인**
   - Remote Control 연결은 정상이다. 계정의 다른 세션 5개가 보인다. idle: "서울 버스 승하차 히트맵"(RC), 클라우드 2개. offline: "Naive Bayes iris classification", "지하철 이용승객 분석 중복값".
   - 이 세션에서 클라우드 세션으로 메시지를 보낼 수는 있다. 클라우드 세션은 아직 다른 세션으로 답장을 보낼 수 없어서, 결과는 그 세션의 대화 기록에서 확인해야 한다. 로컬 세션과 RC 세션끼리는 메시지를 주고받을 수 있다.
   - 클라우드 세션 "텍스트 답변", "리포지토리 파일 목록"은 출처를 모른다(사용자가 만든 기억 없음). 루틴 목록과 실행 기록에도 없었다. claude.ai/code에서 첫 메시지를 보고 정리할 것.
   - 예약 루틴은 모두 일회성이고 이미 끝나 꺼져 있다(리마인더 3개, `limit_wake` 다수).
2. **인계 수신**: 이 파일을 받아 읽었다. 리포는 main `dc8c228`이고 origin과 같다. 이 파일과 p2 CSV 8개는 untracked이고, 커밋하지 않았다.
3. **로컬 메모리 통합** (사용자 승인)
   - 중심: `C:\Users\jsgold\.claude\projects\d--1-workspace-0-python\memory`
   - aix 메모리 10개와 aix-p1-eda-vibe 메모리 1개를 중심으로 합쳤다. 새 메모리 4개를 추가했다: `ai-x-project`, `ai-x-rules`, `daily-handoff-routine`, `ai-x-log-2026-10-26`.
   - 태그: `[공통]` 8개, `[AI-X]` 4개, `[AI-X][aix-p1]` 3개. 태그는 description 앞과 `metadata.tags`에 함께 넣었다. MEMORY.md는 태그별로 묶었다.
   - 정션 6개를 만들었다. `-AI-X`, `-aix`, `-aix-p1-eda`, `-aix-p1-eda-vibe`, `-aix-p1-eda-vibe-final`, `-aix-p1-eda-vibe-fv2`의 `memory`가 모두 중심 폴더를 가리킨다. 기존 폴더는 각 프로젝트 폴더 안의 `memory.bak-20261026`에 보존했다.
   - 이 정션들은 OMEN에만 있다. gram은 따로 관리한다.
4. **작업 규칙 추가**: AI-X 작업일 마무리 때 이 파일에 `## 날짜 진행 기록`을 덧붙이고, 같은 내용을 `ai-x-log-날짜` 메모리로 남긴다.
5. **전역 안내 작성**: `C:\Users\jsgold\.claude\CLAUDE.md`(모든 세션이 자동으로 읽음)에 중심 메모리 위치, 정션 목록, 정션 밖 폴더에서 연 세션이 할 일, 이 인계 파일 위치를 적었다.

### p2 빌드 상태 (위 4절 확인 순서 기준)
- [x] 리포 클론 (`D:\1_workspace\0.python\AI-X`, `dc8c228`)
- [x] gram에서 CSV 옮김: scheme 5개, rawfiles 3개
- [ ] `p2\.env` (`CARTO_KEYS`) 만들기: 사용자가 할 일
- [ ] `cd AI-X\p2` → `uv sync` → 노트북 커널을 `p2\.venv`로 선택
- [ ] `01_정류장_유동량_지도.ipynb`를 처음부터 실행해 확인 (지도는 `outputs\*.html`로만 저장)

### 다음에 할 일
1. 위 p2 빌드 남은 단계를 진행한다. 명령은 설명하고 승인받은 뒤 실행한다.
2. 위 6절의 남은 작업: 7-1 선 색, 8절 범례 겹침, 6절 원 크기, 지도 5개 CartoDB 통일 여부, `outputs/` git 제외 여부.
3. CARTO 키 노출을 정리한다(`outputs\01_시간대별_히트맵.html`, p1 최종발표용 노트북 출력).
4. 이 인계 파일과 CSV를 커밋할지 사용자가 결정한다(CSV는 gitignore 대상인지 확인 필요).
5. 메모리 `p1-eda-vibe-final-workspace` 등에 남아 있는 옛 `aix\...` 경로를 AI-X `p1\aix_beginner_p1eda...` 경로로 고칠지 결정한다.

---

## 2026-10-26 진행 기록 (2) (OMEN 16, 두 번째 세션)

### 한 일
1. **분석 결과 확인**: 인계 파일에는 분석 결과가 없다. 그래서 `reports\p2_버스수요분석_자료분석.pdf`(10-23 작성)를 분석 결과로 보고 요약했다. 분석을 요청한 원래 문장은 gram 세션 아카이브에만 있어서 확인하지 못했다.
2. **`uv sync`**: 사용자가 직접 실행했다. `p2\.venv`가 생겼다.
3. **보고서 재검증**: `p2_bus_prototype\verify_report.py`를 사용자 승인을 받아 p2 `.venv`로 실행했다.
   - 7절 상관표가 그대로 재현됐다(노선 수 0.667, 유동 0.566, 정류장 0.560, 수도권 0.477, 거주 0.365).
   - 강동구 노선 21개(서울 최저)가 맞다. ARS 방식, 정류장 좌표 방식, 노선 경유 좌표 방식 모두 21개다. ARS 앞자리 구와 좌표 구가 어긋나는 정류장은 0.8%뿐이다. (세션 초반에 이 숫자를 의심했는데 틀린 의심이었다.)
   - `*`를 0~2.9명으로 바꿔도 결론이 같다. 승차가 적은 구는 강동·광진·성동, 많은 구는 관악·성북·서대문이다.
   - 8-2절 가설: H3(노선 수 상위 구는 1인당 승차가 많다)은 Holm p=0.020으로 채택했다. H4(고령 비율)와 H5(심야 비중과 세대당인구, r=-0.13)는 기각하지 못했다.
4. **노트북 13절 추가**: `01_정류장_유동량_지도.ipynb` 맨 끝에 "13. 보고서 수치 재검증"(13-1~13-6, 셀 12개)을 넣었다. 코드는 scratchpad의 테스트 .py로 먼저 실행해 같은 숫자가 나오는지 확인한 뒤 넣었다. **노트북 자체는 실행하지 않았다**(출력 없음). 지도 `outputs\01_구별_유동대비승차_잔차지도.html`은 테스트 실행 결과를 복사해 둔 것이다.
5. **보고서 보완 문서**: 원본 PDF의 소스는 OMEN에 없다(gram에 있음). 그래서 PDF는 건드리지 않고, 고칠 내용을 `reports\p2_버스수요분석_자료분석_보완_2026-10-26.md`에 정리했다. 8-2절 표의 "(계산 필요)" 세 칸 채우기, 8-3절 3번을 관악구 사례로 한정하기, 7절 단서 추가.
6. **`p2\.gitignore`**: `*.csv`(원본 데이터. gram에도 있으므로 리포에 올리지 않음)와 `**/outputs/*.html`(노트북이 만드는 지도)을 추가했다. `git check-ignore`로 동작을 확인했다.

### 남은 것 / 결정할 것
- **이미 추적 중인 html 6개**: `outputs\01_*.html` 6개는 dc8c228에 이미 올라가 있어서, `.gitignore`에 추가해도 계속 추적된다. 빼려면 `git rm --cached`가 필요하다(사용자 결정 필요. 하지 않았다). 이렇게 빼도 CARTO 키가 든 `01_시간대별_히트맵.html`은 git 기록에 남으므로 키 재발급은 따로 해야 한다.
- **`rawfiles\bus_hourly_2022.zip`**: CSV가 들어 있는 원본 압축 파일인데 리포에서 추적 중이다. `*.csv` 규칙의 대상이 아니다. 뺄지 사용자가 결정한다.
- **노트북 처음부터 실행**: OMEN에는 `p2\.env`가 없어서 9-1절 히트맵이 OpenStreetMap 배경으로 다시 만들어지고, 추적 중인 html 6개가 바뀐다. 13절 생활이동 읽기는 몇 분 걸린다.
- **점검 대기**: 오늘 결과물 3개의 통과/탈락 판정을 기다린다. (1) 노트북 13절, (2) 보완 md, (3) 잔차 지도 html. `verify_report.py`는 노트북 13절과 내용이 겹친다. 남길지 지울지 사용자가 정한다.
- **gram에서 할 일**: 보완 md 내용을 원본 PDF 소스에 반영하고 PDF를 다시 만든다.
- **커밋**: 하지 않았다. 바뀐 것은 `p2\.gitignore`와 노트북(수정), handoff·보완 md·`verify_report.py`(untracked)다.
- 앞 기록의 "다음에 할 일" 중 2(지도 수정), 3(CARTO 키), 5(메모리 옛 경로)는 그대로 남아 있다.

### 추가: 데이터 파악 메모 검토와 다음 분석 질문 (같은 날 밤)
- 사용자가 데이터 파악용 메모를 줬다. 메모의 주제: 생활이동 구조(5세 단위 나이, 출발/도착 구, 성별, H/W/E 이동유형, 평균 이동 시간으로 혼잡도 계산), 시간별 정체, 구·동별 히트맵, 상권과 이용량, 유동인구와 주민등록인구, 인구와 정류장·노선 수, 업종과 인구·유동인구, 도로 총면적과 혼잡도, 야간 노선 지도, 유형별 가장 긴/짧은 노선.
- 메모에서 바로잡을 점
  1. 생활이동은 일자별이 아니라 요일별 월 합산이다. 요일을 비교하려면 하루 평균으로 바꾼다.
  2. 0~9세와 80세 이상은 한 묶음이다.
  3. 평균 이동 시간은 모든 교통수단을 포함하고 10분 단위다. 혼잡도로 쓰려면 같은 구 쌍을 시간대끼리 비교한다.
  4. 생활이동은 구 단위까지만 있다. 동 단위는 버스 승하차와 업종으로만 볼 수 있다.
  5. 도로 면적(외부 데이터, .go.kr 2차 검증 필요)과 노선 유형 열은 데이터에 없다.
- 다음 분석 질문 22개. **굵은 글씨**는 강하게 추천하는 질문이다. 각 질문의 데이터·방법·이유는 `p2\p2_bus_prototype\reports\p2_2026-10-26_작업요약.md` 3절에 있다.
  - 정량: **Q1 행정동 단위로 내리기(n 25 → 약 420)** / Q2 종로·중구 제외 민감도 / Q3 구×시간대 버스 분담 / **Q4 같은 구 쌍 시간대별 지연 지수** / Q5 업무지구·주거지구 지수 / Q6 정류장·노선당 인구 / Q7 유형별 노선 길이·km당 승차·굴곡도 / Q8 도로 면적 대비 지연(외부 데이터)
  - 노선 형성: **Q9 구 쌍 수요 대비 직결 노선 부족** / **Q10 광진·성동 = 지하철 대체인가** / **Q11 강동구 동 단위 분해** / Q12 노선 중복 구간 재배치·증편 / **Q13 심야 수요 대비 N버스 공백** / Q14 경기 연계 / Q15 중앙차로 정류장
  - 타겟층: **Q16 구별 연령×시간대 이동 프로필** / Q17 20~34세 심야 비중(H5 다시) / Q18 65세 이상 구 안 이동 / Q19 10대 하교·학원 / Q20 통근 vs 생활 이동유형 / Q21 여성 늦은 밤 도착 / Q22 동 단위 상권과 저녁 하차
  - 추천 순서: Q1·Q16 표 먼저 → Q10 → Q9 → Q11 → Q13
- 작업 요약 문서 `reports\p2_2026-10-26_작업요약.md`를 만들었다(오늘 한 일, 재검증 결과, 질문 목록, 남은 결정). 통과/탈락 점검 대기 목록에 추가한다. 점검 대기는 모두 4개다: 노트북 13절, 보완 md, 잔차 지도, 작업요약 md.

## 2026-10-26 진행 기록 (3) (OMEN 16, 같은 세션 이어서)

### 한 일
1. **1차 보고서 원본 md**: 사용자가 gram에서 `reports\p2_버스수요분석_자료분석.md`를 가져왔다. 이 파일에 다음을 반영했다.
   - 보완 md 내용을 넣었다(6·7·8-2·8-3·10절, 새 11절).
   - 노트북 10절로 초안 숫자를 대조해 오류 4곳을 고쳤다(일요일 57% → 56%, 주말/평일 0.67~0.89 → 0.57~0.76, 강동 정류장당 노선 수 "최저" → 성동 다음, 강일·고덕 서술 → 지하철역 연결 정류장).
   - 계산 기준을 밝혔다(가상 정류장 포함, 수도권 유입 비중의 분모, 업종 상관을 택시·용달로 나눔). 대조 표는 11-6절에 있다.
2. **PDF 만들기**
   - md → HTML → Edge headless 인쇄로 만든다(원본 PDF도 Chromium 인쇄). 변환기는 scratchpad의 `md_to_pdf.py`이고, 표준 라이브러리만 쓴다.
   - 2차 보고서 PDF는 `reports\`에 넣었다.
   - **1차 PDF는 `reports\`의 파일이 다른 프로그램에서 열려 있어 덮어쓰지 못했다.** 새 파일은 scratchpad `pdf_out\`에 있다.
3. **노트북 `01_정류장_유동량_지도.ipynb`** (109셀)
   - 10절 데이터 개요·품질 점검을 넣었다(보고서 4~7절 숫자 재계산). 생활이동 집계 `mv_all`·`mv_type`은 14절 이후에서도 쓴다.
   - 13-1절에 "ARS는 서울 번호인데 좌표는 서울 밖" 정류장 목록 출력을 덧붙였다.
   - 14~20절을 넣었다: Q1·Q16 기본 표, 15 정량(Q2·Q3·Q4·Q5·Q7·Q8), 16 노선 형성(Q9~Q13), 17 타겟층(Q18·Q20·Q22), 18 흐름 표, 19 행정동 시간대 승하차 지도, 20 결과 요약.
   - 맨 앞에 "이 노트북 읽는 법" 표 1개와 단계 머리 셀 5개를 넣었다(1단계 1~5, 2단계 6~9, 3단계 10~13, 4단계 14~17, 5단계 18~20).
   - 테스트 러너(scratchpad `nb_runner.py --as-is`)로 노트북을 처음부터 실행해 **72초, 오류 없음**을 확인했다. 출력은 노트북에 저장하지 않았다.
4. **2차 보고서** `reports\p2_버스수요분석_2차보고서.md`·`.pdf`(9쪽)
   - 1페이지는 1차 요약이고, 이어서 결론, 기본 표, 질문별 결과, 흐름(Q1·Q16 → Q10 → Q9 → Q11 → Q13)과 제안, 지도, 한계 순서다.
5. **새 지도 2개**(`outputs\`, gitignore 대상): `01_심야노선_지도.html`, `01_행정동_시간대별_승하차지도.html`
   - 동 단위 지도로 그렸다. 생활이동은 구 단위까지만 있어서, 정류장 좌표 → 행정동으로 버스 승하차를 모았다.
   - 승차/하차/합계 버튼과 시간 슬라이더를 한 화면에 넣었다.
6. **주요 결과**
   - 1순위 후보는 강동구다(노선 수 최저, 출근 버스 몫 하위, 역 접근성 중앙값 아래, 심야 공백 1위). 강동 → 용산, 노원 → 강동은 버스·지하철 모두 직결이 없다. 강동구 안에서는 천호2동(노선 1개당 승차 서울 4위)이 1순위다.
   - 성동구는 지하철 대체 여지가 크다(역 500m 안 정류장 72%).
   - 1차 결론은 종로·중구를 빼도 유지된다.
   - Q4: 생활이동의 출근 시간 평균 이동 시간이 낮보다 짧다(0.93). 도로 혼잡 지표로는 한계가 있고, 퇴근 지연을 쓴다.
   - Q12(구간 2×2)는 방법의 한계로 결론을 내지 못했다.

### 남은 것 / 결정할 것
- 1차 PDF: 열려 있는 PDF를 닫은 뒤 scratchpad `pdf_out\p2_버스수요분석_자료분석.pdf`를 `reports\`로 복사한다.
- **데이터 승인이 필요한 것**(.go.kr 2차 검증 후):
  - 2022년 4월 지하철 승하차(Q10)
  - 2022년 기준 지하철역 좌표(강일역 등 누락 보완)
  - 구별 도로 면적(Q8)
- Q12는 도로 축·격자 단위로 다시 해야 한다.
- 결과물 점검 대기:
  - 앞 기록의 4개: 노트북 13절, 보완 md, 잔차 지도, 작업요약 md
  - 이번에 추가된 것: 노트북 10·14~20절과 안내 셀, 1차 보고서 md·PDF 수정본, 2차 보고서 md·PDF, 지도 2개
- 보완 md(`..._보완_2026-10-26.md`)는 1차 md에 반영되어 내용이 겹친다. 지울지 정한다.
- scratchpad 도구(`md_to_pdf.py`, `nb_cells.py`, `nb_runner.py`)는 이 세션 임시 폴더에 있다. 다른 세션이나 gram에서 쓰려면 리포(예: `p2\tools\`)로 옮길지 정한다.
- 앞 기록의 남은 것도 그대로다: 추적 중인 html 6개(`git rm --cached`), `bus_hourly_2022.zip`, `verify_report.py`, 커밋.

## 2026-10-26 진행 기록 (4) (같은 세션, 데이터 추가)

### 사용자 지시 (메모리에 저장)
- 로컬 Claude Code에서는 결과물 통과/탈락 점검을 묻지 않는다. 라이브러리에 올릴 수 없기 때문이다(`local-no-review-gate`).
- 보고서 PDF는 덮어쓰지 않고 버전과 날짜를 붙여 저장한다(`version-dont-overwrite`).

### 한 일
1. **데이터 다운로드**: .go.kr 2차 검증을 했다. 최종 호스트, `urllib` 인증서 검증, 포털 페이지 파일 목록 대조를 모두 확인했다. 받은 파일은 `rawfiles\`에 있고 gitignore 대상이다.
   - `CARD_SUBWAY_MONTH_2022.csv`: 서울 열린데이터광장 OA-12914, seq 113, `datafile.seoul.go.kr`의 `nio_download.do`에 POST(`infId`, `seq`, `infSeq=3`)로 받았다.
   - `전국도시철도역사정보표준데이터.csv`: 공공데이터포털 15013205. `/download/columList.json?pk=15013205` 다음에 `/download/standard.json`(page=1)으로 받았다.
   - `2022년말_기준_도로현황조서(원본)_최종.zip`: 국토교통 통계누리 `/portal/common/downLoadFile.do`. `.gitignore`에 `**/rawfiles/*도로현황조서*.zip`을 추가했다.
   - 다운로드 스크립트는 scratchpad의 `fetch_data.py`다.
2. **노트북**(110셀, 처음부터 190초, 오류 없음)
   - 15-6 Q8: 도로현황조서의 서울 특별시도·구도 차로별 연장을 표준 라이브러리로 xlsx를 읽어 차로-km 밀도로 만들고, 지연 지수와 비교했다.
   - 16-2 Q10: 2022년 4월 지하철 승차와 역 좌표 보충(p1 수도권 → 표준데이터 → 같은 이름 버스정류장 평균; 강일역)을 넣고, 버스+지하철 잔차를 계산했다.
   - 18절 흐름 표, 20절 요약, 안내 셀도 갱신했다.
3. **결과**
   - Q10: 지하철을 더하면 상관이 0.57 → 0.88로 오른다. 광진 -0.52 → -0.15, 성동 -0.48 → -0.13으로 지하철 대체가 확인됐다. 강동은 -0.56 → -0.49로 여전히 최저다. 양천(-0.35)이 새 후보로 나왔다. 지하철 몫과 버스 잔차는 ρ = -0.58(p = 0.003)이다.
   - Q8: 차로-km 밀도와 지연은 관계가 없다(ρ 0.07~0.10). 강동은 "도로 좁음 · 퇴근 지연 큼"이다.
4. **보고서**
   - 2차 보고서 md를 개정했다(결론, Q8 5-6절 신설, Q10, Q11, 흐름 표, 제안 5번 양천, 한계, 11절 데이터 검증 표).
   - PDF는 `reports\p2_버스수요분석_2차보고서_v2_2026-10-26.pdf`(11쪽)와 `reports\p2_버스수요분석_자료분석_v2_2026-10-26.pdf`(1차, 기존 PDF는 그대로 둠)다.

### 받지 못한 데이터 (사용자에게 보고함)
- 구별 도로 면적: `stat.eseoul.go.kr` 통계표 뷰어로만 제공된다. 사용자가 브라우저에서 CSV를 받아야 한다.
- 서울시 역사마스터(OA-21232, Open API `subwayStationMaster`, 784개 역): 서울 열린데이터광장 인증키가 필요하다.
- 신분당선 2022년 승하차: 공개 포털에서 찾지 못했다.
- 버스운행노선 정보(유형·인가대수·배차): 2025년 6월판만 있다.
- 행정동 생활이동(OA-22300): 2023년 1월부터만 있다.

## 2026-10-26 진행 기록 (5) : reports 폴더 정리
- `p2_bus_prototype\reports\`를 `md\`(보고서 md 4개)와 `pdf\`(PDF 4개)로 나눴다. 이 기록의 앞부분에 나오는 `reports\파일명` 경로는 지금은 `reports\md\` 또는 `reports\pdf\` 아래에 있다.
- 노트북(8곳)과 md 문서 안의 경로 참조를 새 위치로 고쳤다. PDF 안에 인쇄된 옛 경로 문구는 그대로다.
- git이 추적하던 원본 1차 PDF(`reports\p2_버스수요분석_자료분석.pdf`)는 PDF 뷰어가 열고 있어 원래 자리에서 지우지 못했다. `reports\pdf\`에 같은 파일(해시 일치)이 있으니, 뷰어를 닫은 뒤 원래 자리 파일을 지운다.

## 2026-10-26 진행 기록 (6) : 서울시 역사마스터 반영
- 사용자가 서울 열린데이터광장에서 `rawfiles\서울시 역사마스터 정보.csv`를 직접 받았다(OA-21232, cp949, 784개 역, 열은 역사_ID·역사명·호선·위도·경도).
  - 강일·남위례·하남시청·하남검단산 좌표가 들어 있다.
  - 겹치는 612개 역에서 p1 좌표와의 차이는 중앙값 24m다. 다만 같은 이름의 다른 역(양평 등)이 있다.
- 노트북 16-2(Q10)의 역 좌표 순서를 바꿨다: 역사마스터 → p1 → 표준데이터 → 버스정류장.
  - 2022년 4월 뒤 개통 노선(신림선, 신분당선 연장2, 별내선, GTX-A)은 뺐다.
  - 승하차와 좌표는 역 이름 + 호선(별칭 표 포함)으로 맞췄다.
  - 같은 이름의 역은 1km 안이면 한 역으로 묶었다.
  - 노트북을 처음부터 실행해 71초, 오류 없음을 확인했다.
- 바뀐 결과: 버스+지하철 상관 0.88 → 0.89, 지하철 몫과 버스 잔차 ρ -0.58 → -0.60(p 0.002), 양천 잔차 -0.35 → -0.27, 서울 안 역 300개, 강동 → 영등포 지하철 직결 2 → 1, 버스·지하철 모두 직결 없는 쌍 32 → 34, 강일동 역 500m 비율 16 → 18%.
  - 강동은 지하철 몫(59%)이 서울 중앙값(52%)보다 높은데도 합친 승차가 최저다.
- 2차 보고서 md를 고치고 `reports\pdf\p2_버스수요분석_2차보고서_v3_2026-10-26.pdf`를 만들었다(v2는 그대로 둠).

---

## 2026-10-27 진행 기록 (OMEN 16, 10-26 세션 이어서)

### 한 일
1. **설명과 확인** (노트북·보고서는 바꾸지 않음)
   - 강동구 1순위의 근거인 "유동인구 대비 버스 승차" 잔차를 설명했다. log(구별 버스 승차)를 log(생활이동 도착 합계)로 회귀한 잔차다. 강동 -0.56은 예상의 약 57%라는 뜻이다.
   - 사용자 질문 "~H(귀가) 도착이 많아서 승차가 적게 보이는 것 아니냐"에 대해, 도착 1건마다 그 구 승차 1건이 생기는 구조(주민의 아침 출발 / 방문자의 귀가 출발)와 구별 출발/도착 비율 0.998~1.001로 설명했다.
     - scratchpad `home_share_check.py`로 확인했다. ~H 도착 비중과 잔차의 상관은 0.05(p 0.81)이고, ~H 비중을 통제해도·출발 기준으로 바꿔도 강동 -0.56~-0.57로 1위다.
     - **사용자 지시로 노트북·보고서에는 넣지 않았다.**
   - 버스 몫(Q3), 지연 지수(Q4) 계산 방법을 설명했다.
     - 버스 몫: 분자는 외부 OA-12913 시간대별 하차, 분모는 교재 생활이동 도착이고 1시간 단위로 짝을 맞췄다. 환승 하차가 섞이는 한계가 있다.
     - 지연 지수: 같은 구 쌍의 인원 가중 평균 이동 시간을 출근 또는 퇴근 ÷ 낮으로 나눈 값이다. **주말이 포함돼 있다**(평일만 다시 계산할지 제안했고 답이 없음).
2. **노트북 누락 점검**
   - 보고서 숫자 가운데 노트북에서 계산하지 않는 것이 10개 있다(좌표 기준 잔차, `*`별 잔차 값, H5 ρ, 토요일만 본 주말/평일 비율, 수도권 유입 다른 분모, 택시+용달 합, 강일·고덕 정류장 순위, 143번 가상 제외 값, 역사마스터-p1 좌표 차이, 다운로드 파일 메타).
   - **사용자 지시로 넣지 않았다.**
3. **`.gitignore` 점검** (고치지 않음, 결정 대기)
   - AI-X 루트에는 `.gitignore`가 없다.
   - p1 4곳: `p1eda`만 `*.html`이 있고, `vibe`는 특정 csv 1개만, `vibe_no_tendency`·`vibe_final`은 둘 다 없다.
   - p2: `*.csv`는 있고, html은 `**/outputs/*.html`만 있다.
   - 이미 git이 추적 중인 파일: p1 CSV 39개, p1 html 1개(`p1eda/subway_heatmap.html`), p2 outputs html 6개.
4. **데이터 폴더 이동**
   - 사용자가 `scheme`·`rawfiles`를 `p2_bus_prototype\`에서 `p2\`로 옮겼다.
   - 노트북 1절 경로를 `SCHEME = BASE.parent / 'scheme'`, `RAW = BASE.parent / 'rawfiles'`로 바꿨다. 안내 셀, `verify_report.py`, 1차·2차 보고서 md의 데이터 위치 문구도 고쳤다.
   - 노트북을 처음부터 실행해 76초, 오류 없음을 확인했다(110셀).
   - `p2\p2_bus_prot2`는 빈 폴더다(사용자가 만든 것).
5. **실수와 수정**
   - 10-26 밤의 노트북 확인 실행(`--as-is`) 때 테스트 러너가 지도를 실제 `p2_bus_prototype\outputs\`에 저장했다. 그래서 git이 추적하는 html 6개가 수정 상태(M)다.
   - 러너는 고쳤다(이후 실행은 scratchpad로 저장).
   - 다시 만든 `01_시간대별_히트맵.html`에는 `p2\.env`의 CARTO 키가 들어 있다(원래 파일에도 키가 있었음). 커밋하면 키가 올라간다.

### 현재 상태 (다음 세션이 알아야 할 것)
- **폴더**
  - `p2\scheme\`(교재), `p2\rawfiles\`(외부 데이터 8개)
  - `p2_bus_prototype\01_정류장_유동량_지도.ipynb`(110셀)
  - `p2_bus_prototype\reports\md\`, `reports\pdf\`, `p2_bus_prototype\outputs\`
- **최신 보고서**
  - 1차: md `reports\md\p2_버스수요분석_자료분석.md`, PDF `reports\pdf\..._v2_2026-10-26.pdf`
  - 2차: md `reports\md\p2_버스수요분석_2차보고서.md`, PDF `reports\pdf\..._v3_2026-10-26.pdf`
  - md는 버전별 사본 없이 한 파일을 고쳐 왔다.
- **결론**
  - 1순위 강동구다(버스+지하철 잔차 -0.49로 최저, 노선 21개로 최저, 심야 공백 1위). 동 단위로는 천호2동이 1순위다.
  - 광진·성동은 지하철 대체로 설명된다. 양천이 새 후보로 나왔다.
- **PDF 변환 도구**는 이 세션 scratchpad에만 있다(`md_to_pdf.py`, `nb_runner.py`, `nb_cells.py`, `fetch_data.py`). 다른 세션에서 PDF를 다시 만들려면 리포로 옮겨야 한다.
- **커밋**은 하지 않았다.

### 마무리 재기록 (같은 날, 사용자 지시 처리)
6. **outputs html 복구** (사용자 위임, 두 번 확인 뒤 실행)
   - 수정된 추적 파일이 6개뿐이고 스테이징된 변경이 없는 것을 확인한 뒤 `git checkout -- p2/p2_bus_prototype/outputs`를 실행했다.
   - 6개가 커밋된 버전(gram에서 만든 것)으로 돌아왔다. 추적하지 않는 새 지도 3개는 그대로다.
7. **csv·html 추적 해제** (사용자 위임, 두 번 확인 뒤 실행)
   - AI-X 루트에 `.gitignore`(`*.csv`, `*.html`)를 새로 만들었다.
   - `git ls-files`로 목록을 뽑고(45개 = p1 csv 38 + p1 html 1 + p2 outputs html 6), `git rm --cached -n` 미리보기도 45개로 같은 것을 확인한 뒤 `git --literal-pathspecs rm --cached`로 실행했다.
   - 실행 후 확인: 스테이징된 삭제 45개, 남은 csv·html 추적 0개, 로컬 파일 45개 모두 있음, 45개 모두 `.gitignore`로 무시됨.
   - **커밋하지 않았다.** 지금 스테이징 영역에는 이 45개만 있다.
   - 앞의 기록에서 p1 CSV를 39개라고 적었는데 정확히는 38개다.
8. **원본 1차 PDF**(`reports\p2_버스수요분석_자료분석.pdf`)는 사용자 지시로 지우지 않고 둔다.
9. **도구를 `p2\tools\`로 옮겼다**(scratchpad에서 복사하고 경로를 고침).
   - 바로 아래: `md_to_pdf.py`, `nb_runner.py`, `fetch_data.py`, `xlsx_peek.py`
   - `checks\`: 보고서 숫자 확인 스크립트 8개
   - `notebook_patches\`: 노트북에 이미 적용한 수정 스크립트 10개
   - `_work\`: 생활이동 집계 캐시 약 44MB, 러너 로그·지도. `p2\.gitignore`에 `tools/_work/`를 추가했다.
   - 사용법은 `p2\tools\README.md`에 있다. 폴더째 지워도 노트북·보고서에는 영향이 없다.
   - 확인 결과:
     - 모든 .py 문법 검사를 통과했다.
     - `checks\home_share_check.py`가 같은 결과를 냈다.
     - `nb_runner.py --as-is`로 노트북을 처음부터 98초, 오류 없이 실행했고, **실제 `outputs\` 지도는 그대로였다**(수정 시각 비교).
     - `md_to_pdf.py`가 `_work`에 PDF를 정상으로 만들었다.
10. **현재 git 상태**
    - 스테이징됨: csv·html 추적 해제 45개
    - 스테이징 안 됨: 노트북·`p2\.gitignore` 수정, 사용자가 옮긴 `p2_bus_prototype\scheme`·`rawfiles`의 옛 위치 삭제
    - 새 파일(추적 안 됨): 루트 `.gitignore`, handoff, `p2\scheme\`, `p2\rawfiles\`, `p2\tools\`, `reports\md\`·`reports\pdf\`, `verify_report.py`, `p2\p2_bus_prot2\`
    - 커밋하려면 옛 위치 삭제와 새 위치 추가를 함께 해야 한다(`git add -A p2` 등). 그 전에 `p2\rawfiles\bus_hourly_2022.zip`(33MB)을 올릴지 정해야 한다.

11. **사용자 결정 반영**
    - zip은 리포에 올리지 않는다. `p2\.gitignore` 규칙을 `**/rawfiles/*.zip`으로 넓혔다(`bus_hourly_2022.zip`, 도로현황조서 zip 모두 무시).
    - md도 버전별 사본을 남긴다(메모리 `version-dont-overwrite` 갱신).
      - 1차: 지금 md로 `pdf\p2_버스수요분석_자료분석_v3_2026-10-27.pdf`를 만들고 `md\..._v3_2026-10-27.md`로 복사했다.
      - 2차: `md\p2_버스수요분석_2차보고서_v3_2026-10-26.md`로 복사했다(v3 PDF와 내용이 같고, PDF에 안 나오는 머리말 한 줄만 다름).
      - 예전 판(1차 v1, 2차 v1·v2)의 md는 남아 있지 않다.

12. **커밋 준비 점검 (스테이징·커밋은 하지 않음)**
    - "새 위치 추가와 함께 커밋"의 뜻: git에는 이동 기록이 따로 없다. 옛 위치 삭제와 새 위치 추가가 한 커밋에 같이 들어가야 rename으로 잡힌다. 삭제만 커밋하면 교재 노트북·PDF가 리포에서 사라지고, 추가만 하면 두 곳에 중복된다.
    - gram에서 pull할 때 지워지는 파일: 새 커밋이 삭제로 기록한 파일만 지워진다(`.gitignore` 때문이 아니라 `git rm --cached`·옛 위치 삭제가 커밋에 들어가기 때문).
      - 지워지는 것: p1 CSV 38개, html 7개, 옛 위치 `bus_hourly_2022.zip`
      - 옮겨지는 것: 교재 노트북 7개와 PDF(`p2\scheme\`로)
      - 그대로인 것: git이 추적한 적 없는 파일(p2 CSV 전부, `.venv`, `.env` 등)
      - 조건: gram이 dc8c228에 있어야 한다. gram에서 그 파일을 고쳤다면 pull이 멈춘다. 지워진 파일은 dc8c228 기록에서 되살릴 수 있다.
      - gram의 p2 CSV는 git으로 오지 않는다. 옛 위치에 있다면 `p2\scheme`·`p2\rawfiles`로 직접 옮기고, OMEN에서 새로 받은 외부 데이터는 직접 복사해야 한다.
      - gram에서 pull 전 확인: `git fetch` 다음 `git diff --name-status --diff-filter=D HEAD origin/main`
    - 사용자가 지워질 파일을 백업했다.
    - 비밀값 점검(키워드 검색): 노트북 저장 출력 28개에 CARTO 키 없음(`cartocdn`은 코드의 `{CARTO_KEY}` 자리 한 곳뿐). `p2\tools`, handoff, `p2_bus_prot2`에도 키·토큰 값 없음.
    - `git add -n .`(미리보기, AI-X 루트에서 실행) 결과: 이미 스테이징된 삭제 45개에 더해 58개.
      - 수정 2: `p2\.gitignore`, 노트북
      - 옛 위치 삭제 9: 교재 노트북 7, 교재 PDF, `bus_hourly_2022.zip`
      - 새 위치 추가 8: `p2\scheme\`의 같은 파일(이동으로 잡힘)
      - 새 파일 39: 루트 `.gitignore`, handoff, `reports\md` 6, `reports\pdf` 6, `verify_report.py`, `p2\tools` 23
      - 확인 필요 1: `p2\p2_bus_prot2\20261026_회의결과.txt`(빈 폴더인 줄 알았는데 이 파일이 있다. 내용은 열어 보지 않았다)
      - 들어가지 않는 것: csv, html, zip, `.env`, `.venv`, `tools\_work`. p1 쪽 새 파일은 없다.
      - 1차 원본 PDF는 `reports\`(추적 중, 지우지 않음)와 `reports\pdf\` 두 곳에 올라간다.

### 다음에 할 일 (사용자 결정 필요)
1. 커밋: 회의결과 txt를 넣을지 정한 뒤 AI-X 루트에서 `git add .` → 커밋. 사용자가 직접 하거나 지시하면 진행한다. CARTO 키 재발급(옛 키는 git 기록에 남아 있음).
2. gram: pull 전에 삭제 목록 확인, pull 뒤 CSV·외부 데이터를 `p2\scheme`·`p2\rawfiles`로 옮기기.
3. 지연 지수(Q4)를 평일만으로 다시 계산할지.
4. 데이터 보완
   - 구별 도로 면적: 서울 통계 통계표에서 수동으로 받는다.
   - 버스 노선 유형: 2025년판을 근사로 쓸지 정한다.
   - 행정동 생활이동: 2023년 4월로 대체할지 정한다.
   - Q12: 도로 축·격자 단위로 다시 한다.

---

## 2026-10-27 진행 기록 (2) (gram 추정 : 컴퓨터 이름 JSGOLD, 경로 `d:\1.workspace\0.python`)

### 시작 상태
- main은 `cce672c`("p1 gitignore수정, p2 gitignore 수정과 새 프로젝트 초안 완성, 회의결과 반영")이고 origin과 같다. 위 기록의 커밋 결정 대기는 이 커밋으로 끝난 것으로 보인다.
- 이 PC의 메모리에는 `memory-sync-ai-x` 하나만 있다. OMEN에서 만든 메모리(`ai-x-rules`, `version-dont-overwrite`, `local-no-review-gate` 등)는 없다. 그래서 이 파일에 적힌 규칙을 따랐다.

### 한 일
1. **외부 데이터 3개 다시 받기** (사용자 지시. `p2\rawfiles\`, gitignore 대상)
   - 받은 파일과 출처
     - `CARD_SUBWAY_MONTH_2022.csv` : OA-12914 seq 113, 13.1MB, cp949, 2022-01-01~12-31. 4월은 30일, 노선 25개, 역 608개
     - `전국도시철도역사정보표준데이터.csv` : 15013205, 898행, 좌표 빈칸 없음
     - `2022년말_기준_도로현황조서(원본)_최종.zip` : 통계누리 hRsId=59, 9.8MB, 손상 없음, 114개 파일
   - .go.kr 2차 검증을 모두 확인했다 : 최종 호스트가 `datafile.seoul.go.kr` · `www.data.go.kr` · `stat.molit.go.kr`이고, urllib 인증서 검증을 통과했고, 포털 페이지에 같은 파일 이름이 있다. 도구는 `p2\tools\fetch_data.py`를 썼다.
   - `bus_hourly_2022.zip`은 받지 않았다. 노트북이 쓰는 4월분 CSV가 이미 있다.
   - OMEN에서 받은 파일과 해시가 같은지는 확인하지 못했다.
2. **새 노트북 `p2\p2_bus_prot2\01_교재데이터_필요구_선별.ipynb`** (24개 코드 셀, 처음부터 87초, 오류 없음, 출력 저장, 470KB)
   - 사용자 지시 : **교재 CSV 5개(`p2\scheme\`)만 쓴다.** 외부 데이터가 필요한 주제는 범주만 두고 분석하지 않는다.
   - 범주 : A 준비 / B 시간대 공백 / C 유동 대비 공급 / D 타겟층 / E 업무·통근 / F 외부 데이터 필요(보류) / G 종합
   - 지정 주제와 선별 결과
     - 1 야간(23~4시) 도착 대비 N버스 : 강동, 송파, 강남, 노원, 강서. N 노선이 0개인 구는 없고, 강동만 1개다.
     - 2 유동 지수 대비 정류장(부족 지수 = 유동 지수 ÷ 정류장 지수) : 중구, 강남, 송파, 광진, 강동
     - 3 65세 이상 낮(10~15시) 이동 대비 마을버스 : 송파, 중구, 동대문, 강동, 강남. 송파는 마을 정류장이 13곳이다.
     - 4 업무 지수(평일 W 도착 ÷ 거주인구) 상위 구 중 정류장 부족 : 중구, 강남, 종로, 영등포(1을 넘는 구가 4개뿐)
   - 추가 주제
     - 5 유동 대비 버스 이용 잔차 : 1차 보고서를 재현했다(r = 0.566, 강동 -0.56).
     - 6 정차 쌍당 승차(증편 후보) : 관악 등
     - 7 10대 학원 시간대 : 학원 종사자와 ρ 0.84
     - 8 서울 밖 유입 대비 경기 연결 노선
     - 9 평일만 다시 계산한 퇴근 지연 : 위 기록 "다음에 할 일" 3번 처리
   - 범주 F(보류) : 10 지하철 대체, 11 고지대, 12 면적·접근 거리, 13 도로 여건, 14 동 단위
   - 종합 : 강동(6개 주제에서 선별), 강남(6개, 지정 1~4 모두), 송파(5), 중구(4), 광진(3). 주제 2·3·7은 점수 상관이 0.80~0.86이라 겹쳐 센다는 점을 적었다.
   - 노선 유형은 교재 승하차 데이터의 번호 규칙으로 나눴다. 이 데이터의 N 노선은 13개다(지난 분석의 경유 자료로는 9개).
3. **보고서** `p2\p2_bus_prot2\reports\md\p2_교재데이터_구선별_보고서_v1_2026-10-27.md`와 `reports\pdf\` 아래 같은 이름의 PDF(5쪽)
   - 노트북은 그대로 두고 따로 썼다(사용자 지시).
   - 숫자는 노트북 출력과 대조했다.
4. **도구 문제** : 이 PC에서 `tools\md_to_pdf.py`가 "PDF 없음" 오류를 낸다. Edge가 프로세스를 끝낸 뒤에 PDF를 쓰는데, 변환기가 그 전에 확인하기 때문이다. 이번에는 만들어진 파일을 직접 복사했다. 도구는 고치지 않았다.

### 현재 상태
- 새 파일(추적 안 됨) : `p2\p2_bus_prot2\01_교재데이터_필요구_선별.ipynb`, `p2\p2_bus_prot2\reports\`
- 이 세션이 바꾸지 않은 변경도 작업 트리에 있다(다른 작업에서 바꾼 것)
  - 루트 `.gitignore`
  - p1 geojson·지하철 좌표 경로를 `p1\rawfiles\`로 바꾼 수정 8개 파일(노트북, 1차 md, `verify_report.py`, `tools\checks` 5개)
  - `p2_bus_prototype\reports\p2_버스수요분석_자료분석.md`(추적 안 됨)
- 노트북 생성·실행 스크립트(`cells_code.py`, `cells_md.py`, `build_nb.py`)는 이 세션 scratchpad에만 있다. 노트북을 다시 만들려면 리포로 옮겨야 한다.
- 커밋은 하지 않았다.

### 다음에 할 일 (사용자 결정 필요)
1. prot2 노트북·보고서를 커밋할지 정한다. 노트북에는 출력이 저장되어 있다(그래프 5장).
2. 범주 F 주제 가운데 먼저 할 것을 고른다. 동 단위(14)와 지하철 대체(10)가 후보 구를 좁히는 데 가장 직접적이다. 이미 받은 외부 데이터를 쓸 수 있다.
3. `md_to_pdf.py`의 PDF 생성 대기 문제를 고칠지 정한다.
4. 빌드 스크립트를 `p2\p2_bus_prot2\tools\` 등으로 옮길지 정한다.
5. 이 PC 메모리에 작업 규칙(`ai-x-rules` 등)을 만들지 정한다.

---

## 2026-10-28 진행 기록 (OMEN 16, **새벽 세션 : KST 약 01:30 ~ 05:55**)

> 이 기록은 2026-10-28 **새벽**에 한 작업을 마지막에 한 번에 정리한 것이다. 같은 날 낮·밤에도 이어서 작업할 예정이므로, 그 기록은 이 아래에 따로 덧붙인다.
> 시작 상태 : main `30961ad`("2차분석_조건별 지역구 탐색", gram 10-27 (2) 작업을 사용자가 gram에서 커밋하고 OMEN에서 pull함). 커밋은 사용자가 한다.

### ★ gram 새 세션이 할 일 (순서대로, 다른 작업보다 먼저)

gram 세션은 git pull 뒤에 이 handoff를 읽는다. 아래 1~6을 순서대로 한다. 명령은 무엇을 하는지 설명하고 사용자 허락을 받은 뒤 실행한다. gram 경로는 `d:\1.workspace\0.python\AI-X`(점)이다.

**1. 규칙을 gram 전역 메모리에 저장한다** (사용자 지시)
- 아래 "규칙" 표의 규칙을 OMEN과 **같은 이름**의 메모리 파일로 만들어, gram의 중심(전역) 메모리 폴더에 둔다.
  - 위치 : `C:\Users\jsgol\.claude\projects\d--1-workspace-0-python\memory\`. 이 handoff 5절에 따르면 gram의 AI-X 폴더 메모리(`…-AI-X\memory`)는 이곳을 가리키는 정션이다.
  - 각 파일은 frontmatter(name, description, metadata.type)와 본문, **Why**, **How to apply**로 쓴다.
  - `MEMORY.md`에 한 줄씩 추가한다.
- gram에서 바꿔 읽을 점이 있는 규칙(예 : `gram-sync-via-git`은 gram에서는 "OMEN 기록이 gram에 있으면 OMEN에서 커밋하고 gram에서 pull한 것")은 표의 오른쪽 칸대로 고쳐 저장한다.
- 이전부터 OMEN에만 있는 기본 규칙(`ai-x-rules`, `explain-before-running`, `version-dont-overwrite`, `local-no-review-gate`, `reply-in-korean`, `memory-check-question` 등)을 gram에도 만들지는 사용자에게 묻는다(gram 10-27 (2) "다음에 할 일" 5번).

**2. 데이터가 gram에 맞게 있는지 확인한다**
- CSV·zip·`p1\rawfiles\`·`p2\rawfiles\dem\`의 zip은 git으로 오지 않는다.
- `d:\1.workspace\0.python\AI-X\p2\.venv\Scripts\python.exe d:\1.workspace\0.python\AI-X\p2\tools\project_tree.py`로 gram 구조도를 출력한다. 이 절 맨 끝의 OMEN 구조도와 비교해 **[무시] 파일 가운데 빠진 것**을 목록으로 사용자에게 알린다.
- 빠지기 쉬운 것과 구하는 법 :

| 위치 | 파일 | 구하는 법 |
|---|---|---|
| `p2\rawfiles\` | `LOCAL_PEOPLE_DONG_2022_상반기.zip` (317,414,056 bytes) | `p2\tools\fetch_data.py people2022h1 <저장 경로>`(.go.kr 2차 검증 포함) 또는 OMEN에서 복사 |
| `p2\rawfiles\` | `도로현황(도로율)_20261028041206.csv` (1,022 bytes) | 아래 "도로 면적 받는 법"대로 사용자에게 안내하거나 OMEN에서 복사 |
| `p2\rawfiles\dem\` | 공개DEM zip 13개 `(B080)공개DEM_<도엽>_img_<연도>.zip` | 로그인이 필요하다. OMEN에서 복사하거나 아래 "DEM 받는 법" |
| `p2\rawfiles\` | 앞 기록의 CSV·zip 8개(정류소 위치·노선별 정류소·시간대별 승하차·지하철 2022·역사마스터·표준데이터·도로현황조서·bus_hourly) | 앞 기록대로 |
| `p2\scheme\` | 교재 CSV 5개 | 교재 자료 |
| `p1\rawfiles\` | geojson, `지하철노선위경도정보2.csv`, 2019년 CSV 7개 | 사용자가 확인함 : gram의 `p1\rawfiles\`는 OMEN과 같은 위치·같은 내용이다 |

- 폴더마다 `README.md`(파일 목록)가 있다 : `p1\rawfiles`, `p2\rawfiles`, `p2\rawfiles\dem`, `p2\tools\_work`, `p2\p2_bus_prototype\outputs`.

**3. 경로를 대조한다** (사용자 지시)
- `p2\tools`의 스크립트 일부는 OMEN 경로 `D:\1_workspace\0.python\AI-X`로 고정되어 있다.
  - 예 : `nb_runner.py` 27행 `NB_REAL`, `checks\home_share_check.py` 20행 `BASE`
- 실행하기 전에 gram 경로와 대조하고, 다르면 그 스크립트를 상대 경로(`Path(__file__).resolve()` 기준)로 바꾼다.
- 다른 스크립트도 `1_workspace`로 검색해 같은 식으로 처리하고, 바꾼 파일은 gram의 handoff 기록에 적는다.
- `notebook_patches\nb_patch*.py`는 이미 적용한 1회용이라 실행하지 않는다.

**4. 노트북이 도는지 확인한다** (데이터가 다 있을 때)

| 노트북 | 확인 명령(p2 가상환경) | OMEN 결과 |
|---|---|---|
| `p2_bus_prototype\01_정류장_유동량_지도.ipynb` | `p2\tools\nb_runner.py --as-is`(지도는 `tools\_work\nb_out\`에만 저장) | 코드 셀 51개, 74초, 오류 0. Q4(평일) 출근 0.946 / 퇴근 1.088, 594쌍 |
| `p2_bus_prot2\02_외부데이터_보완_선별.ipynb` | `p2\p2_bus_prot2\tools\build_nb02.py --test` | 22초, 오류 0. 주제 3 보완 송파·중랑·동대문·강남·강동, (2-1) 서초·중구, (2-2) 관악 |

**5. gram의 도구 스크립트를 리포에 넣어 공유한다** (사용자 지시 : 두 PC의 도구 스크립트는 공유한다)
- gram 10-27 (2) 세션이 scratchpad에만 둔 prot2 01 빌드 스크립트(`cells_code.py`, `cells_md.py`, `build_nb.py`)가 아직 있으면, `p2\p2_bus_prot2\tools\`로 옮기고 `git add`로 추적 목록에 넣는다(커밋은 사용자).
- 그 밖에 gram에서 만든 도구도 같다.

**6. 하루 마무리는 사용자가 지시할 때만, 그날 일을 총괄해서 한다**
- handoff 끝에 `p2\tools\project_tree.py --append <handoff 경로>`로 gram 구조도를 붙인다(마무리 때 맨 마지막).

**도로 면적 받는 법** (통계표 화면에서만 받을 수 있어 사용자가 브라우저로 받는다)
- 서울특별시 시정통계 「도로현황(도로율)」 : https://stat.eseoul.go.kr/statHtml/statHtml.do?orgId=201&tblId=DT_201004_K050002
  - 서울 열린데이터광장 DT201004K050002와 같은 표다.
  - 2차 검증 : 호스트 .go.kr, HTTPS 정상, 교차 확인
- 순서
  1. 분류 : 합계와 25개 구, 항목 : 3개 모두, 시점 : 2022 → "적용" → "통계표조회"
  2. "다운로드" → 일반 다운로드 → "CSV", "셀단위" 체크 → "다운로드"
- 저장 : `d:\1.workspace\0.python\AI-X\p2\rawfiles\`
- 도로율은 도로면적 ÷ 시가화면적이다. 아직 분석에는 쓰지 않았다.

**DEM 받는 법**
- 국토정보플랫폼 국토정보맵(http://map.ngii.go.kr/ms/map/NlipMap.do?tabGb=total)에 로그인 → "간편지도 검색" → 항목 선택(**인덱스** 또는 **영역**) → **"공개DEM"** → 도엽 선택
- 행정구역 "서울특별시"로 고르면 37608 하나만 나온다. 서울은 1:50,000 도엽 **37608(북서)·37612(남서)·37705(북동)·37709(남동)**이 필요하다.
- **분석은 2022년판**, 2025년판은 교차 검증용이다.
- 압축을 풀지 않는다. `.img`는 Windows가 디스크 이미지로 열어 "손상"으로 보이지만 정상이다(ERDAS Imagine 래스터).

### 규칙 (사용자 지시) : gram 세션은 아래를 gram 전역 메모리에 저장한다

| 메모리 이름(OMEN과 같게) | 규칙 | gram에서 바꿔 읽을 점 |
|---|---|---|
| `daily-handoff-routine` | AI-X 작업일의 하루 마무리 : handoff에 `## 날짜 진행 기록`을 덧붙이고, 같은 내용을 날짜 메모리 `ai-x-log-날짜`(시간대가 구분되면 `-dawn` 등)로 남긴다. 아래 규칙들을 함께 지킨다 | gram에는 이 메모리가 없다(10-27 (2) 기준). 새로 만든다 |
| `wrapup-only-when-instructed` | 하루 마무리·handoff 작성은 꼭 필요하거나 사용자가 지시했을 때만 한다. 작업 중간에 handoff에 조각을 덧붙이지 않고, 전체 작업이 끝난 뒤 지시받으면 그날 일을 **총괄해서 한 번에** 정리한다 | |
| `handoff-is-latest` | handoff가 언제나 가장 최신이다. 메모리와 handoff가 다른 것은 정상이고, 다르면 handoff를 따른다 | |
| `dont-edit-past-memories` | 하루 마무리 때 기록한 메모리(날짜 로그·스레드 기록)는 고치지 않는다. 마무리를 한 그 세션이 이어질 때 같은 메모리에 덧붙이는 것은 된다. 새로 알게 된 것은 새 파일로 남긴다 | |
| `gram-sync-via-git` | 다른 PC 세션의 기록·파일이 이 PC에 있으면, 사용자가 그 PC에서 커밋하고 이 PC에서 pull한 것이다. 출처를 따로 확인하지 않는다 | gram에서는 "OMEN 기록·파일이 gram에 있으면 OMEN에서 커밋 → gram에서 pull" |
| `fix-pull-issues-before-push` | handoff는 언제나 git pull **뒤에** 읽힌다. 그래서 "pull 하기 전에 ○○를 하라"는 경고는 쓰지 않는다. 다른 PC가 pull할 때 생길 문제는 **지금 작업 중인 PC에서 해결하고 push**한다 | |
| `handoff-record-untracked-files` | 새로 받거나 만든 파일이 git이 추적하지 않는 타입(csv, zip, html, `_work` 산출물 등)이면 반드시 handoff에 적는다 : 이름, 위치, 크기, 출처·만든 도구, 다른 PC에 필요한지와 구하는 법 | |
| `track-folder-trace-in-git` | 그런 파일을 모으는 하위 폴더를 만들면, 내용물은 빼고 폴더 자체는 git에 올라가게 `README.md`를 둔다. 폴더째 무시 규칙(`dir/`)이면 `dir/*`와 `!dir/README.md`로 바꾼다. **README의 파일 목록은 최신으로 유지**한다(마무리 때 맞춤) | |
| `handoff-project-tree` | **하루 마무리 때마다** handoff에 그 PC의 프로젝트 폴더·파일 전체 구조(파일마다 git 상태·크기, PC·경로·HEAD·파이썬 버전)를 적는다. 넘겨받은 PC가 이전 PC의 환경을 세세하게 알게 하려는 것이다. `p2\tools\project_tree.py --append`를 맨 마지막에 쓴다 | |
| `share-tool-scripts-via-git` | 두 PC가 만든 도구 스크립트는 공유한다. 새 도구는 리포 도구 폴더(`p2\tools\…`, `p2\p2_bus_prot2\tools\` 등)에 두고 `git add`로 추적 목록에 넣는다. scratchpad에만 두지 않는다 | |
| `ask-download-before-substitute` | 가장 품질이 좋고 분석 목적에 맞는 데이터를 받을 수 없으면, 대체 자료를 쓰기 전에 사용자에게 다운로드를 먼저 부탁한다(이름, 받는 곳, 메뉴, 범위, 형식, 저장 위치를 알려 줌) | |
| `data-base-year-2022` | p2 데이터 기준 연도는 2022년이다. 다른 연도판(예 : DEM 2025년판)은 교차 검증·비교용으로만 쓴다 | |

- 그 밖의 지시
  - 사용자가 지우라고 하지 않은 폴더·파일은 지우지 않는다.
  - 새벽처럼 시간대가 구분되는 세션은 기록 제목에 KST 시간대를 적는다.

### 한 일 (KST, 대략)
1. **메모리·handoff 점검** (01:30~02:10)
   - 다른 세션의 메모리 21개를 확인했다.
   - 위 규칙 가운데 `handoff-is-latest`, `gram-sync-via-git`, `dont-edit-past-memories`를 정했다. 수정 금지 범위는 사용자가 "하루 마무리 기록"으로 다시 정했다.
   - 남은 일 가운데 분석·도구·정리 부분을 설명했다.
2. **`md_to_pdf.py` 검토** (실행·수정 안 함)
   - 브라우저(Edge)가 꼭 필요하지는 않다.
   - Edge를 유지하고, Edge가 끝난 직후 PDF를 확인하는 182~185행에 PDF가 생길 때까지 기다리는 몇 줄만 더하기를 권했다(gram 오류의 원인). 고칠지는 사용자 결정이다.
3. **Q4 지연 지수를 평일(21일) 기준으로 전환** (04:15~04:30)
   - 테스트 `p2\tools\checks\q4_weekday_test.py`·`q8_weekday_test.py`로 기존 숫자를 재현했다.
   - `p2\tools\notebook_patches\nb_patch8.py`로 prototype 노트북 셀 79·80·85·89·110을 고쳤다.
   - 처음부터 74초, 오류 없음
   - 결과 : 594쌍, 출근 0.95(513쌍 1 미만), 퇴근 1.09(48쌍). 퇴근 지연 상위 서대문·양천·동작·관악·강동. Q8 ρ 0.06·0.07, 2×2 분류 그대로. 모든 요일 vs 평일 순위 상관 0.96·0.99
4. **2차 보고서 v4 → v5**
   - v4(04:32) : Q4 평일 숫자, 5-6절 차로-km 밀도 최하위에서 v3가 빠뜨린 강북(23.1)을 정정, 12절 개정 기록
   - v5(05:48) : 받아 둔 구별 도로 면적 CSV의 위치를 10·11절에 적었다. 수치는 v4와 같다.
   - 파일 : `p2_bus_prototype\reports\md\…_v4_2026-10-28.md`·`…_v5_2026-10-28.md`, `reports\pdf\` 같은 이름. v3 이하는 그대로다.
5. **외부 데이터**
   - 구별 도로 면적의 위치를 확인했다(위 "도로 면적 받는 법"). 사용자가 CSV를 받았다(04:12).
   - 생활인구 OA-14991 2022년 상반기 zip을 받았다(`fetch_data.py people2022h1` 추가).
     - 최종 호스트 `datafile.seoul.go.kr`, 인증서 검증 통과, 포털 목록 번호 2223
     - 4월 파일은 줄 끝 쉼표 때문에 `index_col=False`로 읽는다.
   - 공개DEM은 사용자가 받았다(`p2\rawfiles\dem\` 13개).
     - 확인 결과 : zip CRC 정상, UTM-K·90m·무압축 f32
     - 2022년판 4개 도엽으로 서울 100m 격자 60,634개 100% 덮음
     - 2022 vs 2025 칸 상관 0.995~0.998
     - 확인 스크립트 : `checks\dem_zip_check.py`, `dem_img_info.py`, `dem_coverage_check.py`
6. **새 노트북 `p2\p2_bus_prot2\02_외부데이터_보완_선별.ipynb`** (교재 + 외부 데이터, 37셀, 커널 실행 22초, 출력 저장, 215KB)
   - 만드는 스크립트 : `p2\p2_bus_prot2\tools\build_nb02.py`(`--test` / `--build`)
   - **1. 주제 3 보완**
     - 교재만 쓴 선별(송파·중구·동대문·강동·강남)을 재현했다.
     - 수요를 낮 65세 이상 생활인구로, 공급을 마을버스 정류장 300m 권역(정류장 500m 안 생활권 100m 격자)으로 바꾸면 **송파·중랑·동대문·강남·강동**이다.
     - 중구는 빠지고(방문 중심, 다른 버스 가까움) 중랑이 들어왔다(마을 정류장 39곳, 생활권 78%가 300m 밖).
   - **2. 고지대 구**
     - 기준 : 생활권 해발 48.2m 이상(상위 25%) 비율이 25%보다 큰 구 9개
     - 이 가운데 유동인구가 많은 구 : 서초·중구·종로·관악·성북
     - **(2-1) 서초·중구**, **(2-2) 관악**. 2025년판 DEM으로도 같다.
7. **새 보고서** `p2\p2_bus_prot2\reports\md\p2_외부데이터_보완선별_보고서.md`(작업용)
   - v1(05:10) : "교재 데이터에 더해 외부 데이터를 사용했다"고 밝혔다.
   - v2(05:48) : 2절 정류장·노선 수 기준, 4-3절 교재 보고서 주제 2와의 비교(중구), 7절 다음 단계를 더했다. 수치는 v1과 같다.
   - 파일 : `…_v1_2026-10-28.md`·`…_v2_2026-10-28.md`, `reports\pdf\` 같은 이름
8. **git 정리** (사용자 지시)
   - `p2\.gitignore` : 기존 `**/rawfiles/*.zip` 아래에 `**/rawfiles/dem/*.zip`을 추가했다(DEM zip 무시).
   - 폴더 흔적 `README.md` 5개(위 ★ 2) : 폴더째 무시하던 두 줄을 같은 범위의 내용물 규칙으로 바꿨다.
     - 루트 `p1/rawfiles/` → `p1/rawfiles/*` + `!p1/rawfiles/README.md`
     - `p2` `tools/_work/` → `tools/_work/*` + `!tools/_work/README.md`
     - 무시되는 파일은 같다.
   - **p1 geojson**
     - 결정 : `p1\rawfiles\`의 1개만 남기고 p1 하위 폴더의 사본은 지운다. 사용자가 gram에서 정했고, handoff에는 여기서 처음 적는다.
     - OMEN에서는 하위 폴더 `rawfiles`가 모두 지워졌다. git이 추적하던 사본 2개는 삭제(D)로 커밋된다.
     - 사용자가 gram의 `p1\rawfiles\`가 OMEN과 같다고 확인해서, pull 문제는 없다.
     - p1 vibe 노트북·`test_추가분석1.py`는 하위 폴더 `./rawfiles/`를 읽어 다시 실행하면 오류가 난다(p1은 끝난 프로젝트라 고치지 않음).
   - **도구 스크립트 11개를 스테이징했다**(`git add`, 사용자 지시 : 도구 공유) : `checks\` 8개, `notebook_patches\nb_patch8.py`, `project_tree.py`, `p2_bus_prot2\tools\build_nb02.py`
9. **새 도구** `p2\tools\project_tree.py`(`--append`로 handoff에 구조도를 붙임). `p2\tools\README.md`에 오늘 도구를 적었다.

### git 상태 (05:50, 커밋 안 함 : 사용자가 확인 후 커밋)
- **스테이징됨(A)** : 도구 스크립트 11개(위 8번)
- **수정(M, 스테이징 안 됨)** : 루트 `.gitignore`, `p2\.gitignore`, 이 handoff, `p2_bus_prototype\01_정류장_유동량_지도.ipynb`, `p2_bus_prototype\reports\md\p2_버스수요분석_2차보고서.md`, `p2\tools\README.md`, `p2\tools\fetch_data.py`
- **삭제(D)** : `p1\aix_beginner_p1_eda_vibe_final\rawfiles\seoul_hangjeongdong_20190403.geojson`, `p1\aix_beginner_p1eda_vibe\rawfiles\seoul_hangjeongdong_20190403.geojson`(위 결정대로)
- **새 파일(??)** : README 5개, `p2_bus_prot2\02_…ipynb`, `p2_bus_prot2\reports\` 보고서 md 3개·pdf 2개, 2차 보고서 v4·v5 md·pdf
- 들어가지 않는 것(무시) : 아래 "git이 추적하지 않는 파일" 표

### 이번 세션에서 받거나 만든, git이 추적하지 않는 파일

| 위치 | 파일 | 크기 | 출처·만든 도구 | 다른 PC에 필요한가 |
|---|---|---:|---|---|
| `p2\rawfiles\` | `LOCAL_PEOPLE_DONG_2022_상반기.zip` | 317,414,056 B | OA-14991, `fetch_data.py people2022h1` | 필요(prot2 02). 받거나 복사 |
| `p2\rawfiles\` | `도로현황(도로율)_20261028041206.csv` | 1,022 B | 사용자(서울시 시정통계) | 아직 안 씀. ★ 도로 면적 받는 법 |
| `p2\rawfiles\dem\` | 공개DEM zip 13개 | 각 약 280KB | 사용자(국토정보플랫폼, 로그인) | 필요(prot2 02 D절). 복사 |
| `p1\rawfiles\` | geojson, `지하철노선위경도정보2.csv`, 2019년 CSV 7개 | 합 약 9MB | 사용자가 p1 하위 폴더에서 모음 | gram에 이미 있음(사용자 확인) |
| `p2\tools\_work\` | `nb_run.log`, `nb_out\` 지도 9개 | 73KB, 32MB | `nb_runner.py --as-is` | 필요 없음(다시 생김) |
| `p2\tools\_work\` | `pdf_v4\`, `pdf_v5\`, `pdf_prot2_v1\`, `pdf_prot2_v2\`(html, pdf, `edge_profile\`) | 각 약 11MB | `md_to_pdf.py` | 필요 없음(PDF는 `reports\pdf\`에 있음) |
| `p2\tools\_work\` | `kernels\aixp2\kernel.json` | 180 B | `build_nb02.py --build` | 필요 없음 |
| `p2\tools\_work\` | `page_OA-14991.html` | 123KB | `fetch_data.py page` | 필요 없음 |
| `p2\tools\_work\` | `project_tree_2026-10-28.md` | 수 KB | `project_tree.py` | 필요 없음 |
| `p2\tools\checks\__pycache__\` | `q4_weekday_test.cpython-314.pyc` | 9.8KB | `q8_weekday_test.py`가 불러올 때 생김 | 필요 없음 |

- 리포 밖(이 세션 scratchpad)에 git pull 재현용 복제본 `sim_pull\`이 있다. 리포와 관계없다.

### 다음에 할 일
1. 사용자 : 확인 후 커밋·push
2. gram : 위 "★ gram 새 세션이 할 일" 1~6
3. 결정 대기
   - 받아 둔 구별 도로 면적 CSV를 Q8(prototype)·주제 13(prot2)에 반영할지
   - `md_to_pdf.py`에 PDF 대기 몇 줄을 더할지(Edge 유지 권장)
4. 앞 기록에서 남은 것
   - CARTO 키 재발급
   - 옛 `aix` 경로 메모리(`p1-eda-vibe-final-workspace`)를 고칠지
   - `memory.bak-20261026` 정리
   - 출처를 모르는 클라우드 세션 2개
   - 노선 유형 2025년판·행정동 생활이동 2023년·Q12 도로 축(이번에는 하지 말라는 지시로 하지 않음)
5. prot2 보류 주제 : 10 지하철 대체, 12 면적·접근 거리, 13 도로 여건, 14 동 단위(외부데이터 보완 보고서 v2 7절)

### 이 PC(DESKTOP-5FIKM03)의 프로젝트 폴더·파일 구조 (하루 마무리 시점, `p2\tools\project_tree.py`)

- 작성 : 2026-10-28 05:50 (KST), PC DESKTOP-5FIKM03, 사용자 jsgold
- 프로젝트 경로 : `D:\1_workspace\0.python\AI-X`
- git : ## main...origin/main, HEAD `30961ad 2차분석_조건별 지역구 탐색`
- p2 가상환경 : `p2\.venv` (Python 3.14.6)
- 항목 수 : 추적 114, 새 파일 15, 삭제됨 2, 무시 74(무시 폴더는 1개로 셈)
- 표시 : [추적] git이 추적 / [새 파일] git이 아직 모름(add하면 올라감) / [무시] .gitignore 대상 / [삭제됨] 추적 중인데 디스크에 없음

```text
AI-X/
  p1/
    aix_beginner_p1_eda_vibe_final/
      rawfiles/
        seoul_hangjeongdong_20190403.geojson  [삭제됨] -
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      main.py  [추적] 101B
      pyproject.toml  [추적] 170B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
    aix_beginner_p1eda/
      .gitignore  [추적] 170B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_개인코딩.ipynb  [추적] 2.1MB
      1.지하철 이용승객 분석 EDA 프로젝트_최종발표용.ipynb  [추적] 11.2MB
      eda_subway.py  [추적] 637B
      extra_analysis_cells.py  [추적] 20.4KB
      main.py  [추적] 90B
      merge_check.py  [추적] 1.8KB
      pyproject.toml  [추적] 431B
      README.md  [추적] 0B
      subway_heatmap.html  [무시] 4.0KB
      subway_merged.csv  [무시] 11.6MB
      subway_merged_fixed.csv  [무시] 11.6MB
      subway_raw.csv  [무시] 8.9MB
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 417.2KB
    aix_beginner_p1eda_vibe/
      .mplconfig/
        fontlist-v3.11.0.json  [추적] 151.4KB
      rawfiles/
        seoul_hangjeongdong_20190403.geojson  [삭제됨] -
      .env  [추적] 0B
      .gitignore  [추적] 214B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_vibe.ipynb  [추적] 2.3MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_3주차.ipynb  [추적] 1.5MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_보정전.ipynb  [추적] 1.2MB
      CLAUDE.md  [추적] 409B
      fix_seoul_station.py  [추적] 3.3KB
      main.py  [추적] 95B
      pyproject.toml  [추적] 309B
      q7_cell100.md  [추적] 4.1KB
      q7_cell98.md  [추적] 1.0KB
      q7_insight.md  [추적] 4.2KB
      README.md  [추적] 6.9KB
      recalc_q7_seoul.py  [추적] 3.0KB
      seoul_pattern.py  [추적] 5.8KB
      subway_eda.py  [추적] 8.7KB
      subway_raw.csv  [무시] 8.1MB
      subway_raw_보정후.csv  [무시] 8.1MB
      test_추가분석1.py  [추적] 21.9KB
      uv.lock  [추적] 217.6KB
      verify_insights.py  [추적] 1.7KB
      verify_seoul_fix.py  [추적] 3.2KB
    aix_beginner_p1eda_vibe_no_tendency/
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트.ipynb  [추적] 5.1MB
      main.py  [추적] 99B
      pyproject.toml  [추적] 387B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 237.8KB
      지하철 이용승객 분석 EDA 보고서.pdf  [추적] 1.9MB
    rawfiles/
      201901~201906동별연령별인구수데이터(5세단위).csv  [무시] 1.8MB
      CARD_SUBWAY_MONTH_201901.csv  [무시] 928.0KB
      CARD_SUBWAY_MONTH_201902.csv  [무시] 836.4KB
      CARD_SUBWAY_MONTH_201903.csv  [무시] 929.7KB
      CARD_SUBWAY_MONTH_201904.csv  [무시] 900.8KB
      CARD_SUBWAY_MONTH_201905.csv  [무시] 930.5KB
      CARD_SUBWAY_MONTH_201906.csv  [무시] 898.4KB
      README.md  [새 파일] 1.1KB
      seoul_hangjeongdong_20190403.geojson  [무시] 847.7KB
      지하철노선위경도정보2.csv  [무시] 50.2KB
  p2/
    .venv/  [무시 : 가상환경, 내용 생략]
    p2_bus_prot2/
      reports/
        md/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.md  [추적] 15.8KB
          p2_외부데이터_보완선별_보고서.md  [새 파일] 20.0KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.md  [새 파일] 18.2KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.md  [새 파일] 20.0KB
        pdf/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.pdf  [추적] 315.7KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.pdf  [새 파일] 352.6KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.pdf  [새 파일] 370.4KB
      tools/
        build_nb02.py  [추적] 47.7KB
      01_교재데이터_필요구_선별.ipynb  [추적] 469.8KB
      02_외부데이터_보완_선별.ipynb  [새 파일] 215.2KB
      20261026_회의결과.txt  [추적] 167B
    p2_bus_prototype/
      outputs/
        01_구별_유동대비승차_잔차지도.html  [무시] 935.3KB
        01_상위20퍼센트_MST_연결.html  [무시] 6.8MB
        01_상위20퍼센트_노선.html  [무시] 4.0MB
        01_상위20퍼센트_노선순서_연결.html  [무시] 8.7MB
        01_시간대별_격자지도.html  [무시] 572.0KB
        01_시간대별_히트맵.html  [무시] 5.8MB
        01_심야노선_지도.html  [무시] 994.5KB
        01_정류장_일평균유동량_지도.html  [무시] 3.5MB
        01_행정동_시간대별_승하차지도.html  [무시] 1.1MB
        README.md  [새 파일] 964B
      reports/
        md/
          p2_2026-10-26_작업요약.md  [추적] 14.7KB
          p2_버스수요분석_2차보고서.md  [추적] 38.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.md  [추적] 35.8KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.md  [새 파일] 38.1KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.md  [새 파일] 38.6KB
          p2_버스수요분석_자료분석.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_v3_2026-10-27.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_보완_2026-10-26.md  [추적] 3.0KB
        pdf/
          p2_버스수요분석_2차보고서.pdf  [추적] 459.4KB
          p2_버스수요분석_2차보고서_v2_2026-10-26.pdf  [추적] 515.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.pdf  [추적] 520.0KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.pdf  [새 파일] 544.5KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.pdf  [새 파일] 548.0KB
          p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
          p2_버스수요분석_자료분석_v2_2026-10-26.pdf  [추적] 643.3KB
          p2_버스수요분석_자료분석_v3_2026-10-27.pdf  [추적] 643.2KB
        p2_버스수요분석_자료분석.md  [추적] 34.7KB
        p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
      01_정류장_유동량_지도.ipynb  [추적] 242.0KB
      verify_report.py  [추적] 15.2KB
    rawfiles/
      dem/
        (B080)공개DEM_37607_img_2025.zip  [무시] 284.5KB
        (B080)공개DEM_37608_img_2022.zip  [무시] 282.2KB
        (B080)공개DEM_37608_img_2025.zip  [무시] 282.8KB
        (B080)공개DEM_37612_img_2022.zip  [무시] 285.1KB
        (B080)공개DEM_37612_img_2025.zip  [무시] 285.3KB
        (B080)공개DEM_37705_img_2022.zip  [무시] 281.1KB
        (B080)공개DEM_37705_img_2025.zip  [무시] 281.1KB
        (B080)공개DEM_37706_img_2022.zip  [무시] 280.0KB
        (B080)공개DEM_37706_img_2025.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2022.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2025.zip  [무시] 280.3KB
        (B080)공개DEM_37710_img_2022.zip  [무시] 278.4KB
        (B080)공개DEM_37710_img_2025.zip  [무시] 278.6KB
        README.md  [새 파일] 1.1KB
      2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv  [무시] 12.9MB
      2022년각월1일기준_서울시노선별정류소정보.csv  [무시] 37.5MB
      2022년각월1일기준_서울시버스정류소위치정보.csv  [무시] 9.7MB
      2022년말_기준_도로현황조서(원본)_최종.zip  [무시] 9.4MB
      bus_hourly_2022.zip  [무시] 32.3MB
      CARD_SUBWAY_MONTH_2022.csv  [무시] 12.5MB
      LOCAL_PEOPLE_DONG_2022_상반기.zip  [무시] 302.7MB
      README.md  [새 파일] 2.0KB
      도로현황(도로율)_20261028041206.csv  [무시] 1022B
      서울시 역사마스터 정보.csv  [무시] 39.4KB
      전국도시철도역사정보표준데이터.csv  [무시] 203.1KB
    scheme/
      0. Tutorial.ipynb  [추적] 132.3KB
      1.1 bus_station.csv  [무시] 320.7KB
      1.1 BUS_STATION_BOARDING_MONTH_202204.csv  [무시] 107.0MB
      1.1 데이터 불러오기 및 분석(EDA)_1차_버스정류장데이터.ipynb  [추적] 17.0KB
      1.2 seoul_moving_month_4.csv  [무시] 1.3GB
      1.2 데이터 불러오기 및 분석(EDA)_1차_유동인구데이터.ipynb  [추적] 14.5KB
      1.3 seoul_people.csv  [무시] 2.6KB
      1.3 데이터 불러오기 및 분석(EDA)_1차_주민등록데이터.ipynb  [추적] 7.0KB
      1.4 business_type.csv  [무시] 39.5KB
      1.4 데이터 불러오기 및 분석(EDA)_1차_업종등록데이터.ipynb  [추적] 8.5KB
      1.5 데이터 불러오기 및 분석(EDA)_1차_데이터 분석.ipynb  [추적] 8.9KB
      2.1 조별 제출물_00반_00조.ipynb  [추적] 69.5KB
      상명대_AI+X_서울버스수요분석 강의교재.pdf  [추적] 2.6MB
    tools/
      _work/
        kernels/  [무시 폴더 : 파일 1개, 180B]
        mplconfig/  [무시 폴더 : 파일 1개, 151.4KB]
        nb_out/  [무시 폴더 : 파일 9개, 32.3MB]
        pdf_check/  [무시 폴더 : 파일 246개, 22.3MB]
        pdf_prot2_v1/  [무시 폴더 : 파일 246개, 11.1MB]
        pdf_prot2_v2/  [무시 폴더 : 파일 246개, 7.2MB]
        pdf_v3/  [무시 폴더 : 파일 248개, 11.5MB]
        pdf_v4/  [무시 폴더 : 파일 246개, 11.4MB]
        pdf_v5/  [무시 폴더 : 파일 246개, 11.4MB]
        cache_10-3a.pkl  [무시] 34.7MB
        cache_mv_agg.pkl  [무시] 9.2KB
        mv_all_cache.pkl  [무시] 9.1MB
        nb_run.log  [무시] 73.1KB
        page_OA-14991.html  [무시] 120.5KB
        project_tree_2026-10-28.md  [무시] 11.8KB
        README.md  [새 파일] 1.4KB
      checks/
        __pycache__/  [무시 : 캐시, 생략]
        dem_coverage_check.py  [추적] 9.3KB
        dem_img_info.py  [추적] 4.0KB
        dem_zip_check.py  [추적] 2.1KB
        env_check.py  [추적] 488B
        home_share_check.py  [추적] 3.6KB
        inspect_dl.py  [추적] 987B
        master_probe.py  [추적] 2.9KB
        nb10_diag.py  [추적] 8.9KB
        nb10_test.py  [추적] 16.8KB
        nb13_test.py  [추적] 13.4KB
        peek_ext_data.py  [추적] 1.6KB
        peek_lp.py  [추적] 922B
        q4_weekday_test.py  [추적] 5.2KB
        q8_weekday_test.py  [추적] 6.3KB
        subway_probe.py  [추적] 1.4KB
        subway_probe2.py  [추적] 1.5KB
      notebook_patches/
        __pycache__/  [무시 : 캐시, 생략]
        nb_cells.py  [추적] 75.0KB
        nb_guide.py  [추적] 4.9KB
        nb_insert.py  [추적] 1.6KB
        nb_patch2.py  [추적] 16.7KB
        nb_patch3.py  [추적] 3.4KB
        nb_patch4.py  [추적] 8.8KB
        nb_patch5.py  [추적] 2.0KB
        nb_patch6.py  [추적] 942B
        nb_patch7.py  [추적] 1.7KB
        nb_patch8.py  [추적] 3.9KB
        reorg_reports.py  [추적] 1.7KB
      fetch_data.py  [추적] 4.6KB
      md_to_pdf.py  [추적] 8.6KB
      nb_runner.py  [추적] 5.1KB
      project_tree.py  [추적] 5.3KB
      README.md  [추적] 4.0KB
      xlsx_peek.py  [추적] 2.5KB
    .env  [무시] 60B
    .gitignore  [추적] 899B
    pyproject.toml  [추적] 311B
    uv.lock  [추적] 247.1KB
  .gitignore  [추적] 792B
  2026-10-26_p2_handoff_Omen16.md  [추적] 58.0KB
  README.md  [추적] 6B
```

---

## 2026-10-28~29 진행 기록 (gram JSGOLD, `d:\1.workspace\0.python\AI-X`, **10-28 KST 약 05:58~06:15, 10-29 KST 약 16:50~18:45**)

> 한 세션이 10-28 새벽에 시작해 10-29 낮에 이어졌다. 그날 일을 마지막에 한 번에 정리했다.
> 시작 상태 : main `b5d8b7d`("2차 분석_외부데이터 사용 및 기존 교재데이터만 사용 분석내용 수정", OMEN 10-28 새벽 작업을 사용자가 커밋·push하고 gram에서 pull함). 10-29에 `git fetch`로 다시 확인했을 때도 원격에 새 커밋은 없었다. 커밋은 사용자가 한다.

### 한 일
1. **위 "★ gram 새 세션이 할 일" 1~5** (10-28 06:00경)
   - ★1 규칙 메모리 : 규칙 표의 12개를 OMEN과 같은 이름으로 gram 중심 메모리(`C:\Users\jsgol\.claude\projects\d--1-workspace-0-python\memory\`)에 만들었다. `gram-sync-via-git`은 gram 기준으로 바꿔 읽었다. 기본 규칙 5개(`ai-x-rules`, `explain-before-running`, `version-dont-overwrite`, `local-no-review-gate`, `reply-in-korean`)는 10-29에 사용자 지시로 handoff 내용을 바탕으로 만들었다. **`memory-check-question`은 handoff에 이름만 있고 내용이 없어 만들지 않았다**(사용자 : OMEN에서 자세히 검토).
   - ★2 데이터 : 처음에는 생활인구 zip, 도로율 CSV, DEM 13개가 없었다. 10-29에 모두 채웠다(아래 4번). 지금 OMEN 대비 없는 것은 `bus_hourly_2022.zip`(노트북이 안 씀)과 지도 html(노트북을 실행하면 생김)뿐이다.
   - ★3 경로 : `1_workspace`로 고정된 **17개 파일**을 `Path(__file__).resolve()` 기준 상대 경로로 바꿨다. 두 PC 모두에서 그대로 돈다.
     - `p2\tools\nb_runner.py`(`NB_REAL`)
     - `p2\tools\checks\` 8개 : `home_share_check.py`, `inspect_dl.py`, `master_probe.py`, `nb10_diag.py`, `nb10_test.py`, `nb13_test.py`, `subway_probe.py`, `subway_probe2.py`(빠져 있던 `from pathlib import Path`도 더함)
     - `p2\tools\notebook_patches\` 8개 : `nb_guide.py`, `nb_insert.py`, `nb_patch3.py`, `nb_patch5.py`, `nb_patch6.py`, `nb_patch7.py`, `nb_patch8.py`, `reorg_reports.py`(1회용이라 실행하지 않음)
   - ★4 노트북 : prototype `nb_runner.py --as-is` 코드 셀 51개, 185초, 오류 0. Q4(평일) 594쌍, 출근 0.946 / 퇴근 1.088로 OMEN과 같다. prot2 02 `build_nb02.py --test` 62초, 오류 0(데이터를 받은 뒤 10-29). 주제 3 보완 송파·중랑·동대문·강남·강동, (2-1) 서초·중구, (2-2) 관악으로 OMEN과 같다.
   - ★5 도구 공유 : gram 10-27 (2) 세션 scratchpad의 prot2 01 빌드 스크립트를 `p2\p2_bus_prot2\tools\`로 옮겼다 : `build_nb.py`, `cells_code.py`, `cells_md.py`, `dev_run.py`, `mv_cache.py`(gram 고정 경로를 상대 경로로). 다운로드 확인 `check_dl.py`는 `p2\tools\checks\`로. `medians.py`는 아무 일도 하지 않는 일회성 보조 스크립트라 옮기지 않았다.
2. **xhigh 코드 검토**(10-28, 옮긴 스크립트에서 15건) **와 수정**(10-29, 사용자 지시)
   - A1 `dev_run.py` 셀 순서에 `sum_list`가 빠져 종합 셀이 `NameError` → 노트북 순서와 같게 맞춤
   - A2 `check_dl.py` "4월 역 수"가 승차 인원 열을 셈(12268) → `역명`으로 셈(520개, 노선·역 조합 608개. 10-27 (2) 기록의 "역 608개"는 조합 수였다)
   - A3 `build_nb.py` : 셀 오류가 나도 노트북을 덮어쓰고 종료 코드 0, 커널을 이름(`python3`)으로만 찾음 → 실행한 파이썬으로 커널을 띄우고(`build_nb02.py`와 같은 방식), 오류면 저장하지 않고 종료 코드 1
   - A4 `check_dl.py` 인코딩이 모두 실패하면 `NameError` → "읽지 못했다"고 알리고 끝냄
   - C 메모리 누수 : 생활이동 집계 셀이 마지막 청크(약 190만 행)를 커널 전역에 남김 → `del` 추가(`cells_code.py`와 노트북 셀 11)
   - `dev_run.py` : 셀 오류가 나도 종료 코드 0 → 1로 끝나고 멈춘 셀 이름을 출력(사용자 제안은 -1이었으나, 셸마다 255·4294967295로 보여 다른 빌드 도구와 같은 1로 함)
   - **B1** `'*'` 행 비중 : 분자(서울 도착 `*` 행)와 분모(전체 행)의 범위가 달라 8.1%로 낮게 나옴 → 서울 도착 행 수 `n_seoul`을 세어 **11.9%**(19,726,944행 중 2,351,038행)로 고치고, `*` 인원 몫 0.59%도 함께 출력. 결과(선별)에는 영향 없음. `mv_cache.py` 캐시도 `n_seoul`을 담도록 바꿔 다시 만듦
   - **B2** 종합 평균 백분위 : 주제 3·4·7은 점수가 있는 구(13·9·13개)끼리 순위를 매긴다. 사용자 결정대로 **메인은 그대로**(점수 있는 구끼리, 점수 없는 구는 포함하지 않는다는 주석), **25개 구 기준은 참고 열로 계산**해 두고 `PCT_ALL_GU = True`로 바꾸면 정렬·히트맵·상관이 25개 구 기준으로 바뀌게 했다. 범주 G 설명(셀 54)의 "25개 구 안의 백분위" 문장도 고쳤다. 메인 순서는 그대로(강동, 강남, 송파, 중구, 광진 …)
   - **B3** 지정 주제를 `t[0] in '1234'`(첫 글자)로 고름 : 지금은 주제 1~9뿐이라 잘못 분류되는 주제가 없다. 범주 F를 계획대로 `pick('10 지하철 대체', …)`처럼 넣으면 "10"·"12"·"14"가 지정 주제로 들어간다. **고치지 않았다**(범주 F 시작 때 `int(t.split()[0]) <= 4`로 한 줄)
   - prot2 01 노트북을 `build_nb.py`로 다시 빌드했다(코드 셀 24개, 101초, 오류 0). 직전 판과 달라진 셀은 11·12·54·56·57뿐이고 그림 5장 그대로
3. **p1 정리** : p1 하위 프로젝트 폴더의 `rawfiles` 사본 4곳(`p1eda`, `vibe`, `vibe_no_tendency`, `vibe_final`, 파일 30개 모두 `p1\rawfiles\`와 해시가 같음)을 OMEN 구조에 맞춰 지웠다(사용자 지시). gram에만 있는 p1 실행 산출물(html 2, `fig01~05.png`, `vibe\outputs\`, `vibe_no_tendency\subway_raw.csv`, `.venv` 3개)은 두었다.
4. **데이터 받기** (10-29, .go.kr 2차 검증)
   - 공개DEM 13개 : 사용자가 Google Drive 묶음(`Downloads\drive-download-20261027T200705Z-1-001.zip`)으로 가져왔다. 바깥 zip만 풀어 `p2\rawfiles\dem\`에 넣었다(안쪽 zip은 풀지 않음). 이름·크기가 OMEN과 같고 CRC 정상(`checks\dem_zip_check.py`)
   - `LOCAL_PEOPLE_DONG_2022_상반기.zip` : `fetch_data.py people2022h1`. 포털 페이지 최종 호스트 `data.seoul.go.kr`, 받기 `datafile.seoul.go.kr`, 인증서 검증 통과, 포털 목록 `downloadFile('2223')`에 같은 이름. 317,414,056 bytes(OMEN과 같음), zip 검사 정상(2022년 1~6월 CSV 6개)
   - `도로현황(도로율)_20261028041206.csv` : 새 도구 `p2\tools\fetch_road_ratio.py`로 통계표 화면의 조회·다운로드 순서를 따라 받았다(최종 호스트 `stat.eseoul.go.kr`, 인증서 검증 통과). 화면 기본값(소수점 "조회화면과 동일")으로 받아 OMEN 파일과 같은 이름으로 저장했다. **1,025 bytes로 OMEN(1,022 bytes)과 3 bytes 다르다** : gram 파일은 BOM(`ef bb bf`)으로 시작한다. OMEN 파일에 BOM이 없는 것으로 추정한다. 머리글의 단위 표기("도로연장 (m)", "도로면적 (㎡)")가 값(합계 8,328, 86.90)과 맞지 않아 보인다(km, km²로 보임)
5. **02 노트북** : 사용자가 VS Code에서 다시 실행했다(18:03). 오류 없음, 소스·출력 글자·그림이 커밋된 판과 같다. diff는 형식 변경(키 순서, 실행 번호 24~40, 그림 인코딩, 커널 표시 이름)뿐이다. **커밋할 때 사용자가 "형식 변경"이라고 적는다**(되돌리지 않음).
6. **새 도구** : `p2\tools\fetch_road_ratio.py`(위 4번), `p2\tools\compare_tree.py`(handoff의 다른 PC 마지막 구조도와 이 PC 구조도를 비교해 빠진 [무시] 파일을 보여 줌. 새 세션 시작 때 쓴다). `p2\tools\README.md`에 적었다.
7. **메모리** (gram 중심 메모리)
   - 새로 만든 것 : 규칙 12개(★1), 기본 규칙 5개, `one-pc-at-a-time`(사용자는 한 PC 작업이 끝나기 전엔 다른 PC에서 시작하지 않으므로 PC 간 충돌 경고 불필요), `notebook-format-diff-ok`(VS Code 형식 diff는 되돌리자고 하지 않음)
   - 고친 것 : `share-tool-scripts-via-git`(계속 쓸 도구만 옮김, **일회성 판단과 tools 이동은 하루 마무리 때**), `handoff-project-tree`·`daily-handoff-routine`(구조도에서 **그 작업 단계에 새로 받은 데이터 줄에는 받은 스크립트 안내와 데이터 간략 정보**를 덧붙임. 스크립트 내용은 넣지 않음)
8. **도구 일회성 판단** (마무리) : 재사용할 것만 tools로 옮겼다(`fetch_road_ratio.py`, `compare_tree.py`). 이 세션 scratchpad에 둔 일회성 스크립트 : `fix_paths.py`(경로 일괄 치환), `nb_del_line.py`(노트북 한 줄 수정), `nb_locate.py`(B 위치 찾기), `b_numbers.py`(B 설명용 숫자, 지금은 노트북이 직접 출력), `road_form.py`(통계표 폼 조사), `extract_dem.py`(Drive 묶음 풀기), `zip_list.py`(`dem_zip_check.py`와 겹침). gram 10-27 세션 scratchpad의 p1 경로 패치 스크립트(`patch_p1_rawfiles.py`, `scan_paths.py`, `p1run\*`)도 일회성이라 그대로 둔다(사용자 결정).

### git 상태 (10-29 18:45, 커밋 안 함 : 사용자가 확인 후 커밋)
- **스테이징됨(A)** 8개 : `p2_bus_prot2\tools\` 5개(`build_nb.py`, `cells_code.py`, `cells_md.py`, `dev_run.py`, `mv_cache.py`), `p2\tools\checks\check_dl.py`, `p2\tools\fetch_road_ratio.py`, `p2\tools\compare_tree.py`
- **수정(M, 스테이징 안 함)** : 경로를 바꾼 도구 17개(위 ★3), `p2\tools\README.md`, 폴더 README 5개(`p1\rawfiles`, `p2\rawfiles`, `p2\rawfiles\dem`, `p2\tools\_work`, `p2_bus_prototype\outputs`), prot2 01 노트북(B1·B2 재빌드), prot2 02 노트북(형식 변경), 이 handoff
- 새 파일(??)·삭제(D) 없음

### 이번 세션에서 받거나 만든, git이 추적하지 않는 파일

| 위치 | 파일 | 크기 | 출처·만든 도구 | 다른 PC에 필요한가 |
|---|---|---:|---|---|
| `p2\rawfiles\dem\` | 공개DEM zip 13개 | 각 약 285KB | 사용자(Drive 묶음으로 옮김) | OMEN에 이미 있음 |
| `p2\rawfiles\` | `LOCAL_PEOPLE_DONG_2022_상반기.zip` | 317,414,056 B | `tools\fetch_data.py people2022h1` | OMEN에 이미 있음 |
| `p2\rawfiles\` | `도로현황(도로율)_20261028041206.csv` | 1,025 B | `tools\fetch_road_ratio.py` | OMEN에 이미 있음(1,022 B). BOM 차이 확인 |
| `p2\tools\_work\` | `prot2_mv_cache.pkl` | 106,545,517 B | `p2_bus_prot2\tools\mv_cache.py`(약 85초) | OMEN에는 없음. `dev_run.py` 전에 만든다 |
| `p2\tools\_work\` | `kernels\aixp2\kernel.json` | 약 180 B | `build_nb.py`, `build_nb02.py` | 필요 없음(PC마다 다시 생김) |
| `p2\tools\_work\` | `nb_run.log`, `nb_out\` 지도 9개, `mplconfig\` | 73KB, 33MB | `nb_runner.py --as-is` | 필요 없음 |
| `p2\p2_bus_prot2\tools\__pycache__\` | `.pyc` | 수십 KB | 셀 정의 모듈을 불러올 때 생김 | 필요 없음 |

- 리포 밖 : 이 세션 scratchpad의 일회성 스크립트(위 8번), 비교용 노트북 사본, 다운로드 확인 페이지. 리포와 관계없다.

### ★ OMEN 새 세션이 할 일 (명령은 설명하고 허락받은 뒤 실행)
1. `p2\.venv\Scripts\python.exe p2\tools\compare_tree.py 2026-10-26_p2_handoff_Omen16.md`로 아래 gram 구조도와 비교한다. 경로를 바꾼 도구 17개가 OMEN에서도 도는지(예 : `nb_runner.py --as-is`) 확인한다.
2. `p2\rawfiles\도로현황(도로율)_20261028041206.csv`의 맨 앞 3바이트가 `ef bb bf`(BOM)인지 확인한다. gram 파일과 다른 점이 BOM뿐인지 사용자에게 알린다.
3. `memory-check-question` 메모리를 사용자와 자세히 검토한다(gram에는 없음).
4. gram에서 새로 만들거나 고친 규칙 메모리(위 7번 : `one-pc-at-a-time`, `notebook-format-diff-ok`, `share-tool-scripts-via-git`·`handoff-project-tree`·`daily-handoff-routine` 수정)를 OMEN 메모리에도 같게 둘지 사용자에게 묻는다.
5. prot2 01 셀 테스트(`dev_run.py`)를 쓰려면 먼저 `p2_bus_prot2\tools\mv_cache.py`로 캐시를 만든다(옛 캐시는 없음).
6. `p2\.env` : gram 파일(50B, `CARTO_KEYS` 한 줄)과 크기가 다르다. 키 재발급 때 함께 맞춘다.

### 다음에 할 일 / 결정 대기
1. 사용자 : 확인 후 커밋·push(02 노트북은 형식 변경이라고 적음)
2. `build_nb02.py`에도 A3와 같은 문제(셀 오류가 나도 노트북 저장)가 있다. `build_nb.py`·`build_nb02.py` 모두 커널 준비 대기가 `try` 밖이라 커널이 뜨지 않으면 프로세스가 남을 수 있다. 고칠지 정한다.
3. B3 : 범주 F를 시작할 때 한 줄 고친다.
4. prot2 01 보고서 v1(`p2_교재데이터_구선별_보고서_v1_2026-10-27.md` 167행)에도 "25개 구 안의 백분위" 문장이 있다(덮어쓰지 않는 규칙이라 그대로). B1 숫자는 보고서에 없다. v2를 만들지 정한다.
5. gram에만 있는 p1 실행 산출물(위 3번)을 지울지 정한다.
6. 받아 둔 도로율 CSV를 Q8(prototype)·주제 13(prot2)에 반영할지(앞 기록에서 이어짐). 쓸 때는 단위 표기를 확인한다.
7. 앞 기록에서 남은 것 : CARTO 키 재발급, 옛 `aix` 경로 메모리, `memory.bak-20261026` 정리(OMEN), 출처를 모르는 클라우드 세션 2개, prot2 보류 주제 10·12·13·14

### 이 PC(JSGOLD)의 프로젝트 폴더·파일 구조 (하루 마무리 시점, `p2\tools\project_tree.py`)

- 작성 : 2026-10-29 18:30 (KST), PC JSGOLD, 사용자 jsgold
- 프로젝트 경로 : `D:\1.workspace\0.python\AI-X`
- git : ## main...origin/main, HEAD `b5d8b7d 2차 분석_외부데이터 사용 및 기존 교재데이터만 사용 분석내용 수정`
- p2 가상환경 : `p2\.venv` (Python 3.14.4)
- 항목 수 : 추적 137, 새 파일 0, 삭제됨 0, 무시 78(무시 폴더는 1개로 셈)
- 표시 : [추적] git이 추적 / [새 파일] git이 아직 모름(add하면 올라감) / [무시] .gitignore 대상 / [삭제됨] 추적 중인데 디스크에 없음

```text
AI-X/
  p1/
    aix_beginner_p1_eda_vibe_final/
      .gitignore  [추적] 109B
      .python-version  [추적] 5B
      main.py  [추적] 95B
      pyproject.toml  [추적] 163B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
    aix_beginner_p1eda/
      .venv/  [무시 : 가상환경, 내용 생략]
      .gitignore  [추적] 170B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_개인코딩.ipynb  [추적] 2.1MB
      1.지하철 이용승객 분석 EDA 프로젝트_최종발표용.ipynb  [추적] 11.2MB
      eda_subway.py  [추적] 637B
      extra_analysis_cells.py  [추적] 20.4KB
      main.py  [추적] 90B
      merge_check.py  [추적] 1.8KB
      pyproject.toml  [추적] 431B
      README.md  [추적] 0B
      subway_merged.csv  [무시] 11.6MB
      subway_merged_fixed.csv  [무시] 11.6MB
      subway_raw.csv  [무시] 8.9MB
      subway_raw_보정후.csv  [무시] 8.1MB
      subway_station_type_line1.html  [무시] 140.6KB
      subway_station_type_line2.html  [무시] 76.2KB
      uv.lock  [추적] 417.2KB
    aix_beginner_p1eda_vibe/
      .mplconfig/
        fontlist-v3.11.0.json  [추적] 151.4KB
      .venv/  [무시 : 가상환경, 내용 생략]
      outputs/  [무시 폴더 : 파일 13개, 719.4KB]
      .env  [추적] 0B
      .gitignore  [추적] 214B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_vibe.ipynb  [추적] 2.3MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_3주차.ipynb  [추적] 1.5MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_보정전.ipynb  [추적] 1.2MB
      CLAUDE.md  [추적] 409B
      fig01.png  [무시] 55.3KB
      fig02.png  [무시] 55.6KB
      fig03.png  [무시] 25.9KB
      fig04.png  [무시] 27.6KB
      fig05.png  [무시] 19.3KB
      fix_seoul_station.py  [추적] 3.3KB
      main.py  [추적] 95B
      pyproject.toml  [추적] 309B
      q7_cell100.md  [추적] 4.1KB
      q7_cell98.md  [추적] 1.0KB
      q7_insight.md  [추적] 4.2KB
      README.md  [추적] 6.9KB
      recalc_q7_seoul.py  [추적] 3.0KB
      seoul_pattern.py  [추적] 5.8KB
      subway_eda.py  [추적] 8.7KB
      subway_raw.csv  [무시] 8.1MB
      subway_raw_보정후.csv  [무시] 8.1MB
      test_추가분석1.py  [추적] 21.9KB
      uv.lock  [추적] 217.6KB
      verify_insights.py  [추적] 1.7KB
      verify_seoul_fix.py  [추적] 3.2KB
    aix_beginner_p1eda_vibe_no_tendency/
      .venv/  [무시 : 가상환경, 내용 생략]
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트.ipynb  [추적] 5.1MB
      main.py  [추적] 99B
      pyproject.toml  [추적] 387B
      README.md  [추적] 0B
      subway_raw.csv  [무시] 8.3MB
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 237.8KB
      지하철 이용승객 분석 EDA 보고서.pdf  [추적] 1.9MB
    rawfiles/
      201901~201906동별연령별인구수데이터(5세단위).csv  [무시] 1.8MB
      CARD_SUBWAY_MONTH_201901.csv  [무시] 928.0KB
      CARD_SUBWAY_MONTH_201902.csv  [무시] 836.4KB
      CARD_SUBWAY_MONTH_201903.csv  [무시] 929.7KB
      CARD_SUBWAY_MONTH_201904.csv  [무시] 900.8KB
      CARD_SUBWAY_MONTH_201905.csv  [무시] 930.5KB
      CARD_SUBWAY_MONTH_201906.csv  [무시] 898.4KB
      README.md  [추적] 1.3KB
      seoul_hangjeongdong_20190403.geojson  [무시] 847.7KB
      지하철노선위경도정보2.csv  [무시] 50.2KB
  p2/
    .venv/  [무시 : 가상환경, 내용 생략]
    p2_bus_prot2/
      reports/
        md/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.md  [추적] 15.6KB
          p2_외부데이터_보완선별_보고서.md  [추적] 20.2KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.md  [추적] 18.4KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.md  [추적] 20.2KB
        pdf/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.pdf  [추적] 315.7KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.pdf  [추적] 352.6KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.pdf  [추적] 370.4KB
      tools/
        __pycache__/  [무시 : 캐시, 생략]
        build_nb.py  [추적] 5.2KB
        build_nb02.py  [추적] 48.5KB
        cells_code.py  [추적] 31.2KB
        cells_md.py  [추적] 28.7KB
        dev_run.py  [추적] 2.2KB
        mv_cache.py  [추적] 2.5KB
      01_교재데이터_필요구_선별.ipynb  [추적] 475.0KB
      02_외부데이터_보완_선별.ipynb  [추적] 212.3KB
      20261026_회의결과.txt  [추적] 167B
    p2_bus_prototype/
      outputs/
        README.md  [추적] 1.1KB
      reports/
        md/
          p2_2026-10-26_작업요약.md  [추적] 14.7KB
          p2_버스수요분석_2차보고서.md  [추적] 38.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.md  [추적] 35.8KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.md  [추적] 38.1KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.md  [추적] 38.6KB
          p2_버스수요분석_자료분석.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_v3_2026-10-27.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_보완_2026-10-26.md  [추적] 3.0KB
        pdf/
          p2_버스수요분석_2차보고서.pdf  [추적] 459.4KB
          p2_버스수요분석_2차보고서_v2_2026-10-26.pdf  [추적] 515.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.pdf  [추적] 520.0KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.pdf  [추적] 544.5KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.pdf  [추적] 548.0KB
          p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
          p2_버스수요분석_자료분석_v2_2026-10-26.pdf  [추적] 643.3KB
          p2_버스수요분석_자료분석_v3_2026-10-27.pdf  [추적] 643.2KB
        p2_버스수요분석_자료분석.md  [추적] 34.3KB
        p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
      01_정류장_유동량_지도.ipynb  [추적] 242.0KB
      verify_report.py  [추적] 15.2KB
    rawfiles/
      dem/ — 2026-10-29 새로 받음 : 국토지리정보원 공개DEM(90m, ERDAS .img 들어 있는 zip 13개 : 2022년판 6개·2025년판 7개 도엽). 사용자가 Google Drive 묶음으로 옮겨 왔고(받는 법은 `dem/README.md`·handoff "DEM 받는 법"), CRC는 tools의 `dem_zip_check.py`로 확인
        (B080)공개DEM_37607_img_2025.zip  [무시] 284.5KB
        (B080)공개DEM_37608_img_2022.zip  [무시] 282.2KB
        (B080)공개DEM_37608_img_2025.zip  [무시] 282.8KB
        (B080)공개DEM_37612_img_2022.zip  [무시] 285.1KB
        (B080)공개DEM_37612_img_2025.zip  [무시] 285.3KB
        (B080)공개DEM_37705_img_2022.zip  [무시] 281.1KB
        (B080)공개DEM_37705_img_2025.zip  [무시] 281.1KB
        (B080)공개DEM_37706_img_2022.zip  [무시] 280.0KB
        (B080)공개DEM_37706_img_2025.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2022.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2025.zip  [무시] 280.3KB
        (B080)공개DEM_37710_img_2022.zip  [무시] 278.4KB
        (B080)공개DEM_37710_img_2025.zip  [무시] 278.6KB
        README.md  [추적] 1.3KB
      2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv  [무시] 12.9MB
      2022년각월1일기준_서울시노선별정류소정보.csv  [무시] 37.5MB
      2022년각월1일기준_서울시버스정류소위치정보.csv  [무시] 9.7MB
      2022년말_기준_도로현황조서(원본)_최종.zip  [무시] 9.4MB
      CARD_SUBWAY_MONTH_2022.csv  [무시] 12.5MB
      LOCAL_PEOPLE_DONG_2022_상반기.zip  [무시] 302.7MB — 2026-10-29 새로 받음 : 서울 열린데이터광장 OA-14991 행정동 단위 서울 생활인구(내국인) 2022년 1~6월, 월별 CSV 6개(4월 `LOCAL_PEOPLE_DONG_202204.csv` 약 174MB), 317,414,056 bytes. tools의 다운로드 스크립트(`fetch_data.py people2022h1`)로 받음
      README.md  [추적] 2.5KB
      도로현황(도로율)_20261028041206.csv  [무시] 1.0KB — 2026-10-29 새로 받음 : 서울특별시 시정통계 「도로현황(도로율)」 DT_201004_K050002, 2022년 합계+25개 구 × 도로연장·도로면적·도로율, utf-8-sig, 1,025 bytes(OMEN 1,022 bytes, BOM 차이 추정). tools에 넣어 둔 `fetch_road_ratio.py`로 받아 OMEN과 같은 이름으로 저장
      서울시 역사마스터 정보.csv  [무시] 39.4KB
      전국도시철도역사정보표준데이터.csv  [무시] 203.1KB
    scheme/
      0. Tutorial.ipynb  [추적] 132.3KB
      1.1 bus_station.csv  [무시] 320.7KB
      1.1 BUS_STATION_BOARDING_MONTH_202204.csv  [무시] 107.0MB
      1.1 데이터 불러오기 및 분석(EDA)_1차_버스정류장데이터.ipynb  [추적] 17.0KB
      1.2 seoul_moving_month_4.csv  [무시] 1.3GB
      1.2 데이터 불러오기 및 분석(EDA)_1차_유동인구데이터.ipynb  [추적] 14.5KB
      1.3 seoul_people.csv  [무시] 2.6KB
      1.3 데이터 불러오기 및 분석(EDA)_1차_주민등록데이터.ipynb  [추적] 7.0KB
      1.4 business_type.csv  [무시] 39.5KB
      1.4 데이터 불러오기 및 분석(EDA)_1차_업종등록데이터.ipynb  [추적] 8.5KB
      1.5 데이터 불러오기 및 분석(EDA)_1차_데이터 분석.ipynb  [추적] 8.9KB
      2.1 조별 제출물_00반_00조.ipynb  [추적] 69.5KB
      상명대_AI+X_서울버스수요분석 강의교재.pdf  [추적] 2.6MB
    tools/
      _work/
        kernels/  [무시 폴더 : 파일 1개, 180B]
        mplconfig/  [무시 폴더 : 파일 1개, 152.9KB]
        nb_out/  [무시 폴더 : 파일 9개, 32.3MB]
        nb_run.log  [무시] 73.1KB
        prot2_mv_cache.pkl  [무시] 101.6MB
        README.md  [추적] 1.9KB
      checks/
        check_dl.py  [추적] 1.6KB
        dem_coverage_check.py  [추적] 9.5KB
        dem_img_info.py  [추적] 4.1KB
        dem_zip_check.py  [추적] 2.2KB
        env_check.py  [추적] 499B
        home_share_check.py  [추적] 3.6KB
        inspect_dl.py  [추적] 968B
        master_probe.py  [추적] 2.8KB
        nb10_diag.py  [추적] 8.8KB
        nb10_test.py  [추적] 16.5KB
        nb13_test.py  [추적] 13.1KB
        peek_ext_data.py  [추적] 1.7KB
        peek_lp.py  [추적] 941B
        q4_weekday_test.py  [추적] 5.3KB
        q8_weekday_test.py  [추적] 6.4KB
        subway_probe.py  [추적] 1.4KB
        subway_probe2.py  [추적] 1.5KB
      notebook_patches/
        __pycache__/  [무시 : 캐시, 생략]
        nb_cells.py  [추적] 75.0KB
        nb_guide.py  [추적] 4.8KB
        nb_insert.py  [추적] 1.6KB
        nb_patch2.py  [추적] 16.7KB
        nb_patch3.py  [추적] 3.4KB
        nb_patch4.py  [추적] 8.8KB
        nb_patch5.py  [추적] 2.0KB
        nb_patch6.py  [추적] 925B
        nb_patch7.py  [추적] 1.6KB
        nb_patch8.py  [추적] 3.9KB
        reorg_reports.py  [추적] 1.7KB
      compare_tree.py  [추적] 3.4KB
      fetch_data.py  [추적] 4.6KB
      fetch_road_ratio.py  [추적] 5.6KB
      md_to_pdf.py  [추적] 8.6KB
      nb_runner.py  [추적] 5.0KB
      project_tree.py  [추적] 5.4KB
      README.md  [추적] 6.3KB
      xlsx_peek.py  [추적] 2.5KB
    .env  [무시] 50B
    .gitignore  [추적] 899B
    pyproject.toml  [추적] 296B
    uv.lock  [추적] 245.8KB
  .gitignore  [추적] 792B
  2026-10-26_p2_handoff_Omen16.md  [추적] 83.6KB
  README.md  [추적] 6B
```

---

## 2026-10-29 진행 기록 (2) (gram JSGOLD, **KST 약 18:50–19:40**, 같은 세션 이어서)

> 위 "2026-10-28~29 진행 기록"을 마무리한 뒤 같은 세션에서 이어서 한 일이다. 위 기록은 고치지 않고, 바뀐 점은 여기에 적는다. 이 기록부터 범위는 `~` 대신 `–`로 쓴다(메모리 `no-tilde-ranges` : `~`가 한 문단에 두 번이면 취소선이 된다).

### 위 기록에서 바뀐 것
- prot2 01 종합 순위 : 위 기록의 "강동, 강남, 송파, 중구, 광진"은 주제 1의 +1을 빼기 전 순서다. 지금은 **강동, 강남, 송파, 광진, 중구**다(광진 4회·평균 백분위 0.71, 중구 4회·0.63).
- `build_nb02.py --build`는 이제 셀 오류 때 노트북을 저장하지 않고 종료 코드 1로 끝난다(위 "결정 대기 2"의 앞부분).
- 02 노트북은 위 기록 때는 형식 변경뿐이었지만, 이번에 검정 절을 넣어 다시 빌드했으므로 **내용 변경**이다.

### 한 일
1. **주제 1 공백 지수에서 +1 제거** (사용자 지시)
   - 공백 지수 = 야간(23–4시) 도착 ÷ N 노선 수. 이 데이터에는 N 노선이 0개인 구가 없다(1개 1구, 2개 2구, 3개 7구, 4개 5구, 5개 1구, 6개 7구, 9개·10개 각 1구). 0개인 구가 생기면 지수를 무한대로 두고 먼저 선별한다(코드 주석).
   - 선별이 강서 → **광진**으로 바뀌었다(강동·송파·강남·노원·광진). 5위 경계가 촘촘하다(광진 15,483 / 은평 14,961 / 강서 14,709). +1 판과의 순위 상관 0.978, 1–4위는 같다. 0–4시만 써도 상위 5개가 같다(ρ 0.999).
   - 종합 : 광진 3회 → 4회(지정 주제 2개)로 4위, 강서 3회 → 2회. 주제 1·5·8 점수 상관 0.39–0.69.
   - 노트북 마크다운(안내 표, 주제 1 정의·결과, 종합 정리)도 고쳤다. **보고서는 쓰지 않았다**(사용자 지시).
   - 주제 8의 ÷(경기 연결 노선 수 + 1)은 그대로다(결정 대기).
2. **주제 4 업무지구 두 버전** (사용자 지시 : 둘 다 계산하고 결과를 보고 고른다)
   - 버전 A : 업무 지수(평일 직장·학교 도착 ÷ 거주인구) > 서울 전체 0.595 → 업무지구 9개, 선별 중구·강남·종로·영등포
   - 버전 B : prototype 노트북 15-4절 Q5의 출퇴근 지수((7–9시 도착 − 17–19시 도착) ÷ 합, 모든 이동유형·모든 요일) > 0 → 업무지구 4개(중구·종로·강남·금천), 선별 중구·강남. 서초는 −0.0003으로 경계에 걸친다.
   - 종합에는 셀 `t4`의 `WORK_VERSION`(지금 `'A'`)으로 고른 버전을 넣는다. 종합 절의 비교 표(`sum_work`) : 두 버전 모두 상위 5가 같고, 종로 2 → 1회, 영등포 1 → 0회만 바뀐다.
   - 참고 : prototype Q16 군집의 "업무지구형"은 6개 구(종로·중구·금천·영등포·서초·강남)다.
3. **통계 검정과 그래프** (사용자 지시 : prot2 01·02의 가설과 선별이 통계적으로 유의한지, 한눈에 보는 시각자료를 분석 항목 아래에)
   - 공통 도구 : `cells_code.py`의 `'stat_helpers'` 셀(02 빌더도 이 셀을 그대로 불러 넣는다)
     - `supply_test` : log(공급) = a + b·log(수요) 회귀. 전체 = 기울기 t검정·Spearman, 구별 = 외부 스튜던트화 잔차의 한쪽 t검정(자유도 n − 3) + Holm 보정. 회귀는 25개 구로 맞추고, 조건이 있는 주제는 대상 구만 검정한다.
     - `group_test` : 구 안의 단위(동·구 쌍)로 Kruskal-Wallis, 구별 Mann-Whitney U 한쪽 + Holm
     - 그림 `plot_test`(왼쪽 = 회귀선·95% 예측구간 또는 구별 상자 그림, 오른쪽 = 구별 검정 결과), `test_table`(검정 요약 표), `plot_test_summary`(검정 × 구 히트맵, ● 선별, ★ p < 0.05, ★★ Holm 뒤에도 유의)
   - 01 : 방법은 A-7절, 각 주제 결과 아래 "주제 N 검정", 종합 절에 검정 요약 표·히트맵. 02 : 방법은 A-4절, C-4·D-2·D-4·D-5 검정, D-7(고지대와 공급 부족의 상관), F절 한눈에 보기.
   - 01 결과

| 주제 | 전체 관계 | 선별 중 p < 0.05 | Holm 뒤 |
|---|---|---|---|
| 1 야간 N버스 | 유의하지 않음(N 노선이 야간 수요를 따라가지 않음) | 강동 | 없음 |
| 2 유동 대비 정류장 | 유의(b = 0.31) | 중구 | 중구 |
| 3 고령·마을버스 | 유의하지 않음 | 중구, 송파 | 송파 |
| 4 업무지구 A·B | 유의하지 않음. 업무지구의 정류장 부담이 나머지보다 큼 : A p = 0.0007, B p = 0.0021 | 중구 | 중구 |
| 5 유동 대비 버스 이용 | 유의(b = 0.40) | 성동, 광진, 강동 | 없음 |
| 6 노선 승차 부담 | 유의(b = 0.96) | 관악 | 없음 |
| 7 10대 학원 | 유의(b = 0.20) | 광진 | 없음 |
| 8 경기 연결 | 유의하지 않음 | 강서, 강동 | 없음 |
| 9 퇴근 지연 | 구마다 다름(Kruskal p < 0.001), 구 쌍 91%가 퇴근 > 낮 | 양천, 관악 | 양천(선별 밖 동대문도 유의) |

   - 02 결과 : C 마을 정류장 → 중랑·송파(Holm 뒤 송파), C 마을버스 300m 밖(동) → 선별 5개 모두(Holm 뒤 중랑·송파), D-2 고지대(동) → 고지대 9개 중 7개(Holm 뒤 5개), D-4 → 중구 정류장만(노선은 없음), D-5 → 없음, D-7 → "고지대일수록 공급이 부족하다"는 **지지되지 않음**(ρ 0.24–0.53, 양수)
   - 해석 주의(노트북에도 적음) : 구가 25개라 검정력이 낮다. 선별과 검정에 같은 자료를 쓰므로 "선별이 옳은가"가 아니라 "선별된 구의 벗어남이 서울 전체의 흩어짐보다 큰가"를 본다.
4. **노트북 재빌드와 확인** : 01(셀 85, 코드 37, 오류 0, 그림 16, 1.6MB), 02(셀 51, 코드 25, 오류 0, 그림 11, 1.1MB). `verify_nb.py`로 두 노트북이 셀 정의와 같고 검정 셀이 각 항목 아래에 있음을 확인했다. 02는 `build_nb02.py --build`로 다시 만들어 셀 id가 새로 생겼다.
5. **xhigh 검토(15건)와 처리**
   - 고침 : `report()` 음의 기울기 문구("유의한 역관계다"), `compare_tree.py`(PC 이름을 `project_tree.py`와 같은 `COMPUTERNAME`으로, 머리말 뒤 `AI-X/` 블록만 구조도로, stderr 인코딩), `build_nb02.py --build` 오류 때 저장 안 함·종료 코드 1(사용자 지시), `build_nb.py`·`build_nb02.py` stderr 인코딩
   - 메모리에 할 일로 남김 : `build_nb.py` 경로 경고(`build-nb-path-warning`, 사용자 지시)
   - 나머지는 아래 결정 대기
6. **그림 점검 중 고친 것** : 맑은 고딕에 없는 "−" 기호를 그림에서는 "-"로, 구 이름 버그(`replace('구', '')`로 구로구가 "로"가 됨 → 끝의 '구'만 떼는 `short`, 기존 주제 2·4 그림도), 히트맵 기호 ★·진한 칸 흰 글자, 범례를 그림 아래로, 이름표 엇갈림
7. **새 도구**(마무리 때 scratchpad에서 옮김) : `p2_bus_prot2\tools\verify_nb.py`(빌드 뒤 노트북 대조), `p2_bus_prot2\tools\render_figs.py <01|02> <출력 폴더>`(셀을 실행하며 그림을 PNG로 저장). `p2\tools\README.md`에 적었다.
8. **메모리** : `no-tilde-ranges`(범위에 `~`를 쓰지 않는다), `build-nb-path-warning`(할 일)
9. **도구 일회성 판단** : 재사용 = `verify_nb.py`, `render_figs.py`(옮김). 일회성으로 scratchpad에 둔 것 = `annotate_tree.py`(구조도 표시), `nb02_errtest.py`(오류 시험), `nb01_figs.py`·`nb02_figs.py`(`render_figs.py`로 합침)

### git 상태 (19:40, 커밋 안 함 : 사용자가 확인 후 커밋)
- **스테이징됨(A)** 12개 : `p2_bus_prot2\tools\` 7개(`build_nb.py`, `cells_code.py`, `cells_md.py`, `dev_run.py`, `mv_cache.py`, `render_figs.py`, `verify_nb.py`), `p2\tools\checks\check_dl.py`, `p2\tools\compare_tree.py`, `p2\tools\fetch_road_ratio.py` (+ 위 기록 때부터의 것)
- **수정(M)** : 위 기록의 것에 더해 `p2_bus_prot2\tools\build_nb02.py`, 01·02 노트북(검정 추가, 내용 변경), `p2\tools\README.md`
- 새 파일(??)·삭제(D) 없음

### 이번 단계에서 받거나 만든, git이 추적하지 않는 파일
- 새로 받은 데이터 없음. `_work`에 새 파일 없음(`kernels\aixp2\kernel.json`은 빌드 때마다 다시 씀).
- 리포 밖 : scratchpad의 그림 확인 폴더(`render_01`, `render_02`, `figs01`, `figs02`), 일회성 스크립트(위 9번)

### ★ OMEN 새 세션이 할 일 (위 기록 목록 1–6에 더함)
7. 01·02 노트북은 검정 절이 들어간 새 판이다. VS Code에서 다시 불러온 뒤 보고, `p2\.venv\Scripts\python.exe p2\p2_bus_prot2\tools\verify_nb.py`로 셀 정의와 같은지 확인한다.
8. 노트북을 다시 빌드하려면 01은 `build_nb.py p2_bus_prot2/01_교재데이터_필요구_선별.ipynb`(이 경로로만, 메모리 `build-nb-path-warning`), 02는 `build_nb02.py --build`. 셀 테스트(`dev_run.py`)·그림 확인(`render_figs.py 01`) 전에 `mv_cache.py`로 캐시를 만든다.

### 다음에 할 일 / 결정 대기
1. 사용자 : 확인 후 커밋·push(02 노트북은 이번에는 내용 변경)
2. 주제 4 업무지구 버전 A/B 고르기(`WORK_VERSION`)
3. 주제 8의 +1을 뺄지
4. 보고서 : prot2 01 보고서 v1은 지금 노트북과 다르다(주제 1 선별, 종합 4·5위, 업무지구 두 버전, B1·B2, 검정). v2를 쓸지(사용자 : 아직 쓰지 않는다)
5. 파일 속 `~` 범위 표기(노트북 마크다운 11곳, handoff 앞 기록, README 등)를 `–`로 바꿀지
6. 검토에서 남은 것 : `build_nb.py` 경로 경고(메모리), 두 빌더의 커널 준비 대기가 `try` 밖, `supply_test`의 공급 0·구 순서 방어, `fetch_road_ratio.py` 응답 내용 확인, 주제 1 막대의 무한대 값, 중복(`mv_cache.py`와 집계 셀, 두 빌더의 실행부, 셀 순서 두 곳), B3
7. 위 기록의 결정 대기 3–7 그대로

### 이 PC(JSGOLD)의 프로젝트 폴더·파일 구조 (하루 마무리 시점, `p2\tools\project_tree.py`)

- 작성 : 2026-10-29 19:38 (KST), PC JSGOLD, 사용자 jsgold
- 프로젝트 경로 : `D:\1.workspace\0.python\AI-X`
- git : ## main...origin/main, HEAD `b5d8b7d 2차 분석_외부데이터 사용 및 기존 교재데이터만 사용 분석내용 수정`
- p2 가상환경 : `p2\.venv` (Python 3.14.4)
- 항목 수 : 추적 139, 새 파일 0, 삭제됨 0, 무시 78(무시 폴더는 1개로 셈)
- 표시 : [추적] git이 추적 / [새 파일] git이 아직 모름(add하면 올라감) / [무시] .gitignore 대상 / [삭제됨] 추적 중인데 디스크에 없음

```text
AI-X/
  p1/
    aix_beginner_p1_eda_vibe_final/
      .gitignore  [추적] 109B
      .python-version  [추적] 5B
      main.py  [추적] 95B
      pyproject.toml  [추적] 163B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
    aix_beginner_p1eda/
      .venv/  [무시 : 가상환경, 내용 생략]
      .gitignore  [추적] 170B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_개인코딩.ipynb  [추적] 2.1MB
      1.지하철 이용승객 분석 EDA 프로젝트_최종발표용.ipynb  [추적] 11.2MB
      eda_subway.py  [추적] 637B
      extra_analysis_cells.py  [추적] 20.4KB
      main.py  [추적] 90B
      merge_check.py  [추적] 1.8KB
      pyproject.toml  [추적] 431B
      README.md  [추적] 0B
      subway_merged.csv  [무시] 11.6MB
      subway_merged_fixed.csv  [무시] 11.6MB
      subway_raw.csv  [무시] 8.9MB
      subway_raw_보정후.csv  [무시] 8.1MB
      subway_station_type_line1.html  [무시] 140.6KB
      subway_station_type_line2.html  [무시] 76.2KB
      uv.lock  [추적] 417.2KB
    aix_beginner_p1eda_vibe/
      .mplconfig/
        fontlist-v3.11.0.json  [추적] 151.4KB
      .venv/  [무시 : 가상환경, 내용 생략]
      outputs/  [무시 폴더 : 파일 13개, 719.4KB]
      .env  [추적] 0B
      .gitignore  [추적] 214B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_vibe.ipynb  [추적] 2.3MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_3주차.ipynb  [추적] 1.5MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_보정전.ipynb  [추적] 1.2MB
      CLAUDE.md  [추적] 409B
      fig01.png  [무시] 55.3KB
      fig02.png  [무시] 55.6KB
      fig03.png  [무시] 25.9KB
      fig04.png  [무시] 27.6KB
      fig05.png  [무시] 19.3KB
      fix_seoul_station.py  [추적] 3.3KB
      main.py  [추적] 95B
      pyproject.toml  [추적] 309B
      q7_cell100.md  [추적] 4.1KB
      q7_cell98.md  [추적] 1.0KB
      q7_insight.md  [추적] 4.2KB
      README.md  [추적] 6.9KB
      recalc_q7_seoul.py  [추적] 3.0KB
      seoul_pattern.py  [추적] 5.8KB
      subway_eda.py  [추적] 8.7KB
      subway_raw.csv  [무시] 8.1MB
      subway_raw_보정후.csv  [무시] 8.1MB
      test_추가분석1.py  [추적] 21.9KB
      uv.lock  [추적] 217.6KB
      verify_insights.py  [추적] 1.7KB
      verify_seoul_fix.py  [추적] 3.2KB
    aix_beginner_p1eda_vibe_no_tendency/
      .venv/  [무시 : 가상환경, 내용 생략]
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트.ipynb  [추적] 5.1MB
      main.py  [추적] 99B
      pyproject.toml  [추적] 387B
      README.md  [추적] 0B
      subway_raw.csv  [무시] 8.3MB
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 237.8KB
      지하철 이용승객 분석 EDA 보고서.pdf  [추적] 1.9MB
    rawfiles/
      201901~201906동별연령별인구수데이터(5세단위).csv  [무시] 1.8MB
      CARD_SUBWAY_MONTH_201901.csv  [무시] 928.0KB
      CARD_SUBWAY_MONTH_201902.csv  [무시] 836.4KB
      CARD_SUBWAY_MONTH_201903.csv  [무시] 929.7KB
      CARD_SUBWAY_MONTH_201904.csv  [무시] 900.8KB
      CARD_SUBWAY_MONTH_201905.csv  [무시] 930.5KB
      CARD_SUBWAY_MONTH_201906.csv  [무시] 898.4KB
      README.md  [추적] 1.3KB
      seoul_hangjeongdong_20190403.geojson  [무시] 847.7KB
      지하철노선위경도정보2.csv  [무시] 50.2KB
  p2/
    .venv/  [무시 : 가상환경, 내용 생략]
    p2_bus_prot2/
      reports/
        md/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.md  [추적] 15.6KB
          p2_외부데이터_보완선별_보고서.md  [추적] 20.2KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.md  [추적] 18.4KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.md  [추적] 20.2KB
        pdf/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.pdf  [추적] 315.7KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.pdf  [추적] 352.6KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.pdf  [추적] 370.4KB
      tools/
        __pycache__/  [무시 : 캐시, 생략]
        build_nb.py  [추적] 5.7KB
        build_nb02.py  [추적] 57.8KB
        cells_code.py  [추적] 53.9KB
        cells_md.py  [추적] 38.6KB
        dev_run.py  [추적] 2.4KB
        mv_cache.py  [추적] 2.5KB
        render_figs.py  [추적] 3.1KB
        verify_nb.py  [추적] 4.0KB
      01_교재데이터_필요구_선별.ipynb  [추적] 1.6MB
      02_외부데이터_보완_선별.ipynb  [추적] 1.1MB
      20261026_회의결과.txt  [추적] 167B
    p2_bus_prototype/
      outputs/
        README.md  [추적] 1.1KB
      reports/
        md/
          p2_2026-10-26_작업요약.md  [추적] 14.7KB
          p2_버스수요분석_2차보고서.md  [추적] 38.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.md  [추적] 35.8KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.md  [추적] 38.1KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.md  [추적] 38.6KB
          p2_버스수요분석_자료분석.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_v3_2026-10-27.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_보완_2026-10-26.md  [추적] 3.0KB
        pdf/
          p2_버스수요분석_2차보고서.pdf  [추적] 459.4KB
          p2_버스수요분석_2차보고서_v2_2026-10-26.pdf  [추적] 515.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.pdf  [추적] 520.0KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.pdf  [추적] 544.5KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.pdf  [추적] 548.0KB
          p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
          p2_버스수요분석_자료분석_v2_2026-10-26.pdf  [추적] 643.3KB
          p2_버스수요분석_자료분석_v3_2026-10-27.pdf  [추적] 643.2KB
        p2_버스수요분석_자료분석.md  [추적] 34.3KB
        p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
      01_정류장_유동량_지도.ipynb  [추적] 242.0KB
      verify_report.py  [추적] 15.2KB
    rawfiles/
      dem/
        (B080)공개DEM_37607_img_2025.zip  [무시] 284.5KB
        (B080)공개DEM_37608_img_2022.zip  [무시] 282.2KB
        (B080)공개DEM_37608_img_2025.zip  [무시] 282.8KB
        (B080)공개DEM_37612_img_2022.zip  [무시] 285.1KB
        (B080)공개DEM_37612_img_2025.zip  [무시] 285.3KB
        (B080)공개DEM_37705_img_2022.zip  [무시] 281.1KB
        (B080)공개DEM_37705_img_2025.zip  [무시] 281.1KB
        (B080)공개DEM_37706_img_2022.zip  [무시] 280.0KB
        (B080)공개DEM_37706_img_2025.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2022.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2025.zip  [무시] 280.3KB
        (B080)공개DEM_37710_img_2022.zip  [무시] 278.4KB
        (B080)공개DEM_37710_img_2025.zip  [무시] 278.6KB
        README.md  [추적] 1.3KB
      2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv  [무시] 12.9MB
      2022년각월1일기준_서울시노선별정류소정보.csv  [무시] 37.5MB
      2022년각월1일기준_서울시버스정류소위치정보.csv  [무시] 9.7MB
      2022년말_기준_도로현황조서(원본)_최종.zip  [무시] 9.4MB
      CARD_SUBWAY_MONTH_2022.csv  [무시] 12.5MB
      LOCAL_PEOPLE_DONG_2022_상반기.zip  [무시] 302.7MB
      README.md  [추적] 2.5KB
      도로현황(도로율)_20261028041206.csv  [무시] 1.0KB
      서울시 역사마스터 정보.csv  [무시] 39.4KB
      전국도시철도역사정보표준데이터.csv  [무시] 203.1KB
    scheme/
      0. Tutorial.ipynb  [추적] 132.3KB
      1.1 bus_station.csv  [무시] 320.7KB
      1.1 BUS_STATION_BOARDING_MONTH_202204.csv  [무시] 107.0MB
      1.1 데이터 불러오기 및 분석(EDA)_1차_버스정류장데이터.ipynb  [추적] 17.0KB
      1.2 seoul_moving_month_4.csv  [무시] 1.3GB
      1.2 데이터 불러오기 및 분석(EDA)_1차_유동인구데이터.ipynb  [추적] 14.5KB
      1.3 seoul_people.csv  [무시] 2.6KB
      1.3 데이터 불러오기 및 분석(EDA)_1차_주민등록데이터.ipynb  [추적] 7.0KB
      1.4 business_type.csv  [무시] 39.5KB
      1.4 데이터 불러오기 및 분석(EDA)_1차_업종등록데이터.ipynb  [추적] 8.5KB
      1.5 데이터 불러오기 및 분석(EDA)_1차_데이터 분석.ipynb  [추적] 8.9KB
      2.1 조별 제출물_00반_00조.ipynb  [추적] 69.5KB
      상명대_AI+X_서울버스수요분석 강의교재.pdf  [추적] 2.6MB
    tools/
      _work/
        kernels/  [무시 폴더 : 파일 1개, 180B]
        mplconfig/  [무시 폴더 : 파일 1개, 152.9KB]
        nb_out/  [무시 폴더 : 파일 9개, 32.3MB]
        nb_run.log  [무시] 73.1KB
        prot2_mv_cache.pkl  [무시] 101.6MB
        README.md  [추적] 1.9KB
      checks/
        check_dl.py  [추적] 1.6KB
        dem_coverage_check.py  [추적] 9.5KB
        dem_img_info.py  [추적] 4.1KB
        dem_zip_check.py  [추적] 2.2KB
        env_check.py  [추적] 499B
        home_share_check.py  [추적] 3.6KB
        inspect_dl.py  [추적] 968B
        master_probe.py  [추적] 2.8KB
        nb10_diag.py  [추적] 8.8KB
        nb10_test.py  [추적] 16.5KB
        nb13_test.py  [추적] 13.1KB
        peek_ext_data.py  [추적] 1.7KB
        peek_lp.py  [추적] 941B
        q4_weekday_test.py  [추적] 5.3KB
        q8_weekday_test.py  [추적] 6.4KB
        subway_probe.py  [추적] 1.4KB
        subway_probe2.py  [추적] 1.5KB
      notebook_patches/
        __pycache__/  [무시 : 캐시, 생략]
        nb_cells.py  [추적] 75.0KB
        nb_guide.py  [추적] 4.8KB
        nb_insert.py  [추적] 1.6KB
        nb_patch2.py  [추적] 16.7KB
        nb_patch3.py  [추적] 3.4KB
        nb_patch4.py  [추적] 8.8KB
        nb_patch5.py  [추적] 2.0KB
        nb_patch6.py  [추적] 925B
        nb_patch7.py  [추적] 1.6KB
        nb_patch8.py  [추적] 3.9KB
        reorg_reports.py  [추적] 1.7KB
      compare_tree.py  [추적] 4.1KB
      fetch_data.py  [추적] 4.6KB
      fetch_road_ratio.py  [추적] 5.6KB
      md_to_pdf.py  [추적] 8.6KB
      nb_runner.py  [추적] 5.0KB
      project_tree.py  [추적] 5.4KB
      README.md  [추적] 7.3KB
      xlsx_peek.py  [추적] 2.5KB
    .env  [무시] 50B
    .gitignore  [추적] 899B
    pyproject.toml  [추적] 296B
    uv.lock  [추적] 245.8KB
  .gitignore  [추적] 792B
  2026-10-26_p2_handoff_Omen16.md  [추적] 105.5KB
  README.md  [추적] 6B
```

---

## 2026-10-29 진행 기록 (3) (gram JSGOLD, **KST 약 19:40–22:30**, 같은 세션 이어서)

> 위 "진행 기록 (2)"를 마무리한 뒤 같은 세션에서 한 일이다. 사용자가 예약한 하루 마무리(22:30)로 정리했다. 위 기록은 고치지 않는다.

### 시작 상태
- 사용자가 19:40에 `fa0ce85`("파이프라인 구조와 파일 형식 수정, prot2 minor update", 37개 파일)로 커밋·push했다. 위 기록 (2)의 "커밋 안 함" 상태는 이 커밋으로 끝났다. main은 origin과 같다.

### 한 일
1. **발표용 가설 검정 보고서 v1** (사용자 지시 : 발표자료용으로 고른 가설의 자료를 모두 모아 md·pdf로, 검정 자료 포함)
   - 대상 가설 : 01 교재 데이터 주제 1–4(주제 4는 업무지구 버전 A·B 모두), 02 외부 데이터 주제 3 보완, 고지대 기준 선정(D절 전체 : 기준·고지대 구 → 유동 많음 → (2-1)·(2-2) → 공급 관계)
   - 가설마다 정의 → 선별 표 → 그래프 → 검정 표 → 검정 그래프. 종합 표·고른 가설만의 검정 히트맵, 발표용 결론·한계
   - 숫자는 손으로 옮기지 않고, 노트북과 같은 셀을 다시 실행해 뽑은 표로 대조했다.
   - 해석해서 정한 것(사용자에게 알림) : 그림 폴더 "p2/port2/retports/images" → `p2/p2_bus_prot2/reports/images`, "고지대 기준 선정"은 D절 전체, 주제 3의 지표는 마을버스 **정류장** 수(노선 수는 표에 함께), 주제 1은 N 노선이 0개인 구가 없음, 23–04시 표기
2. **v2** (사용자 지시 : 검정 단계를 구분되게)
   - 모든 검정을 **① 상관분석(전체 경향 : 수요가 많은 구에 공급도 많은가)** 과 **② 구별 이상치 검정(이 구가 유독 모자란가 : 회귀선 기준 스튜던트화 잔차 한쪽 t검정 + Holm)** 으로 나눴다. 동 단위는 ① 구 사이 차이(Kruskal-Wallis) / ② 구별 비교(Mann-Whitney + Holm).
   - Holm 보정이 ②에만 있는 이유(25번 검정하면 우연히 하나라도 유의할 확률 약 72%)를 방법 절에 적었다. 6절에 ① 상관분석 요약 표를 더했다. 그림 캡션은 "왼쪽 = ①, 오른쪽 = ②". 수치·그림은 v1과 같다.
   - 그림 안의 칸 제목은 노트북 출력 그대로다(그림에도 ①·②를 넣으려면 공통 그림 코드를 고치고 두 노트북을 다시 빌드해야 함, 결정 대기).
3. **노션용 md** (사용자 지시) : v2에서 HTML 태그(페이지 나눔 주석)와 목차 앵커 링크를 뺀 `..._v2_for_notion.md`. 그림은 상대 경로 그대로라 노션에는 md와 그림 폴더를 zip으로 함께 가져와야 한다.
4. **`p2\tools\md_to_pdf.py` 수정** : 한 줄짜리 그림 `![캡션](md 기준 상대 경로)` 처리(그림이 없으면 멈춤), PDF가 생길 때까지 최대 60초 대기(gram의 "PDF 없음" 문제, 10-27 기록), 변환 전 같은 이름 PDF 삭제, 입력·출력 상대 경로 허용, stdout·stderr 인코딩. 예전 보고서(02 v2)도 다시 변환해 정상임을 확인했다.
5. **도구 일회성 판단** : `make_present_figs.py`는 다음 판 보고서에 다시 쓰므로 `p2\p2_bus_prot2\tools\report_figs.py`로 옮겼다(경로 상대화, 다시 실행해 그림 28장·수치 표가 같음을 확인, `git add`). 이 구간에 다른 scratchpad 스크립트는 없다(노션 변환은 명령 한 줄, 화면 확인용 HTML 조각은 일회성).

### 보고서 파일 (모두 새 파일, git이 추적할 수 있는 형식)

| 종류 | 파일 |
|---|---|
| md | `p2_bus_prot2\reports\md\p2_발표용_가설검정_보고서.md`(작업용, 지금 v2와 같음), `…_v1_2026-10-29.md`, `…_v2_2026-10-29.md`, `…_v2_for_notion.md` |
| pdf | `p2_bus_prot2\reports\pdf\p2_발표용_가설검정_보고서_v1_2026-10-29.pdf`(25쪽, 2.2MB), `…_v2_2026-10-29.pdf`(2.3MB) |
| 그림 | `p2_bus_prot2\reports\images\p2_발표용_가설검정_보고서_v1_2026-10-29\`, `…_v2_2026-10-29\` (각 21장, 1.7MB, v2는 v1과 같은 그림) |

- 핵심 결론 : ② 구별 이상치 검정으로 뒷받침되는 구는 중구(가설 2·4, 고지대 (2-1) 정류장), 송파(가설 3, 외부 보완), 강동(가설 1, 보정 전), 중랑(외부 보완). ① 상관분석에서 가설 1·3·4는 공급이 수요를 따라가지 않았다. 고지대일수록 공급이 부족하다는 가설은 지지되지 않는다.

### git 상태 (22:32, 커밋 안 함 : 사용자가 확인 후 커밋)
- **스테이징됨(A)** : `p2_bus_prot2\tools\report_figs.py`
- **수정(M)** : `p2\tools\md_to_pdf.py`, `p2\tools\README.md`, `p2\tools\_work\README.md`, 이 handoff, 01 노트북(마지막 두 셀의 실행 번호가 비워짐. VS Code에서 바뀐 것으로 보이며 내용 변화 없음)
- **새 파일(??)** : 위 보고서 md 4개, pdf 2개, 그림 42장

### 이번 단계에서 만든, git이 추적하지 않는 파일

| 위치 | 파일 | 크기 | 만든 도구 | 다른 PC에 필요한가 |
|---|---|---:|---|---|
| `p2\tools\_work\` | `pdf_present_v1\`, `pdf_present_v2\` (html, pdf, 임시 Edge 프로필) | 각 약 25MB | `md_to_pdf.py` | 필요 없음(완성 PDF는 `reports\pdf\`) |

- 새로 받은 데이터 없음. 리포 밖 : scratchpad의 그림·수치 확인 폴더(`present`, `present_check`), 화면 확인용 HTML 조각

### ★ OMEN 새 세션이 할 일 (위 기록 목록에 더함)
9. 발표용 보고서 그림을 다시 뽑으려면 `p2\.venv\Scripts\python.exe p2\p2_bus_prot2\tools\report_figs.py <폴더>`(먼저 `mv_cache.py`). PDF는 `p2\tools\md_to_pdf.py <md> <출력 폴더>`(이제 그림·대기 처리 포함).

### 다음에 할 일 / 결정 대기
1. 사용자 : 보고서 파일과 도구 수정 확인 후 커밋·push
2. 그림 안의 칸 제목도 ① 상관분석 / ② 구별 이상치 검정으로 바꿀지(공통 그림 코드 + 두 노트북 재빌드 + 그림 재생성)
3. 노션에 올릴 zip(md + 그림)을 만들지
4. 위 기록 (2)의 결정 대기 2–7 그대로(업무지구 버전, 주제 8 +1, 보고서 v1 문장, `~` 표기, 검토 남은 것, 앞 기록 남은 것)

### 이 PC(JSGOLD)의 프로젝트 폴더·파일 구조 (하루 마무리 시점, `p2\tools\project_tree.py`)

- 작성 : 2026-10-29 22:32 (KST), PC JSGOLD, 사용자 jsgold
- 프로젝트 경로 : `D:\1.workspace\0.python\AI-X`
- git : ## main...origin/main, HEAD `fa0ce85 파이프라인 구조와 파일 형식 수정, prot2 minor update`
- p2 가상환경 : `p2\.venv` (Python 3.14.4)
- 항목 수 : 추적 140, 새 파일 48, 삭제됨 0, 무시 80(무시 폴더는 1개로 셈)
- 표시 : [추적] git이 추적 / [새 파일] git이 아직 모름(add하면 올라감) / [무시] .gitignore 대상 / [삭제됨] 추적 중인데 디스크에 없음

```text
AI-X/
  p1/
    aix_beginner_p1_eda_vibe_final/
      .gitignore  [추적] 109B
      .python-version  [추적] 5B
      main.py  [추적] 95B
      pyproject.toml  [추적] 163B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
    aix_beginner_p1eda/
      .venv/  [무시 : 가상환경, 내용 생략]
      .gitignore  [추적] 170B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_개인코딩.ipynb  [추적] 2.1MB
      1.지하철 이용승객 분석 EDA 프로젝트_최종발표용.ipynb  [추적] 11.2MB
      eda_subway.py  [추적] 637B
      extra_analysis_cells.py  [추적] 20.4KB
      main.py  [추적] 90B
      merge_check.py  [추적] 1.8KB
      pyproject.toml  [추적] 431B
      README.md  [추적] 0B
      subway_merged.csv  [무시] 11.6MB
      subway_merged_fixed.csv  [무시] 11.6MB
      subway_raw.csv  [무시] 8.9MB
      subway_raw_보정후.csv  [무시] 8.1MB
      subway_station_type_line1.html  [무시] 140.6KB
      subway_station_type_line2.html  [무시] 76.2KB
      uv.lock  [추적] 417.2KB
    aix_beginner_p1eda_vibe/
      .mplconfig/
        fontlist-v3.11.0.json  [추적] 151.4KB
      .venv/  [무시 : 가상환경, 내용 생략]
      outputs/  [무시 폴더 : 파일 13개, 719.4KB]
      .env  [추적] 0B
      .gitignore  [추적] 214B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_vibe.ipynb  [추적] 2.3MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_3주차.ipynb  [추적] 1.5MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_보정전.ipynb  [추적] 1.2MB
      CLAUDE.md  [추적] 409B
      fig01.png  [무시] 55.3KB
      fig02.png  [무시] 55.6KB
      fig03.png  [무시] 25.9KB
      fig04.png  [무시] 27.6KB
      fig05.png  [무시] 19.3KB
      fix_seoul_station.py  [추적] 3.3KB
      main.py  [추적] 95B
      pyproject.toml  [추적] 309B
      q7_cell100.md  [추적] 4.1KB
      q7_cell98.md  [추적] 1.0KB
      q7_insight.md  [추적] 4.2KB
      README.md  [추적] 6.9KB
      recalc_q7_seoul.py  [추적] 3.0KB
      seoul_pattern.py  [추적] 5.8KB
      subway_eda.py  [추적] 8.7KB
      subway_raw.csv  [무시] 8.1MB
      subway_raw_보정후.csv  [무시] 8.1MB
      test_추가분석1.py  [추적] 21.9KB
      uv.lock  [추적] 217.6KB
      verify_insights.py  [추적] 1.7KB
      verify_seoul_fix.py  [추적] 3.2KB
    aix_beginner_p1eda_vibe_no_tendency/
      .venv/  [무시 : 가상환경, 내용 생략]
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트.ipynb  [추적] 5.1MB
      main.py  [추적] 99B
      pyproject.toml  [추적] 387B
      README.md  [추적] 0B
      subway_raw.csv  [무시] 8.3MB
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 237.8KB
      지하철 이용승객 분석 EDA 보고서.pdf  [추적] 1.9MB
    rawfiles/
      201901~201906동별연령별인구수데이터(5세단위).csv  [무시] 1.8MB
      CARD_SUBWAY_MONTH_201901.csv  [무시] 928.0KB
      CARD_SUBWAY_MONTH_201902.csv  [무시] 836.4KB
      CARD_SUBWAY_MONTH_201903.csv  [무시] 929.7KB
      CARD_SUBWAY_MONTH_201904.csv  [무시] 900.8KB
      CARD_SUBWAY_MONTH_201905.csv  [무시] 930.5KB
      CARD_SUBWAY_MONTH_201906.csv  [무시] 898.4KB
      README.md  [추적] 1.3KB
      seoul_hangjeongdong_20190403.geojson  [무시] 847.7KB
      지하철노선위경도정보2.csv  [무시] 50.2KB
  p2/
    .venv/  [무시 : 가상환경, 내용 생략]
    p2_bus_prot2/
      reports/
        images/
          p2_발표용_가설검정_보고서_v1_2026-10-29/
            01_검정_한눈에.png  [새 파일] 63.2KB
            01_주제1_검정.png  [새 파일] 87.7KB
            01_주제1_공백지수.png  [새 파일] 44.3KB
            01_주제2_검정.png  [새 파일] 91.8KB
            01_주제2_유동_정류장.png  [새 파일] 57.3KB
            01_주제3_검정.png  [새 파일] 97.2KB
            01_주제3_마을공백지수.png  [새 파일] 44.7KB
            01_주제4_검정_A.png  [새 파일] 94.0KB
            01_주제4_검정_B.png  [새 파일] 88.8KB
            01_주제4_두버전.png  [새 파일] 83.5KB
            02_검정_한눈에.png  [새 파일] 75.0KB
            02_고지대_2-1_검정_노선.png  [새 파일] 85.6KB
            02_고지대_2-1_검정_정류장.png  [새 파일] 89.2KB
            02_고지대_2-2_검정_노선.png  [새 파일] 86.7KB
            02_고지대_2-2_검정_정류장.png  [새 파일] 94.0KB
            02_고지대_검정.png  [새 파일] 96.0KB
            02_고지대_공급관계.png  [새 파일] 108.0KB
            02_고지대_비율.png  [새 파일] 47.0KB
            02_주제3보완_검정_300m밖.png  [새 파일] 96.2KB
            02_주제3보완_검정_마을정류장.png  [새 파일] 95.1KB
            02_주제3보완_점수.png  [새 파일] 36.0KB
          p2_발표용_가설검정_보고서_v2_2026-10-29/
            01_검정_한눈에.png  [새 파일] 63.2KB
            01_주제1_검정.png  [새 파일] 87.7KB
            01_주제1_공백지수.png  [새 파일] 44.3KB
            01_주제2_검정.png  [새 파일] 91.8KB
            01_주제2_유동_정류장.png  [새 파일] 57.3KB
            01_주제3_검정.png  [새 파일] 97.2KB
            01_주제3_마을공백지수.png  [새 파일] 44.7KB
            01_주제4_검정_A.png  [새 파일] 94.0KB
            01_주제4_검정_B.png  [새 파일] 88.8KB
            01_주제4_두버전.png  [새 파일] 83.5KB
            02_검정_한눈에.png  [새 파일] 75.0KB
            02_고지대_2-1_검정_노선.png  [새 파일] 85.6KB
            02_고지대_2-1_검정_정류장.png  [새 파일] 89.2KB
            02_고지대_2-2_검정_노선.png  [새 파일] 86.7KB
            02_고지대_2-2_검정_정류장.png  [새 파일] 94.0KB
            02_고지대_검정.png  [새 파일] 96.0KB
            02_고지대_공급관계.png  [새 파일] 108.0KB
            02_고지대_비율.png  [새 파일] 47.0KB
            02_주제3보완_검정_300m밖.png  [새 파일] 96.2KB
            02_주제3보완_검정_마을정류장.png  [새 파일] 95.1KB
            02_주제3보완_점수.png  [새 파일] 36.0KB
        md/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.md  [추적] 15.6KB
          p2_발표용_가설검정_보고서.md  [새 파일] 42.4KB
          p2_발표용_가설검정_보고서_v1_2026-10-29.md  [새 파일] 34.8KB
          p2_발표용_가설검정_보고서_v2_2026-10-29.md  [새 파일] 42.4KB
          p2_발표용_가설검정_보고서_v2_for_notion.md  [새 파일] 42.5KB
          p2_외부데이터_보완선별_보고서.md  [추적] 20.2KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.md  [추적] 18.4KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.md  [추적] 20.2KB
        pdf/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.pdf  [추적] 315.7KB
          p2_발표용_가설검정_보고서_v1_2026-10-29.pdf  [새 파일] 2.2MB
          p2_발표용_가설검정_보고서_v2_2026-10-29.pdf  [새 파일] 2.3MB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.pdf  [추적] 352.6KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.pdf  [추적] 370.4KB
      tools/
        __pycache__/  [무시 : 캐시, 생략]
        build_nb.py  [추적] 5.7KB
        build_nb02.py  [추적] 57.8KB
        cells_code.py  [추적] 53.9KB
        cells_md.py  [추적] 38.6KB
        dev_run.py  [추적] 2.4KB
        mv_cache.py  [추적] 2.5KB
        render_figs.py  [추적] 3.1KB
        report_figs.py  [추적] 4.7KB
        verify_nb.py  [추적] 4.0KB
      01_교재데이터_필요구_선별.ipynb  [추적] 1.6MB
      02_외부데이터_보완_선별.ipynb  [추적] 1.1MB
      20261026_회의결과.txt  [추적] 167B
    p2_bus_prototype/
      outputs/
        README.md  [추적] 1.1KB
      reports/
        md/
          p2_2026-10-26_작업요약.md  [추적] 14.7KB
          p2_버스수요분석_2차보고서.md  [추적] 38.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.md  [추적] 35.8KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.md  [추적] 38.1KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.md  [추적] 38.6KB
          p2_버스수요분석_자료분석.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_v3_2026-10-27.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_보완_2026-10-26.md  [추적] 3.0KB
        pdf/
          p2_버스수요분석_2차보고서.pdf  [추적] 459.4KB
          p2_버스수요분석_2차보고서_v2_2026-10-26.pdf  [추적] 515.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.pdf  [추적] 520.0KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.pdf  [추적] 544.5KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.pdf  [추적] 548.0KB
          p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
          p2_버스수요분석_자료분석_v2_2026-10-26.pdf  [추적] 643.3KB
          p2_버스수요분석_자료분석_v3_2026-10-27.pdf  [추적] 643.2KB
        p2_버스수요분석_자료분석.md  [추적] 34.3KB
        p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
      01_정류장_유동량_지도.ipynb  [추적] 242.0KB
      verify_report.py  [추적] 15.2KB
    rawfiles/
      dem/
        (B080)공개DEM_37607_img_2025.zip  [무시] 284.5KB
        (B080)공개DEM_37608_img_2022.zip  [무시] 282.2KB
        (B080)공개DEM_37608_img_2025.zip  [무시] 282.8KB
        (B080)공개DEM_37612_img_2022.zip  [무시] 285.1KB
        (B080)공개DEM_37612_img_2025.zip  [무시] 285.3KB
        (B080)공개DEM_37705_img_2022.zip  [무시] 281.1KB
        (B080)공개DEM_37705_img_2025.zip  [무시] 281.1KB
        (B080)공개DEM_37706_img_2022.zip  [무시] 280.0KB
        (B080)공개DEM_37706_img_2025.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2022.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2025.zip  [무시] 280.3KB
        (B080)공개DEM_37710_img_2022.zip  [무시] 278.4KB
        (B080)공개DEM_37710_img_2025.zip  [무시] 278.6KB
        README.md  [추적] 1.3KB
      2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv  [무시] 12.9MB
      2022년각월1일기준_서울시노선별정류소정보.csv  [무시] 37.5MB
      2022년각월1일기준_서울시버스정류소위치정보.csv  [무시] 9.7MB
      2022년말_기준_도로현황조서(원본)_최종.zip  [무시] 9.4MB
      CARD_SUBWAY_MONTH_2022.csv  [무시] 12.5MB
      LOCAL_PEOPLE_DONG_2022_상반기.zip  [무시] 302.7MB
      README.md  [추적] 2.5KB
      도로현황(도로율)_20261028041206.csv  [무시] 1.0KB
      서울시 역사마스터 정보.csv  [무시] 39.4KB
      전국도시철도역사정보표준데이터.csv  [무시] 203.1KB
    scheme/
      0. Tutorial.ipynb  [추적] 132.3KB
      1.1 bus_station.csv  [무시] 320.7KB
      1.1 BUS_STATION_BOARDING_MONTH_202204.csv  [무시] 107.0MB
      1.1 데이터 불러오기 및 분석(EDA)_1차_버스정류장데이터.ipynb  [추적] 17.0KB
      1.2 seoul_moving_month_4.csv  [무시] 1.3GB
      1.2 데이터 불러오기 및 분석(EDA)_1차_유동인구데이터.ipynb  [추적] 14.5KB
      1.3 seoul_people.csv  [무시] 2.6KB
      1.3 데이터 불러오기 및 분석(EDA)_1차_주민등록데이터.ipynb  [추적] 7.0KB
      1.4 business_type.csv  [무시] 39.5KB
      1.4 데이터 불러오기 및 분석(EDA)_1차_업종등록데이터.ipynb  [추적] 8.5KB
      1.5 데이터 불러오기 및 분석(EDA)_1차_데이터 분석.ipynb  [추적] 8.9KB
      2.1 조별 제출물_00반_00조.ipynb  [추적] 69.5KB
      상명대_AI+X_서울버스수요분석 강의교재.pdf  [추적] 2.6MB
    tools/
      _work/
        kernels/  [무시 폴더 : 파일 1개, 180B]
        mplconfig/  [무시 폴더 : 파일 1개, 152.9KB]
        nb_out/  [무시 폴더 : 파일 9개, 32.3MB]
        pdf_present_v1/  [무시 폴더 : 파일 317개, 24.5MB]
        pdf_present_v2/  [무시 폴더 : 파일 300개, 24.6MB]
        nb_run.log  [무시] 73.1KB
        prot2_mv_cache.pkl  [무시] 101.6MB
        README.md  [추적] 2.0KB
      checks/
        check_dl.py  [추적] 1.6KB
        dem_coverage_check.py  [추적] 9.5KB
        dem_img_info.py  [추적] 4.1KB
        dem_zip_check.py  [추적] 2.2KB
        env_check.py  [추적] 499B
        home_share_check.py  [추적] 3.6KB
        inspect_dl.py  [추적] 968B
        master_probe.py  [추적] 2.8KB
        nb10_diag.py  [추적] 8.8KB
        nb10_test.py  [추적] 16.5KB
        nb13_test.py  [추적] 13.1KB
        peek_ext_data.py  [추적] 1.7KB
        peek_lp.py  [추적] 941B
        q4_weekday_test.py  [추적] 5.3KB
        q8_weekday_test.py  [추적] 6.4KB
        subway_probe.py  [추적] 1.4KB
        subway_probe2.py  [추적] 1.5KB
      notebook_patches/
        __pycache__/  [무시 : 캐시, 생략]
        nb_cells.py  [추적] 75.0KB
        nb_guide.py  [추적] 4.8KB
        nb_insert.py  [추적] 1.6KB
        nb_patch2.py  [추적] 16.7KB
        nb_patch3.py  [추적] 3.4KB
        nb_patch4.py  [추적] 8.8KB
        nb_patch5.py  [추적] 2.0KB
        nb_patch6.py  [추적] 925B
        nb_patch7.py  [추적] 1.6KB
        nb_patch8.py  [추적] 3.9KB
        reorg_reports.py  [추적] 1.7KB
      compare_tree.py  [추적] 4.1KB
      fetch_data.py  [추적] 4.6KB
      fetch_road_ratio.py  [추적] 5.6KB
      md_to_pdf.py  [추적] 10.2KB
      nb_runner.py  [추적] 5.0KB
      project_tree.py  [추적] 5.4KB
      README.md  [추적] 7.7KB
      xlsx_peek.py  [추적] 2.5KB
    .env  [무시] 50B
    .gitignore  [추적] 899B
    pyproject.toml  [추적] 296B
    uv.lock  [추적] 245.8KB
  .gitignore  [추적] 792B
  2026-10-26_p2_handoff_Omen16.md  [추적] 123.0KB
  README.md  [추적] 6B
```

## 2026-10-29–30 진행 기록 (OMEN 16, 세션 `1bd5d68d`, **KST 10-29 약 23:00 – 10-30 약 01:00**)

> 시작 상태 : main `1d991c5`("prot2 추가진행 및 파이프라인 수정"). gram 10-29 (3) 작업을 사용자가 gram에서 커밋하고 OMEN에서 pull했다. 커밋은 사용자가 한다.
> 범위는 `~` 대신 `–`로 쓴다(메모리 `no-tilde-ranges`).

### 사용자 결정 (gram 기록 (2)·(3)의 결정 대기, 2026-10-29 사용자 지시)

| 항목 | 결정 |
|---|---|
| 주제 4 업무지구 A/B | 하나를 고르지 않고 **두 버전 모두로 분석**한다(노트북에 이미 두 버전이 다 있다). 종합 표 본문은 `WORK_VERSION = 'A'`, B는 비교 표 |
| +1 | **뺀다.** 주제 1은 gram에서 뺐고, 주제 8에 남아 있던 것은 누락이라 이번에 뺐다 |
| 보고서 | 발표용 가설검정 보고서 v2는 PDF가 있으니 그대로 둔다. `p2_교재데이터_구선별_보고서` v2는 쓰지 않는다 |
| 파일 속 `~` | 읽어서 뜻이 통하면 고치지 않는다. `–`로 바꾼 이유 : 대화창(프롬프트) 출력에서 `~ … ~`가 취소선이 된다 |
| 그림 칸 제목 ①·②, 노션 zip | 무엇인지 설명만 했다. 결정 없음, 건드리지 않음 |
| 그 밖의 결정 대기(검토에서 남은 것, 도로율 반영, gram p1 산출물, OMEN 정리 등) | 건드리지 않는다(사용자 지시) |
| 보고서 유지 여부(2차 보고서 v5 등) | 로컬에서 만든 보고서의 유지·삭제·통과/탈락은 묻지 않는다(메모리 `local-no-review-gate`) |

### 한 일 (KST, 대략)
1. **gram 기록 검토와 OMEN 할 일 실행** (23:00–23:25)
   - `compare_tree.py` : OMEN에 꼭 필요한데 빠진 [무시] 파일은 없다. gram에만 있는 것은 p1 실행 산출물, `.venv`, `_work`의 PDF 작업 폴더, `prot2_mv_cache.pkl`(아래에서 만듦)
   - 경로를 바꾼 도구 17개 : `nb_runner.py --as-is` 코드 셀 51개 84초 오류 0, Q4 594쌍 0.946 / 1.088로 같다. 나머지 16개는 실행하지 않고 `Path(__file__)` 경로만 확인했다(모두 있음, 고정 경로 0개)
   - `mv_cache.py`(41초) → `_work\prot2_mv_cache.pkl`. `dev_run.py`·`report_figs.py`(scratchpad로) : 01·02 전체 오류 없음, 그림 28장과 검정 숫자가 gram과 같다
   - `verify_nb.py` : 두 노트북 모두 셀 정의와 같다
   - **도로율 CSV** : OMEN 파일도 BOM으로 시작한다(gram의 "BOM 차이" 추정은 틀림). **OMEN 파일은 2025년판이고 끝이 잘려 있다**(마지막 값 `24.`). gram 파일(2022년판)이 맞다. `p2\rawfiles\README.md`에 적었다. 바꿀지는 결정 대기
2. **메모리** (OMEN 중심 메모리)
   - `memory-check-question` : 처음 생긴 곳을 찾았다(2026-09-26 00:21 KST, OMEN 세션 `ec718e10`, 사용자 원문 "…메모리를 돌아보고 잊은 점이 없는 지 나에게 확인 질문을 해"). 그 뒤 **사용자 지시로 삭제했다.** gram에도 만들지 않는다
   - gram에서 만들거나 고친 메모리를 handoff 설명 기준으로 반영했다 : 새로 `one-pc-at-a-time`, `notebook-format-diff-ok`, `no-tilde-ranges`, `build-nb-path-warning` / 고침 `share-tool-scripts-via-git`, `handoff-project-tree`, `daily-handoff-routine`
   - 고침 : `no-tilde-ranges`(이유 = 대화창 취소선, 기존 파일의 `~`는 고치지 않음), `local-no-review-gate`(이전 기록에 남은 유지 여부도 다시 묻지 않음)
   - 새로 : `notebook-cell-number-labels`(아래 5번)
3. **주제 8의 +1 제거** (23:30–23:45)
   - 경기 연결 공백 지수 = 서울 밖 유입 ÷ 경기 연결 노선 수(모든 구에 4개 이상, 0개인 구가 생기면 무한대). `cells_code.py`의 `t8`, `cells_md.py`의 정의·결과·검정 설명을 고쳤다
   - 선별은 그대로(강동·강서·송파·강남·성동)다. 지수 순위 상관 0.999(6·7위 광진·노원만 바뀜), 종합 순위와 검정도 그대로다
   - 테스트 `t8_no_plus1_test.py`(scratchpad) → 01 재빌드
4. **주제 4 버전 A 막대그래프** (00:10–00:35, 01 노트북 셀 62·63, 새 셀 `t4_rank`)
   - 업무지구 9개의 업무지구 대비 순위 막대(빨강 = 선별, 점선 = 업무지구 중앙값 1)
   - **중구에만 p1 최종발표용 노트북 방식의 별표**를 붙였다(ns, *, **, ***, ****, p1처럼 보정한 p 기준 → Holm p 0.0017 = `**`. 보정 전 p 0.0002로 매기면 `***`)
   - 처음에는 중구·종로에 ② 한쪽 p = 0.05 경계선을 그렸다(경계에서 다시 계산한 p = 0.0500 확인). 사용자 지시로 중구만, 별표로 바꿨다
   - 종로 : ② 한쪽 t-test p = 0.24(정류장 365곳, 유의하려면 274곳 이하). 선별은 지수 규칙이라 주제 4 선별 목록에는 남는다. 종합 순위는 8위(상위 5 밖)
   - 셀 순서는 `build_nb.py` ORDER와 `dev_run.py` ORDER 두 곳에 넣었다
5. **셀 번호** (00:35–00:50, 사용자 지시 : 모든 셀 맨 위에 번호, p2 아래 모든 노트북, p1은 하지 않음)
   - 형식 : 코드 `# [셀 N]`, 마크다운 `[셀 N]` + 빈 줄. 1부터 VS Code 순서
   - prot2 01·02 : 빌더가 단다. `cells_code.py`의 `cell_label()`을 `build_nb.py`·`build_nb02.py`가 쓰고, `verify_nb.py`가 번호까지 대조한다. 셀 정의에는 번호를 넣지 않는다. 두 노트북을 다시 빌드했다(01 87셀, 02 51셀, 오류 0)
   - 빌더가 없는 8개 : 새 도구 `p2\tools\nb_number_cells.py`로 달았다. `scheme\` 교재 노트북 7개(한 줄 압축 JSON 6개, 2.1은 들여쓰기 2·CRLF)와 prototype(110셀, CRLF)이다. 원본 형식을 한 글자도 다르지 않게 다시 만들 수 있고, 번호를 떼면 원본과 같을 때만 썼다 → **git diff는 번호 줄만이다**
   - prototype은 번호를 단 뒤 `nb_runner.py --as-is` 51셀 129초 오류 0, Q4 숫자가 같다
6. **설명한 것** (노트북·보고서에는 넣지 않음)
   - ② 구별 이상치 검정 = 외부 스튜던트화 잔차의 한쪽 t-test(자유도 22) + Holm 보정. 동·구 쌍 단위는 Mann-Whitney U 한쪽 + Holm. 주제 4의 업무지구 전체 vs 나머지는 Mann-Whitney U 한쪽(보정 없음)
   - ① 상관분석(기울기 b의 t-test, Spearman)은 언제나 25개 구 전체다. 주제 1·4가 유의하지 않은 것은 대상 구만 골라서가 아니다
   - 95% 예측구간은 ② 검정을 그림으로 보여 주는 근사다(양쪽 95%, 25개 구 회귀). 판정은 ②로 한다
   - 주제 4 정류장 부담 = 구 전체 평일 출근 W 도착 ÷ 정류장 수(정류장별 평균이 아님)
   - 노트북 출력 줄("선별 5개 중 … 유의한 구")에는 검정 이름이 없다(`report()`에 이름을 넣는 코드가 없음). 방법 절과 발표용 보고서 방법 표에는 있다
7. **도구 일회성 판단** (마무리) : 재사용 = `nb_number_cells.py`(→ `p2\tools\`, `git add`). 일회성으로 scratchpad에 둔 것 = `path_check.py`(경로 정적 확인), `t8_no_plus1_test.py`, `t4_rank_test.py`

### 분석 결과에서 바뀐 것
- 주제 8 지수 값만 바뀌었다(선별·검정·종합 그대로). 종합 상위 5 : 강동·강남·송파·광진·중구
- 01 노트북에 셀 `t4_rank`를 넣었다(87셀, 그림 17장)
- 발표용 보고서는 그대로다(주제 8 없음, 종합 순위 같음). `report_figs.py`를 다시 돌리면 그림 `01_t4_rank_1.png`가 함께 나온다

### git 상태 (10-30 00:55, 커밋 안 함 : 사용자가 확인 후 커밋)
- **스테이징됨(A)** : `p2/tools/nb_number_cells.py`
- **수정(M)**
  - 노트북 10개 : prot2 01·02(재빌드, 내용 변경 : 셀 번호·주제 8·`t4_rank`), prototype `01_정류장_유동량_지도.ipynb`·`scheme\` 7개(셀 번호만)
  - 도구 : `p2_bus_prot2/tools/`의 `build_nb.py`, `build_nb02.py`, `cells_code.py`, `cells_md.py`, `dev_run.py`, `verify_nb.py`
  - README : `p2/rawfiles/README.md`, `p2/tools/README.md`, `p2/tools/_work/README.md`
  - 이 handoff
- 새 파일(??)·삭제(D) 없음

### 이번 세션에서 받거나 만든, git이 추적하지 않는 파일

| 위치 | 파일 | 크기 | 만든 도구 | 다른 PC에 필요한가 |
|---|---|---:|---|---|
| `p2\tools\_work\` | `prot2_mv_cache.pkl` | 약 102MB | `p2_bus_prot2\tools\mv_cache.py`(41초) | gram에 이미 있음 |
| `p2\tools\_work\` | `nb_run.log`, `nb_out\` 지도 9개, `mplconfig\` | 약 73KB, 33MB | `nb_runner.py --as-is` | 필요 없음(다시 생김) |
| `p2\tools\_work\` | `kernels\aixp2\kernel.json` | 약 180B | `build_nb.py`, `build_nb02.py` | 필요 없음(PC마다 다시 생김) |
| `p2\p2_bus_prot2\tools\__pycache__\` | `.pyc` | 수십 KB | 셀 정의 모듈을 불러올 때 | 필요 없음 |

- 새로 받은 데이터는 없다.
- 리포 밖 : 이 세션 scratchpad의 일회성 스크립트 3개(위 7번), 확인용 그림 폴더(`report_check`, `t4_rank`, `render_01`).

### ★ gram 새 세션이 할 일 (명령은 설명하고 허락받은 뒤 실행)
1. **메모리** (gram 중심 메모리)
   - 새로 만든다 : `notebook-cell-number-labels`([공통]) — 노트북을 편집할 때 모든 셀 맨 위에 셀 번호를 단다(코드 `# [셀 N]`, 마크다운 `[셀 N]` + 빈 줄, 1부터 VS Code 순서). 셀을 넣거나 빼면 뒤쪽 번호를 다시 맞춘다. prot2 01·02는 빌더가 달고(`cell_label`), 빌더가 없는 노트북은 `p2\tools\nb_number_cells.py`로 단다. 적용 범위는 p2 아래 노트북 전부, p1은 하지 않는다. Why : 2026-10-30 사용자 지시 "앞으로 노트북 편집할 땐, 모든 셀에 셀 번호를 주석이나 텍스트로 셀 최상단에 달아줘", "p1은 하지말고, p2아래 모든 노트북에 달아줘"
   - 고친다 : `no-tilde-ranges` — 이유는 "대화창(프롬프트)에 출력되는 글에 `~ … ~`가 있으면 취소선으로 바뀌어서"이다. 이미 있는 파일의 `~`는 읽어서 뜻이 통하면 고치지 않는다(결정 대기가 아니다)
   - 고친다 : `local-no-review-gate` — 이전 기록에 "유지 여부 답을 받지 못했다"고 남은 보고서도 유지·삭제를 다시 묻지 않는다(2026-10-29 OMEN에서 2차 보고서 v5 유지 여부를 물었다가 강하게 지적받음)
   - `memory-check-question`은 만들지 않는다(사용자가 삭제하라고 함)
2. VS Code에 노트북이 열려 있으면 저장하지 말고 Revert File로 다시 불러온다(노트북 10개가 바뀌었다).
3. 확인 : `p2\.venv\Scripts\python.exe p2\p2_bus_prot2\tools\verify_nb.py`(번호까지 대조), 빌더가 없는 노트북은 `p2\tools\nb_number_cells.py --check <노트북>`.
4. `dev_run.py`·`report_figs.py`의 셀 순서에 `t4_rank`가 들어갔다. gram의 `prot2_mv_cache.pkl`은 그대로 쓴다.

### 다음에 할 일 / 결정 대기
1. 사용자 : 확인 후 커밋·push(노트북 10개 : prot2 01·02는 내용 변경, 나머지 8개는 셀 번호만)
2. OMEN 도로율 CSV(2025년판, 잘림)를 2022년판으로 바꿀지 : OMEN에서 `fetch_road_ratio.py`로 다시 받거나(.go.kr 2차 검증 후 승인) gram 파일을 복사한다. 지금 파일은 지우지 않고 이름을 바꿔 두는 안
3. 검정 유의성을 선별 조건으로 쓸지(주제 4 종로처럼 지수로는 선별되지만 검정으로 뒷받침되지 않는 구)
4. `t4_rank` 별표 기준 : 지금은 Holm p(`**`). 보정 전 p로 바꾸면 `***`
5. 노트북 출력 줄에 검정 이름(한쪽 t-test / Mann-Whitney U)을 넣을지(`report()` 한 곳 + 두 노트북 재빌드)
6. gram 기록 (2)·(3)의 나머지 결정 대기는 사용자 지시로 그대로 둔다(위 "사용자 결정" 표)

### 이어서 한 일 (10-30 KST 약 01:00–01:05, 같은 세션)
- **위 결정 대기 2–5의 사용자 결정**
  - 2 OMEN 도로율 CSV 교체 : **했다**(아래)
  - 3 검정 유의성을 선별 조건으로 쓰기 : **쓰지 않는다**(선별은 지수 규칙 그대로)
  - 4 `t4_rank` 별표 기준 : **Holm p**(지금 그대로, 중구 `**`)
  - 5 노트북 출력 줄에 검정 이름 넣기 : **넣지 않는다**
- **도로율 CSV 교체** (.go.kr 2차 검증 → 사용자 승인 → 받음)
  - 검증 : `tools\fetch_road_ratio.py --probe` → 최종 호스트 `stat.eseoul.go.kr`, HTTPS 인증서 검증 통과, 상태 200, 자치구 25개. 교차 확인 : 서울 열린데이터광장 DT201004K050002와 같은 표
  - 받기 : `fetch_road_ratio.py <scratchpad\road_dl> --name 도로현황(도로율)_20261028041206.csv`(서버 이름 `도로현황(도로율)_20261030010133.csv`) → 1,025 bytes, 시점 2022, 합계 8,328·86.90·23.35, 마지막 줄(강동구 24.63)까지 온전하다. gram 파일과 크기·합계가 같다
  - `p2\rawfiles\` : 옛 OMEN 파일은 지우지 않고 `도로현황(도로율)_20261028041206_2025판_잘림.csv`(1,022 bytes)로 이름만 바꿨다. 새 파일은 gram과 같은 이름 `도로현황(도로율)_20261028041206.csv`로 두었다. 둘 다 git 무시 대상(`*.csv`)이다
  - 아직 분석에는 쓰지 않는다(분석 반영은 사용자 지시로 그대로 둠). `p2\rawfiles\README.md`에 적었다
- **git이 추적하지 않는 파일** (위 표에 더함)

| 위치 | 파일 | 크기 | 출처·만든 도구 | 다른 PC에 필요한가 |
|---|---|---:|---|---|
| `p2\rawfiles\` | `도로현황(도로율)_20261028041206.csv` | 1,025 B | 새로 받은 2022년판, `tools\fetch_road_ratio.py --name …` | gram에 이미 있음(같은 내용) |
| `p2\rawfiles\` | `도로현황(도로율)_20261028041206_2025판_잘림.csv` | 1,022 B | 옛 OMEN 파일(10-28 사용자가 브라우저로 받음), 이름만 바꿈 | 필요 없음 |

- 리포 밖 : scratchpad의 `road_dl\`(받은 원본), 일회성 스크립트 `handoff_cut_tree.py`(구조도를 다시 붙이려고 이 세션이 붙인 옛 구조도를 뗌)
- **git 상태** : 위와 같다(스테이징 `p2/tools/nb_number_cells.py`, 수정 목록 그대로). CSV는 무시 대상이고, `p2/rawfiles/README.md`는 이미 수정 목록에 있다
- **구조도** : 이 세션이 01:00 전에 붙였던 구조도를 떼고, 교체 뒤 상태로 다시 뽑아 아래에 붙였다
- **다음에 할 일** : 사용자 확인 후 커밋·push. 위 결정 대기 2–5는 끝났다. 나머지(6번)는 사용자 지시로 그대로 둔다

### 이 PC(DESKTOP-5FIKM03)의 프로젝트 폴더·파일 구조 (하루 마무리 시점, `p2\tools\project_tree.py`)

- 작성 : 2026-10-30 01:03 (KST), PC DESKTOP-5FIKM03, 사용자 jsgold
- 프로젝트 경로 : `D:\1_workspace\0.python\AI-X`
- git : ## main...origin/main, HEAD `1d991c5 prot2 추가진행 및 파이프라인 수정`
- p2 가상환경 : `p2\.venv` (Python 3.14.6)
- 항목 수 : 추적 189, 새 파일 0, 삭제됨 0, 무시 77(무시 폴더는 1개로 셈)
- 표시 : [추적] git이 추적 / [새 파일] git이 아직 모름(add하면 올라감) / [무시] .gitignore 대상 / [삭제됨] 추적 중인데 디스크에 없음

```text
AI-X/
  p1/
    aix_beginner_p1_eda_vibe_final/
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      main.py  [추적] 101B
      pyproject.toml  [추적] 170B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
    aix_beginner_p1eda/
      .gitignore  [추적] 170B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_개인코딩.ipynb  [추적] 2.1MB
      1.지하철 이용승객 분석 EDA 프로젝트_최종발표용.ipynb  [추적] 11.2MB
      eda_subway.py  [추적] 637B
      extra_analysis_cells.py  [추적] 20.4KB
      main.py  [추적] 90B
      merge_check.py  [추적] 1.8KB
      pyproject.toml  [추적] 431B
      README.md  [추적] 0B
      subway_heatmap.html  [무시] 4.0KB
      subway_merged.csv  [무시] 11.6MB
      subway_merged_fixed.csv  [무시] 11.6MB
      subway_raw.csv  [무시] 8.9MB
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 417.2KB
    aix_beginner_p1eda_vibe/
      .mplconfig/
        fontlist-v3.11.0.json  [추적] 151.4KB
      .env  [추적] 0B
      .gitignore  [추적] 214B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트_vibe.ipynb  [추적] 2.3MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_3주차.ipynb  [추적] 1.5MB
      1.지하철 이용승객 분석 EDA 프로젝트_vibe_보정전.ipynb  [추적] 1.2MB
      CLAUDE.md  [추적] 409B
      fix_seoul_station.py  [추적] 3.3KB
      main.py  [추적] 95B
      pyproject.toml  [추적] 309B
      q7_cell100.md  [추적] 4.1KB
      q7_cell98.md  [추적] 1.0KB
      q7_insight.md  [추적] 4.2KB
      README.md  [추적] 6.9KB
      recalc_q7_seoul.py  [추적] 3.0KB
      seoul_pattern.py  [추적] 5.8KB
      subway_eda.py  [추적] 8.7KB
      subway_raw.csv  [무시] 8.1MB
      subway_raw_보정후.csv  [무시] 8.1MB
      test_추가분석1.py  [추적] 21.9KB
      uv.lock  [추적] 217.6KB
      verify_insights.py  [추적] 1.7KB
      verify_seoul_fix.py  [추적] 3.2KB
    aix_beginner_p1eda_vibe_no_tendency/
      .gitignore  [추적] 119B
      .python-version  [추적] 6B
      1.지하철 이용승객 분석 EDA 프로젝트.ipynb  [추적] 5.1MB
      main.py  [추적] 99B
      pyproject.toml  [추적] 387B
      README.md  [추적] 0B
      subway_raw_보정후.csv  [무시] 8.1MB
      uv.lock  [추적] 237.8KB
      지하철 이용승객 분석 EDA 보고서.pdf  [추적] 1.9MB
    rawfiles/
      201901~201906동별연령별인구수데이터(5세단위).csv  [무시] 1.8MB
      CARD_SUBWAY_MONTH_201901.csv  [무시] 928.0KB
      CARD_SUBWAY_MONTH_201902.csv  [무시] 836.4KB
      CARD_SUBWAY_MONTH_201903.csv  [무시] 929.7KB
      CARD_SUBWAY_MONTH_201904.csv  [무시] 900.8KB
      CARD_SUBWAY_MONTH_201905.csv  [무시] 930.5KB
      CARD_SUBWAY_MONTH_201906.csv  [무시] 898.4KB
      README.md  [추적] 1.3KB
      seoul_hangjeongdong_20190403.geojson  [무시] 847.7KB
      지하철노선위경도정보2.csv  [무시] 50.2KB
  p2/
    .venv/  [무시 : 가상환경, 내용 생략]
    p2_bus_prot2/
      reports/
        images/
          p2_발표용_가설검정_보고서_v1_2026-10-29/
            01_검정_한눈에.png  [추적] 63.2KB
            01_주제1_검정.png  [추적] 87.7KB
            01_주제1_공백지수.png  [추적] 44.3KB
            01_주제2_검정.png  [추적] 91.8KB
            01_주제2_유동_정류장.png  [추적] 57.3KB
            01_주제3_검정.png  [추적] 97.2KB
            01_주제3_마을공백지수.png  [추적] 44.7KB
            01_주제4_검정_A.png  [추적] 94.0KB
            01_주제4_검정_B.png  [추적] 88.8KB
            01_주제4_두버전.png  [추적] 83.5KB
            02_검정_한눈에.png  [추적] 75.0KB
            02_고지대_2-1_검정_노선.png  [추적] 85.6KB
            02_고지대_2-1_검정_정류장.png  [추적] 89.2KB
            02_고지대_2-2_검정_노선.png  [추적] 86.7KB
            02_고지대_2-2_검정_정류장.png  [추적] 94.0KB
            02_고지대_검정.png  [추적] 96.0KB
            02_고지대_공급관계.png  [추적] 108.0KB
            02_고지대_비율.png  [추적] 47.0KB
            02_주제3보완_검정_300m밖.png  [추적] 96.2KB
            02_주제3보완_검정_마을정류장.png  [추적] 95.1KB
            02_주제3보완_점수.png  [추적] 36.0KB
          p2_발표용_가설검정_보고서_v2_2026-10-29/
            01_검정_한눈에.png  [추적] 63.2KB
            01_주제1_검정.png  [추적] 87.7KB
            01_주제1_공백지수.png  [추적] 44.3KB
            01_주제2_검정.png  [추적] 91.8KB
            01_주제2_유동_정류장.png  [추적] 57.3KB
            01_주제3_검정.png  [추적] 97.2KB
            01_주제3_마을공백지수.png  [추적] 44.7KB
            01_주제4_검정_A.png  [추적] 94.0KB
            01_주제4_검정_B.png  [추적] 88.8KB
            01_주제4_두버전.png  [추적] 83.5KB
            02_검정_한눈에.png  [추적] 75.0KB
            02_고지대_2-1_검정_노선.png  [추적] 85.6KB
            02_고지대_2-1_검정_정류장.png  [추적] 89.2KB
            02_고지대_2-2_검정_노선.png  [추적] 86.7KB
            02_고지대_2-2_검정_정류장.png  [추적] 94.0KB
            02_고지대_검정.png  [추적] 96.0KB
            02_고지대_공급관계.png  [추적] 108.0KB
            02_고지대_비율.png  [추적] 47.0KB
            02_주제3보완_검정_300m밖.png  [추적] 96.2KB
            02_주제3보완_검정_마을정류장.png  [추적] 95.1KB
            02_주제3보완_점수.png  [추적] 36.0KB
        md/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.md  [추적] 15.8KB
          p2_발표용_가설검정_보고서.md  [추적] 42.9KB
          p2_발표용_가설검정_보고서_v1_2026-10-29.md  [추적] 35.2KB
          p2_발표용_가설검정_보고서_v2_2026-10-29.md  [추적] 42.9KB
          p2_발표용_가설검정_보고서_v2_for_notion.md  [추적] 42.5KB
          p2_외부데이터_보완선별_보고서.md  [추적] 20.0KB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.md  [추적] 18.2KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.md  [추적] 20.0KB
        pdf/
          p2_교재데이터_구선별_보고서_v1_2026-10-27.pdf  [추적] 315.7KB
          p2_발표용_가설검정_보고서_v1_2026-10-29.pdf  [추적] 2.2MB
          p2_발표용_가설검정_보고서_v2_2026-10-29.pdf  [추적] 2.3MB
          p2_외부데이터_보완선별_보고서_v1_2026-10-28.pdf  [추적] 352.6KB
          p2_외부데이터_보완선별_보고서_v2_2026-10-28.pdf  [추적] 370.4KB
      tools/
        __pycache__/  [무시 : 캐시, 생략]
        build_nb.py  [추적] 6.0KB
        build_nb02.py  [추적] 57.9KB
        cells_code.py  [추적] 56.5KB
        cells_md.py  [추적] 40.0KB
        dev_run.py  [추적] 2.4KB
        mv_cache.py  [추적] 2.6KB
        render_figs.py  [추적] 3.2KB
        report_figs.py  [추적] 4.7KB
        verify_nb.py  [추적] 4.6KB
      01_교재데이터_필요구_선별.ipynb  [추적] 1.6MB
      02_외부데이터_보완_선별.ipynb  [추적] 1.1MB
      20261026_회의결과.txt  [추적] 167B
    p2_bus_prototype/
      outputs/
        01_구별_유동대비승차_잔차지도.html  [무시] 935.3KB
        01_상위20퍼센트_MST_연결.html  [무시] 6.8MB
        01_상위20퍼센트_노선.html  [무시] 4.0MB
        01_상위20퍼센트_노선순서_연결.html  [무시] 8.7MB
        01_시간대별_격자지도.html  [무시] 572.0KB
        01_시간대별_히트맵.html  [무시] 5.8MB
        01_심야노선_지도.html  [무시] 994.5KB
        01_정류장_일평균유동량_지도.html  [무시] 3.5MB
        01_행정동_시간대별_승하차지도.html  [무시] 1.1MB
        README.md  [추적] 1.1KB
      reports/
        md/
          p2_2026-10-26_작업요약.md  [추적] 14.7KB
          p2_버스수요분석_2차보고서.md  [추적] 38.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.md  [추적] 35.8KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.md  [추적] 38.1KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.md  [추적] 38.6KB
          p2_버스수요분석_자료분석.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_v3_2026-10-27.md  [추적] 43.6KB
          p2_버스수요분석_자료분석_보완_2026-10-26.md  [추적] 3.0KB
        pdf/
          p2_버스수요분석_2차보고서.pdf  [추적] 459.4KB
          p2_버스수요분석_2차보고서_v2_2026-10-26.pdf  [추적] 515.6KB
          p2_버스수요분석_2차보고서_v3_2026-10-26.pdf  [추적] 520.0KB
          p2_버스수요분석_2차보고서_v4_2026-10-28.pdf  [추적] 544.5KB
          p2_버스수요분석_2차보고서_v5_2026-10-28.pdf  [추적] 548.0KB
          p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
          p2_버스수요분석_자료분석_v2_2026-10-26.pdf  [추적] 643.3KB
          p2_버스수요분석_자료분석_v3_2026-10-27.pdf  [추적] 643.2KB
        p2_버스수요분석_자료분석.md  [추적] 34.7KB
        p2_버스수요분석_자료분석.pdf  [추적] 538.3KB
      01_정류장_유동량_지도.ipynb  [추적] 244.6KB
      verify_report.py  [추적] 15.2KB
    rawfiles/
      dem/
        (B080)공개DEM_37607_img_2025.zip  [무시] 284.5KB
        (B080)공개DEM_37608_img_2022.zip  [무시] 282.2KB
        (B080)공개DEM_37608_img_2025.zip  [무시] 282.8KB
        (B080)공개DEM_37612_img_2022.zip  [무시] 285.1KB
        (B080)공개DEM_37612_img_2025.zip  [무시] 285.3KB
        (B080)공개DEM_37705_img_2022.zip  [무시] 281.1KB
        (B080)공개DEM_37705_img_2025.zip  [무시] 281.1KB
        (B080)공개DEM_37706_img_2022.zip  [무시] 280.0KB
        (B080)공개DEM_37706_img_2025.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2022.zip  [무시] 280.1KB
        (B080)공개DEM_37709_img_2025.zip  [무시] 280.3KB
        (B080)공개DEM_37710_img_2022.zip  [무시] 278.4KB
        (B080)공개DEM_37710_img_2025.zip  [무시] 278.6KB
        README.md  [추적] 1.3KB
      2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv  [무시] 12.9MB
      2022년각월1일기준_서울시노선별정류소정보.csv  [무시] 37.5MB
      2022년각월1일기준_서울시버스정류소위치정보.csv  [무시] 9.7MB
      2022년말_기준_도로현황조서(원본)_최종.zip  [무시] 9.4MB
      bus_hourly_2022.zip  [무시] 32.3MB
      CARD_SUBWAY_MONTH_2022.csv  [무시] 12.5MB
      LOCAL_PEOPLE_DONG_2022_상반기.zip  [무시] 302.7MB
      README.md  [추적] 3.4KB
      도로현황(도로율)_20261028041206.csv  [무시] 1.0KB — 2026-10-30 새로 받음 : `tools/fetch_road_ratio.py --name 도로현황(도로율)_20261028041206.csv`, 서울시 시정통계 DT_201004_K050002 2022년 합계+25개 구 × 도로연장·도로면적·도로율, 1,025 bytes(gram과 같음)
      도로현황(도로율)_20261028041206_2025판_잘림.csv  [무시] 1022B — 옛 OMEN 파일(2025년판, 끝 잘림)의 이름만 바꿈. 쓰지 않음
      서울시 역사마스터 정보.csv  [무시] 39.4KB
      전국도시철도역사정보표준데이터.csv  [무시] 203.1KB
    scheme/
      0. Tutorial.ipynb  [추적] 132.8KB
      1.1 bus_station.csv  [무시] 320.7KB
      1.1 BUS_STATION_BOARDING_MONTH_202204.csv  [무시] 107.0MB
      1.1 데이터 불러오기 및 분석(EDA)_1차_버스정류장데이터.ipynb  [추적] 17.9KB
      1.2 seoul_moving_month_4.csv  [무시] 1.3GB
      1.2 데이터 불러오기 및 분석(EDA)_1차_유동인구데이터.ipynb  [추적] 15.3KB
      1.3 seoul_people.csv  [무시] 2.6KB
      1.3 데이터 불러오기 및 분석(EDA)_1차_주민등록데이터.ipynb  [추적] 7.4KB
      1.4 business_type.csv  [무시] 39.5KB
      1.4 데이터 불러오기 및 분석(EDA)_1차_업종등록데이터.ipynb  [추적] 9.0KB
      1.5 데이터 불러오기 및 분석(EDA)_1차_데이터 분석.ipynb  [추적] 9.4KB
      2.1 조별 제출물_00반_00조.ipynb  [추적] 70.7KB
      상명대_AI+X_서울버스수요분석 강의교재.pdf  [추적] 2.6MB
    tools/
      _work/
        kernels/  [무시 폴더 : 파일 1개, 180B]
        mplconfig/  [무시 폴더 : 파일 1개, 151.4KB]
        nb_out/  [무시 폴더 : 파일 9개, 32.3MB]
        pdf_check/  [무시 폴더 : 파일 246개, 22.3MB]
        pdf_prot2_v1/  [무시 폴더 : 파일 246개, 11.1MB]
        pdf_prot2_v2/  [무시 폴더 : 파일 246개, 7.2MB]
        pdf_v3/  [무시 폴더 : 파일 248개, 11.5MB]
        pdf_v4/  [무시 폴더 : 파일 246개, 11.4MB]
        pdf_v5/  [무시 폴더 : 파일 246개, 11.4MB]
        cache_10-3a.pkl  [무시] 34.7MB
        cache_mv_agg.pkl  [무시] 9.2KB
        mv_all_cache.pkl  [무시] 9.1MB
        nb_run.log  [무시] 73.1KB
        page_OA-14991.html  [무시] 120.5KB
        project_tree_2026-10-28.md  [무시] 11.8KB
        prot2_mv_cache.pkl  [무시] 101.6MB
        README.md  [추적] 2.4KB
      checks/
        __pycache__/  [무시 : 캐시, 생략]
        check_dl.py  [추적] 1.6KB
        dem_coverage_check.py  [추적] 9.3KB
        dem_img_info.py  [추적] 4.0KB
        dem_zip_check.py  [추적] 2.1KB
        env_check.py  [추적] 488B
        home_share_check.py  [추적] 3.6KB
        inspect_dl.py  [추적] 993B
        master_probe.py  [추적] 2.9KB
        nb10_diag.py  [추적] 8.9KB
        nb10_test.py  [추적] 16.8KB
        nb13_test.py  [추적] 13.4KB
        peek_ext_data.py  [추적] 1.6KB
        peek_lp.py  [추적] 922B
        q4_weekday_test.py  [추적] 5.2KB
        q8_weekday_test.py  [추적] 6.3KB
        subway_probe.py  [추적] 1.4KB
        subway_probe2.py  [추적] 1.5KB
      notebook_patches/
        __pycache__/  [무시 : 캐시, 생략]
        nb_cells.py  [추적] 75.0KB
        nb_guide.py  [추적] 4.9KB
        nb_insert.py  [추적] 1.6KB
        nb_patch2.py  [추적] 16.7KB
        nb_patch3.py  [추적] 3.4KB
        nb_patch4.py  [추적] 8.8KB
        nb_patch5.py  [추적] 2.0KB
        nb_patch6.py  [추적] 945B
        nb_patch7.py  [추적] 1.7KB
        nb_patch8.py  [추적] 4.0KB
        reorg_reports.py  [추적] 1.7KB
      compare_tree.py  [추적] 4.2KB
      fetch_data.py  [추적] 4.6KB
      fetch_road_ratio.py  [추적] 5.6KB
      md_to_pdf.py  [추적] 10.2KB
      nb_number_cells.py  [추적] 3.9KB
      nb_runner.py  [추적] 5.1KB
      project_tree.py  [추적] 5.3KB
      README.md  [추적] 8.9KB
      xlsx_peek.py  [추적] 2.5KB
    .env  [무시] 60B
    .gitignore  [추적] 899B
    pyproject.toml  [추적] 311B
    uv.lock  [추적] 247.1KB
  .gitignore  [추적] 792B
  2026-10-26_p2_handoff_Omen16.md  [추적] 152.0KB
  README.md  [추적] 6B
```
