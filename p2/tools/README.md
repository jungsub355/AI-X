# p2 tools

2026-10-26~27 OMEN 16 세션에서 만든 도구를 옮겨 둔 폴더다(이후 두 PC가 만든 도구도 여기에 둔다). 필요 없으면 폴더째 지워도 노트북과 보고서에는 영향이 없다.
모두 p2 가상환경으로 실행한다 : `AI-X\p2\.venv\Scripts\python.exe <스크립트>`
경로는 모두 스크립트 위치(`Path(__file__).resolve()`) 기준 상대 경로라 gram(`d:\1.workspace\…`)·OMEN(`D:\1_workspace\…`) 어디서나 그대로 돈다(2026-10-29 gram에서 OMEN 고정 경로 17곳을 바꿈).

## 바로 아래 : 계속 쓸 도구
| 파일 | 하는 일 | 사용법 |
|---|---|---|
| `md_to_pdf.py` | 보고서 md → HTML → PDF(Edge headless 인쇄). 표준 라이브러리만 사용 | `python md_to_pdf.py <md 파일> <출력 폴더>` (출력 폴더에 같은 이름의 .html, .pdf). 새 판은 기존 파일을 덮어쓰지 않고 `reports\pdf\이름_vN_날짜.pdf`로 저장하고, 같은 시점의 md를 `reports\md\이름_vN_날짜.md`로 복사해 둔다 |
| `nb_runner.py` | `01_정류장_유동량_지도.ipynb`를 처음부터 실행해 셀별 출력·오류를 로그로 남긴다. 노트북 파일에는 출력을 저장하지 않는다 | `python nb_runner.py --as-is` (로그 `_work/nb_run.log`, 지도 `_work/nb_out/`) |
| `fetch_data.py` | 공공데이터 내려받기(서울 열린데이터광장 OA-12914 2022년 지하철, OA-14991 2022년 상반기 행정동 생활인구, 국토교통부 2022년말 도로현황조서, 공공데이터포털 표준데이터). HTTPS 인증서 검증, 최종 호스트 출력 | `python fetch_data.py subway2022 <저장 경로>`, `people2022h1 <저장 경로>` 등 (파일 맨 위 설명) |
| `xlsx_peek.py` | zip 안의 xlsx 시트를 openpyxl 없이 읽어 앞부분을 보여 준다 | `python xlsx_peek.py <zip> <파일 이름 일부> [행 수]` |
| `fetch_road_ratio.py` | 서울특별시 시정통계 「도로현황(도로율)」(DT_201004_K050002) 2022년 합계+25개 구 × 도로연장·도로면적·도로율 CSV 받기. 통계표 화면의 조회·다운로드 요청 순서를 따르고, 응답마다 최종 호스트가 .go.kr인지 확인 | `python fetch_road_ratio.py <저장 폴더> [--name <파일 이름>] [--original] [--probe]` (기본은 화면 기본값 "조회화면과 동일", 브라우저로 받은 파일과 같음) |
| `project_tree.py` | AI-X 전체 폴더·파일 구조를 git 상태(추적·새 파일·무시·삭제됨)·크기와 함께 마크다운으로 출력. 하루 마무리 때 리포 루트 `project_tree.md`에 덮어쓴다(구조도는 이 파일 1개만 둔다) | `python project_tree.py` (화면 출력만), `--write <project_tree.md>` (그 파일에 덮어씀) |
| `compare_tree.py` | `project_tree.md`에 있는 다른 PC의 구조도와 이 PC 구조도를 비교해, 빠진 [무시] 파일(데이터 등)·이 PC에만 있는 파일·크기가 다른 파일을 보여 준다. 다른 PC 작업을 이어받을 때 쓴다 | `python compare_tree.py <project_tree.md> [--pc <PC 이름>]` (파일은 쓰지 않음) |
| `compare_tree_full.py` | `compare_tree.py`에서 이상이 보일 때 쓴다. `project_tree.md`의 다른 PC 구조도와 이 PC 구조도를 모든 항목(추적·새 파일·무시·폴더의 파일 수와 크기)에 대해 대조하고, 추적 파일의 크기 차이가 줄바꿈(LF·CRLF)만으로 설명되는지 HEAD 내용으로 확인한다. 양쪽 HEAD와 파이썬 버전도 보여 준다 | `python compare_tree_full.py <project_tree.md> [--pc <PC 이름>]` (파일은 쓰지 않음) |
| `token_audit.py` | 이 PC의 Claude Code 대화 기록을 읽어 토큰 소모처를 집계한다(읽기 전용, 결과는 화면과 `_work\token_audit_report.txt`). 가중치는 상대 비교용이다. 셸 명령이 `0.py`로 묶이는 표시 버그가 있다 | `python token_audit.py` |
| `handoff_archive.py` | handoff에서 양쪽 PC의 절이 한 번씩 나온 뒤의 오래된 절을 글자 그대로 `handoff_archive\YYYY-MM.md`로 옮긴다. 하루 마무리 때 구조도 갱신 바로 전에 쓴다 | `python handoff_archive.py [--check]` (`--check` : 옮길 절만 보여 줌) |
| `nb_number_cells.py` | 빌더가 없는 노트북(prototype, `scheme\` 교재 노트북 등)의 모든 셀 맨 위에 셀 번호를 단다(코드 `# [셀 n]`, 마크다운 `[셀 n]`, 1부터 VS Code 순서). 이미 있는 번호는 떼고 다시 매긴다. 원본 파일 형식(들여쓰기·압축·CRLF·BOM)을 그대로 다시 만들 수 있고, 번호를 떼면 내용이 원본과 같을 때만 쓴다(2026-10-30 OMEN) | `python nb_number_cells.py [--check] <노트북> ...` (`--check` : 확인만) |

## `checks\` : 노트북 밖에서 계산한 보고서 숫자 확인용
| 파일 | 보고서 숫자 |
|---|---|
| `nb10_diag.py` | 1차 11-6 초안 대조(토요일만 본 주말/평일, 수도권 유입 다른 분모, 택시+용달 합, 강일·고덕 정류장 순위, 143번 가상 제외 값) |
| `home_share_check.py` | 귀가(~H) 도착 비중과 잔차의 관계(보고서·노트북에 넣지 않음) |
| `master_probe.py` | 서울시 역사마스터와 p1 역 좌표 비교(612개 역, 차이 중앙값 24m) |
| `subway_probe.py`, `subway_probe2.py` | 2022년 4월 지하철 역 이름 대응, 동명이역 확인 |
| `inspect_dl.py` | 내려받은 도로현황조서 zip 목록, 지하철 CSV 인코딩 |
| `nb10_test.py`, `nb13_test.py` | 노트북 10절·13절을 넣기 전에 쓴 테스트 |
| `q4_weekday_test.py`, `q8_weekday_test.py` | Q4 지연 지수·Q8을 모든 요일 vs 평일로 비교(2026-10-28 평일 전환 전 테스트) |
| `peek_ext_data.py`, `peek_lp.py`, `env_check.py` | 외부 자료(생활인구 zip·정류소 위치·노선별 정류소·행정동 경계) 열 확인, 노트북 실행 패키지 확인 |
| `dem_zip_check.py`, `dem_img_info.py`, `dem_coverage_check.py` | 공개DEM zip 손상 여부, `.img` 머리 정보, 서울 전체를 덮는지·2022 vs 2025 비교 |

## `p2_bus_prot3_week3\tools\` : 구간(간선) 가중치 분석 (2026-11-03 OMEN)
결과는 `p2_bus_prot3_week3\outputs\`, 보고서는 `p2_bus_prot3_week3\reports\`에 쓴다. 아래 순서로 실행한다.
| 파일 | 하는 일 |
|---|---|
| `fetch_turn.py`, `inspect_turn.py` | OA-21220 2022년 4월 운행횟수 zip 받기, 형식·연결·규모 점검 |
| `edge_weight_scheme.py` | 1단계 : 교재 데이터만으로 간선 가중치 시도(순서 기준 통과 못함, 비교용) |
| `edge_weight_measured.py` | 2단계 : OA-1095 순번과 OA-12913으로 5개 방식 계산, csv와 상위 20개 표. `--alight-fix`로 하차 보정을 켠다 |
| `edge_weight_map.py`, `edge_weight_map_hourly.py` | 3개 시간대 지도, 0–23시 지도(CARTO 키 필요) |
| `edge_weight_map_linear.py` | 색 구간을 방식별 최댓값의 일정 간격으로 나눈 0–23시 지도. 튀는 간선을 찾는 용도이고 위 두 지도와 독립이다(CARTO 키 필요) |
| `edge_turn.py` | 누적, 운행횟수, 한 대당 인원 계산과 표·지도 |
| `edge_gu_rank.py`, `edge_rank_report.py` | 구별 순위 합, 운행횟수를 넣은 정리 페이지 |
| `build_report.py` | 보고서 md 만들기(`python build_report.py <md 경로>`), 이어서 `md_to_pdf.py`로 PDF를 만든다 |

노트북 `01_혼잡시간대_인접_노드_정체해소.ipynb`, `02_혼잡시간대_붐비는_누적_승차&하차_경로_선별.ipynb`는 위 `outputs` CSV를 읽는다. 02의 도로 매칭은 `rawfiles\[2022-05-11]NODELINKDATA.zip`이 있어야 한다.

`p2_bus_prot2\02_외부데이터_보완_선별.ipynb`는 `p2_bus_prot2\tools\build_nb02.py`로 만든다(`--test` : 셀 테스트, `--build` : 노트북 만들고 커널로 실행해 출력 저장).

`p2_bus_prot2\01_교재데이터_필요구_선별.ipynb`(2026-10-27 gram)는 `p2_bus_prot2\tools\`의 `cells_code.py`(코드 셀)·`cells_md.py`(마크다운 셀)로 정의하고 `build_nb.py <노트북 경로>`로 만든다(커널로 실행해 출력 저장). 셀 테스트는 `mv_cache.py`로 생활이동 집계 캐시(`_work\prot2_mv_cache.pkl`)를 한 번 만든 뒤 `dev_run.py [셀 이름 ...]`로 한다(셀 순서는 `build_nb.py`의 ORDER와 같게 유지한다).
- `build_nb.py`·`build_nb02.py --build`는 실행한 파이썬(p2 `.venv`)으로 커널을 띄우고(`_work\kernels\aixp2`), 셀 오류가 나면 노트북을 저장하지 않고(기존 파일 유지) 종료 코드 1로 끝난다. `build_nb02.py --test`도 오류면 종료 코드 1이다(`build_nb02.py --build`는 2026-10-29에 바꿈).
- 보고서 그림·수치 : `p2_bus_prot2\tools\report_figs.py <그림 폴더>` (01·02 셀을 실행해 그림 130dpi와 표 `facts.txt`를 뽑는다. 보고서 그림 폴더 `reports\images\<보고서 이름>\`에는 필요한 것만 골라 복사한다)
- `md_to_pdf.py`는 2026-10-29부터 한 줄짜리 그림 `![캡션](md 기준 상대 경로)`을 넣고, PDF가 생길 때까지 최대 60초 기다리며, 상대 경로 입력도 받는다.
- 빌드 뒤 확인 : `p2_bus_prot2\tools\verify_nb.py` (두 노트북이 셀 정의와 같은지, 오류·그림·검정 셀 위치, `~` 문단), `p2_bus_prot2\tools\render_figs.py <01|02> <출력 폴더>` (셀을 실행하며 그림을 PNG로 저장해 눈으로 확인. 노트북 파일은 만들지 않음)
- 통계 검정·그림 도구(`supply_test`, `group_test`, `plot_test`, `plot_test_summary`, Holm 보정)는 `cells_code.py`의 `'stat_helpers'` 셀 하나에 있다. `build_nb02.py`도 이 셀을 그대로 불러 02 노트북에 넣으므로, 고칠 때는 이곳만 고치고 두 노트북을 모두 다시 빌드한다(2026-10-29).
- 주제 4 업무지구는 두 버전(A : 업무 지수 > 서울 전체, B : prototype Q5 출퇴근 지수 > 0)을 모두 계산한다. 종합에 넣는 버전은 셀 `t4`의 `WORK_VERSION`.
- `dev_run.py`도 셀 오류가 나면 종료 코드 1로 끝나고 마지막 줄에 멈춘 셀 이름을 출력한다. 캐시가 옛 형식(2026-10-29 전, `n_seoul` 없음)이면 `mv_cache.py`를 다시 실행하라고 알리고 멈춘다.
- 셀 번호(2026-10-30 OMEN) : 두 빌더가 노트북을 만들 때 모든 셀 맨 위에 번호를 단다(`cells_code.py`의 `cell_label()`, 코드 `# [셀 n]`, 마크다운 `[셀 n]`). 셀 정의(C·M·`build_nb02.CELLS`)에는 번호를 넣지 않으므로 `dev_run.py`·`report_figs.py`·`render_figs.py`는 그대로 돈다. `verify_nb.py`는 번호까지 대조하고, 번호가 없거나 위치와 다른 셀을 알린다.
- 01 노트북 주제 4 아래 셀 `t4_rank`(2026-10-30 OMEN) : 버전 A 업무지구 9개의 업무지구 대비 막대, 중구에만 p1 최종발표용 노트북과 같은 별표(Holm p 기준). 셀 순서는 `build_nb.py` ORDER와 `dev_run.py` ORDER 두 곳에 함께 넣었다.

업종·유동량 상관 보고서(`p2_bus_prot2\reports\md\p2_업종_유동량_상관_보고서.md`, 2026-11-03)는 `p2_bus_prot2\tools\`의 세 스크립트를 차례로 실행해 다시 만들 수 있다. 숫자는 화면에 출력되고, 스크립트끼리 넘겨받는 CSV 3개만 `_work\biz_flow\`에 생긴다.
- `biz_flow_corr.py` : 구별 중점 업종과 유동량의 상관, 업종끼리의 상관(교재 1.1, 1.3, 1.4)
- `biz_flow_model.py` : 부동산 잔차, 상권 지수, 변수를 하나씩 더하는 회귀, 1인당 상관의 기준선
- `biz_flow_figs.py <그림 폴더>` : 보고서 그림 5개

`checks\check_dl.py <rawfiles 경로>` : 2026-10-27 gram에서 다시 받은 도로현황조서 zip·2022년 지하철 CSV·도시철도 표준데이터의 손상·인코딩·범위 확인.

`home_share_check.py`, `nb10_diag.py`는 `_work/`의 생활이동 집계 캐시를 읽는다(1.44GB를 다시 읽지 않기 위해).

## `notebook_patches\` : 이미 노트북에 적용한 1회성 수정 기록
노트북 10절·14~20절 셀(`nb_cells.py`)과 이후 수정(`nb_patch2~8.py`, `nb_guide.py`, `reorg_reports.py`. `nb_patch8.py`는 2026-10-28 Q4 평일 전환, `nb_patch9.py`는 2026-11-03 Q9·Q10 원자료 지표 셀). 다시 실행할 일은 없다. `nb_runner.py`가 `nb_cells.py`를 불러오므로 지우려면 함께 정리한다.

## `_work\` : 실행 산출물 (gitignore 대상)
러너 로그, 테스트 지도, 생활이동 집계 캐시(`cache_10-3a.pkl`, `mv_all_cache.pkl`, `cache_mv_agg.pkl`, 약 44MB, prot2 01 셀 테스트용 `prot2_mv_cache.pkl` 약 102MB). 지워도 되고, 지우면 확인 스크립트 일부가 캐시를 다시 만들어야 한다. 목록은 `_work\README.md`.
