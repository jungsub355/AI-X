# p3/rawfiles : UCI HAR 원본 데이터와 설명

- **용도** : 교재 데이터(`p3\scheme\data01_train.csv`, `features.csv`)의 원문 확인과 데이터 대조용이다. 원본의 변수 정의, 측정 방법, 행 수 등을 확인할 때만 연다.
- **읽기 전용으로만 쓴다.** 이 폴더의 파일은 고치거나, 이름을 바꾸거나, 지우거나, 덮어쓰지 않는다. 분석 결과나 가공한 파일은 여기에 저장하지 않고 각 작업 폴더의 `outputs\`나 `tools\_work\`에 둔다.
- p3 분석의 기준 데이터는 교재 데이터다. 이 폴더의 원본으로 분석을 대체하지 않는다.
- **git** : 이 README만 git이 추적한다. 나머지는 루트 `.gitignore`의 `p3/rawfiles/*` 규칙으로 무시된다(약 405 MB).

## 출처

| 항목 | 내용 |
|---|---|
| 데이터셋 | Human Activity Recognition Using Smartphones (UCI Machine Learning Repository, id 240) |
| 페이지 | https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones |
| DOI | 10.24432/C54S4K |
| 라이선스 | CC BY 4.0 (UCI 페이지 표기). 데이터 안 `README.txt`는 "논문 [1] 인용 필수, 상업적 이용 금지"라고 적어 두 표기가 다르다. 서비스로 쓸 때는 `README.txt`의 조건을 먼저 확인한다 |
| 만든 사람 | Jorge Reyes-Ortiz, Davide Anguita, Alessandro Ghio, Luca Oneto, Xavier Parra (2013) |
| 인용 | Reyes-Ortiz, J., Anguita, D., Ghio, A., Oneto, L., & Parra, X. (2013). Human Activity Recognition Using Smartphones [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C54S4K |
| 소개 논문 | D. Anguita, A. Ghio, L. Oneto, X. Parra, J. L. Reyes-Ortiz, "A Public Domain Dataset for Human Activity Recognition Using Smartphones", ESANN 2013, Bruges. PDF : https://www.esann.org/sites/default/files/proceedings/legacy/es2013-84.pdf |
| 저자들의 모델 | 다중 클래스 SVM(일대다, 가우시안 커널, 초매개변수는 10겹 교차 검증). 시험 데이터 2,947개에서 정확도 96%, 재현율이 가장 낮은 행동은 앉기 88%(소개 논문 3절, 표 4) |
| 받은 날 | 2026-11-20, OMEN 16 |

## 2026-11-20 OMEN 16 기준 파일

| 파일 | 크기(bytes) | 내용 |
|---|---|---|
| `human+activity+recognition+using+smartphones.zip` | 61,005,872 | UCI에서 받은 그대로의 zip. 안에 아래 `.names`와 `UCI HAR Dataset.zip`이 있다 |
| `UCI HAR Dataset.names` | 6,304 | 데이터 설명. `UCI HAR Dataset\README.txt`와 내용이 같다(`cmp`로 확인) |
| `UCI HAR Dataset.zip` | 60,999,314 | 원본 데이터 zip(바깥 zip에서 꺼냄) |
| `UCI HAR Dataset\` | 282,554,634 (파일 28개) | 위 zip을 푼 폴더. 아래 표 |
| `uci_har_dataset_240.json` | 63,904 | UCI 데이터셋 페이지 정보(초록, 목적, 변수 설명, 전처리, 소개 논문). `https://archive.ics.uci.edu/api/dataset?id=240`에서 받음 |
| `es2013-84.pdf` | 149,128 | 소개 논문(ESANN 2013). 실험 방법과 데이터 구성 설명. 위 출처 표의 ESANN 주소에서 받음 |

- zip 안에 있던 맥 메타데이터(`__MACOSX\`, `.DS_Store`)는 데이터가 아니어서 풀고 난 뒤 지웠다(2026-11-20 사용자 결정). 다시 풀 때는 `unzip -x "__MACOSX/*"`로 빼고, `.DS_Store`는 지운다.

### `UCI HAR Dataset\` 안

| 파일 | 크기(bytes) | 내용 |
|---|---|---|
| `README.txt` | 6,304 | 데이터 설명(실험 방법, 파일 구성, 라이선스 문구) |
| `features_info.txt` | 2,809 | 변수 561개를 만든 방법(센서 신호, 필터, 집계 함수 목록) |
| `features.txt` | 15,785 | 변수 번호와 이름 561줄. 교재 `features.csv`와 대조할 때 쓴다 |
| `activity_labels.txt` | 80 | 행동 번호 1–6과 이름 |
| `train\X_train.txt` | 66,006,256 | 학습 데이터 7,352행 × 561열 |
| `train\y_train.txt`, `subject_train.txt` | 14,704 / 20,152 | 학습 데이터의 행동 번호, 참가자 번호(7,352줄) |
| `test\X_test.txt` | 26,458,166 | 시험 데이터 2,947행 × 561열 |
| `test\y_test.txt`, `subject_test.txt` | 5,894 / 7,934 | 시험 데이터의 행동 번호, 참가자 번호(2,947줄) |
| `train\Inertial Signals\` | 15,071,600 × 9개 | 원 센서 신호(가속도·몸 가속도·자이로 × X·Y·Z, 128칸 창) |
| `test\Inertial Signals\` | 6,041,350 × 9개 | 같음(시험) |

- 원본 전체는 7,352 + 2,947 = 10,299행이다. 교재 `data01_train.csv`는 5,881행이다.

## 2026-12-15 OMEN 16 기준 추가 파일

| 파일 | 크기(bytes) | 내용 |
|---|---|---|
| `es2013-84_ko.md` | 21,629 | 소개 논문 한국어 번역(2026-12-12 세션 `6dbd85d2`이 씀, 역주 5개). 사용자 지시로 이 폴더에 둠(위 "가공 파일은 여기에 두지 않는다"와 다름) |
| `es2013-84_ko.pdf` | 266,931 | 위 md를 `p2\tools\md_to_pdf.py`(기본 모양)로 만든 PDF |
| `archive.zip` | 5,975,124,029 | 2026-12-04 08:09에 생김. handoff와 세션 기록에 출처가 없고 내용은 확인하지 않았다. Kaggle에서 받으면 이 이름이 되지만, `## 남은 일`에 적힌 "93 Human Gait Database" 크기(2,993,911,531)와 다르다 |

- 번역본 두 개는 분석에 쓰지 않는 읽기용이다. 다른 PC에서 보려면 OMEN에서 복사한다.

## 다른 PC에서 구하는 법

1. 위 페이지의 zip 주소 `https://archive.ics.uci.edu/static/public/240/human+activity+recognition+using+smartphones.zip`(58.2 MB)를 이 폴더에 받는다.
2. 바깥 zip을 풀고, 안의 `UCI HAR Dataset.zip`을 이 폴더에 다시 푼다.
3. 페이지 정보는 `https://archive.ics.uci.edu/api/dataset?id=240`을 `uci_har_dataset_240.json`으로, 소개 논문은 출처 표의 PDF 주소를 `es2013-84.pdf`로 저장한다.
4. 크기와 줄 수(`X_train.txt` 7,352줄, `X_test.txt` 2,947줄, `features.txt` 561줄)가 위와 같은지 확인한다.
