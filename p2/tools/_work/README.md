# p2/tools/_work : 도구 실행 산출물

- 이 폴더의 내용물은 git에 올라가지 않는다(`p2/.gitignore`의 `tools/_work/*`). 폴더가 있다는 흔적을 남기려고 이 README만 올린다.
- 지워도 노트북과 보고서에는 영향이 없다. 지우면 일부 확인 스크립트가 생활이동 집계 캐시를 다시 만든다(1.44GB 다시 읽음).
- 무엇이 생기는지는 `p2/tools/README.md`의 "`_work\`" 항목과 handoff의 "git이 추적하지 않는 파일" 기록을 본다.

## 들어 있는 것 (2026-10-28 OMEN 16 기준)

| 이름 | 만드는 도구 | 내용 |
|---|---|---|
| `nb_run.log`, `nb_out/` | `tools/nb_runner.py` | 노트북 셀별 실행 로그, 테스트 실행 지도(실제 `outputs/`는 건드리지 않음) |
| `cache_10-3a.pkl`, `mv_all_cache.pkl`, `cache_mv_agg.pkl` | `nb_runner.py`, `checks/*` | 생활이동 집계 캐시(약 44MB) |
| `pdf_*/` | `tools/md_to_pdf.py` | 보고서 PDF 변환 중간 파일(html, pdf, 임시 Edge 프로필 `edge_profile/`) |
| `kernels/aixp2/kernel.json` | `p2_bus_prot2/tools/build_nb02.py`, `build_nb.py` | 01·02 노트북 실행용 커널 설정(그 PC의 p2 `.venv` 파이썬 경로) |
| `prot2_mv_cache.pkl` | `p2_bus_prot2/tools/mv_cache.py` | prot2 01 셀 테스트(`dev_run.py`)용 생활이동 집계 캐시(약 102MB, 2026-10-29부터 `n_seoul` 포함) |
| `page_OA-14991.html` | `tools/fetch_data.py page` | 다운로드 링크 확인용 페이지 원문 |
| `mplconfig/` | `nb_runner.py` | matplotlib 설정·글꼴 캐시 |
| `project_tree_<날짜>.md` | `tools/project_tree.py` | handoff에 붙인 프로젝트 구조도의 사본 |
| `biz_flow/` | `p2_bus_prot2/tools/biz_flow_corr.py`, `biz_flow_model.py` | 업종·유동량 상관 스크립트들이 서로 넘겨받는 CSV 3개(약 5KB, 2026-11-03) |
| `road_paths_seoulid.pkl`, `road_paths.pkl`, `road_turn_17-20.pkl` | `p2_bus_prot3_week3/tools/road_congestion.py` | 간선–도로 경로 캐시(기본은 `road_paths_seoulid.pkl`, `--legacy`·`--no-seoul-id`는 `road_paths.pkl`, 각 약 30MB)와 17–20시 운행 캐시(약 0.5MB). 없으면 도구가 다시 만든다(2026-11-05) |
| `cluster27_route.pkl`, `cluster27_stops.pkl`, `cluster28_route.pkl`, `cluster28_stops.pkl`, `cluster2728_route.pkl`, `cluster2728_stops.pkl` | `p2_teamidea/cluster27_28/tools/`의 `cluster27_route_search.py`, `cluster27_stops.py`, `cluster28_route_search.py`, `cluster2728_loop.py`(`--save`) | 군집 27·28 노선·정류장 결과(합 약 10.8MB). 그림·보고서·PPT를 다시 만들 때 쓴다(2026-11-05) |
| `pylib/` | 직접 설치(`p2_teamidea/cluster27_28/tools/build_deck.py` 첫머리의 명령) | python-pptx 등(약 29MB, 프로젝트 의존성 아님, 2026-11-05) |
| `deck_png/` | `p2_teamidea/cluster27_28/tools/render_deck.ps1`, `tools/render_pptx.ps1` | PPT 쪽별 PNG 렌더링(실행 때 기존 PNG를 지움) |
| `report_pdf/` | `p2_teamidea/cluster27_28/tools/build_reports_cluster27_28.py` | 군집 보고서 PDF 변환 중간 파일(임시 Edge 프로필 포함, 2026-11-05) |
| `html_shots/` | `tools/capture_html.py` | HTML 첫 화면 캡처 기본 출력(2026-11-06 대조 때는 아직 없음) |
| `cluster2728_compare/` | `p2_teamidea/cluster27_28/tools/`의 `cluster2728_*.py` 화면 출력 | 군집 서울 비교 로그 8개(합 202,050 bytes, 2026-11-10). `build_report_compare.py`가 읽는다. `_pos`·`_perm`이 없는 `cluster2728_elev_elderly.log`, `cluster2728_burden.log`, `cluster2728_highland_geo.log`는 재실행 값이 같은지 대조하는 기준이다 |
| `cluster2728_dong_table.pkl` | `p2_teamidea/cluster27_28/tools/summary_extract_dong.py` | 고지대 동 분석의 행정동별 값(60,256 bytes, 2026-11-10). `summary_figs_metric.py`가 읽는다 |
| `cluster2728_score_cache/` | `p2_teamidea/cluster27_28/tools/score_dev/`의 도구 | 점수식 도구의 입력과 결과 캐시 11개(202,659,536 bytes, 2026-11-10 세션 `9d2ca66a`의 scratchpad에서 복사). `resident_share.py`, `map_build.py`, `map_final.py`가 읽는다 |
| `resident_share.log` | `p2_teamidea/cluster27_28/tools/score_dev/resident_share.py` | 점수식디벨롭 v4 2–5절 계산 값(168줄, 2026-11-10) |
| `cluster4_16/` | `p2_teamidea/cluster4_16/tools/`의 도구 | 입력 그림 `c16A_hi.png`, `c16B_hi.png`, `c4_zoom.png`(`prep_figs.py`), 그 원본 렌더 `render_c16/`, `render_c4/`, 결과 `route16.pkl`, `eval.pkl`, `benefit.pkl`, `hourly.pkl`, 확인 그림 `check16_안A.png`, `check16_안B.png`, 실행 로그 5개(2026-11-11). 팀원 PDF가 있으면 `prep_figs.py`부터 다시 만든다 |
| `edge_capture_profile/` | 세션 절에 기록 없음(이름으로는 HTML 캡처용 Edge 프로필) | 328개, 25,266,217 bytes(2026-11-10 05:44). 다른 PC에 필요 없다 |

- 2026-10-29 gram(JSGOLD)에 있는 것 : `nb_run.log`, `nb_out/`(지도 9개), `mplconfig/`, `kernels/aixp2/`, `prot2_mv_cache.pkl`, `pdf_present_v1/`·`pdf_present_v2/`(발표용 보고서 v1·v2의 html·pdf·임시 Edge 프로필, 완성 PDF는 `p2_bus_prot2/reports/pdf/`). 나머지(캐시 3개, `pdf_*/`, `page_OA-14991.html`)는 gram에서 아직 만들지 않았다.
- 2026-10-30 OMEN(DESKTOP-5FIKM03)에 있는 것 : 위 표의 것 가운데 `pdf_present_v1/`·`pdf_present_v2/`를 뺀 전부(`pdf_v3/`·`pdf_v4/`·`pdf_v5/`·`pdf_prot2_v1/`·`pdf_prot2_v2/`·`pdf_check/`). `prot2_mv_cache.pkl`은 2026-10-29 OMEN에서 `mv_cache.py`로 처음 만들었다. `nb_run.log`·`nb_out/`은 2026-10-30 셀 번호를 단 prototype 노트북으로 다시 만들었다.
- 2026-11-03 OMEN : `nb_run.log`, `nb_out/`(지도 9개), `kernels/aixp2/kernel.json`을 prototype 사본 실행과 빌드로 다시 썼다. 구조도는 이제 리포 루트 `project_tree.md` 1개만 쓰므로 `project_tree_<날짜>.md`는 새로 생기지 않는다(옛 사본 `project_tree_2026-10-28.md`는 남아 있다). `tools/token_audit.py`가 쓰는 `token_audit_report.txt`는 지금 이 폴더에 없다.
- 2026-11-04 OMEN 대조 : 표의 것 가운데 `pdf_present_v1/`·`pdf_present_v2/`, `token_audit_report.txt`를 뺀 전부가 있다. 2026-11-03에 `biz_flow/`와 `pdf_biz_flow_v1/`(268개, 12.1MB, 임시 Edge 프로필 포함)이 새로 생겼다. `osm_tiles`(25.3MB)는 같은 날 사용자 지시로 지웠다.
- 2026-11-05 OMEN 세션 `a77f6704` : `road_paths_seoulid.pkl`(29,270,492 bytes), `road_paths.pkl`(29,537,856 bytes), `road_turn_17-20.pkl`(466,328 bytes), `pdf_scheme_corr_v1/`(247개, 23,778,353 bytes, 임시 Edge 프로필 포함), `pdf_week3_2026-11-05/`(282개, 28,770,200 bytes, 임시 Edge 프로필 포함)이 새로 생겼다. 폴더 전체 대조는 하루 마무리 때 한다.
- 2026-11-06 OMEN 세션 `a77f6704`(이어서) : 누적 v5 보고서의 PDF 변환 중간 파일 `pdf_week3_2026-11-06/`(약 24MB, 임시 Edge 프로필 포함)이 새로 생겼다. 다른 PC에는 필요 없다.
- 2026-11-06 OMEN 하루 마무리 대조 : 표의 것 가운데 `pdf_present_v1/`·`pdf_present_v2/`, `token_audit_report.txt`, `html_shots/`를 뺀 전부가 있다. 11-05 군집 작업에서 생긴 `cluster*.pkl` 6개(1,906,991 / 524,998 / 3,998,359 / 2,803,968 / 1,480,142 / 49,193 bytes), `pylib/`(646개, 29,312,297 bytes), `deck_png/`(15개, 2,304,838 bytes), `report_pdf/`(246개, 8,231,368 bytes)를 표에 넣었다. 다른 PC는 군집 그림·보고서·PPT를 다시 만들 때만 pkl(`--save`)과 `pylib/`가 필요하다.
- 2026-11-10 OMEN 하루 마무리 대조 : 11-06 이후 `pdf_hub_split_2026-11-10/`(274개, 24,311,828 bytes), `pdf_hub_split_v2_2026-11-10/`(250개, 23,683,626 bytes), `pdf_hub_split_v3_2026-11-10/`(251개, 23,685,192 bytes), `pdf_hub_split_v4_2026-11-10/`(255개, 24,230,727 bytes), `pdf_route_building_change_v1_2026-11-10/`(254개, 11,686,150 bytes), `pdf_summary_v1_2026-11-10/`(251개, 24,094,346 bytes), `pdf_summary_v2_2026-11-10/`(278개, 24,606,137 bytes), `pdf_summary_v3_2026-11-10/`(252개, 25,270,728 bytes)가 새로 생겼다. 모두 `md_to_pdf.py` 변환 중간 파일(임시 Edge 프로필 포함)이고 완성 PDF는 `reports\pdf`에 있어 다른 PC에 필요 없다. `report_pdf/`는 서울비교 v1–v3 변환으로 295개, 35,200,114 bytes가 됐다. `html_shots/`는 있으나 비어 있다.
- 2026-11-11 OMEN 하루 마무리 대조 : 11-10 이후 `cluster4_16/`(42개, 51,535,959 bytes, 위 표), `pdf_c4_16_v1_2026-11-11/`(272개, 23,297,719 bytes), `pdf_c4_16_v2_2026-11-11/`(250개, 11,737,130 bytes)가 새로 생겼다. 뒤의 둘은 군집 4·16 5지표평가 보고서 v1·v2의 `md_to_pdf.py` 변환 중간 파일(임시 Edge 프로필 포함)이고 완성 PDF는 `p2_teamidea\reports\pdf`에 있어 다른 PC에 필요 없다.
- 2026-11-11 OMEN 세션 `04bf634a`(하루 마무리 뒤) : `cluster8_vs_all_2026-11-11/`(PNG 14개, 1,463,312 bytes)이 새로 생겼다. 팀 군집 8개 고도·인구·고령 비교검정의 그림 원본이다. 보고서에 쓴 그림은 `p2_teamidea\reports\images\`에 복사되어 있어 다른 PC에는 필요 없다. 만든 스크립트 `cluster8_vs_all.py`는 그 세션 scratchpad에만 있다.
- 2026-11-16 OMEN 사용자 지시로 지움 : PDF 변환 중간 폴더 13개, 합 293,153,647 bytes(약 293.2MB). `pdf_scheme_corr_v1/`, `pdf_week3_2026-11-05/`, `pdf_week3_2026-11-06/`, `pdf_hub_split_2026-11-10/`, `pdf_hub_split_v2_2026-11-10/`, `pdf_hub_split_v3_2026-11-10/`, `pdf_hub_split_v4_2026-11-10/`, `pdf_route_building_change_v1_2026-11-10/`, `pdf_summary_v1_2026-11-10/`, `pdf_summary_v2_2026-11-10/`, `pdf_summary_v3_2026-11-10/`, `pdf_c4_16_v1_2026-11-11/`, `pdf_c4_16_v2_2026-11-11/`. 위 줄들의 기록은 그대로 둔다. 남은 `pdf_` 폴더는 `pdf_biz_flow_v1/`, `pdf_check/`, `pdf_prot2_v1/`, `pdf_prot2_v2/`, `pdf_v3/`, `pdf_v4/`, `pdf_v5/` 7개다. 완성 PDF는 각 `reports\pdf`에 그대로 있다.
- 2026-11-17 OMEN 사용자 지시로 지움 : 남은 PDF 변환 중간 폴더 7개, 합 1,746개, 90,614,797 bytes. `pdf_biz_flow_v1/`(268개, 12,131,229 bytes), `pdf_check/`(246개, 23,359,276 bytes), `pdf_prot2_v1/`(246개, 11,690,999 bytes), `pdf_prot2_v2/`(246개, 7,514,877 bytes), `pdf_v3/`(248개, 12,094,415 bytes), `pdf_v4/`(246개, 11,910,909 bytes), `pdf_v5/`(246개, 11,913,092 bytes). 이제 `pdf_` 폴더는 없다. 2026-11-16부터 `md_to_pdf.py`는 중간 html과 임시 Edge 프로필을 시스템 임시 폴더에 만들고 지우므로 위 표의 `pdf_*/`는 새로 생기지 않는다.
- 2026-11-17 OMEN 하루 마무리 대조(세션 `a288f731`) : `token_audit_report.txt`(12,563 bytes, 2026-11-16 19:42)가 `tools/token_audit.py`로 새로 생겼다. 토큰 집계 결과이고, 다른 PC는 그 PC에서 도구를 돌리면 생기므로 필요 없다. 이날 그 밖에 생기거나 바뀐 것은 없다.
