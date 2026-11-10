"""군집 16 안 A·안 B 경로를 그림에서 좌표로 옮긴다.
1. 그림의 파란 정류장 점 ↔ 2022-04-01 실제 정류장으로 축척·이동을 맞춘다(회전 0).
2. 손으로 읽은 꺾이는 점을 노선 색 픽셀에 붙이고, 점 사이를 노선 색 픽셀을 따라 잇는다.
3. 길이와 정류장 누적 거리를 보고서 값과 대조하고, 경로 점이 노선 색 위에 있는 비율을 낸다.
입력 : _work/cluster4_16/c16A_hi.png, c16B_hi.png (prep_figs.py로 만든다)
결과 : _work/cluster4_16/route16.pkl (안별 경로 좌표 EPSG:5179, 정류장 좌표), 확인 그림 check16_안A.png, check16_안B.png
"""
import heapq
import pickle
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402

WK = geo.WORK
st = pd.read_csv(geo.STOPS_CSV, encoding="cp949", dtype={"STDR_DE": str, "STTN_NO": str}, index_col=False)
st = st[st["STDR_DE"] == "20220401"]
g = gpd.GeoSeries(gpd.points_from_xy(st["CRDNT_X"], st["CRDNT_Y"]), crs=4326).to_crs(5179)
S = np.c_[g.x, g.y]
ts = cKDTree(S)
_, H = geo.homes(16)
tb = cKDTree(H)


def apply(s, t, q):
    q = np.asarray(q, float)
    return s * np.c_[q[:, 0], -q[:, 1]] + t


def georef(img, s0, legend_x):
    dots, _ = geo.blobs(img, (143, 52, 17))
    blue, _ = geo.blobs(img, (41, 120, 214))
    blue = blue[blue[:, 0] > legend_x]
    t = H.mean(0) - s0 * np.c_[dots[:, 0], -dots[:, 1]].mean(0)
    s = s0
    for _ in range(100):
        d, j = ts.query(apply(s, t, blue))
        keep = d <= max(np.percentile(d, 70), 5)
        A, B = np.c_[blue[keep, 0], -blue[keep, 1]], S[j[keep]]
        ma, mb = A.mean(0), B.mean(0)
        s = ((A - ma) * (B - mb)).sum() / ((A - ma) ** 2).sum()
        t = mb - s * ma
    ds = ts.query(apply(s, t, blue))[0]
    db = tb.query(apply(s, t, dots))[0]
    print(f"  축척 {s:.4f} m/px, 정류장 {len(blue)}곳 오차 중앙값 {np.median(ds):.1f} m(최대 {ds.max():.1f}), 건물 점 {len(dots)}개 오차 중앙값 {np.median(db):.1f} m, 90% {np.percentile(db, 90):.1f} m")
    return s, t


def trace(mask, pts, snap=8):
    """꺾이는 점을 마스크에 붙이고, 점 사이를 마스크 픽셀 위 최단 경로(마스크 밖은 비용 20배)로 잇는다."""
    h, w = mask.shape
    yy, xx = np.nonzero(mask)
    mt = cKDTree(np.c_[xx, yy])
    snapped = []
    for p in pts:
        d, j = mt.query(p)
        snapped.append((int(xx[j]), int(yy[j])) if d <= snap else (int(p[0]), int(p[1])))
    cost = np.where(mask, 1.0, 20.0)
    out = [snapped[0]]
    for a, b in zip(snapped[:-1], snapped[1:]):
        # 두 점을 둘러싼 상자 안에서만 다익스트라
        pad = 40
        x0, x1 = max(min(a[0], b[0]) - pad, 0), min(max(a[0], b[0]) + pad, w - 1)
        y0, y1 = max(min(a[1], b[1]) - pad, 0), min(max(a[1], b[1]) + pad, h - 1)
        sub = cost[y0:y1 + 1, x0:x1 + 1]
        start, goal = (a[1] - y0, a[0] - x0), (b[1] - y0, b[0] - x0)
        dist = np.full(sub.shape, np.inf)
        prev = {}
        dist[start] = 0
        pq = [(0.0, start)]
        while pq:
            dd, u = heapq.heappop(pq)
            if u == goal:
                break
            if dd > dist[u]:
                continue
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == dx == 0:
                        continue
                    v = (u[0] + dy, u[1] + dx)
                    if 0 <= v[0] < sub.shape[0] and 0 <= v[1] < sub.shape[1]:
                        nd = dd + sub[v] * (1.4142 if dy and dx else 1.0)
                        if nd < dist[v]:
                            dist[v] = nd
                            prev[v] = u
                            heapq.heappush(pq, (nd, v))
        path, u = [], goal
        while u != start:
            path.append((u[1] + x0, u[0] + y0))
            u = prev[u]
        out.extend(path[::-1])
    return np.array(out, float), snapped


def smooth_len(xy, step=6):
    """픽셀 계단을 줄이려고 step 간격으로 솎은 뒤 길이를 잰다."""
    idx = np.r_[np.arange(0, len(xy) - 1, step), len(xy) - 1]
    p = xy[idx]
    return p, np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


PLANS = {
    "안A": dict(img=WK / "c16A_hi.png", rgb=(187, 89, 49), s0=200 / 382, legend_x=200, report=1626, stop_at={1: 0, 2: 562, 3: 784, 4: 1004},
               pts=[("1", (1608, 1320)), (None, (1448, 1505)), (None, (960, 1112)), (None, (858, 1243)), (None, (805, 1108)), ("2", (848, 1078)),
                    (None, (870, 935)), (None, (912, 885)), (None, (808, 752)), ("3", (853, 720)), (None, (952, 845)), (None, (1062, 730)),
                    (None, (1128, 792)), ("4", (1185, 733)), (None, (1338, 530)), (None, (1430, 592)), (None, (1370, 712)), (None, (1435, 752)),
                    (None, (1345, 905)), (None, (1690, 1220)), ("1", (1608, 1320))]),
    "안B": dict(img=WK / "c16B_hi.png", rgb=(12, 53, 107), s0=250 / 424, legend_x=560, report=5489, stop_at={1: 0, 2: 1591, 3: 2476, 4: 4425, 5: 4646, 6: 4866},
               pts=[("1", (3060, 1354)), (None, (2840, 1620)), (None, (2670, 1820)), (None, (2390, 2150)), (None, (2230, 2330)), (None, (2060, 2394)),
                    (None, (1870, 2444)), (None, (1690, 2280)), (None, (1610, 2210)), ("2", (1110, 1840)), (None, (950, 1710)), (None, (1190, 1450)),
                    (None, (1264, 1376)), (None, (1130, 1220)), (None, (1060, 1140)), (None, (890, 1050)), ("3", (690, 1250)), (None, (790, 1420)),
                    (None, (700, 1536)), (None, (950, 1710)), ("2", (1110, 1840)), (None, (1610, 2210)), (None, (1680, 2140)), (None, (1750, 2170)),
                    (None, (1830, 2260)), (None, (2080, 2060)), (None, (2360, 1750)), (None, (2544, 1500)), (None, (2490, 1380)), (None, (2500, 1300)),
                    ("4", (2486, 1174)), (None, (2520, 1080)), (None, (2456, 930)), ("5", (2490, 900)), (None, (2570, 990)), (None, (2650, 910)),
                    (None, (2700, 956)), ("6", (2744, 912)), (None, (2860, 760)), (None, (2930, 800)), (None, (2934, 920)), (None, (2870, 1040)),
                    (None, (3120, 1280)), ("1", (3060, 1354))]),
}

result = {}
for name, P in PLANS.items():
    print(f"\n=== 군집 16 {name} ===")
    s, t = georef(P["img"], P["s0"], P["legend_x"])
    a = np.asarray(Image.open(P["img"]).convert("RGB")).astype(int)
    mask = np.abs(a - np.array(P["rgb"])).max(axis=2) <= 25
    mask = ndimage.binary_closing(mask, iterations=2)
    pix, snapped = trace(mask, [p for _, p in P["pts"]])
    on = mask[pix[:, 1].astype(int), pix[:, 0].astype(int)].mean()
    p, cum = smooth_len(pix)
    W = apply(s, t, p)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(W, axis=0).T))]
    print(f"  경로 픽셀 중 노선 색 위 {on * 100:.1f}%, 길이 {L[-1]:,.0f} m (보고서 {P['report']:,} m, 차이 {(L[-1] / P['report'] - 1) * 100:+.1f}%)")
    # 정류장 누적 거리 : 꺾이는 점 목록에서 처음 나오는 정류장 번호의 위치
    sp = {}
    for (lab, _), q in zip(P["pts"], snapped):
        if lab and int(lab) not in sp:
            i = int(np.argmin(np.hypot(*(p - np.array(q)).T)))
            sp[int(lab)] = (L[i], W[i])
    for k, v in P["stop_at"].items():
        if k in sp:
            print(f"  정류장 {k} : 증산역에서 {sp[k][0]:,.0f} m (보고서 {v:,} m)")
    result[name] = dict(xy=W, L_trace=float(L[-1]), L_report=P["report"], stops={k: v[1] for k, v in sp.items()}, scale=s, t=t)
    # 확인 그림 : 그림 위에 복원 경로를 겹친다(작업 폴더에만)
    im = Image.open(P["img"]).convert("RGB")
    dr = ImageDraw.Draw(im)
    dr.line([tuple(q) for q in p], fill=(0, 200, 255), width=3)
    for q in snapped:
        dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=(255, 0, 255), width=3)
    im.resize((im.width // 2, im.height // 2)).save(WK / f"check16_{name}.png")

with open(WK / "route16.pkl", "wb") as h:
    pickle.dump(result, h)
print("\n저장 : route16.pkl, 확인 그림 check16_안A.png, check16_안B.png")
