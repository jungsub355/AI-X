"""판단 변수 7개(is_dynamic 등)마다 같은 묶음(group_seed100.py의 245개)으로 묶음 중요도를 시드 100개로 잰다.

사용 : <p3 파이썬> p3\\tools\\binary_group_seed100.py   (group_seed100.py 다음, 약 4분)
입력 : p3\\scheme\\data01_train.csv, p3\\tools\\_work\\group_seed\\step1.pkl
출력 : p3\\tools\\_work\\group_seed\\binary.pkl (git 무시)
판단 변수 정의는 학생용 노트북 세부 요구사항과 교재 PDF 21–24쪽을 따른다.
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_binary_group_seed.py로 만들어 옮김)
"""
import time, pickle
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, recall_score

HERE = Path(__file__).resolve().parent
D = HERE / "_work" / "group_seed"
group = pickle.load(open(D / "step1.pkl", "rb"))["group"]
data = pd.read_csv(HERE.parent / "scheme" / "data01_train.csv")
x = data.drop(columns=["Activity", "subject"])
assert list(x.columns) == list(group.index)
act = data["Activity"]
TARGETS = {
    "is_dynamic": act.isin(["WALKING", "WALKING_UPSTAIRS", "WALKING_DOWNSTAIRS"]),
    "is_standing": act == "STANDING", "is_sitting": act == "SITTING", "is_laying": act == "LAYING",
    "is_walking": act == "WALKING", "is_walking_up": act == "WALKING_UPSTAIRS", "is_walking_down": act == "WALKING_DOWNSTAIRS",
}
out, t0 = {}, time.time()
for name, yb in TARGETS.items():
    yb = yb.astype(int)
    GI, acc, rec, nodes = [], [], [], []
    for s in range(100):
        xt, xv, yt, yv = train_test_split(x, yb, test_size=.3, random_state=s)
        m = RandomForestClassifier(random_state=s, n_jobs=-1).fit(xt, yt)
        p = m.predict(xv)
        GI.append(pd.Series(m.feature_importances_, index=x.columns).groupby(group).sum())
        acc.append(accuracy_score(yv, p)); rec.append(recall_score(yv, p))
        nodes.append(np.mean([e.tree_.node_count for e in m.estimators_]))
    GI = pd.DataFrame(GI)
    out[name] = dict(GI=GI, GR=GI.rank(axis=1, ascending=False, method="min"),
                     acc=pd.Series(acc), rec=pd.Series(rec), nodes=pd.Series(nodes))
    print(f"{name} 끝 ({time.time() - t0:.0f}s)", flush=True)
(D / "binary.pkl").write_bytes(pickle.dumps(out))
print("저장 :", D / "binary.pkl")
