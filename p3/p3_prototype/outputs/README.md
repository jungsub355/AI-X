# p3/p3_prototype/outputs : 노트북이 저장하는 결과

- `스마트폰센서데이터_탐색적데이터분석_학생용.ipynb`의 셀 153이 관점 8개의 변수 중요도를 합친 결과를 여기에 저장한다(노트북이 이 폴더도 만든다).
- 이 폴더의 결과 파일은 git에 올라가지 않는다(루트 `.gitignore`의 `p3/p3_prototype/outputs/*`). 폴더가 있다는 흔적을 남기려고 이 README만 올린다.
- 다시 만들려면 노트북을 처음부터 끝까지 실행한다. `random_state=2022`로 고정해서 같은 결과가 나온다(데이터는 `p3\scheme\README.md` 참고).

## 2026-11-19 OMEN 16 기준 파일 (1개)

| 파일 | 크기(bytes) | 내용 |
|---|---|---|
| `fi_analysis.pkl` | 58,862 | `joblib.dump`로 저장한 DataFrame. 561행 × 12열 : `sensor`, `agg`, `axis`, `feature_name`(fBodyGyro 중복 보정 뒤) + 중요도 8열 `fi_all`, `fi_dynamic`, `fi_standing`, `fi_sitting`, `fi_laying`, `fi_walking`, `fi_walking_up`, `fi_walking_down`(열마다 합계 1). `subject` 제외 |

- 2026-11-19 노트북 실행본은 같은 코드의 .py 테스트 결과와 값까지 같았다(최대 차이 0).
