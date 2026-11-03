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

- 2026-10-29 gram(JSGOLD)에 있는 것 : `nb_run.log`, `nb_out/`(지도 9개), `mplconfig/`, `kernels/aixp2/`, `prot2_mv_cache.pkl`, `pdf_present_v1/`·`pdf_present_v2/`(발표용 보고서 v1·v2의 html·pdf·임시 Edge 프로필, 완성 PDF는 `p2_bus_prot2/reports/pdf/`). 나머지(캐시 3개, `pdf_*/`, `page_OA-14991.html`)는 gram에서 아직 만들지 않았다.
- 2026-10-30 OMEN(DESKTOP-5FIKM03)에 있는 것 : 위 표의 것 가운데 `pdf_present_v1/`·`pdf_present_v2/`를 뺀 전부(`pdf_v3/`·`pdf_v4/`·`pdf_v5/`·`pdf_prot2_v1/`·`pdf_prot2_v2/`·`pdf_check/`). `prot2_mv_cache.pkl`은 2026-10-29 OMEN에서 `mv_cache.py`로 처음 만들었다. `nb_run.log`·`nb_out/`은 2026-10-30 셀 번호를 단 prototype 노트북으로 다시 만들었다.
- 2026-11-03 OMEN : `nb_run.log`, `nb_out/`(지도 9개), `kernels/aixp2/kernel.json`을 prototype 사본 실행과 빌드로 다시 썼다. 구조도는 이제 리포 루트 `project_tree.md` 1개만 쓰므로 `project_tree_<날짜>.md`는 새로 생기지 않는다(옛 사본 `project_tree_2026-10-28.md`는 남아 있다). `tools/token_audit.py`가 쓰는 `token_audit_report.txt`는 지금 이 폴더에 없다.
- 2026-11-04 OMEN 대조 : 표의 것 가운데 `pdf_present_v1/`·`pdf_present_v2/`, `token_audit_report.txt`를 뺀 전부가 있다. 2026-11-03에 `biz_flow/`와 `pdf_biz_flow_v1/`(268개, 12.1MB, 임시 Edge 프로필 포함)이 새로 생겼다. `osm_tiles`(25.3MB)는 같은 날 사용자 지시로 지웠다.
