# AI-X 인계 (handoff)

읽는 법 : 최신 기록이 위에 온다. 전체를 한 번에 읽지 않는다. 다른 PC 작업을 이어받으면 `## 남은 일`을 읽고 자기 PC 절이 나오기 전까지 읽는다. 같은 PC의 새 세션은 `## 남은 일`과 맨 위 세션 절 1개를 읽는다. 더 필요하면 아래로 내려가고, 그다음 `handoff_archive\YYYY-MM.md`를 본다. 규칙은 `CLAUDE.md`, 폴더 구조는 `project_tree.md`에 있다.

## 남은 일 (2026-11-03 OMEN 16 작성, 하루 마무리 때 덮어씀)

### 할 일
1. 사용자 : 확인 후 커밋·push. 두 세션과 하루 마무리의 변경이 섞여 있으니 나눠서 본다. 스테이징된 것은 없다. 새 도구 `handoff_archive.py`, `token_audit.py`, `nb_patch9.py`는 승인받아 `git add`한다.
   - 세션 `8b59abb1`(규칙 정리) : `CLAUDE.md`(새), `project_tree.md`(새), `handoff_archive\`(새), 이 handoff, `claude_setup\`(새), `p2\tools\project_tree.py`, `compare_tree.py`, `handoff_archive.py`(새), `token_audit.py`(새), `p2\tools\README.md`
   - 세션 `5cbb768e`(원자료 지표 비교) : 노트북 3개(`p2_bus_prot2\01_교재데이터_필요구_선별.ipynb`, `p2_bus_prot2\02_외부데이터_보완_선별.ipynb`, `p2_bus_prototype\01_정류장_유동량_지도.ipynb`, 모두 내용 변경), `p2\p2_bus_prot2\tools\`의 `cells_code.py`, `cells_md.py`, `dev_run.py`, `build_nb.py`, `build_nb02.py`, `p2\tools\notebook_patches\nb_patch9.py`(새), `p2\tools\README.md`
   - 하루 마무리 : 이 handoff, `project_tree.md`, `p2\tools\_work\README.md`, `p2\rawfiles\dem\README.md`(DEM 받는 법 안내를 `handoff_archive\2026-10.md`로 고침)
2. VS Code에 위 노트북 3개가 열려 있으면 저장하지 말고 Revert File로 다시 불러온다. prototype의 새 셀(Q9, Q10)은 출력이 저장되어 있지 않다.
3. 20만 배수 알림 문구와 토큰 표시줄이 화면에 보이는지 확인한다. 아직 확인하지 못했다.
4. 며칠 쓴 뒤 사용자가 허락하면 `p2\tools\token_audit.py`로 실제 절감을 잰다.

### 사용자 결정 대기
1. 메모리 누적 대책 : 목록과 `CLAUDE.md`의 크기 경고 훅, `CLAUDE.md`를 p1·p2로 나누기, 끝난 프로젝트 보관(위치는 리포 안 또는 여유로운 드라이브)
2. 두 마무리 스킬을 리포 `.claude\skills\`로 옮길지
3. 코디네이터가 있는 클라우드 프로젝트를 문서 작업에 시험해 볼지
4. 종합을 원자료 지표로 바꿀지(지금은 기존 지표 그대로). 세션 `5cbb768e`의 권장 : 제안의 5–11번을 비교한 뒤 한 번에 정한다

### 보류 (사용자 지시로 묻지 않음)
- 검토에서 남은 것 : `build_nb.py` 경로 경고, 두 빌더의 커널 준비 대기가 `try` 밖, `supply_test`의 공급 0·구 순서 방어, `fetch_road_ratio.py` 응답 내용 확인, 주제 1 막대의 무한대 값, 중복(`mv_cache.py`와 집계 셀, 두 빌더의 실행부, 셀 순서 두 곳), B3
- 받아 둔 도로율 CSV를 Q8(prototype)·주제 13(prot2)에 반영할지
- gram에만 있는 p1 실행 산출물을 지울지
- 그림 안의 칸 제목을 ① 상관분석 / ② 구별 이상치 검정으로 바꿀지, 노션에 올릴 zip을 만들지
- CARTO 키 재발급(리포를 공유하거나 public으로 바꾸기 전에는 반드시 한다), `p2\.env` 크기 차이도 그때 맞춘다
- 옛 `aix` 경로 메모리, `memory.bak-20261026` 정리(OMEN), 출처를 모르는 클라우드 세션 2개, prot2 보류 주제 10·12·13·14
- 자세한 내용은 `handoff_archive\2026-10.md`의 gram 10-29 (2) 절과 아래 gram 10-29 (3) 절에 있다

### 다른 PC가 할 일 (gram)
1. pull한 뒤 `CLAUDE.md`를 읽는다. AI-X 규칙은 이제 이 파일 기준이다. handoff 구조와 세션 정리·하루 마무리 방식이 2026-11-03에 바뀌었다. 구조도는 `project_tree.md` 1개만 둔다.
2. `[공통]` 규칙 메모리를 같은 이름으로 맞춘다(gram 중심 메모리, 이미 맞으면 그대로 둔다).
   - 새로 `report-only-on-request`([공통]) : 보고서는 사용자가 요청할 때만 한 번에 제대로 쓰고, 분석이 바뀌어도 스스로 고치거나 새 판을 만들지 않는다. Why : 2026-11-03 "보고서는 내가 요청할 때 한번만 제대로 쓰도록 기록해둬"
   - 새로 `notebook-cell-number-labels`([공통]) : 노트북을 편집할 때 모든 셀 맨 위에 번호를 단다(코드 `# [셀 N]`, 마크다운 `[셀 N]` + 빈 줄, 1부터 VS Code 순서). 셀을 넣거나 빼면 뒤쪽 번호를 다시 맞춘다. prot2 01·02는 빌더가 달고, 빌더가 없는 노트북은 `p2\tools\nb_number_cells.py`로 단다. p2 전체에 적용하고 p1은 하지 않는다. Why : 2026-10-30 "앞으로 노트북 편집할 땐, 모든 셀에 셀 번호를 주석이나 텍스트로 셀 최상단에 달아줘", "p1은 하지말고, p2아래 모든 노트북에 달아줘"
   - 고침 `no-tilde-ranges`([공통]) : 이유는 대화창에 출력되는 글의 `~ … ~`가 취소선으로 바뀌기 때문이다. 이미 있는 파일의 `~`는 읽어서 뜻이 통하면 고치지 않는다.
   - 고침 `local-no-review-gate`([공통]) : 이전 기록에 "유지 여부 답을 받지 못했다"고 남은 보고서도 유지·삭제를 다시 묻지 않는다. Why : 2026-10-29 OMEN에서 2차 보고서 v5 유지 여부를 물었다가 강하게 지적받음
   - 지움 `memory-check-question` : 사용자 지시로 삭제했다. gram에도 만들지 않는다.
3. gram 메모리에 남은 옛 AI-X 규칙은 `CLAUDE.md`로 대체됐다. 사용자 승인 뒤 목록에서 뺀다 : `daily-handoff-routine`, `ai-x-rules`, `handoff-is-latest`, `gram-sync-via-git`, `handoff-record-untracked-files`, `track-folder-trace-in-git`, `fix-pull-issues-before-push`, `share-tool-scripts-via-git`, `one-pc-at-a-time`, `notebook-format-diff-ok`, `build-nb-path-warning`, `wrapup-only-when-instructed`, `handoff-project-tree`, `data-base-year-2022`
4. `ai-x-log`, `ai-x-thread`는 새로 만들지 않는다.
5. 기본 effort high, 컨텍스트 알림 훅과 `context-watch` 스킬, 토큰 표시줄, 고친 `daily-wrapup`·`session-wrapup`, 전역 `CLAUDE.md`, 메모리 변경을 gram에도 적용한다(사용자 지시). 방법은 아래 세션 `8b59abb1` 절의 "gram 적용 방법"에 있다.
6. VS Code에 열린 노트북이 바뀌었으면 저장하지 말고 Revert File로 다시 불러온다. 2026-11-03에 3개(위 할 일 1번), 2026-10-29–30에 p2 노트북 10개가 바뀌었다.
7. 확인(리포 `d:\1.workspace\0.python\AI-X`에서, 명령은 설명하고 허락받은 뒤 실행). 숫자는 OMEN 결과다.
   - `p2\.venv\Scripts\python.exe p2\tools\compare_tree.py project_tree.md` : [무시] 파일 차이 확인
   - `p2\.venv\Scripts\python.exe p2\p2_bus_prot2\tools\verify_nb.py` : 통과. 01은 95셀·그림 21개, 02는 55셀
   - `p2\.venv\Scripts\python.exe p2\tools\nb_number_cells.py --check p2\p2_bus_prototype\01_정류장_유동량_지도.ipynb` : 통과. 114셀
8. 2026-10-29–30 절 "★ gram 새 세션이 할 일"의 4번(`dev_run.py`·`report_figs.py` 셀 순서의 `t4_rank`)도 함께 본다.

### 필요한 비추적 파일 (자세한 목록은 `project_tree.md`와 각 폴더 README)
| 위치 | 내용 | 크기 | 구하는 법 |
|---|---|---|---|
| `p2\.env` | `CARTO_KEYS` 한 줄 | 60B | 사용자가 직접 만든다 |
| `p2\scheme\` | 교재 CSV | 가장 큰 파일 1.3GB, 107.0MB | 교재 자료, 다른 PC에서 복사 |
| `p2\rawfiles\` | 외부 CSV·zip 11개 | 약 437MB | `p2\tools\fetch_data.py`, `fetch_road_ratio.py`, 일부는 사용자가 받음(`p2\rawfiles\README.md`) |
| `p2\rawfiles\dem\` | 공개DEM 90m zip 13개 | 약 3.7MB | 사용자가 받음(`p2\rawfiles\dem\README.md`) |
| `p1\rawfiles\` | p1 원본 자료 9개 | 약 8.4MB | `p1\rawfiles\README.md` |
| `p2\tools\_work\prot2_mv_cache.pkl` | 생활이동 집계 캐시 | 약 102MB | `p2\p2_bus_prot2\tools\mv_cache.py`로 다시 만든다 |
| `p2\p2_bus_prototype\outputs\` | 지도 html 9개 | 약 34MB | 노트북을 실행하면 생긴다 |

---

## 2026-11-03 세션 (gram, `fabce2ac`, KST 08:29–08:45)

**한 일** : pull한 `6a40b9f`의 규칙 변경을 gram에 반영했다(`## 남은 일`의 gram 항목 1–8, 세션 `8b59abb1` 절의 "gram 적용 방법" 1–7). 그 뒤 구조도 전체와 메모리 동기화를 다시 대조했고, 구조도 대조 순서를 규칙으로 적었다. 분석과 노트북은 건드리지 않았다.

**바꾼 파일** :
- 리포 : `CLAUDE.md`(구조도 절의 대조 순서), `p2\tools\README.md`(새 도구 한 줄), `p2\tools\compare_tree_full.py`(새), 이 handoff
- 리포 밖 설정(gram) : `settings.json`(기본 effort xhigh → high, Stop 훅, 표시줄. `"model": "opus"`는 OMEN과 같아 그대로, 백업 `settings.json.bak.20261103083609`), 전역 `CLAUDE.md`(AI-X 안내 두 줄)
- 리포 밖 스킬·훅(gram) : `daily-wrapup`, `session-wrapup`(gram에 처음 설치, `claude_setup\` 사본과 같음), `context-watch`(경로 3곳을 gram 값으로), `hooks\tokens_statusline.py`와 버전 기록(`cc-token-statusline` 0.4.5)
- 리포 밖 메모리(gram 중심 메모리)
  - 새로 : `report-only-on-request`, `notebook-cell-number-labels`, `p2-venv-path`, `dont-delete-unasked`, `past-rules-2026-11-03`
  - 고침 : `no-tilde-ranges`, `local-no-review-gate`, `explain-before-running`, 옮긴 규칙을 가리키던 링크만 `reply-in-korean`, `version-dont-overwrite`, `dont-edit-past-memories`, `ask-download-before-substitute`
  - 옮김 : 옛 AI-X 규칙 14개를 `_moved-to-repo-claude-md\`로(내용 그대로, README 있음). `MEMORY.md` 목록에서 뺐다
  - 사본 : `_past-rules-2026-11-03\` 10개(전역 `CLAUDE.md`, settings, `MEMORY.md`, 고친 규칙 7개, 맨 위에 과거 규칙 표시)

**결과 숫자** :
- 구조도 전체 대조(OMEN 구조도 07:09와 이 PC) : 추적 200개가 모두 양쪽에 있다. 크기 표시는 HEAD와 같음 124, 줄바꿈만 다름 76, 설명 안 됨 0. git 상태가 다른 11개는 구조도를 쓴 뒤 커밋해서 새 파일 → 추적이 된 것이다
- [무시] 차이 : OMEN에만 24개, gram에만 14개, 크기 다름 3개(아래 "git이 추적하지 않는 파일")
- p2 파이썬 : OMEN 3.14.6, gram 3.14.4. 아래 확인 명령은 gram에서 통과했다
- `verify_nb.py` 통과 : 01은 95셀·그림 21장, 02는 55셀·그림 11장. `nb_number_cells.py --check` 통과 : prototype 114셀. OMEN 숫자와 같다
- `t4_rank` : `dev_run.py` 셀 순서 42개 중 하나로 들어 있고, `report_figs.py`도 그 순서를 읽는다
- `handoff_archive.py --check`(이 절을 쓰기 전) : 옮길 절 0개
- 메모리 대조 실패 0건 : handoff 지시 항목, `MEMORY.md` 목록 19개와 파일 일치, 규칙 메모리 13개의 링크, 정션, 사본 대조. OMEN 메모리 파일은 gram에서 읽을 수 없어 handoff와 git 이력에 적힌 내용 기준이다
- 훅 : 응답 뒤 `skills\context-watch\state\`에 이 세션 기록이 생겨 실제로 돈 것을 확인했다. 표시줄은 직접 실행으로 `[ctx 290k/1M 29%]` 출력을 확인했다. 둘 다 화면 표시는 미확인이다

**사용자 결정** :
- 반영 범위(옛 규칙 정리 승인 포함) : "이 노트북에 반영해야 할 것들은 지금 전부 싹 다 반영해둬. 규칙 없는건 전부 알맞게 만드는거 잊지말고."
- 대조 : "구조도랑 같은지 다시 제대로 체크해봐", "그리고 메모리 동기화도 다시 대조해"
- 구조도 대조 순서와 도구 추적 : "그거, 무시부터 확인해보고 이상이 있으면 full compare 쓰도록 규칙 써놔. 앞으로 쓸 일이 있나 싶지만 추적은 해둬야겠어". `CLAUDE.md`에는 "이상"을 필요한 비추적 파일이 빠졌거나 설명되지 않는 차이가 있는 경우로 풀어 적었다
- 마무리 : 처음에는 "랩업은 굳이 안할거야"였다가 "이 세션 마무리해. 하루 마무리는 좀 뒤에 할거야"로 바꿨다
- 판단해 정한 것(사용자에게 알림) : handoff 목록 밖의 `p2-venv-path`(`CLAUDE.md`가 `[공통]`으로 꼽는데 없었음), `dont-delete-unasked`(10-28 handoff "그 밖의 지시"가 어디에도 저장되지 않았음), `explain-before-running` 고침(읽기 전용 명령도 예외 아님, 11-03 지적). 앞의 두 이름은 gram에서 정해 OMEN과 다를 수 있다
- 정정 : 처음에 "꼭 필요한데 빠진 파일은 없다"고 보고했지만, `outputs\` 지도 html 9개는 `## 남은 일`의 필요한 비추적 파일 표에 있는데 gram에 없다. 사용자가 다시 대조하라고 해서 찾았다

**git이 추적하지 않는 파일** : 이 세션이 리포 안에 새로 받거나 만든 비추적 파일은 없다. 리포 밖의 설정·스킬·메모리·표시줄은 위 "바꾼 파일"에 있고 OMEN에는 이미 있거나 아래 "이어서 할 일"로 처리한다. gram과 OMEN의 [무시] 차이는 아래와 같다.
| 구분 | 위치와 파일 | 크기 | 다른 PC에 필요한지, 구하는 법 |
|---|---|---:|---|
| OMEN에만 | `p2\p2_bus_prototype\outputs\` 지도 html 9개 | 약 34MB | 필요한 비추적 파일 표에 있다. prototype 노트북을 실행하면 생긴다. 같은 이름의 지도가 gram `p2\tools\_work\nb_out\`에 있다 |
| OMEN에만 | `p2\rawfiles\bus_hourly_2022.zip` | 32.3MB | 쓰는 코드 없음(노트북은 4월분 CSV를 쓴다). OA-12913 |
| OMEN에만 | `p2\rawfiles\도로현황(도로율)_20261028041206_2025판_잘림.csv` | 1,022B | 필요 없음(handoff 기록) |
| OMEN에만 | `_work\cache_10-3a.pkl`, `mv_all_cache.pkl`, `cache_mv_agg.pkl` | 34.7MB, 9.1MB, 9.2KB | `checks\` 스크립트와 `nb_runner.py`가 쓴다. README에는 다시 만들 수 있다고 되어 있고, 실행해 확인하지는 않았다 |
| OMEN에만 | `_work\` PDF 작업 폴더 6개, `page_OA-14991.html`, `project_tree_2026-10-28.md`, `checks\__pycache__\`, `p1\aix_beginner_p1eda\subway_heatmap.html` | 약 75MB 외 | 필요 없음(작업 부산물, p1 출력) |
| gram에만 | p1 `.venv` 3개, p1 실행 산출물 등 9개, `_work\pdf_present_v1\`·`v2\` | 약 58MB 외 | OMEN에 필요 없음. p1 산출물을 지울지는 보류 항목 |
| 크기 다름 | `p2\.env` 60B → 50B, `_work\nb_run.log`, `_work\mplconfig\` | | `.env`는 보류 항목, 나머지는 실행 기록 |

**도구** : 재사용 = `p2\tools\compare_tree_full.py`(사용자 지시로 추적, 스테이징함, README에 적음, 경로는 `Path(__file__)` 기준) / 일회성(scratchpad) = `apply_gram_rules.py`(메모리·스킬 반영), `apply_settings.py`(settings·전역 `CLAUDE.md`), `apply_rule.py`(`CLAUDE.md`·README 수정), `full_tree_compare.py`(`compare_tree_full.py`의 원본), `recheck_sync.py`(크기 차이 검증·메모리 대조), `hooktest\`(훅 파이프 테스트)

**이어서 할 일** :
- 사용자 : 확인 후 커밋·push. 스테이징됨 `p2\tools\compare_tree_full.py` / 수정 `CLAUDE.md`, `p2\tools\README.md`, 이 handoff
- 사용자 : VS Code 창을 다시 불러오고, 열린 노트북이 있으면 저장하지 말고 Revert File로 다시 불러온다. 알림과 토큰 표시줄이 화면에 보이는지 확인한다
- 하루 마무리 때 `## 다른 PC가 할 일`에 적는다 : 새로 `p2-venv-path`, `dont-delete-unasked`, 고침 `explain-before-running`(모두 `[공통]`, OMEN에 같은 내용이 있는지 확인하지 못함)
- 하루 마무리 때 `## 남은 일`의 gram 항목 1–8을 지운다
- 고치지 않은 것 : `compare_tree.py`는 폴더 차이를 찾아도 파일 수와 크기를 빈칸으로 보여 준다
- 다음 작업은 새 세션에서 한다(이 세션 컨텍스트 약 35만)

## 2026-11-03 하루 요약 (OMEN 16, 세션 절 2개)

> 시작 상태 : main `bce5455`("p2 수정사항 및 파이프라인 조정"). 커밋은 사용자가 한다.

**요약** : 토큰 소모를 점검해 AI-X 규칙을 `CLAUDE.md`로 옮기고, handoff를 역순과 `## 남은 일` 구조로 바꾸고, 구조도를 `project_tree.md` 1개로 줄였다(`8b59abb1`). 보고서 판을 지시 원문과 대조해 `report-only-on-request`를 만들고, 비율·곱 지표를 원자료 지표로 바꾼 비교 셀을 노트북 3개에 넣었다(`5cbb768e`). 하루 마무리는 규칙을 바꾼 뒤 처음이고 새 세션에서 했다. 보관은 월 단위 실행이 아니라 하루 마무리 때마다 실행하고 월은 보관 파일 이름에만 쓴다고 설명했고, 사용자가 "규칙대로 전부 실행해"라고 했다.

**분석 결과에서 바뀐 것** : 노트북 3개에 원자료 지표 비교 셀이 늘었다. 새 셀은 `pick`을 호출하지 않아 종합·검정 결과는 그대로다. 보고서는 고치지 않았다. 숫자는 세션 `5cbb768e` 절에 있다.

**git 상태 (11-03 07:01, 커밋 안 함)** :
- 스테이징됨 : 없음
- 수정(M) : 이 handoff, `p2\tools\README.md`, `compare_tree.py`, `project_tree.py`, `p2\p2_bus_prot2\tools\`의 5개, 노트북 내용 변경 3개. 이 시각 뒤에 `p2\tools\_work\README.md`, `p2\rawfiles\dem\README.md`를 고쳤다
- 새 파일(??) : `CLAUDE.md`, `claude_setup\`, `handoff_archive\`, `project_tree.md`, `p2\tools\handoff_archive.py`, `token_audit.py`, `notebook_patches\nb_patch9.py`
- 삭제(D) : 없음

**첫 마무리 점검 (사용자 지시)** :
- 이동 : `handoff_archive.py`를 scratchpad 사본에서 돌렸다. 가짜 gram 절을 넣어 절 4개를 2026-11, 2026-10 보관으로 옮겼고, 글자 대조 7개 항목을 모두 통과했다. 실제 파일은 바뀌지 않았다.
- 비교 : `compare_tree.py project_tree.md --pc DESKTOP-5FIKM03` 차이 0건. gram과의 실제 비교는 gram에서 처음 돌린다.
- 남은 결함 : 이동 때 handoff 끝에 CR만 있는 바이트 1개가 생긴다. 지금 이 파일 끝에도 있다. 내용 손실은 없고 고치지 않았다.
- 일회성 도구 : scratchpad의 `test_archive_move.py`(보관 이동 시험)

## 2026-11-03 세션 (OMEN 16, `5cbb768e`, KST 03:36–06:55)

**한 일** : 그동안의 보고서 갱신 내역을 지시 원문과 대조해 규칙 메모리를 만들었다. 비율·곱 지표를 원자료 지표로 바꾼 비교(앞서 제안한 1–4번)를 계산해 노트북 3개의 해당 분석 셀 아래에 넣었다. 새 셀은 비교용이라 `pick`을 호출하지 않아 종합·검정에 들어가지 않는다. 보고서는 고치지 않았다.

**바꾼 파일**
- 노트북(내용 변경)
  - `p2_bus_prot2\01_교재데이터_필요구_선별.ipynb` : 87 → 95셀, 그림 17 → 21. 새 셀 주제 1(23–24), 주제 2(32–33), 주제 3(51–52), 주제 8(72–73)
  - `p2_bus_prot2\02_외부데이터_보완_선별.ipynb` : 51 → 55셀. 새 셀 (2-1)(38–39), (2-2)(44–45)
  - `p2_bus_prototype\01_정류장_유동량_지도.ipynb` : 110 → 114셀. 새 셀 Q9(90–91), Q10(94–95). 뒤쪽 셀 번호가 다시 매겨졌다. 새 셀 출력은 저장되어 있지 않다
- 도구 : `p2_bus_prot2\tools\`의 `cells_code.py`(새 셀 4개, 기존 `helpers` 셀에 `raw_pick`·`raw_compare`·`raw_plot` 추가), `cells_md.py`, `build_nb.py`, `build_nb02.py`, `dev_run.py`, `p2\tools\notebook_patches\nb_patch9.py`(새), `p2\tools\README.md`
- 메모리(리포 밖) : `report-only-on-request`([공통], 새로 만듦). 이 PC의 `MEMORY.md`에 한 줄 추가

**결과 숫자**
- 보고서 판 12개 대조 : 요청 없이 만든 판 2개(2차 v3, 1차 v3), 요청은 있었지만 수치가 그대로인 판 3개(2차 v5, 외부데이터 보완 v2, 발표용 v2). gram에서 만든 판은 handoff 기록으로만 확인했다.
- 선별 규칙 : 수요가 25개 구 중앙값 이상인 구 가운데 공급 원자료가 적은 순으로 5개

| 주제 | 기존 지표 선별 | 원자료 선별 |
|---|---|---|
| 1 야간 N버스 | 강동, 송파, 강남, 노원, 광진 | 강동, 송파, 광진, 노원, 은평 |
| 2 유동 대비 공급(정차 쌍) | 중구, 강남, 송파, 광진, 강동 | 광진, 강동, 중구, 종로, 관악 |
| 3 고령·마을버스(구 안 도착) | 송파, 중구, 동대문, 강동, 강남 | 송파, 중랑, 광진, 강동, 은평 |
| 8 경기 연결 | 강동, 강서, 송파, 강남, 성동 | 강동, 강서, 노원, 송파, 강남 |

- 종합 선별 횟수(위 4개만 바꾼 테스트, 노트북에는 없음) : 강동 6 → 6, 광진 4 → 5, 송파 5 → 4, 강남 6 → 3, 중구 4 → 3, 종로 2 → 3, 관악 2 → 3
- 민감도(수요 상위 10개 구 기준) : 주제 1 강동·송파·노원·성북·강남 / 주제 2 강동·중구·종로·노원·송파 / 주제 3 송파·중랑·강동·은평·노원 / 주제 8 강동·강서·송파·강남·서초
- Q9 직결 없는 출근 인원의 구별 합(출발 + 도착, 명/일) : 버스 없음 52쌍 35,600명, 강동 16,383 · 송파 11,811 · 마포 5,166 / 버스·지하철 모두 없음 34쌍 19,335명, 강동 9,365 · 송파 4,673 · 강북 4,559
- 고지대(정차 쌍 중앙값 1,400 기준) : (2-1) 서초·중구 → 중구·종로 / (2-2) 관악 → 해당 없음(관악 1,522)
- 확인 : 세 노트북 실행 오류 0(prototype은 사본으로 83초). `verify_nb.py` 통과, `nb_number_cells.py --check` 통과. HEAD와 대조해 기존 셀의 글자 출력이 달라진 셀 0개

**사용자 결정**
- 보고서는 요청할 때만 쓴다 : "보고서는 내가 요청할 때 한번만 제대로 쓰도록 기록해둬"
- 원자료 지표 : "해보고, 노트북에도 기존에 선택한 지표로 분석한 셀을 찾아서 바로 아래에 추가해줘."
- 종합을 원자료 지표로 바꿀지는 답을 받지 않았다. 종합은 기존 지표 그대로다.

**설명만 한 것** : 분석 주제·방법·결과 전체 정리, tools 수정과 폴더가 2개인 이유, 토큰이 많이 든 이유, 호출마다 컨텍스트를 읽는 방식과 캐시, 세션 정리를 동시에 할 때의 위험

**git이 추적하지 않는 파일** : 새로 받은 데이터 없음. `p2\tools\_work\`의 `nb_run.log`, `nb_out\` 지도 9개(prototype 사본 실행으로 다시 씀), `kernels\aixp2\kernel.json`(빌드 때 다시 씀)과 `p2_bus_prot2\tools\__pycache__\`는 실행하면 다시 생기므로 다른 PC에 필요 없다.

**도구** : 재사용 = 없음 / 일회성 = `nb_patch9.py`(이미 적용한 prototype 패치. 같은 종류의 기록이 있는 `notebook_patches\`에 두고 README에 적음, git add 전), scratchpad의 `raw_metric_test.py`(원자료 선별·민감도·종합 비교), `compare_with_head.py`(HEAD와 노트북 대조), `proto_copy.ipynb`(prototype 시험 사본)

**이어서 할 일**
- 사용자 : `nb_patch9.py` git add 승인, 확인 후 커밋·push(`8b59abb1` 변경과 섞여 있으니 위 "바꾼 파일" 기준으로 나눈다)
- 종합을 원자료 지표로 바꿀지 결정. 이 세션의 권장 : 제안의 5–11번(잔차를 명 단위로, 주제 4의 출근 도착·순유입, 정차 쌍 초과 개수, 퇴근 지연 분 차이, 300m 밖 격자 수, 도로 면적, 묶음별 선별 횟수)을 비교한 뒤 한 번에 정한다
- 하루 마무리 때 `## 다른 PC가 할 일`에 `report-only-on-request`를 적는다(`[공통]`이라 `CLAUDE.md`로 옮겨지지 않음, gram에 없음)
- VS Code에 세 노트북이 열려 있으면 저장하지 말고 Revert File로 다시 불러온다

## 2026-11-03 세션 (OMEN 16, `8b59abb1`, KST 04:44–06:53)

**한 일** : 토큰 소모를 점검하고(메모리·규칙·스킬 전체와 이 PC 대화 기록 39개 집계), 그 결과로 설정과 인계 규칙을 고쳤다.
- 구조도 5벌을 handoff에서 빼고 `project_tree.md` 1개로 옮겼다.
- AI-X 규칙을 메모리에서 `CLAUDE.md`로 옮겼다. 옛 규칙 메모리 14개는 OMEN 메모리의 `_moved-to-repo-claude-md\`에 있다.
- 기본 effort를 high로 낮췄고, 20만 배수 알림 훅과 `context-watch` 스킬, 토큰 표시줄을 넣었다.
- handoff를 역순으로 바꾸고 맨 위에 `## 남은 일`을 넣었다. 옛 절 12개는 `handoff_archive\2026-10.md`로 옮겼다.
- 세션 정리와 하루 마무리 규칙을 바꿨다. 수정 전 규칙은 OMEN 메모리 `past-rules-2026-11-03`과 `_past-rules-2026-11-03\`에 "과거 규칙, 사용하지 않음, 단순 기록용" 표시와 함께 복사했다.
- 설명만 한 주제 : 클라우드 코디네이터 활용, 노트북 직접 실행, Sonnet 사용, 메모리 누적과 완료 프로젝트 보관, 가격표 재계산, 절감 어림

**바꾼 파일** :
- 리포 : `CLAUDE.md`(새), `project_tree.md`(새), `handoff_archive\2026-10.md`(새), `claude_setup\`(새, gram 설치용 사본), 이 handoff, `p2\tools\project_tree.py`, `compare_tree.py`, `handoff_archive.py`(새), `token_audit.py`(새), `p2\tools\README.md`
- 리포 밖(OMEN) : `settings.json`과 백업, 전역 `CLAUDE.md`, `MEMORY.md`, 옛 규칙 14개 이동, 과거 규칙 사본, `daily-wrapup`, `session-wrapup`, `context-watch`(새), 표시줄 파일 2개(새)

**결과 숫자** :
- 소모(가중 토큰, 캐시 배수는 가정) : 캐시 읽기 58.8%, 캐시 쓰기 21.0%, 출력 20.1%. 상위 세션 4개가 55.0%, 마무리·기록 요청 12.5%, 1시간 넘게 쉬고 이어 가기 10.0%
- 호출당 소모 : 10-01 약 29K, 10-26 약 70K. 평균 컨텍스트 200K, 471K
- handoff : 2,224줄에서 224줄로(보관 730줄). 사본 대조 실패 0건, 내용 줄 767개 중 빠진 줄 0개
- 절감 어림(실측 아님) : 규칙 수정만 약 5%, 세션을 20만 근처에서 끊으면 합쳐서 약 20–35%
- 미확인 : 알림 문구는 대화 기록에 남았지만 화면 표시는 미확인. 토큰 표시줄은 실행 흔적이 없음. 새 세션 정리와 하루 마무리는 이 절이 첫 사용이고, `compare_tree.py`는 실행하지 않음

**사용자 결정** :
- handoff의 목적 : "이 노트북의 로컬 세션이 해둔 작업물을 다른 노트북의 세션이 완벽히 이해할 수 있는 인계 파일"
- "지금까지의 구조도를 모두 지우고 별도 파일에 최신화된 구조도를 남기도록 규칙 수정해. 지금."
- "세션의 기본 노력치는 일단 high로 낮춰", "Sonnet은 내가 알아서 모델 바꿔서 쓰면 될 것 같고, 기록도 여전히 Opus high를 쓰는 걸로 유지"
- "AI-X 규칙을 리포의 CLAUDE.md로 옮기는 일은 진행해봐", "토큰 표시줄은 어떤 건지 모르겠지만, 일단 해봐"
- "좋아, 너의 최종안 대로 규칙 수정해. 지금 현 상태의 규칙은 별도 메모리에 과거 규칙이고, 지금은 사용하지 않는 단순 기록용이라고 명시해둔 채로 옮겨두는거 잊지말고"
- "지금 변경한 내용들, 기본 effort 등등 모두 포함해서 gram에서도 바로 반영할 수 있도록 handoff에 써둬"
- 지적 : "작업을 진행하라는 말은 스크립트를 실행하라는 게 아니라 점검 작업을 이어나가란 얘기"(허락 없이 집계 스크립트를 실행함). 제 제안을 합의한 결론처럼 적었다가 "의논한 기억이 없다"고 지적받음

**git이 추적하지 않는 파일** : 리포 안에 새로 생긴 것은 없다. 리포 밖의 훅 기록(`skills\context-watch\state\`)과 scratchpad는 다른 PC에 필요 없다.

**도구** : 재사용 = `p2\tools\handoff_archive.py`, `p2\tools\token_audit.py`(토큰 재집계용, 셸 명령이 `0.py`로 묶이는 표시 버그는 고치지 않음). 둘 다 스테이징 안 함 / 일회성(scratchpad) = `cut_trees.py`(구조도 제거), `snapshot_rules.py`(과거 규칙 사본), `verify_snapshot.py`(사본 대조), `reverse_handoff.py`(역순 변경), `verify_after.py`(내용 줄 대조)

**이어서 할 일** : 맨 위 `## 남은 일`을 본다. 며칠 쓴 뒤 사용자가 허락하면 `token_audit.py`로 실제 절감을 잰다.

### gram 적용 방법 (사용자 지시 : 변경 내용을 gram에서도 바로 반영)
gram 값 : 리포 `d:\1.workspace\0.python\AI-X`, 사용자 폴더 `C:\Users\jsgol\.claude\`, 중심 메모리 `C:\Users\jsgol\.claude\projects\d--1-workspace-0-python\memory\`, p2 파이썬 `d:/1.workspace/0.python/AI-X/p2/.venv/Scripts/python.exe`. 명령은 설명하고 허락받은 뒤 실행한다.

1. **과거 규칙부터 기록** : gram에 있는 `daily-wrapup`, `session-wrapup` 스킬과 전역 `CLAUDE.md`, `MEMORY.md`를 고치기 전에 중심 메모리의 `_past-rules-<날짜>\`로 복사한다. 사본 맨 위에 "[과거 규칙 기록 : 수정 전 사본. 지금은 사용하지 않는다. 단순 기록용이며 따르지 않는다.]"를 붙이고, 내용이 원본과 같은지 대조한다. 설명 메모리 `past-rules-<날짜>`와 `MEMORY.md` 줄도 만든다.
2. **메모리** : 옛 AI-X 규칙 14개(`## 남은 일`의 목록)를 지우지 말고 중심 메모리의 `_moved-to-repo-claude-md\`로 옮긴다. 같은 표시를 적은 README를 둔다. `MEMORY.md`에서 그 줄들을 빼고 "AI-X 규칙은 리포 `AI-X\CLAUDE.md`로 옮겼다"는 한 줄로 바꾼다. gram에 `report-only-on-request`([공통], 세션 `5cbb768e`가 OMEN에 만듦)가 없으면 같은 이름으로 만든다 : 보고서는 사용자가 요청할 때만 한 번에 제대로 쓰고, 분석이 바뀌어도 스스로 고치거나 새 판을 만들지 않는다.
3. **스킬** : `claude_setup\`의 파일을 복사한다.
   - `daily-wrapup_SKILL.md` : `C:\Users\jsgol\.claude\skills\daily-wrapup\SKILL.md`
   - `session-wrapup_SKILL.md` : `C:\Users\jsgol\.claude\skills\session-wrapup\SKILL.md`
   - `context-watch_SKILL.md` : `C:\Users\jsgol\.claude\skills\context-watch\SKILL.md`(안의 OMEN 경로를 위 gram 값으로 바꾼다)
   - `context_watch.py` : `C:\Users\jsgol\.claude\skills\context-watch\context_watch.py`
4. **토큰 표시줄** : `C:\Users\jsgol\.claude\plugins\synced\` 아래에서 `cc-token-statusline` 플러그인의 `scripts\install.py`를 찾아 p2 파이썬으로 실행한다. `settings.json`을 백업한 뒤 표시줄을 연결한다. 플러그인이 없으면 사용자에게 알린다.
5. **설정** : 4번 뒤에 `C:\Users\jsgol\.claude\settings.json`을 읽고 기존 값을 유지한 채 아래를 합친다. 기존 `hooks`가 있으면 지우지 않고 더한다. OMEN은 `"model": "opus"`도 쓴다. gram 값이 다르면 사용자에게 묻는다.
   ```json
   {
     "modelSettings": { "claude-opus-5-5": { "effortLevel": "high" } },
     "hooks": { "Stop": [ { "hooks": [ { "type": "command", "command": "d:/1.workspace/0.python/AI-X/p2/.venv/Scripts/python.exe C:/Users/jsgol/.claude/skills/context-watch/context_watch.py", "timeout": 10 } ] } ] }
   }
   ```
6. **전역 `CLAUDE.md`** (`C:\Users\jsgol\.claude\CLAUDE.md`) : 파일이 있으면 아래 두 줄을 넣고 옛 안내(handoff "진행 기록"과 `ai-x-log` 확인)를 뺀다. 없으면 새로 만들지 사용자에게 묻는다.
   - AI-X 작업은 최신 진행 상황을 `d:\1.workspace\0.python\AI-X\2026-10-26_p2_handoff_Omen16.md` 맨 위(`## 남은 일`과 최신 절)에서 먼저 확인한다. 전체를 한 번에 읽지 않는다.
   - AI-X 규칙은 `d:\1.workspace\0.python\AI-X\CLAUDE.md`(git 추적)에 있다. 리포 밖 폴더에서 연 세션은 AI-X 작업 전에 먼저 읽는다.
7. **확인** : VS Code 창을 다시 불러온다. 응답이 끝난 뒤 `skills\context-watch\state\`에 파일이 생기면 훅이 돈 것이다(컨텍스트가 20만을 넘어야 생긴다). 알림 문구와 표시줄이 화면에 보이는지 사용자에게 묻는다. OMEN에서도 아직 화면 표시를 확인하지 못했다.

---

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

---
