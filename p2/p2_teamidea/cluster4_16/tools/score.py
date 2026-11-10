"""5개 지표 가중합 : (가) 후보끼리 min-max, (나) 정규화 없음. 비용은 운영 부담(작을수록 좋음)."""
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 30)
E = pickle.load(open(Path(__file__).resolve().parents[3] / "tools" / "_work" / "cluster4_16" / "eval.pkl", "rb"))
W = {"평균정류장거리": .28, "취약건물수": .23, "비용": .23, "고령인구": .13, "왕복고도차": .13}
LOW_BETTER = {"비용"}


def row(no, cost):
    b = E["base_ind"][no]
    return dict(평균정류장거리=b["평균정류장거리"], 취약건물수=b["취약건물수"], 비용=cost, 고령인구=b["고령인구"], 왕복고도차=b["왕복고도차"])


SETS = {
    "군집 4 = 관악08 경유안 전체의 운영 부담": {"4 관악08 경유": row(4, E["costs"]["4경유"]["운영부담"]), "16 안A": row(16, E["costs"]["16안A"]["운영부담"]), "16 안B": row(16, E["costs"]["16안B"]["운영부담"])},
    "군집 4 = 정류장 C015 증분 운영 부담": {"4 C015 증분": row(4, E["inc"]["운영부담"]), "16 안A": row(16, E["costs"]["16안A"]["운영부담"]), "16 안B": row(16, E["costs"]["16안B"]["운영부담"])},
}
for name, s in SETS.items():
    raw = pd.DataFrame(s).T
    print(f"\n==================== {name} ====================")
    print("원값 :\n", raw.round(3).to_string())
    mm = raw.copy()
    for c in raw:
        lo, hi = raw[c].min(), raw[c].max()
        mm[c] = 0.0 if hi == lo else ((hi - raw[c]) if c in LOW_BETTER else (raw[c] - lo)) / (hi - lo)
    contrib = mm * pd.Series(W) * 100
    contrib["점수"] = contrib.sum(axis=1)
    print("\n(가) 후보끼리 min-max 뒤 가중 점수(100점 만점, 항목별 기여) :\n", contrib.round(1).to_string())
    r2 = raw.copy()
    r2["비용"] = 1 - r2["비용"]          # 정규화 없이 더할 때도 방향은 맞춘다(1 − 운영 부담)
    c2 = r2 * pd.Series(W)
    c2["점수"] = c2.sum(axis=1)
    share = c2.drop(columns="점수").div(c2["점수"], axis=0) * 100
    print("\n(나) 정규화 없이 가중합(비용은 1 − 운영 부담) :\n", c2.round(2).to_string())
    print("    점수 안 몫(%) :\n", share.round(1).to_string())
