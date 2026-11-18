# AI-X p3 인계 (handoff)

읽는 법 : 최신 기록이 위에 온다. 전체를 한 번에 읽지 않는다. 다른 PC 작업을 이어받으면 `## 남은 일`을 읽고 자기 PC 절이 나오기 전까지 읽는다. 같은 PC의 새 세션은 `## 남은 일`과 맨 위 세션 절 1개를 읽는다. 더 필요하면 아래로 내려가고, 그다음 `handoff_archive\p3_YYYY-MM.md`를 본다. 규칙은 `CLAUDE.md`, 폴더 구조는 `project_tree.md`에 있다. p2 기록(2026-10-26–11-17, 끝남)은 `2026-10-26_p2_handoff_Omen16.md`에 있다.

## 남은 일 (2026-11-19 OMEN 16 작성, 하루 마무리 때 덮어씀)

### 할 일
1. 스테이징·커밋·push : 사용자가 한다.
   - 수정(M) : `CLAUDE.md`, `.claude\skills\daily-wrapup\SKILL.md`, `2026-10-26_p2_handoff_Omen16.md`(맨 위 p2 마무리 안내 2줄만), `p2\tools\handoff_archive.py`, `p2\tools\token_audit.py`, `p2\tools\README.md`, `p3\pyproject.toml`, `project_tree.md`
   - 새 파일(??) : 이 handoff, `p3\uv.lock`, `p3\p3_prototype\01_데이터_탐색.ipynb`, `p3\reports\md\p3_데이터설명_보고서_v1_2026-11-19.md`, `p3\reports\pdf\p3_데이터설명_보고서_v1_2026-11-19.pdf`
   - 삭제·이동·무시 규칙 변경은 없다.
2. VS Code 커널을 `p3\.venv`로 바꾼다. 사용자가 집에서 한다("차후에 집에 가면 내가 바꿀게"). 그때까지 분석은 p2 파이썬으로 실행한다.
3. p3 탐색 1단계를 설계 보고 → .py 테스트 → 노트북 순서로 진행한다.
   - 데이터 불러오기와 형태·자료형 확인
   - `Activity`, `subject` 빈도
   - `features.csv`와 데이터 열 이름 대조(`fBodyGyro` 중복 포함)
4. 작은 결함(고치지 않음) : `md_to_pdf.py`가 `<sub>` 태그를 바꾸지 못해 글자 그대로 찍는다. 보고서 근거는 `<sub>` 대신 맨 끝 `## 근거` 절로 쓴다.

### 사용자 결정 대기
1. `features.csv` 중복(`fBodyGyro`의 `bandsEnergy` 14개 × 3번)을 고치는 방법. 예를 들면 데이터 헤더 순서대로 `.1`/`.2`를 붙인다. 탐색 단계에서 설계와 함께 다시 제안한다.
2. 학생용 노트북의 `subject` 포함과 `random_state` 없음을 따를지, 고칠지.
3. `p3\scheme`에 git이 무시하는 csv 2개가 있다. 이 폴더에 `README.md`를 두고 CLAUDE.md의 README 대상 목록에 넣을지. `p3\rawfiles`, `p3\tools`(빈 폴더)는 어떻게 쓸지.
4. p3에서도 쓰는 `p2\tools`의 공통 도구(`md_to_pdf.py`, `render_pdf.ps1`, `build_report_page.py`, `handoff_archive.py`, `project_tree.py` 등)를 리포 공통 위치로 옮길지. 지금은 `p2\tools`에 그대로 두고 쓴다.
5. p2 handoff `## 남은 일`의 공통 항목은 p2 handoff에 그대로 있다. 끝난 세션 scratchpad 정리(결정 대기 8번), `thread-wrapup`의 세션 이름 찾는 법(7번), 도구 작은 결함(할 일 2번)이다. 필요하면 p3 쪽으로 다시 연다.

### 보류 (사용자 지시로 묻지 않음)
- `p3\.venv`와 환경변수 : 건드리지 않는다("환경변수는 건들지마 …, 지금은 일단 성공한 채로 둬").
- 사용자가 직접 할 것 : 끝난 프로젝트 메모리 보관(p1·p2, 11-16 결정, p2 handoff 보류 첫 항목).
- 메모리 크기 경고 훅 : 후보로 유지(p2 handoff 보류).

### 다른 PC가 할 일
1. `[공통]` 메모리
   - 지움 : `stop-on-error-warning`(11-18에 만들었다가 11-19 사용자 지시로 지움). gram에는 이 메모리가 없을 것이다.
   - 새로 만듦 : `triage-errors-by-impact`([공통]). 규칙 : 명령에서 오류·경고가 나오면 바로 재실행하지 말고 원인을 먼저 파악·검토한다. 줄바꿈 경고처럼 목적에 크게 어긋나지 않으면 계속하고 보고에 한 줄 적는다. 목적·결과물에 큰 영향을 주거나 데이터를 잃을 위험이 있으면 멈추고 보고한다. Why(원문) : "오류가 발생하면 바로 재실행 하지 않고 어떤 오류인지 먼저 파악&검토한 뒤에, 줄바꿈 오류 같이 원래 목적에 크게 위배되지 않는 오류라면 실행하고, 목적에 큰 영향을 미치거나, 결과물이 크게 달라지거나, 아예 데이터가 날아갈 위험이 있는 오류라면 멈추고 나한테 보고하는 방향으로 가자."
2. gram의 전역 `CLAUDE.md`나 메모리가 p2 handoff를 최신 진행 상황으로 가리키면 p3 handoff로 바꾼다. OMEN 전역 `CLAUDE.md`는 바꿨다.
3. p3 가상환경 : `p3`에서 `uv sync`로 만든다. gram에 uv가 있는지는 확인하지 않았다. OMEN은 Python 3.14.6, uv 0.11.32다.
4. 확인 : `p3\scheme\data01_train.csv`는 줄 5,882개(머리 1줄 + 5,881행), `features.csv`는 줄 562개(머리 1줄 + 561행)여야 한다.
5. VS Code에 `p3\p3_prototype\01_데이터_탐색.ipynb`가 열려 있으면 저장하지 말고 Revert File로 다시 불러온다.

### 필요한 비추적 파일
| 위치 | 내용 | 크기 | 구하는 법 |
|---|---|---|---|
| `p3\scheme\data01_train.csv` | p3 교재 데이터(5,881행 × 563열) | 38,574,479 bytes | 사용자가 교재 자료에서 직접 복사(`*.csv` 무시) |
| `p3\scheme\features.csv` | 변수 이름 표(561행 × 4열) | 29,048 bytes | 같음 |
| `p3\.venv\` | p3 가상환경 | — | `p3`에서 `uv sync` |

p2에 필요한 비추적 파일은 p2 handoff `## 남은 일`의 표에 있다.

---

## 2026-11-18 하루 요약 (OMEN 16, 세션 절 1개)

> 시작 상태 : main `7bc04b0`("p3 starting setup"). 커밋은 사용자가 한다.

**요약** :
- p2를 끝내고 p3를 시작했다. p3 교재 자료를 읽고 데이터를 확인했다.
- `p3\.venv`를 만들고, 탐색용 노트북을 만들었다.
- 데이터 설명 보고서 v1을 md, PDF, Artifact로 냈다.
- handoff를 p3 전용 파일로 나눴다. p2 handoff에는 마무리 안내만 넣었고, 규칙·스킬·도구가 p3 handoff를 가리키게 바꿨다.
- 오류 처리 메모리를 "무조건 멈춤"에서 "영향을 보고 판단"으로 바꿨다.

**분석 결과에서 바뀐 것** : p3 데이터 사실 확인(세션 절의 결과 숫자). p2 분석 결과는 바뀌지 않았다.

**git 상태 (11-19 02:10, 커밋 안 함)** :
- 수정(M) : `.claude\skills\daily-wrapup\SKILL.md`, `2026-10-26_p2_handoff_Omen16.md`, `CLAUDE.md`, `p2\tools\README.md`, `p2\tools\handoff_archive.py`, `p2\tools\token_audit.py`, `p3\pyproject.toml`, `project_tree.md`(구조도 갱신)
- 새 파일(??) : `2026-11-18_p3_handoff_Omen16.md`, `p3\p3_prototype\`, `p3\reports\`, `p3\uv.lock`
- 삭제(D) : 없음. 노트북은 새 파일뿐이다.
- `git status`에 줄바꿈 경고(`LF will be replaced by CRLF`)가 4개 파일에서 나왔다 : `daily-wrapup\SKILL.md`, `handoff_archive.py`, `token_audit.py`, `pyproject.toml`. `core.autocrlf=true`라 커밋 때 맞춰진다. 사용자 결정으로 그대로 둔다("그대로 두고").

---

## 2026-11-18 세션 (OMEN 16, `c918b7fb`, KST 11-18 06:22–11-19 02:10)

**한 일** :
- p2 종료, p3 시작. 사용자 원문 : "p2 프로젝트는 끝났어. 이제 p3 시작이야. 폴더 만들어 뒀으니까, 그 폴더의 가상환경이 이제부터 p3의 작업환경인거 인지해". p3 주제는 스마트폰 센서 데이터로 행동 6가지를 분류하고 랜덤포레스트 변수 중요도를 분석하는 것이다(UCI HAR).
- p3 scheme 읽기 : 교재 PDF(29쪽), 학생용 노트북(155셀), `data01_train.csv`, `features.csv`.
- p3 가상환경 : 사용자가 `uv init`을 해 둔 상태에서 `uv add`로 `p3\.venv`를 만들었다(Python 3.14.6, uv 0.11.32).
  - 실행 중 경고 2개가 나왔는데 멈추지 않고 계속 진행해서 사용자 지적을 받았다. 하나는 `VIRTUAL_ENV`가 p2 `.venv`를 가리킨다는 것, 다른 하나는 하드링크 실패로 복사했다는 것이다.
  - 환경변수는 사용자 결정에 따라 건드리지 않고 그대로 두었다.
- 설명만 한 주제 : `.venv\.gitignore`(`*`)가 생긴 이유, 하드링크와 실패 원인(uv 캐시는 C:, 프로젝트는 D:).
- 탐색용 노트북 `p3\p3_prototype\01_데이터_탐색.ipynb`를 만들었다(셀 2개 : 제목 마크다운, 빈 코드 셀). VS Code 커널을 p3로 바꾸는 일은 사용자가 집에서 한다. 그때까지 분석은 p2 파이썬으로 한다.
- 데이터 설명 보고서 v1을 md와 PDF로 만들었다.
  - 첫 PDF에 `<sub>` 태그가 글자 그대로 찍혀서, 근거를 맨 끝 `## 근거` 절로 바꾸고 같은 v1로 다시 만들었다.
  - 같은 보고서를 HTML로 바꿔 Artifact로 게시했다 : https://claude.ai/artifact/ST4TbzZnWZAgdm7FwqA2Cg (비공개). 클라우드 프로젝트 라이브러리에 바로 올리는 도구는 로컬에 없다.
- handoff 나누기
  - 세션 정리로 이 절을 처음에는 p2 handoff에 넣었다. 사용자 지적("이건 p3 handoff인데 왜 제목이 갱신이 안돼있을까?")을 받고 이 파일로 옮겼다.
  - p2 handoff에서 그 절을 뺄 때 `sed`가 p2 handoff 전체의 줄 끝을 CRLF에서 LF로 바꿨다. 곧바로 CRLF로 되돌렸고, HEAD와 바이트까지 같은 것을 확인한 뒤 p2 마무리 안내 2줄을 넣었다.
  - 규칙·스킬·도구를 p3 handoff에 맞춰 고쳤다. `handoff_archive.py`의 보관 파일 이름은 `p3_YYYY-MM.md`로 나눴다.
- 메모리
  - `stop-on-error-warning`([공통])을 11-18에 만들었다가 11-19 사용자 지시로 지웠다.
  - 그 자리에 `triage-errors-by-impact`([공통])를 새로 만들었다.
  - `ai-x-p3-start`는 만들었다가 사용자 지시로 지웠다(handoff와 내용이 겹침).

**바꾼 파일** :
- 수정
  - `p3\pyproject.toml`(uv add로 의존성 7개 추가 : ipykernel, joblib, matplotlib, numpy, pandas, scikit-learn, seaborn)
  - `CLAUDE.md`(handoff 절의 파일 이름과 p2 기록 위치, 보관 파일 이름 `p3_YYYY-MM.md`, 3곳)
  - `.claude\skills\daily-wrapup\SKILL.md`(handoff 경로)
  - `p2\tools\handoff_archive.py`(대상 p3 handoff, 보관 파일 이름 앞에 `p3_`)
  - `p2\tools\token_audit.py`(대상 p3 handoff)
  - `p2\tools\README.md`(`handoff_archive.py` 설명)
  - `2026-10-26_p2_handoff_Omen16.md`(맨 위 p2 마무리 안내 2줄만)
- 새 파일
  - 이 handoff
  - `p3\uv.lock`
  - `p3\p3_prototype\01_데이터_탐색.ipynb`
  - `p3\reports\md\p3_데이터설명_보고서_v1_2026-11-19.md`
  - `p3\reports\pdf\p3_데이터설명_보고서_v1_2026-11-19.pdf`(242,453 bytes)
- 리포 밖
  - `p3\.venv\`
  - 전역 `C:\Users\jsgold\.claude\CLAUDE.md`(AI-X 최신 진행 상황 → p3 handoff, p2 기록 위치)
  - 메모리 `triage-errors-by-impact.md`, `MEMORY.md` 한 줄

**결과 숫자** :
- `data01_train.csv`
  - 5,881행 × 563열(센서 변수 561 + `subject` + `Activity`), 빈칸 0, 센서 값은 모두 -1–1
  - 행동별 행 수 : LAYING 1,115, STANDING 1,087, SITTING 1,032, WALKING 998, WALKING_UPSTAIRS 858, WALKING_DOWNSTAIRS 791
  - 정적 3,234행(55.0%), 동적 2,647행(45.0%)
- 변수 561개 구성 : 시간 영역 3축 200, 시간 영역 크기 65, 주파수 영역 3축 237, 주파수 영역 크기 52, angle 7
- `features.csv` 결함 : 462–503행(`fBodyGyro`의 `bandsEnergy`)이 42줄인데 이름은 14개이고, 각각 `.1`/`.2` 붙임 없이 3번씩 되풀이된다. 그대로 merge하면 중요도 28개가 빠지고 14개가 3번씩 세어진다.
- 학생용 노트북 주의점 3가지
  - `subject`가 입력 변수에 포함된다.
  - `random_state`가 없다.
  - 미션 2 대체 셀은 그대로는 동작하지 않는다.
- 보고서 HTML 변환 : 숫자 127개가 변환 전후 순서까지 일치했다.

**사용자 결정** :
- 메모리에 p3 시작을 쓰지 않음 : "뭣하러 굳이 p3 시작을 메모리에 남기냐 어차피 세션 마무리 하면 handoff 쓸텐데", "일단 메모리는 지워"
- 경고가 나오면 멈춤(11-18) : "오류가 나왔으면 일단 멈춰야지 강제로 진행하는건 뭘까?", "명령에서 오류나 경고가 나오면 그 자리에서 멈추고 먼저 보고한다 이건 메모리 추가해"
  - 11-19에 다음 원문으로 바꿨다 : "그대로 두고, 오류가 발생하면 무조건 멈추는 규칙도 삭제해. 대신 오류가 발생하면 바로 재실행 하지 않고 어떤 오류인지 먼저 파악&검토한 뒤에, 줄바꿈 오류 같이 원래 목적에 크게 위배되지 않는 오류라면 실행하고, 목적에 큰 영향을 미치거나, 결과물이 크게 달라지거나, 아예 데이터가 날아갈 위험이 있는 오류라면 멈추고 나한테 보고하는 방향으로 가자."
- 환경변수와 가상환경 : "환경변수는 건들지마 어차피 그 패키지들은 가상환경을 폐기할 때 같이 삭제되니까, 지금은 일단 성공한 채로 둬"
- 노트북 위치 : "예시 위치와 파일명 그대로 폴더 만들어서 노트북 만들고 커널 바꿔. 데이터 뜯어보는 과정을 여기서 할거야"
- 당분간 p2 환경 사용 : "그럼 일단은 p2의 환경으로 진행해. 차후에 집에 가면 내가 바꿀게"
- 보고서 PDF까지 만들기 : md만 쓰고 PDF 명령의 허락을 다시 물은 데 대해 "왜 바로 안만들고 md만 만들어?" → "만들어". 보고서 요청에는 PDF 변환 실행 허락까지 들어 있는 것으로 본다.
- Artifact 게시 : "이거 아티팩트화 해서 클라우드 라이브러리에 올려."
- handoff 나누기 : "이건 p3 handoff인데 왜 제목이 갱신이 안돼있을까? p2 handoff는 p2에서 잘 마무리한거 아니었나?" → "전부 기록하고, 추가로 p2 handoff에 p2는 마무리 되었다는 사실도 삽입해. 작업 끝나면 하루 마무리까지 진행해"
- git 줄바꿈 경고 : "그대로 두고"

**git이 추적하지 않는 파일** :
- `p3\scheme\data01_train.csv`, `p3\scheme\features.csv` : 사용자가 넣은 교재 데이터이고, 루트 `.gitignore`의 `*.csv`로 무시된다. 다른 PC에 필요하며, 크기와 구하는 법은 `## 남은 일` 표에 있다.
- `p3\.venv\` : uv가 만든 `.gitignore`(`*`)로 무시된다. 다른 PC는 `uv sync`로 만든다.
- `p3\rawfiles\`, `p3\tools\`는 빈 폴더라 git에 올라가지 않는다.
- scratchpad(일회성) : 보고서 HTML 1개(Artifact 원본), PDF 쪽 그림 4장

**도구** : 재사용 = `handoff_archive.py`, `token_audit.py`를 p3 handoff 대상으로 고쳤다(`p2\tools`에 그대로 둠). 쓴 도구 : `md_to_pdf.py --theme report`, `render_pdf.ps1`, `build_report_page.py` / 일회성 = 없음(scratchpad에 스크립트 없음)

**이어서 할 일** : `## 남은 일`의 할 일 2·3번, 결정 대기 1–3번
