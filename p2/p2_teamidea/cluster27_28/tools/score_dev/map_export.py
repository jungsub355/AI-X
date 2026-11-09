"""03 노트북과 같은 계산으로 허브 종류별 상위 노선의 경로·정류장을 꺼내 _cache/map_tops.pkl에 둔다."""
import pickle

import numpy as np

import hub_split as hs
from common import CACHE

OUT = {}


def collect(d):
    no, name, t, rec, ctx, allh = d["no"], d["name"], d["t"], d["rec"], d["ctx"], d["allh"]
    v0 = float(np.median(d["Vs"]))
    s = hs.compute(t, rec, v0, d["H"], d["nowo"].time(v0, 1.507, 1.749), d["ref"], 1.507, 1.749)
    s["i"] = np.arange(len(s))
    levels = [None]
    if no == 28:
        lv = np.sort(t["포함"].round(6).unique())[::-1]
        levels += [float(lv[1]), float(lv[0])]
    s = s[s["점유"].str.len() == 0]
    tops = {}
    for cover in levels:
        p = s if cover is None else s[s["포함"].round(6) >= cover]
        for cls in ("대규모", "소규모"):
            q = p[p["종류"] == cls].sort_values("S2", ascending=False).head(2)
            tops[(cover, cls)] = [dict(row=r.to_dict(), xy=ctx.xy[rec[int(r["i"])]["path"]], plan=rec[int(r["i"])]["plan"].copy()) for _, r in q.iterrows()]
            print(name, cover, cls, [f"{r['row']['허브']} {r['row']['길이']:,.0f} m S2 {r['row']['S2']:.2f}" for r in tops[(cover, cls)]], flush=True)
    c = ctx.center
    roads = ctx.links.cx[c[0] - 7000:c[0] + 7000, c[1] - 7000:c[1] + 7000][["ROAD_NAME", "LANES", "geometry"]]
    OUT[name] = dict(no=no, tops=tops, homes=ctx.homes, hubs=allh[["x", "y", "이름", "역", "노선수"]].copy(), center=c, roads=roads)


hs.HOOK = collect
hs.main()
with open(CACHE / "map_tops.pkl", "wb") as f:
    pickle.dump(OUT, f, protocol=pickle.HIGHEST_PROTOCOL)
print("저장 완료", list(OUT))
