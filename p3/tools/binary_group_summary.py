"""판단 변수 7개와 6가지 행동의 묶음 순위를 같은 규칙으로 정리해 표로 출력한다.

순위 규칙 : 시드 100개 모두 상위 5 = 확정(평균 순위 순), 50번 이상 = 단독 순위(횟수 순), 1–49번 = 공동 마지막 순위
사용 : <p2 파이썬> p3\\tools\\binary_group_summary.py   (binary_group_seed100.py 다음)
입력 : p3\\tools\\_work\\group_seed\\step1.pkl, binary.pkl
출력 : 화면 표, p3\\tools\\_work\\group_seed\\binary_summary.pkl (git 무시)
(2026-11-19 OMEN 세션 c1028ec5에서 scratchpad p3_binary_summary.py로 만들어 옮김)
"""
import pickle
from pathlib import Path
import pandas as pd

D = Path(__file__).resolve().parent / "_work" / "group_seed"
R = pickle.load(open(D / "step1.pkl", "rb")); B = pickle.load(open(D / "binary.pkl", "rb"))
group, imp0 = R["group"], R["imp0"]
B["all(6가지)"] = dict(GI=R["GI"], GR=R["GR"], acc=R["acc"], rec=None, nodes=None)
pd.set_option("display.width", 250)


def ranking(GR):
    cnt = (GR <= 5).sum(); cnt = cnt[cnt > 0]
    fixed = sorted([g for g in cnt.index if cnt[g] == 100], key=lambda g: GR[g].mean())
    rest = sorted([g for g in cnt.index if cnt[g] < 100], key=lambda g: (-cnt[g], GR[g].mean()))
    solo = [g for g in rest if cnt[g] >= 50]; co = [g for g in rest if cnt[g] < 50]
    rank = {g: str(i + 1) for i, g in enumerate(fixed + solo)}
    rank.update({g: f"공동 {len(fixed) + len(solo) + 1}" for g in co})
    return fixed, solo, co, cnt, rank


seen, res = set(), {}
for name, r in B.items():
    GI, GR = r["GI"], r["GR"]
    fixed, solo, co, cnt, rank = ranking(GR)
    sel = fixed + solo + co; seen.update(sel)
    t = pd.DataFrame({"순위": [rank[g] for g in sel], "변수 수": [int((group == g).sum()) for g in sel],
                      "평균 중요도": GI[sel].mean().values, "표준편차": GI[sel].std().values,
                      "평균 순위": GR[sel].mean().values, "최고": GR[sel].min().values.astype(int),
                      "최저": GR[sel].max().values.astype(int), "상위5 횟수": [int(cnt[g]) for g in sel],
                      "1위 횟수": [int((GR[g] == 1).sum()) for g in sel]}, index=sel)
    res[name] = dict(table=t, fixed=fixed, solo=solo, co=co, rank=rank)
    head = f"\n===== {name} : 정확도 평균 {r['acc'].mean():.4f} ({r['acc'].min():.4f}–{r['acc'].max():.4f})"
    if r["rec"] is not None:
        head += f", 1의 재현율 평균 {r['rec'].mean():.4f}, 나무당 노드 평균 {r['nodes'].mean():.1f}"
    print(head); print(t.round(4).to_string())

print("\n===== 등장한 묶음 구성원(시드 2022 6가지 행동 중요도 순) =====")
for g in sorted(seen):
    mem = imp0[group == g].sort_values(ascending=False)
    print(f"[{g}] {len(mem)}개 :", ", ".join(mem.index))
(D / "binary_summary.pkl").write_bytes(pickle.dumps(res))
