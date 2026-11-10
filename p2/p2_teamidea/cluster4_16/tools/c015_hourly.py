"""관악08 21867 → 21873 구간의 시간대별 재차 추정과, 낮 시간(10–16시)만 경유할 때의 손실·이득."""
import pickle, sys, re
from pathlib import Path
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
sys.path.insert(1, str(geo.TOOLS27))
import cluster27_baseline_hubs as base
ctx = pickle.load(open(geo.CTX27, "rb"))
B = pickle.load(open(geo.WORK / "benefit.pkl", "rb"))
g08 = ctx.oa[ctx.oa["ROUTE_NM"] == "관악08"].sort_values("순번").reset_index(drop=True)
h = pd.read_csv(base.HOURLY, encoding="cp949", dtype={"노선번호": str, "버스정류장ARS번호": str})
h = h[h["노선번호"] == "관악08"]
hr = lambda c: int(re.match(r"(\d+)시", c).group(1))
bc = sorted([c for c in h.columns if c.endswith("승차총승객수")], key=hr)
ac = sorted([c for c in h.columns if c.endswith("하차총승객수")], key=hr)
on = h.groupby("버스정류장ARS번호")[bc].sum() / 30
off = h.groupby("버스정류장ARS번호")[ac].sum() / 30
off.columns = on.columns
cnt = g08["STTN_NO"].value_counts()
rows = [(on.loc[s] - off.loc[s]) / cnt[s] if s in on.index else pd.Series(0.0, index=on.columns) for s in g08["STTN_NO"]]
load = np.cumsum(np.vstack([r.to_numpy() for r in rows]), axis=0)
iA = g08.index[g08["STTN_NO"] == "21867"][0]
lab = load[iA].clip(min=0)
board_all = on.sum(axis=0).to_numpy()
tot = lab.sum()
day = [hr(c) for c in bc]
mid = np.isin(day, range(10, 16))
print("시간대별 21867→21873 재차 추정(명/일) :", {d: round(float(v)) for d, v in zip(day, lab) if v >= 1})
print(f"하루 합 {tot:,.0f}명, 10–16시 {lab[mid].sum():,.0f}명({lab[mid].sum() / tot * 100:.1f}%)")
print(f"관악08 전체 승차 중 10–16시 몫 {board_all[mid].sum() / board_all.sum() * 100:.1f}%")
save = B["walk"]["save"]
for k, d in B["demand"]["dem"].items():
    g_mid = 2 * d["C015승차"] * (board_all[mid].sum() / board_all.sum()) * save
    l_mid = lab[mid].sum() * (2 + 26 / 60)
    print(f"  {k} : 낮만 경유 → 손실 {l_mid:,.0f}인·분, 이득 {g_mid:,.0f}인·분(승차의 낮 몫을 관악08 전체와 같다고 봄) → {g_mid / l_mid:.2f}배")
pickle.dump(dict(lab=lab, day=day, mid_share_load=lab[mid].sum() / tot, mid_share_board=board_all[mid].sum() / board_all.sum()), open(geo.WORK / "hourly.pkl", "wb"))
