"""정답 8개(6가지 행동 + 판단 변수 7개) × 시드 0–99의 변수별 중요도를 모두 저장한다.
묶는 기준을 바꿔도 다시 학습하지 않고 묶음 중요도를 다시 더할 수 있다. 0.9 묶음으로 더해 앞 결과와 같은지도 확인한다.

사용 : <p2 파이썬> p3\\tools\\var_imp_seed100.py   (group_seed100.py, binary_group_seed100.py 다음, 약 5분)
입력 : p3\\scheme\\data01_train.csv, p3\\tools\\_work\\group_seed\\step1.pkl, binary.pkl
출력 : p3\\tools\\_work\\group_seed\\var_imp_seed100.pkl (git 무시)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_g08_seed.py로 만들어 옮김)
"""
import time, pickle
from pathlib import Path
import numpy as np, pandas as pd
from scipy.cluster.hierarchy import fcluster
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, recall_score

HERE = Path(__file__).resolve().parent
W = HERE / "_work" / "group_seed"
R = pickle.load(open(W / "step1.pkl", "rb"))
data = pd.read_csv(HERE.parent / "scheme" / "data01_train.csv")
x = data.drop(columns=["Activity", "subject"]); act = data["Activity"]
assert list(x.columns) == list(R["group"].index)
TARGETS = {"6가지 행동": act,
           "is_dynamic": act.isin(["WALKING", "WALKING_UPSTAIRS", "WALKING_DOWNSTAIRS"]).astype(int),
           "is_standing": (act == "STANDING").astype(int), "is_sitting": (act == "SITTING").astype(int),
           "is_laying": (act == "LAYING").astype(int), "is_walking": (act == "WALKING").astype(int),
           "is_walking_up": (act == "WALKING_UPSTAIRS").astype(int), "is_walking_down": (act == "WALKING_DOWNSTAIRS").astype(int)}
IMP, ACC, REC, t0 = {}, {}, {}, time.time()
for name, yv_all in TARGETS.items():
    M, a_, r_ = np.zeros((100, x.shape[1]), dtype=np.float64), [], []
    for s in range(100):
        xt, xv, yt, yv = train_test_split(x, yv_all, test_size=.3, random_state=s)
        m = RandomForestClassifier(random_state=s, n_jobs=-1).fit(xt, yt); p = m.predict(xv)
        M[s] = m.feature_importances_; a_.append(accuracy_score(yv, p))
        if name != "6가지 행동": r_.append(recall_score(yv, p))
    IMP[name] = pd.DataFrame(M, columns=x.columns); ACC[name] = pd.Series(a_); REC[name] = pd.Series(r_)
    print(f"{name} 끝 ({time.time() - t0:.0f}s)", flush=True)
(W / "var_imp_seed100.pkl").write_bytes(pickle.dumps(dict(IMP=IMP, ACC=ACC, REC=REC)))
print("저장 :", W / "var_imp_seed100.pkl")

# 확인 : 0.9 묶음으로 다시 더하면 앞 결과와 같은가
g9 = R["group"]
print("6가지 행동 0.9 묶음 중요도 재현 :", np.allclose(IMP["6가지 행동"].T.groupby(g9).sum().T.values, R["GI"].values))
B = pickle.load(open(W / "binary.pkl", "rb"))
print("판단 변수 0.9 재현 :", all(np.allclose(IMP[k].T.groupby(g9).sum().T.values, B[k]["GI"].values) for k in B))
