# p2 tools

2026-10-26~27 OMEN 16 세션에서 만든 도구를 옮겨 둔 폴더다. 필요 없으면 폴더째 지워도 노트북과 보고서에는 영향이 없다.
모두 p2 가상환경으로 실행한다 : `AI-X\p2\.venv\Scripts\python.exe <스크립트>`

## 바로 아래 : 계속 쓸 도구
| 파일 | 하는 일 | 사용법 |
|---|---|---|
| `md_to_pdf.py` | 보고서 md → HTML → PDF(Edge headless 인쇄). 표준 라이브러리만 사용 | `python md_to_pdf.py <md 파일> <출력 폴더>` (출력 폴더에 같은 이름의 .html, .pdf). 새 판은 기존 파일을 덮어쓰지 않고 `reports\pdf\이름_vN_날짜.pdf`로 저장하고, 같은 시점의 md를 `reports\md\이름_vN_날짜.md`로 복사해 둔다 |
| `nb_runner.py` | `01_정류장_유동량_지도.ipynb`를 처음부터 실행해 셀별 출력·오류를 로그로 남긴다. 노트북 파일에는 출력을 저장하지 않는다 | `python nb_runner.py --as-is` (로그 `_work/nb_run.log`, 지도 `_work/nb_out/`) |
| `fetch_data.py` | 공공데이터 내려받기(서울 열린데이터광장 OA-12914 2022년 지하철, OA-14991 2022년 상반기 행정동 생활인구, 국토교통부 2022년말 도로현황조서, 공공데이터포털 표준데이터). HTTPS 인증서 검증, 최종 호스트 출력 | `python fetch_data.py subway2022 <저장 경로>`, `people2022h1 <저장 경로>` 등 (파일 맨 위 설명) |
| `xlsx_peek.py` | zip 안의 xlsx 시트를 openpyxl 없이 읽어 앞부분을 보여 준다 | `python xlsx_peek.py <zip> <파일 이름 일부> [행 수]` |
| `project_tree.py` | AI-X 전체 폴더·파일 구조를 git 상태(추적·새 파일·무시·삭제됨)·크기와 함께 마크다운으로 출력. 하루 마무리 때 handoff에 붙인다 | `python project_tree.py` (화면 출력만) |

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

`p2_bus_prot2\02_외부데이터_보완_선별.ipynb`는 `p2_bus_prot2\tools\build_nb02.py`로 만든다(`--test` : 셀 테스트, `--build` : 노트북 만들고 커널로 실행해 출력 저장).

`home_share_check.py`, `nb10_diag.py`는 `_work/`의 생활이동 집계 캐시를 읽는다(1.44GB를 다시 읽지 않기 위해).

## `notebook_patches\` : 이미 노트북에 적용한 1회성 수정 기록
노트북 10절·14~20절 셀(`nb_cells.py`)과 이후 수정(`nb_patch2~8.py`, `nb_guide.py`, `reorg_reports.py`. `nb_patch8.py`는 2026-10-28 Q4 평일 전환). 다시 실행할 일은 없다. `nb_runner.py`가 `nb_cells.py`를 불러오므로 지우려면 함께 정리한다.

## `_work\` : 실행 산출물 (gitignore 대상)
러너 로그, 테스트 지도, 생활이동 집계 캐시(`cache_10-3a.pkl`, `mv_all_cache.pkl`, `cache_mv_agg.pkl`, 약 44MB). 지워도 되고, 지우면 확인 스크립트 일부가 캐시를 다시 만들어야 한다.
