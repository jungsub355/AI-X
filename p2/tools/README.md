# p2 tools

2026-10-26~27 OMEN 16 세션에서 만든 도구를 옮겨 둔 폴더다(이후 두 PC가 만든 도구도 여기에 둔다). 필요 없으면 폴더째 지워도 노트북과 보고서에는 영향이 없다.
모두 p2 가상환경으로 실행한다 : `AI-X\p2\.venv\Scripts\python.exe <스크립트>`
경로는 모두 스크립트 위치(`Path(__file__).resolve()`) 기준 상대 경로라 gram(`d:\1.workspace\…`)·OMEN(`D:\1_workspace\…`) 어디서나 그대로 돈다(2026-10-29 gram에서 OMEN 고정 경로 17곳을 바꿈).

## 바로 아래 : 계속 쓸 도구
| 파일 | 하는 일 | 사용법 |
|---|---|---|
| `md_to_pdf.py` | 보고서 md → HTML → PDF(Edge headless 인쇄). 표준 라이브러리만 사용 | `python md_to_pdf.py <md 파일> <출력 폴더> [--theme report] [--keep-work <폴더>]` (출력 폴더에는 같은 이름의 .pdf만 생긴다. 2026-11-16부터 중간 html과 임시 Edge 프로필은 시스템 임시 폴더 `md_to_pdf_*`에 만들고 끝나면 지운다. 중간 html을 보려면 `--keep-work`로 리포 밖이나 `_work` 아래 폴더를 준다. `--theme report`는 아래 설명). 새 판은 기존 파일을 덮어쓰지 않고 `reports\pdf\이름_vN_날짜.pdf`로 저장하고, 같은 시점의 md를 `reports\md\이름_vN_날짜.md`로 복사해 둔다 |
| `build_report_page.py` | 보고서 md → 그림을 data URI로 넣은 HTML 한 장, 변환 전후 숫자 순서 대조. 클라우드 세션(휴대폰)에서 보겠다는 요청이 있을 때만 Artifact 게시용으로 쓴다(2026-11-10 OMEN) | `python build_report_page.py <md> <출력 html> [제목]` (출력은 scratchpad에 둔다) |
| `team_top10_figs.py` | 팀 TOP 10 유형 분석 보고서 v4·v5의 그림 7개(검정 단위별 상관, 구간별 300 m 밖 비율, 주말 ÷ 평일, 300 m 인구, 유형 결정 흐름, 개선 전후, 운송원가 회수율)와 수익성 계산값 출력(2026-11-10 OMEN) | `python team_top10_figs.py <그림 폴더>` |
| `nb_runner.py` | `01_정류장_유동량_지도.ipynb`를 처음부터 실행해 셀별 출력·오류를 로그로 남긴다. 노트북 파일에는 출력을 저장하지 않는다 | `python nb_runner.py --as-is` (로그 `_work/nb_run.log`, 지도 `_work/nb_out/`) |
| `fetch_data.py` | 공공데이터 내려받기(서울 열린데이터광장 OA-12914 2022년 지하철, OA-14991 2022년 상반기 행정동 생활인구, 국토교통부 2022년말 도로현황조서, 공공데이터포털 표준데이터). HTTPS 인증서 검증, 최종 호스트 출력 | `python fetch_data.py subway2022 <저장 경로>`, `people2022h1 <저장 경로>` 등 (파일 맨 위 설명) |
| `xlsx_peek.py` | zip 안의 xlsx 시트를 openpyxl 없이 읽어 앞부분을 보여 준다 | `python xlsx_peek.py <zip> <파일 이름 일부> [행 수]` |
| `fetch_road_ratio.py` | 서울특별시 시정통계 「도로현황(도로율)」(DT_201004_K050002) 2022년 합계+25개 구 × 도로연장·도로면적·도로율 CSV 받기. 통계표 화면의 조회·다운로드 요청 순서를 따르고, 응답마다 최종 호스트가 .go.kr인지 확인 | `python fetch_road_ratio.py <저장 폴더> [--name <파일 이름>] [--original] [--probe]` (기본은 화면 기본값 "조회화면과 동일", 브라우저로 받은 파일과 같음) |
| `project_tree.py` | AI-X 전체 폴더·파일 구조를 git 상태(추적·새 파일·무시·삭제됨)·크기와 함께 마크다운으로 출력. 하루 마무리 때 리포 루트 `project_tree.md`에 덮어쓴다(구조도는 이 파일 1개만 둔다) | `python project_tree.py` (화면 출력만), `--write <project_tree.md>` (그 파일에 덮어씀) |
| `compare_tree.py` | `project_tree.md`에 있는 다른 PC의 구조도와 이 PC 구조도를 비교해, 빠진 [무시] 파일(데이터 등)·이 PC에만 있는 파일·크기가 다른 파일을 보여 준다. 다른 PC 작업을 이어받을 때 쓴다 | `python compare_tree.py <project_tree.md> [--pc <PC 이름>]` (파일은 쓰지 않음) |
| `compare_tree_full.py` | `compare_tree.py`에서 이상이 보일 때 쓴다. `project_tree.md`의 다른 PC 구조도와 이 PC 구조도를 모든 항목(추적·새 파일·무시·폴더의 파일 수와 크기)에 대해 대조하고, 추적 파일의 크기 차이가 줄바꿈(LF·CRLF)만으로 설명되는지 HEAD 내용으로 확인한다. 양쪽 HEAD와 파이썬 버전도 보여 준다 | `python compare_tree_full.py <project_tree.md> [--pc <PC 이름>]` (파일은 쓰지 않음) |
| `token_audit.py` | 이 PC의 Claude Code 대화 기록을 읽어 토큰 소모처를 집계한다(읽기 전용, 결과는 화면과 `_work\token_audit_report.txt`). 가중치는 상대 비교용이다. 셸 명령이 `0.py`로 묶이는 표시 버그가 있다 | `python token_audit.py` |
| `handoff_archive.py` | handoff에서 양쪽 PC의 절이 한 번씩 나온 뒤의 오래된 절을 글자 그대로 `handoff_archive\p3_YYYY-MM.md`로 옮긴다(2026-11-19부터 대상은 p3 handoff, p2 보관은 `handoff_archive\YYYY-MM.md`). 하루 마무리 때 구조도 갱신 바로 전에 쓴다 | `python handoff_archive.py [--check]` (`--check` : 옮길 절만 보여 줌) |
| `nb_number_cells.py` | 빌더가 없는 노트북(prototype, `scheme\` 교재 노트북 등)의 모든 셀 맨 위에 셀 번호를 단다(코드 `# [셀 n]`, 마크다운 `[셀 n]`, 1부터 VS Code 순서). 이미 있는 번호는 떼고 다시 매긴다. 원본 파일 형식(들여쓰기·압축·CRLF·BOM)을 그대로 다시 만들 수 있고, 번호를 떼면 내용이 원본과 같을 때만 쓴다(2026-10-30 OMEN) | `python nb_number_cells.py [--check] <노트북> ...` (`--check` : 확인만) |
| `render_pptx.ps1` | pptx를 PowerPoint로 열어 쪽마다 PNG로 내보낸다(눈으로 확인용). 받은 파일만 닫고, 실행 전에 PowerPoint가 떠 있었으면 종료하지 않는다(2026-11-06 OMEN) | `powershell -File render_pptx.ps1 -Deck <pptx> [-Out <폴더>] [-Width 1300]` (기본 출력 `_work\deck_png`) |
| `render_pdf.ps1` | PDF를 Windows 내장 PDF 엔진으로 쪽마다 PNG로 내보내고 쪽 수를 출력한다(설치 없음, 눈으로 확인용, 2026-11-10 OMEN) | `powershell -File render_pdf.ps1 -Pdf <pdf 절대 경로> -Out <폴더 절대 경로> [-Width 1000]` (출력 폴더의 기존 `p*.png`를 지운다) |
| `capture_html.py` | 이미 만든 HTML 지도·표의 첫 화면을 Edge 헤드리스로 PNG 캡처한다. 새로 그리지 않는다. 슬라이더 지도는 처음 열린 시간대가 찍힌다(2026-11-06 OMEN) | `python capture_html.py <html> ... [--out <폴더>] [--size 1400,1000]`, `--preset slider` (발표 PPT에 넣은 슬라이드 바·단추 HTML 10개). 기본 출력 `_work\html_shots` |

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
| `road_congestion.py` | 간선을 표준노드링크 도로에 올려 아침 06–09시, 저녁 17–20시의 인접 혼잡 구간(승하차), 통과 인원 구간(누적), 누적 혼잡 경로(승차 위주로 쌓여 한번에 빠지는 경로)를 고른다. `--legacy`는 2026-11-05 보고서의 08시·18시 기준을 내고, `--no-seoul-id`는 구 경계로만 서울을 판정한 인접 v4·누적 v3 보고서 결과를 낸다(기본은 좌표가 서울 밖이어도 ID가 서울 코드면 포함). 기본은 최고점 뒤 검사도 한다(빠지는 인원 ÷ 최고로 쌓인 인원 50% 이상, 최고점 뒤에 먼저 내린 합 < 빠지는 인원). `--no-peak-check`는 이 검사를 빼고 누적 v4 보고서 결과를 낸다. `--map`은 `outputs\도로기준_혼잡구간_경로_지도_06-09_17-20_최고점검사.html`(`--no-peak-check`면 끝이 `_서울ID포함`인 파일, `--no-seoul-id`면 끝의 이름이 없는 파일, `--legacy`면 `도로기준_혼잡구간_경로_지도.html`, CARTO 키 필요), `--figs <폴더>`는 보고서 그림, `--tables <폴더>`는 보고서 표 조각. 위 csv 4개와 `rawfiles`의 노선별 정류소·시간대별 승하차·`[2022-05-11]NODELINKDATA.zip`·`tpss_sta_route_hturn_202204.zip`을 읽고, 간선–도로 경로를 `_work\road_paths_seoulid.pkl`(`--legacy`·`--no-seoul-id`는 `road_paths.pkl`, 각 약 30MB, 없으면 약 1분 걸려 다시 만듦), 17–20시 운행을 `_work\road_turn_17-20.pkl`에 둔다 |

노트북 `01_혼잡시간대_인접_노드_정체해소.ipynb`, `02_혼잡시간대_붐비는_누적_승차&하차_경로_선별.ipynb`는 위 `outputs` CSV를 읽는다. 02의 도로 매칭은 `rawfiles\[2022-05-11]NODELINKDATA.zip`이 있어야 한다.

`p2_bus_prot2\02_외부데이터_보완_선별.ipynb`는 `p2_bus_prot2\tools\build_nb02.py`로 만든다(`--test` : 셀 테스트, `--build` : 노트북 만들고 커널로 실행해 출력 저장).

`p2_bus_prot2\01_교재데이터_필요구_선별.ipynb`(2026-10-27 gram)는 `p2_bus_prot2\tools\`의 `cells_code.py`(코드 셀)·`cells_md.py`(마크다운 셀)로 정의하고 `build_nb.py <노트북 경로>`로 만든다(커널로 실행해 출력 저장). 셀 테스트는 `mv_cache.py`로 생활이동 집계 캐시(`_work\prot2_mv_cache.pkl`)를 한 번 만든 뒤 `dev_run.py [셀 이름 ...]`로 한다(셀 순서는 `build_nb.py`의 ORDER와 같게 유지한다).
- `build_nb.py`·`build_nb02.py --build`는 실행한 파이썬(p2 `.venv`)으로 커널을 띄우고(`_work\kernels\aixp2`), 셀 오류가 나면 노트북을 저장하지 않고(기존 파일 유지) 종료 코드 1로 끝난다. `build_nb02.py --test`도 오류면 종료 코드 1이다(`build_nb02.py --build`는 2026-10-29에 바꿈).
- 보고서 그림·수치 : `p2_bus_prot2\tools\report_figs.py <그림 폴더>` (01·02 셀을 실행해 그림 130dpi와 표 `facts.txt`를 뽑는다. 보고서 그림 폴더 `reports\images\<보고서 이름>\`에는 필요한 것만 골라 복사한다)
- `md_to_pdf.py`는 2026-10-29부터 한 줄짜리 그림 `![캡션](md 기준 상대 경로)`을 넣고, PDF가 생길 때까지 최대 60초 기다리며, 상대 경로 입력도 받는다.
- `md_to_pdf.py --theme report`(2026-11-10 OMEN) : 보고서용 템플릿. 남색 표지 띠, 번호를 강조한 절 제목, 남색 머리 표와 줄무늬 행, 쪽 번호, 인용 상자 종류(`**한눈에` 남색, `**핵심` 주황, `**결론`·`**공통 결론` 초록, `**주의` 노랑)를 쓴다. `==글자==`는 형광 표시다. 옵션이 없으면 예전 모양 그대로 만든다. 첫 사용 : `p2_팀TOP10_유형분석_보고서_v4_2026-11-10`.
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

교재 데이터 상관 분석 보고서(`p2_bus_prot2\reports\md\p2_교재데이터_상관분석_보고서.md`, 2026-11-05)는 `p2_bus_prot2\tools\`의 두 스크립트로 다시 만들 수 있다. CSV는 만들지 않고 숫자는 화면에 출력된다. 입력은 교재 1.1, 1.3, 1.4와 `_work\prot2_mv_cache.pkl`(없으면 `mv_cache.py`)이다.
- `scheme_corr9.py` : 상관 분석 9개와 BH 보정, 심야 도착의 도착지별 추가 확인
- `scheme_corr9_figs.py <그림 폴더>` : `scheme_corr9.py`를 실행해 보고서 그림 6개를 만든다

`checks\check_dl.py <rawfiles 경로>` : 2026-10-27 gram에서 다시 받은 도로현황조서 zip·2022년 지하철 CSV·도시철도 표준데이터의 손상·인코딩·범위 확인.

`home_share_check.py`, `nb10_diag.py`는 `_work/`의 생활이동 집계 캐시를 읽는다(1.44GB를 다시 읽지 않기 위해).

## `p2_teamidea\cluster27_28\tools\` : 팀 공동 목표, 군집 27·28 노선 설계 (2026-11-05 OMEN)
입력은 `p2_teamidea\scheme_team\`과 `p2\rawfiles\`다. `--save`의 결과는 `_work\cluster*.pkl`에 저장한다. 그림과 보고서, PPT는 이 pkl을 읽는다.

| 도구 | 용도 |
|---|---|
| `cluster27_route_search.py [--save]` | 군집 27 노선 후보, 점수, 가중치 검정, 마을버스 점유, 군집 앞 회차 민감도 |
| `cluster27_baseline_hubs.py` | 도로망, 2022 마을버스 기준값, 허브 점수. 군집 건물은 팀 목록 CSV를 읽는다. 위 스크립트들이 불러 쓴다 |
| `cluster27_stops.py [--save]` | 노선의 모든 정류장(기존·신규), 삭제 후보, 간격 500 m 재구성 |
| `cluster28_route_search.py [--save]` | 군집 28 노선 후보와 같은 점수, 정류장 구성 |
| `cluster2728_loop.py [--save]` | 두 군집을 잇는 회차 없는 원형 노선 |
| `cluster27_figs.py <그림 폴더>` | 보고서 그림 |
| `build_nb_cluster27.py` | `p2_teamidea\01_군집27_노선설계.ipynb` 빌드와 실행 |
| `build_reports_cluster27_28.py` | 군집 27 정류장 재구성, 군집 28, 통합 원형 보고서 md·PDF. 이름이 v1 고정이라 내용이 바뀌면 버전을 올린 뒤 실행 |
| `build_deck.py`, `render_deck.ps1` | 발표 PPT 빌드, PowerPoint로 슬라이드 PNG 렌더링. python-pptx는 `_work\pylib`에 둔다(프로젝트 의존성 아님) |
| `check_team_buildings.py` | 팀 취약 건물 목록과 건물 파일의 위치 대조 |
| `extract_cluster27_28.py` | 건물 찾기와 공통 경로, 함수. 위 스크립트들이 불러 쓴다 |
| `cluster27_road_check.py`, `reproduce_clusters.py` | 쓰지 않는다. 지울지는 사용자 결정 대기 |
| `cluster2728_vs_seoul.py` | 군집 모양을 서울 250 m 격자로 옮긴 특성 비교(순위 검정, BH)와 경로·공용 함수. 아래 네 도구가 불러 쓴다 |
| `cluster2728_demand.py` | 행정동 나이대(생활인구)·상권(교재 업종), 군집 주변 정류장 승하차, 수요 규모 추정 |
| `cluster2728_elev_elderly.py` | 주거지 한정 고도·65세 이상 비교, 특성 24개 종합 보정, 서울 분포 위치 |
| `cluster2728_burden.py` | 접근 부담 주 가설 6개와 탐색 지표 11개, 서울 분포 위치 |
| `cluster2728_highland_geo.py` | 앞선 p2 분석을 가져온 고지대 동 분석, 구 안 순열 검정, 수요 대비 공급 잔차, 군집 지리 특성 |
| `build_report_compare.py` | 위 도구의 로그로 `p2_군집27_28_서울비교_통계분석_보고서_v3_유효결론_2026-11-10.md`를 만든다. 로그는 `_work\cluster2728_compare\`에서 읽는다. 있는 파일은 `--force` 없이 덮어쓰지 않고, `--out <경로>`로 다른 곳에 쓸 수 있다. 이어서 `md_to_pdf.py`로 PDF를 만든다 |
| `summary_figs_method.py [출력 폴더]` | 총정리 보고서 부록의 검정 방법별 그림 A1, A2. 값은 서울비교 v3 결론 장의 표에서 읽는다. 기본 출력은 총정리 v3 그림 폴더 |
| `summary_extract_dong.py` | `cluster2728_highland_geo.py`의 동별 표 구간을 그대로 실행해 `_work\cluster2728_dong_table.pkl`에 저장하고, 서울비교 v3 표와 대조한다("불일치 수 : 0"이 정상) |
| `summary_figs_metric.py [출력 폴더]` | 총정리 보고서 부록의 지표별 그림 A3, A4. `summary_extract_dong.py`를 먼저 실행한다 |
| `score_dev\common.py`, `stopplan.py`, `run_all.py`, `hub_split.py` | 점수식 개선과 허브 분리의 공통 입력, 정류장 설계, 평가. 캐시는 `_work\cluster2728_score_cache\`에 쓴다. `run_all.py`는 `stage0.py`가 만든 `old_results.pkl`, `members.pkl`을 읽는다 |
| `score_dev\stage0.py` | 옛 점수 결과와 후보 구성을 캐시에 저장한다 |
| `score_dev\map_export.py`, `map_build.py`, `map_final.py` | 허브 종류별 상위 노선을 캐시로 꺼내고(`map_export`), 대화형 지도와 그림(`map_build`), 최종 노선 그림(`map_final`)을 만든다. `map_build`, `map_final`은 보고서 그림 폴더에 덮어쓴다 |
| `score_dev\resident_share.py` | 점수식디벨롭 v4 2–5절의 주민 이득, 신설 정류장, 기존 노선, 정류장 공유 계산. 값은 화면과 `_work\resident_share.log`에 남긴다 |
| `score_dev\build_nb02_time_score.py`, `build_nb03_score_dev.py` | `p2_teamidea`의 02, 03 노트북 빌더. `--test`는 셀 실행만 하고, 옵션 없이 실행하면 노트북을 덮어쓴다. 지금 03 노트북의 16번 셀에는 지도용 저장(`path`, `plan`) 코드가 없어 빌더와 다르다(계산값에는 영향 없음) |
| `score_dev\RULES.md` | 점수식 개선을 시작할 때 먼저 고정한 규칙과 사후 변경 기록 |

군집 서울 비교의 로그는 위 다섯 분석 도구의 화면 출력을 `_work\cluster2728_compare\`에 저장한 것이다. 다시 만들 때 이름은 `cluster2728_vs_seoul_v2.log`(`vs_seoul`), `cluster2728_demand_v2.log`(`demand`), `cluster2728_elev_elderly_pos.log`(`elev_elderly`), `cluster2728_burden_pos.log`(`burden`), `cluster2728_highland_geo_perm.log`(`highland_geo`)다. 입력은 `scheme_team\`, `rawfiles\`, `scheme\`, `p1\rawfiles\seoul_hangjeongdong_20190403.geojson`이다. 파일 목록과 대조 기준은 `_work\README.md`에 있다.

## `p2_teamidea\cluster4_16\tools\` : 군집 4·16 다섯 지표 평가와 정류장 C015 손익 (2026-11-11 OMEN)
`p2_군집4_16_5지표평가_보고서_v1·v2_2026-11-11`의 숫자를 낸 도구다. 아래 순서로 실행한다. 입력 그림·결과 pkl·확인 그림은 `_work\cluster4_16\`에 둔다. 입력은 팀 취약 건물 목록 `scheme_team\군집 4 취약건물.csv`, `군집 16 취약건물.csv`, `scheme_team\` 공유 자료, `rawfiles\`의 승하차·노선별 정류소, `_work\cluster2728_score_cache\ctx27.pkl`이다.

| 파일 | 하는 일 |
|---|---|
| `prep_figs.py <군집 15·16 PDF> <군집 4 PDF>` | 팀원 보고서 PDF를 `render_pdf.ps1`로 4200 px 렌더링하고 노선도 3장을 자른다. 팀원 PDF는 리포에 없다(사용자가 올린 파일) |
| `geo.py` | 공통 경로, 팀 건물 목록 읽기, 그림 색 점 찾기. 아래 도구가 불러 쓴다 |
| `route16_from_fig.py` | 군집 16 안 A·B 노선도를 정류장 점으로 좌표에 맞추고 경로를 옮긴다. 길이와 정류장 누적 거리를 보고서와 대조한다 → `route16.pkl`, 확인 그림 |
| `eval_cost.py` | 지표 4개, 운영 부담(안 A·B, 관악08 경유, C015 증분), C015 위치, 기존 승객 손실 → `eval.pkl` |
| `score.py` | 후보끼리 min-max와 정규화 없는 가중 점수 |
| `c015_benefit.py` | C015 경유의 주민 이득(걷는 시간·오르막), 300 m 범위, 승차·수입·회수율, 시간 수지, 506 비교 → `benefit.pkl` |
| `c015_hourly.py` | 관악08 21867 → 21873 시간대별 재차 추정과 낮 시간만 경유할 때 → `hourly.pkl` |

2026-11-11에 옮긴 뒤 다시 실행해 v2의 숫자와 같음을 확인했다. 실행 로그는 `_work\cluster4_16\*.log`다.

## `notebook_patches\` : 이미 노트북에 적용한 1회성 수정 기록
노트북 10절·14~20절 셀(`nb_cells.py`)과 이후 수정(`nb_patch2~8.py`, `nb_guide.py`, `reorg_reports.py`. `nb_patch8.py`는 2026-10-28 Q4 평일 전환, `nb_patch9.py`는 2026-11-03 Q9·Q10 원자료 지표 셀). 다시 실행할 일은 없다. `nb_runner.py`가 `nb_cells.py`를 불러오므로 지우려면 함께 정리한다.

## `_work\` : 실행 산출물 (gitignore 대상)
러너 로그, 테스트 지도, 생활이동 집계 캐시(`cache_10-3a.pkl`, `mv_all_cache.pkl`, `cache_mv_agg.pkl`, 약 44MB, prot2 01 셀 테스트용 `prot2_mv_cache.pkl` 약 102MB). 지워도 되고, 지우면 확인 스크립트 일부가 캐시를 다시 만들어야 한다. 목록은 `_work\README.md`.
