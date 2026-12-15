# p3/tools : p3 분석 도구

p3(스마트폰 센서 데이터, 행동 분류와 변수 중요도) 분석을 다시 만드는 도구다. 파이썬은 p3 가상환경(`p3\.venv\Scripts\python.exe`, `p3`에서 `uv sync`로 만듦)으로 실행한다(scipy, scikit-learn, seaborn 필요). 2026-11-19 결과는 p2 가상환경에서 만들었고, p3 환경으로 다시 실행했을 때 같은지는 아직 확인하지 않았다(라이브러리 판이 다름). 경로는 모두 `Path(__file__)` 기준이라 PC와 상관없이 같다.

중간 산출물(pkl)은 `_work\group_seed\`(git 무시)에 쌓이고, 보고서 그림은 `p3\reports\images\` 아래 해당 보고서 폴더에 덮어쓴다. 랜덤포레스트 시드를 고정해서 다시 실행해도 같은 결과가 나온다.

## 변수 묶음 중요도 (2026-11-19 OMEN, 세션 c1028ec5)

`p3_변수묶음중요도_보고서_v1–v4_2026-11-19`의 숫자와 그림 7장을 만든다. 아래 순서대로 실행한다.

| 순서 | 도구 | 하는 일 | 걸리는 시간 | 출력 |
|---|---|---|---|---|
| 1 | `group_seed100.py` | 센서 변수 561개를 상관으로 묶음(\|r\| 0.9 이상, complete 연결 → 245묶음), 6가지 행동의 묶음 중요도를 시드 0–99로 측정, 중요도와 분할 빈도 비교 | 약 1분 | `_work\group_seed\step1.pkl` |
| 2 | `group_figs.py` | 6가지 행동 그림 4장, 1–4위 묶음 사이 상관 | 수 초 | 보고서 v1 이미지 폴더 `01–04_*.png` |
| 3 | `binary_group_seed100.py` | 판단 변수 7개(`is_dynamic` 등) × 시드 100개 묶음 중요도, 정확도·재현율 | 약 4분 | `_work\group_seed\binary.pkl` |
| 4 | `binary_group_summary.py` | 정답 8개의 묶음 순위표(확정 = 100번 모두 상위 5, 단독 = 50번 이상, 공동 = 1–49번)와 묶음 구성원 | 수 초 | 화면, `_work\group_seed\binary_summary.pkl` |
| 5 | `binary_group_figs.py` | 판단 변수 그림 2장, 변수 561개 평면 지도(거리 1-\|r\|, MDS 고전 시작점, 19묶음 표시, MDS 적합도 출력) | 약 1분 | 보고서 v2 이미지 폴더 `05·06_*.png`, v4 이미지 폴더 `07_변수_평면지도_MDS.png` |

## 묶음 검증과 기준 0.8 민감도 (2026-11-19 OMEN, 세션 c1028ec5)

보고서에는 아직 넣지 않았다. 출력 그림은 `_work\` 아래(git 무시)에 둔다. 위 1·3단계 다음에 실행한다.

| 순서 | 도구 | 하는 일 | 걸리는 시간 | 출력 |
|---|---|---|---|---|
| 6 | `cluster_check.py` | 0.9 묶음 확인 : 묶음 사이 \|r\| 0.9 이상 겹침, 실루엣, cophenetic 상관(complete·average), 방법·기준을 바꿨을 때 Jaccard, 그림 2장 | 수 초 | 화면, `_work\cluster_check\A·B_*.png` |
| 7 | `var_imp_seed100.py` | 정답 8개 × 시드 0–99의 변수별 중요도·정확도·재현율을 모두 저장(기준을 바꿔도 재학습 없이 다시 더함), 0.9 묶음 재현 확인 | 약 5분 | `_work\group_seed\var_imp_seed100.pkl` |
| 8 | `threshold08_summary.py` | 기준 \|r\| 0.8(complete, 197묶음) 순위표와 0.9 비교, 묶음 구성원 | 수 초 | 화면, `_work\group_seed\g08_summary.pkl` |
| 9 | `threshold08_figs.py` | 0.8 묶음 평면 지도(그림 07과 같은 좌표, 14묶음 표시)와 정답별 순위 지도 | 약 1분 | `_work\threshold08_figs\08·09_*.png` |

## 시간 순서 복원 (2026-11-26 OMEN, 세션 7094896d)

교재 데이터는 행 순서가 섞여 있어 시간 흐름을 볼 수 없다. 이 도구가 교재 행마다 UCI 원본 학습 데이터의 행 번호와 시간 위치를 붙인다. `p3\p3_recogbywalk` 02와 `p3\p3_feasible`의 노트북(`p3_posturebyperson` 01의 5절과 02, `p3_sitposture`, `p3_phonemode`, `p3_sleepmotion`, `p3_usualpattern`)이 이 결과를 쓴다. `p3_recogbywalk` 02는 7절에서 원본 `subject_train.txt`·`y_train.txt`도 읽는다. 원본(`p3\rawfiles\UCI HAR Dataset\train`)은 읽기만 한다.

| 도구 | 하는 일 | 걸리는 시간 | 출력 |
|---|---|---|---|
| `restore_order.py` | 교재 5,881행을 원본 `X_train.txt`와 값으로 1:1 대응(앞 8개 변수 반올림 값으로 찾고 561개로 확인). 원 신호 `body_acc_x`의 50% 겹침으로 원본 이웃 행이 끊김 없이 이어졌는지 판정해 연속 구간(run)을 만듦. 원본 순서에서 사람·행동이 바뀌기 전까지를 행동 덩어리(block)로 묶음 | 약 5초 | `_work\order\order.pkl`(교재 행 순서 그대로, 열 : `tut_row`, `orig_row`, `subject`, `Activity`, `run`, `pos`, `t_s`, `gap_prev`, `block`, `block_no`, `block_pos`, `block_t_s`) |

- 11-26 결과 : 5,881행 모두 대응(값 차이 0, 사람·행동 일치 100%). 원본 연속 구간 600개(중앙값 12행, 최대 29행 ≈ 38초), 구간 안에서 행동이 바뀌는 곳은 0개. 행동 덩어리 280개(사람마다 행동별 약 2개, 덩어리 하나에 연속 구간 2–3개, 길이 약 27–45초). 덩어리 안 연속 구간 사이의 끊긴 시간 길이는 원본에 없어서, `block_t_s`는 끊긴 시간을 0으로 본 어림 시각이다.
- `rawfiles\UCI HAR Dataset`이 없으면 실행되지 않는다. 받는 법은 `p3\rawfiles\README.md`에 있다.

## 노트북 셀 넣기·실행 (2026-12-15 OMEN, 세션 d6cdb80b에서 scratchpad에서 옮김)

p3 환경에는 nbconvert가 없어서, `jupyter_client`로 p3 커널을 띄워 노트북 셀을 실행하고 출력을 노트북에 저장한다. `p3_EDA_v3.ipynb`를 만들 때 썼다. 노트북을 직접 고치므로, VS Code에 열려 있으면 닫거나 실행 뒤 Revert File로 다시 불러온다(열린 채 저장하면 셀이 사라진다).

| 도구 | 하는 일 | 실행 |
|---|---|---|
| `nb_insert_run.py` | 셀 N 뒤에 셀 여러 개(`.md` 마크다운, `.py` 코드, `.pre.py`는 실행만)를 넣는다. 준비 셀을 먼저 실행하고 새 코드 셀만 실행해 출력을 담는다. 모든 셀 첫 줄 번호(`[셀 N]`, `# [셀 N]`)를 다시 매긴다. 셀 수가 기대와 다르거나 새 셀에서 오류가 나면 저장하지 않는다. 실행 중에 노트북이 바뀌면 `_work\nb_insert\`(git 무시)에 사본으로 저장한다 | `<p3 파이썬> p3\tools\nb_insert_run.py <노트북> <기대 셀 수> <이 셀 뒤에> <준비 셀(쉼표)> <test\|run> <파일 …>` |
| `nb_append_run.py` | 노트북 끝에 마크다운 1개·코드 1개를 붙이고 준비 셀과 새 셀을 실행해 출력을 저장한다. `test`는 저장하지 않고, `replace`는 이 도구가 붙인 끝 두 셀을 다시 만든다 | `<p3 파이썬> p3\tools\nb_append_run.py <노트북> <md> <py> <준비 셀(쉼표)> <기대 셀 수> [test\|replace]` |
| `nbrun.py` | 노트북의 코드 셀을 처음부터 모두 실행해 출력을 저장한다(셀마다 600초 제한, 오류 셀도 계속 진행) | `<p3 파이썬> p3\tools\nbrun.py <노트북>` |

- 화면 출력을 파일로 보낼 때는 `PYTHONIOENCODING=utf-8`을 붙인다. `MPLBACKEND=Agg`를 주면 그림이 셀에 저장되지 않는다.
- `nb_insert_run.py`의 `TEST_SUBS`는 `p3_EDA_v3.ipynb` 34·36절 코드를 시험용으로 줄이는 바꾸기 목록이다. 다른 셀에는 맞는 글자가 없어 아무 영향이 없다.
- 실행 대기 한도는 `nb_insert_run.py`·`nb_append_run.py` 셀마다 7,200초다.

- 실행 예 : `p3\.venv\Scripts\python.exe p3\tools\group_seed100.py`
- 화면 출력을 파일이나 `/dev/null`로 보내면 Windows 기본 인코딩 때문에 멈출 수 있다. 그때는 `PYTHONIOENCODING=utf-8`을 붙인다.
- 그림 안의 묶음 이름(`NAME`)은 묶음 번호(fcluster 결과)에 붙인 설명이다. 데이터가 같으면 번호도 같다.
