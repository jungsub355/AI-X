"""교재 데이터(data01_train.csv) 행에 UCI 원본 학습 데이터의 행 번호와 시간 순서를 붙인다.

- 원본(p3/rawfiles/UCI HAR Dataset)은 읽기만 한다.
- 1) 교재 행을 원본 X_train.txt 행과 값으로 1:1 대응시킨다.
- 2) 원본 이웃 행이 실제로 이어진 시간인지 원 신호(Inertial Signals)로 확인한다.
     2.56초 창이 50% 겹치므로, 이어진 두 창이면 앞 창의 뒤 64칸 = 뒤 창의 앞 64칸이다.
- 3) 이어진 행끼리 묶어 '연속 구간(run)'을 만들고, 구간 안 위치와 시각(초)을 붙인다.
출력 : p3/tools/_work/order/order.pkl (교재 5,881행 순서 그대로의 DataFrame)
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

P3 = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
RAW = P3 / "rawfiles" / "UCI HAR Dataset" / "train"
OUT = P3 / "tools" / "_work" / "order"
STEP_S = 1.28  # 창 간격(2.56초의 절반)

t0 = time.time()
tut = pd.read_csv(P3 / "scheme" / "data01_train.csv")
X_tut = tut.iloc[:, :561].to_numpy()
X_raw = np.loadtxt(RAW / "X_train.txt")
subj_raw = np.loadtxt(RAW / "subject_train.txt", dtype=int)
y_raw = np.loadtxt(RAW / "y_train.txt", dtype=int)
print(f"교재 {X_tut.shape}, 원본 {X_raw.shape}, 읽기 {time.time()-t0:.0f}s")

# 1) 값으로 대응 : 앞 8개 변수를 반올림한 값을 열쇠로 찾고, 561개 전체 차이로 확인
def key(a):
    return [tuple(r) for r in np.round(a[:, :8], 6)]

raw_index = {}
for i, k in enumerate(key(X_raw)):
    raw_index.setdefault(k, []).append(i)
orig = np.full(len(X_tut), -1)
n_multi = 0
for j, k in enumerate(key(X_tut)):
    cand = raw_index.get(k, [])
    if len(cand) > 1:
        n_multi += 1
        cand = [min(cand, key=lambda i: np.abs(X_raw[i] - X_tut[j]).max())]
    if cand:
        orig[j] = cand[0]
matched = orig >= 0
maxdiff = np.abs(X_raw[orig[matched]] - X_tut[matched]).max()
print(f"대응된 행 {matched.sum()} / {len(X_tut)}, 열쇠 중복 {n_multi}, 중복 대응 {len(orig[matched]) - len(set(orig[matched]))}, 최대 값 차이 {maxdiff:.2e}")

act_names = {1: "WALKING", 2: "WALKING_UPSTAIRS", 3: "WALKING_DOWNSTAIRS", 4: "SITTING", 5: "STANDING", 6: "LAYING"}
ok_subj = (subj_raw[orig[matched]] == tut["subject"].to_numpy()[matched]).mean()
ok_act = (pd.Series(y_raw[orig[matched]]).map(act_names).to_numpy() == tut["Activity"].to_numpy()[matched]).mean()
print(f"사람 번호 일치 {ok_subj:.4f}, 행동 일치 {ok_act:.4f}")

# 2) 원본 이웃 행이 이어진 시간인지 : body_acc_x 원 신호의 50% 겹침
sig = np.loadtxt(RAW / "Inertial Signals" / "body_acc_x_train.txt")
cont = np.zeros(len(X_raw), dtype=bool)  # cont[i] : 원본 i-1행과 i행이 이어짐
cont[1:] = np.all(np.isclose(sig[:-1, 64:], sig[1:, :64], atol=1e-7), axis=1) & (subj_raw[:-1] == subj_raw[1:])
run_raw = np.cumsum(~cont) - 1  # 원본 연속 구간 번호
pos_raw = np.zeros(len(X_raw), dtype=int)
for i in range(1, len(X_raw)):
    pos_raw[i] = pos_raw[i - 1] + 1 if cont[i] else 0
runs = pd.DataFrame({"run": run_raw, "subject": subj_raw, "act": y_raw}).groupby("run").agg(
    subject=("subject", "first"), n=("act", "size"), n_act=("act", "nunique"))
print(f"원본 연속 구간 {len(runs)}개, 구간 길이 중앙값 {runs.n.median():.0f}행 (최소 {runs.n.min()}, 최대 {runs.n.max()}), 구간 안에서 행동이 바뀌는 구간 {(runs.n_act > 1).sum()}개")
same_act_next = (y_raw[1:] == y_raw[:-1])
print(f"이어진 이웃 쌍 {cont.sum()}개 중 행동이 같은 쌍 {(same_act_next & cont[1:]).sum()}개")
# 원본 행이 사람별로 모여 있는지
print(f"원본에서 사람 번호가 바뀌는 횟수 {(subj_raw[1:] != subj_raw[:-1]).sum()} (사람 21명이면 최소 20)")

# 원본 행동 덩어리(block) : 원본 순서에서 사람이나 행동이 바뀌기 전까지. 덩어리 안에는 연속 구간이 2–3개 있고,
# 구간 사이 끊긴 시간의 길이는 원본에 없다. block_t_s는 끊긴 시간을 0으로 본 어림 시각이다.
new_block = np.r_[True, (y_raw[1:] != y_raw[:-1]) | (subj_raw[1:] != subj_raw[:-1])]
block_raw = np.cumsum(new_block) - 1
block_start = np.maximum.accumulate(np.where(new_block, np.arange(len(X_raw)), 0))
block_pos_raw = np.arange(len(X_raw)) - block_start
blk = pd.DataFrame({"block": block_raw, "subject": subj_raw, "act": y_raw})
blk["order_in_subject"] = blk.groupby("subject")["block"].rank(method="dense").astype(int)
print(f"원본 행동 덩어리 {block_raw.max()+1}개 (사람당 평균 {(block_raw.max()+1)/21:.1f}개)")

# 3) 교재 행에 붙이기
order = pd.DataFrame({
    "tut_row": np.arange(len(X_tut)),
    "orig_row": orig,
    "subject": tut["subject"].to_numpy(),
    "Activity": tut["Activity"].to_numpy(),
})
order["run"] = np.where(matched, run_raw[orig.clip(0)], -1)
order["pos"] = np.where(matched, pos_raw[orig.clip(0)], -1)
order["t_s"] = order["pos"] * STEP_S
order["block"] = block_raw[orig]
order["block_no"] = blk["order_in_subject"].to_numpy()[orig]  # 사람 안에서 몇 번째 덩어리인지(1부터)
order["block_pos"] = block_pos_raw[orig]
order["block_t_s"] = order["block_pos"] * STEP_S
# 교재에서 빠진 원본 행(20%) 때문에 생기는 틈 : 같은 구간에서 앞 교재 행과의 위치 차이
order = order.sort_values(["run", "pos"])
order["gap_prev"] = order.groupby("run")["pos"].diff()
order = order.sort_values("tut_row").reset_index(drop=True)
print(f"교재 행이 들어간 연속 구간 {order.run.nunique()}개, 구간 안 이웃 교재 행의 위치 차이 분포 :")
print(order.gap_prev.value_counts().sort_index().head(8).to_string())

# 사람·행동별 연속 구간 수와 길이(교재 기준 초)
per = order.groupby(["subject", "Activity", "run"]).agg(n=("pos", "size"), span_s=("t_s", lambda s: s.max() - s.min() + 2.56))
print("\n사람·행동별 연속 구간 수 (사람 21명 평균) :")
print(per.groupby(["subject", "Activity"]).size().groupby("Activity").mean().round(2).to_string())
print("\n연속 구간 길이(초), 행동별 중앙값 / 최소 / 최대 :")
print(per.groupby("Activity").span_s.agg(["median", "min", "max"]).round(1).to_string())
bl = order.groupby(["subject", "Activity", "block"]).agg(n_tut=("pos", "size"), n_run=("run", "nunique"), span_s=("block_t_s", lambda s: s.max() + 2.56))
print("\n행동 덩어리, 행동별 사람당 덩어리 수 / 덩어리 안 연속 구간 수 / 덩어리 길이(초, 끊긴 시간 0으로 어림) 중앙값 :")
print(pd.DataFrame({
    "덩어리수": bl.groupby(["subject", "Activity"]).size().groupby("Activity").mean().round(2),
    "구간수": bl.groupby("Activity").n_run.median(),
    "길이s": bl.groupby("Activity").span_s.median().round(1),
}).to_string())

OUT.mkdir(parents=True, exist_ok=True)
order.to_pickle(OUT / "order.pkl")
print(f"\n저장 : {OUT / 'order.pkl'}  ({time.time()-t0:.0f}s)")
