# p3/tools/_work : p3 도구 실행 산출물

- `p3\tools`의 도구가 만드는 중간 산출물(pkl)을 둔다. git에 올라가지 않는다(루트 `.gitignore`의 `p3/tools/_work/*`). 폴더 흔적을 남기려고 이 README만 올린다.
- 다른 PC는 `p3\tools\README.md`의 순서대로 도구를 실행하면 다시 만들어진다(1–5단계 약 6분, 6–9단계 약 6분, `p3\scheme\data01_train.csv` 필요).

## 2026-11-19 OMEN 16 기준 파일

| 파일 | 만드는 도구 | 내용 |
|---|---|---|
| `group_seed\step1.pkl` | `group_seed100.py` | 묶음(245개), 6가지 행동의 시드 100개 묶음 중요도·순위, 개별 변수 순위, 시드 2022 중요도, 상관 행렬 |
| `group_seed\binary.pkl` | `binary_group_seed100.py` | 판단 변수 7개의 시드 100개 묶음 중요도·순위, 정확도, 재현율, 나무 노드 수 |
| `group_seed\binary_summary.pkl` | `binary_group_summary.py` | 정답 8개의 순위표와 확정·단독·공동 묶음 |
| `group_seed\var_imp_seed100.pkl` | `var_imp_seed100.py` | 정답 8개 × 시드 100개의 변수별 중요도(100 × 561), 정확도, 재현율 |
| `group_seed\g08_summary.pkl` | `threshold08_summary.py` | 기준 0.8 묶음(197개)과 정답 8개의 0.8·0.9 순위표 |
| `threshold08_figs\08_평면지도_기준08.png`, `09_순위지도_기준08.png` | `threshold08_figs.py` | 0.8 묶음 평면 지도, 정답별 순위 지도 |
| `cluster_check\A_움직임계열_확대_상관.png`, `B_실루엣.png` | `cluster_check.py` | 움직임 계열 확대 상관 지도, 실루엣 분포 |

## 2026-11-26 OMEN 16 추가

| 파일 | 만드는 도구 | 내용 |
|---|---|---|
| `order\order.pkl` (약 0.5 MB) | `restore_order.py` | 교재 5,881행의 원본 행 번호, 연속 구간, 행동 덩어리, 시간 위치. 다시 만들려면 `p3\rawfiles\UCI HAR Dataset`이 있어야 한다(약 5초) |

## 2026-12-03 OMEN 16 추가

| 파일 | 만드는 도구 | 내용 |
|---|---|---|
| `feature_sub\<행동>_<시드>.pkl` 18개 | `p3\p3_EDA\p3_특징중요도.ipynb` | 행동 6가지 × 시드 0·1·2의 대입 계산 결과(모델 18개). 이름의 행동은 `LAYING`, `SITTING`, `STANDING`, `WALKING`, `WALKING_DOWNSTAIRS`, `WALKING_UPSTAIRS` |
| `feature_sub\holdout_<행동>_<조>.pkl` 18개 | 같음 | 행동 6가지 × 사람 조 0·1·2의 시험 결과. 파일 하나에 시드 3개가 들어 있다(모델 54개) |

- `feature_sub`는 모두 36개, 17,829,583 bytes다. 없으면 노트북이 다시 계산한다(약 30분, 있으면 약 80초). 다른 위치를 쓰려면 환경 변수 `FEATURE_SUB_CACHE`를 준다.
