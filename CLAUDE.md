# AI-X 리포 규칙

OMEN 16과 LG gram이 git으로 함께 쓰는 AI-X 작업 규칙이다. 규칙이 바뀌면 이 파일을 고치고, 커밋은 사용자가 한다.
`[공통]` 규칙(명령 승인, 한국어 답변, venv 경로, 노트북 편집 등)은 각 PC의 메모리에 있다.
메모리에 아래와 같은 내용의 옛 규칙이 남아 있으면 이 파일을 따른다. gram 메모리의 옛 규칙 정리는 사용자 승인 뒤에 한다.

## PC와 경로
| | OMEN 16 (`DESKTOP-5FIKM03`, 사용자 `jsgold`) | gram (`JSGOLD`, 사용자 `jsgol`) |
|---|---|---|
| 리포 | `D:\1_workspace\0.python\AI-X` (밑줄) | `d:\1.workspace\0.python\AI-X` (점) |
| p3 파이썬 | `<리포>\p3\.venv\Scripts\python.exe` (OMEN 3.14.6, `p3`에서 `uv sync`로 만듦) | 같음 |
| p2 파이썬 | `<리포>\p2\.venv\Scripts\python.exe` | 같음 |

- 2026-11-20부터 파이썬은 p3 파이썬을 쓴다. p3 분석, p3 도구, 공통 도구(`p2\tools`의 `md_to_pdf.py`, `project_tree.py`, `handoff_archive.py`, `compare_tree*.py`, `build_report_page.py` 등. 모두 파이썬 기본 모듈만 씀)가 모두 대상이다. p2 파이썬은 p3 환경에 없는 패키지가 꼭 필요한 p2 작업에만 쓰고, 쓰기 전에 알린다.

- 사용자는 한 PC의 작업을 끝내고 커밋·push한 뒤 다른 PC에서 pull해 이어 간다. PC 사이 충돌 경고나 확인 질문을 하지 않는다.
- 다른 PC의 기록이나 파일이 보이면 사용자가 커밋하고 pull한 것이다. 출처를 의심하거나 확인 명령을 제안하지 않는다.

## git과 작업 범위
- 명시적 허가 없이 commit·push를 하지 않는다. force push는 금지다. 스테이징도 승인받은 것만 한다.
- `.md` 파일은 git 추적 대상이다. 다른 PC에서 보고서를 다시 빌드할 수 있게 하려는 것이다. `.md`를 무시하는 규칙을 넣지 않고, 새로 만든 `.md`도 추적 목록에 넣는다(스테이징은 위 규칙대로 승인받고 한다). 내용물을 무시하는 폴더(`p1/rawfiles`, `p2/tools/_work`, `p2/p2_teamidea/scheme_team`)는 지금처럼 `README.md`만 올린다.
- 이 리포 밖에서 작업할 때는 먼저 묻는다.
- 다른 PC가 pull할 때 생길 문제(삭제, 이동, 덮어쓰기, 무시 규칙·경로 변경)는 지금 PC에서 해결 방법을 제안하고, 결정되면 여기서 처리한다. handoff는 pull 뒤에 읽히므로 "pull 전에 하라"는 경고를 쓰지 않고, 해결한 결과만 적는다.
- VS Code에서 노트북을 다시 실행해 생긴 형식 diff(키 순서, 실행 번호, 그림 인코딩, 커널 표시 이름)는 되돌리자고 하지 않는다. 내용 변경인지 형식 변경인지만 나눠 알린다. 사용자가 커밋할 때 "형식 변경"이라고 적는다. `verify_nb.py`의 "실행 번호가 1부터 차례대로인가 : False"도 VS Code 실행 때문이면 같은 경우다.

## 답변과 데이터
- 답변은 한국어로 쓰고, 근거·출처는 답변 맨 아래 작은 글씨(`<sub>`)로 적는다.
- `.go.kr` 자료는 2차 검증(최종 호스트가 정확히 `.go.kr`, HTTPS 인증서 유효, 공식 포털 교차 확인)을 한 뒤 URL·파일명·저장 위치·검증 결과를 보여 주고 승인받은 뒤에만 받는다.
- p2 메인 데이터의 기준 연도는 언제나 2022년이다(교재 자료는 2022년 4월). 외부 자료는 2022년에 가장 가까운 판을 먼저 쓰고, 없으면 대체하기 전에 알린다. 다른 연도판은 교차 검증·비교에만 쓰고, 2022년판과의 차이를 보고서에 교차 검증으로 적는다.

## 도구 스크립트
- 작업 중 만든 스크립트는 scratchpad에 둔다. 세션 정리 때 일회성인지 판단한다.
- 계속 쓸 도구만 리포 도구 폴더(`p2\tools\`, `p2\tools\checks\`, `p2\p2_bus_prot2\tools\`, `p3\tools\` 등)로 옮겨 `Path(__file__).resolve()` 기준 상대 경로로 고치고, `p2\tools\README.md`(p3 도구는 `p3\tools\README.md`) 목록에 넣고, 승인받아 `git add`한다. 일회성 스크립트는 세션 절에 이름과 용도만 적는다.
- 도구 실행 산출물은 `tools/_work/`(git 무시)에 둔다.
- `p2\p2_bus_prot2\tools\build_nb.py`는 경로를 검사하지 않는다. 01 노트북은 `build_nb.py p2_bus_prot2/01_교재데이터_필요구_선별.ipynb`로만 빌드한다. 경로 경고 코드를 넣는 일이 남아 있다. 02는 `build_nb02.py --build`다.

## git이 추적하지 않는 파일
- 새로 받거나 만든 파일이 git 비추적 타입이면(csv, zip, html, pkl, `tools/_work` 산출물, `p1/rawfiles` 등) 세션 정리 때 세션 절에 이름, 위치, 크기, 출처나 만든 도구, 다른 PC에 필요한지와 구하는 법을 빠짐없이 적는다. 다른 PC에 필요한 것은 하루 마무리 때 `## 남은 일`의 표에 누적한다.
- 그런 파일을 모으는 하위 폴더에는 `README.md`(용도, git에 올라가지 않는다는 것, 파일 목록, handoff 안내)를 두어 폴더 흔적을 git에 남긴다. `.gitignore`가 폴더 규칙(`dir/`)이면 `dir/*`와 `!dir/README.md`로 바꾸고 바로 알린다. `git check-ignore -v`로 확인한다.
- README 목록은 빼지 않고 최신으로 유지하고, 하루 마무리 때 폴더 내용과 맞춘다. 지금 대상 : `p1/rawfiles`, `p2/rawfiles`, `p2/rawfiles/dem`, `p2/tools/_work`, `p2/p2_bus_prototype/outputs`, `p2/p2_bus_prot3_week3/outputs`, `p2/p2_teamidea/scheme_team`, `p2/p2_teamidea/cluster27_28/outputs`, `p3/scheme`, `p3/rawfiles`, `p3/p3_prototype/outputs`, `p3/tools/_work`.

## handoff
- 파일은 `2026-11-18_p3_handoff_Omen16.md`(p3)이고 최신 기록이 위에 온다. p2 기록은 `2026-10-26_p2_handoff_Omen16.md`와 `handoff_archive\YYYY-MM.md`에 있다. p2는 2026-11-17에 끝났고 그 파일에는 더 쓰지 않는다. 맨 위 `## 남은 일`(할 일, 결정 대기, 보류, 다른 PC가 할 일, 필요한 비추적 파일)은 하루 마무리 때 덮어쓰고, 끝난 항목은 지운다. 보류 항목은 사용자에게 다시 묻지 않는다.
- 최신 상태는 언제나 `## 남은 일`과 그 아래 최신 절이다. 메모리는 PC마다 따로 있어 늦거나 다를 수 있다. 다르면 handoff를 따르고, 그 차이를 문제로 보고하거나 메모리를 고치자고 제안하지 않는다.
- handoff에는 사용자가 지시한 세션 정리와 하루 마무리 때만 쓴다. 작업 중에 조각을 덧붙이지 않는다. 넣을 문구를 직접 지시하면 그 부분만 반영한다. 옛 절의 글자는 고치지 않는다.
- 읽는 범위 : 전체를 한 번에 읽지 않는다. 다른 PC 작업을 이어받으면 `## 남은 일`을 읽고 자기 PC 절이 나오기 전까지 읽는다. 같은 PC의 새 세션은 `## 남은 일`과 맨 위 세션 절 1개를 읽는다. 더 필요하면 아래로 내려가고, 그다음 `handoff_archive\p3_YYYY-MM.md`(p2는 `handoff_archive\YYYY-MM.md`)를 본다.

## 세션 정리
- 사용자가 지시할 때 `## 남은 일` 바로 아래에 `## YYYY-MM-DD 세션 (PC, 세션 ID 앞 8자리, KST 시작–끝)` 절을 1개 쓴다. 절차는 리포 스킬 `.claude\skills\session-wrapup`을 따른다(스킬이 보이지 않는 세션에서는 이 파일대로 직접 한다). AI-X가 아닌 작업의 세션 정리는 OMEN 개인 스킬 `thread-wrapup`이 한다.
- 내용 : 한 일, 바꾼 파일, 결과 숫자, 사용자 결정과 원문, git이 추적하지 않는 파일, 도구 판단, 이어서 할 일.
- 5천 자를 기준으로 쓰고, 넘어도 자르지 않는다. 코드, diff, 과정 서술은 넣지 않고, 설명만 한 내용은 주제 이름만 적는다. 시각은 시작과 끝만 적는다.
- 파일도 결정도 바뀌지 않은 세션은 쓰지 않는다. 세션이 동시에 돌면 세션 정리는 한 번에 하나씩 한다.

## 하루 마무리
- 사용자가 지시할 때, 하루를 끝내거나 PC를 바꾸기 전에 한다. 절차는 리포 스킬 `.claude\skills\daily-wrapup`을 따른다(스킬이 보이지 않는 세션에서는 이 파일대로 직접 한다).
- 순서 : (1) 아직 세션 절이 없는 작업을 먼저 쓴다 (2) README 목록과 다른 PC의 pull 문제를 점검한다 (3) `## YYYY-MM-DD 하루 요약 (PC)` 절에 요약, 분석 결과에서 바뀐 것, git 상태를 쓴다 (4) `## 남은 일`을 덮어쓴다 (5) `p2\tools\handoff_archive.py`를 실행한다 (6) 구조도를 갱신한다.
- `handoff_archive.py`는 위에서부터 양쪽 PC의 절이 한 번씩 나올 때까지만 남기고, 그 아래 절을 글자 그대로 `handoff_archive\p3_YYYY-MM.md`로 옮긴다(p3 handoff 대상, 2026-11-19부터. 그 전의 p2 보관은 `handoff_archive\YYYY-MM.md`).
- AI-X의 `ai-x-log`, `ai-x-thread`는 새로 만들지 않는다. 지난 기록은 고치지 않고 그대로 둔다.

## 구조도
- 구조도는 리포 루트의 `project_tree.md` 1개만 둔다. handoff에 붙이지 않는다.
- 하루 마무리 때 다른 파일을 모두 고친 뒤 맨 마지막에 `<p3 파이썬> p2\tools\project_tree.py --write project_tree.md`로 덮어쓴다. 머리말(PC, 경로, git 브랜치·HEAD, 파이썬 버전)과 파일마다 git 상태·크기가 들어간다. 도구가 없는 세션은 같은 내용을 직접 적는다.
- 그 작업 단계에 새로 받은 데이터 줄 끝에는 ` — 받은 스크립트 안내(예 : tools\fetch_data.py people2022h1), 출처·범위·크기`를 덧붙인다. 스크립트 내용은 넣지 않는다.
- 다른 PC 작업을 이어받으면 먼저 `<p3 파이썬> p2\tools\compare_tree.py project_tree.md`로 [무시] 파일 차이를 확인한다. 필요한 비추적 파일이 빠졌거나 설명되지 않는 차이가 있으면 `<p3 파이썬> p2\tools\compare_tree_full.py project_tree.md`로 추적 파일까지 모두 대조한다.
