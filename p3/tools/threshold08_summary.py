"""묶는 기준 |r| 0.8(complete, 197묶음)로 다시 묶어 정답 8개의 묶음 순위표를 만들고 0.9 기준과 비교한다.

사용 : <p2 파이썬> p3\\tools\\threshold08_summary.py   (var_imp_seed100.py 다음, 수 초)
입력 : p3\\tools\\_work\\group_seed\\step1.pkl, var_imp_seed100.pkl
출력 : 화면(순위표, 구성원), p3\\tools\\_work\\group_seed\\g08_summary.pkl (git 무시)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_g08_summary.py로 만들어 옮김)
"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
from scipy.cluster.hierarchy import fcluster

HERE = Path(__file__).resolve().parent
W = HERE / "_work" / "group_seed"
R = pickle.load(open(W / "step1.pkl", "rb")); V = pickle.load(open(W / "var_imp_seed100.pkl", "rb"))
IMP, ACC, REC = V["IMP"], V["ACC"], V["REC"]
corr, Z, g9, imp0 = R["corr"], R["Z"], R["group"], R["imp0"]
g8 = pd.Series(fcluster(Z, t=0.2, criterion="distance"), index=corr.index)
A = corr.abs()
s8 = g8.value_counts()
print(f"0.8 묶음 {g8.nunique()}개, 변수 1개짜리 {int((s8 == 1).sum())}개, 가장 큰 묶음 {s8.max()}개")
pd.set_option("display.width", 250)

def ranking(GR):
    cnt = (GR <= 5).sum(); cnt = cnt[cnt > 0]
    fixed = sorted([g for g in cnt.index if cnt[g] == 100], key=lambda g: GR[g].mean())
    rest = sorted([g for g in cnt.index if cnt[g] < 100], key=lambda g: (-cnt[g], GR[g].mean()))
    solo = [g for g in rest if cnt[g] >= 50]; co = [g for g in rest if cnt[g] < 50]
    rank = {g: str(i + 1) for i, g in enumerate(fixed + solo)}; rank.update({g: f"공동 {len(fixed) + len(solo) + 1}" for g in co})
    return fixed, solo, co, cnt, rank

def head(g, grp):
    mem = imp0[grp == g].sort_values(ascending=False)
    return f"{mem.index[0]} 외 {len(mem) - 1}개" if len(mem) > 1 else mem.index[0]

res, seen = {}, []
for t in IMP:
    out = {}
    for th, grp in [("0.8", g8), ("0.9", g9)]:
        GI = IMP[t].T.groupby(grp).sum().T; GR = GI.rank(axis=1, ascending=False, method="min")
        fixed, solo, co, cnt, rank = ranking(GR)
        sel = fixed + solo + co
        tab = pd.DataFrame({"순위": [rank[g] for g in sel], "변수 수": [int((grp == g).sum()) for g in sel],
                            "평균 중요도": GI[sel].mean().round(4).values, "표준편차": GI[sel].std().round(4).values,
                            "평균 순위": GR[sel].mean().round(2).values, "범위": [f"{int(GR[g].min())}–{int(GR[g].max())}" for g in sel],
                            "상위5": [int(cnt[g]) for g in sel], "1위": [int((GR[g] == 1).sum()) for g in sel],
                            "대표": [head(g, grp) for g in sel],
                            "묶음안 최소|r|": [round(A.loc[grp == g, grp == g].values.min(), 3) for g in sel]}, index=sel)
        out[th] = dict(GI=GI, GR=GR, fixed=fixed, solo=solo, co=co, rank=rank, tab=tab)
        if th == "0.8":
            for g in fixed + solo:
                if g not in seen: seen.append(g)
    res[t] = out
    rec = f", 재현율 {REC[t].mean():.4f}" if len(REC[t]) else ""
    print(f"\n===== {t} (정확도 {ACC[t].mean():.4f}{rec}) : 0.8 기준")
    print(out["0.8"]["tab"].to_string())
    t9 = out["0.9"]["tab"]
    print("  (참고 0.9 기준 :", ", ".join(f"{r} {d}" for r, d in zip(t9["순위"], t9["대표"]) if not r.startswith("공동")), ")")

print("\n===== 0.8 기준에서 확정·단독 순위를 받은 묶음 구성원 =====")
for g in seen:
    mem = imp0[g8 == g].sort_values(ascending=False)
    sub9 = sorted(set(g9[mem.index]))
    print(f"[{g}] {len(mem)}개 (0.9 묶음 {len(sub9)}개가 합쳐짐 : {sub9[:12]}{'…' if len(sub9) > 12 else ''}) : " + ", ".join(mem.index))
(W / "g08_summary.pkl").write_bytes(pickle.dumps(dict(g8=g8, res=res, seen=seen)))
