"""군집 4·16 도구의 공통 경로와 함수 : 팀 건물 목록 읽기, 그림에서 색 점 찾기, 그림 좌표 → EPSG:5179 맞춤."""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
P2 = HERE.parents[2]
SCHEME = HERE.parents[1] / "scheme_team"                       # 팀 자료(git 무시)
STOPS_CSV = next((SCHEME / "데이터(공유용)").glob("2022년각월1일기준_서울시버스정류소위치정보*.csv"))
TOOLS27 = HERE.parents[1] / "cluster27_28" / "tools"           # 군집 27·28 도구(도로망·DEM 함수)
CTX27 = P2 / "tools" / "_work" / "cluster2728_score_cache" / "ctx27.pkl"
WORK = P2 / "tools" / "_work" / "cluster4_16"                  # 입력 그림과 결과 pkl
WORK.mkdir(parents=True, exist_ok=True)


def homes(no):
    t = pd.read_csv(SCHEME / f"군집 {no} 취약건물.csv", encoding="utf-8-sig", dtype={"최근접정류장ARS": str})
    p = gpd.GeoSeries(gpd.points_from_xy(t["경도"], t["위도"]), crs=4326).to_crs(5179)
    return t, np.c_[p.x, p.y]


def blobs(path, rgb, tol=12, min_px=8):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    m = (np.abs(a - np.array(rgb)).max(axis=2) <= tol)
    lab, n = ndimage.label(m)
    cs = ndimage.center_of_mass(m, lab, range(1, n + 1))
    size = ndimage.sum(m, lab, range(1, n + 1))
    return np.array([(c[1], c[0]) for c, s in zip(cs, size) if s >= min_px]), np.array([s for s in size if s >= min_px])


def fit(px, world, s0, iters=60):
    """px(그림, y 아래로) → world. 닮음 변환 world = s R [x, -y] + t."""
    P = np.c_[px[:, 0], -px[:, 1]]
    s, th = s0, 0.0
    t = world.mean(0) - s * P.mean(0)
    tree = cKDTree(world)
    for _ in range(iters):
        R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        W = s * P @ R.T + t
        d, j = tree.query(W)
        keep = d <= max(np.percentile(d, 80), 3)
        A, B = P[keep], world[j[keep]]
        ma, mb = A.mean(0), B.mean(0)
        H = (A - ma).T @ (B - mb)
        U, S, Vt = np.linalg.svd(H)
        Rn = Vt.T @ U.T
        if np.linalg.det(Rn) < 0:
            Vt[1] *= -1
            Rn = Vt.T @ U.T
        s = S.sum() / ((A - ma) ** 2).sum()
        th = np.arctan2(Rn[1, 0], Rn[0, 0])
        t = mb - s * Rn @ ma
    R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    W = s * P @ R.T + t
    d = tree.query(W)[0]
    f = lambda q: s * np.c_[np.asarray(q, float)[:, 0], -np.asarray(q, float)[:, 1]] @ R.T + t
    return f, dict(scale=s, rot_deg=np.degrees(th), med=float(np.median(d)), p90=float(np.percentile(d, 90)), n=len(px))
