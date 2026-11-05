"""팀원이 보낸 군집 27·28 취약 건물 목록을 건물 파일, 내가 찾은 건물과 대조한다.

건물ID는 건물 파일의 행 번호가 아니므로(위치가 수 km 어긋남) 위치로 대조한다. 팀 좌표와 내 좌표는 변환 차이로 수 m 다르다.
파일을 만들지 않고 값만 출력한다.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
from pyproj import Transformer
from rasterio.transform import rowcol
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from shapely.geometry import box
from sklearn.cluster import DBSCAN

import extract_cluster27_28 as ex

FILES = {27: ex.SCHEME / "군집27 취약건물.csv", 28: ex.SCHEME / "군집28 취약건물.csv"}
MATCH_M = 15                  # 팀 건물과 같은 건물로 볼 최대 거리(분석자가 정한 값)


def to_xy(lon, lat):
    p = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=4326).to_crs(ex.METRIC)
    return np.c_[p.x, p.y]


def main():
    targets = ex.read_targets()
    gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
    gu_col = max((c for c in gu.columns if c != "geometry"), key=lambda c: int(gu[c].astype(str).str.contains("종로구").sum()))
    jongno = gu[gu[gu_col] == "종로구"].geometry.iloc[0]
    z, slopes, tr, dem_crs = ex.read_dem()
    stops = ex.read_stops()
    pick = stops[stops["STDR_DE"] == "20220401"]
    crs = pyogrio.read_info(ex.BLD, encoding="cp949")["crs"]
    bbox = tuple(gpd.GeoSeries([box(*jongno.buffer(1000).bounds)], crs=ex.METRIC).to_crs(crs).total_bounds)
    b = pyogrio.read_dataframe(ex.BLD, bbox=bbox, encoding="cp949", columns=["A4", "A5", "A9"]).rename(columns={"A4": "법정동", "A5": "지번", "A9": "용도"})
    xy = ex.to_metric(b.geometry.centroid, ex.CRS_CASES["datum이동있음"])
    slope = ex.sample(xy, slopes["gradient"], tr, dem_crs)
    dist = cKDTree(pick[["x", "y"]].to_numpy()).query(xy)[0]
    inside = gpd.GeoSeries(gpd.points_from_xy(xy[:, 0], xy[:, 1]), crs=ex.METRIC).within(jongno).to_numpy()
    home = b["용도"].astype(str).isin(["단독주택", "공동주택"]).to_numpy()
    sel = np.flatnonzero(inside & home & (slope >= ex.SLOPE_MIN) & (dist > ex.DIST_MIN))
    lab = DBSCAN(eps=ex.EPS, min_samples=ex.MIN_SAMPLES).fit_predict(xy[sel])
    all_idx = np.arange(len(b))     # 팀 건물이 비주거여도 드러나도록 모든 건물과 짝을 짓는다
    to_dem = Transformer.from_crs(ex.METRIC, dem_crs, always_xy=True)
    cell = lambda p: tuple(int(v) for v in rowcol(tr, *to_dem.transform(float(p[0]), float(p[1]))))
    teams = {}

    for no, path in FILES.items():
        t = pd.read_csv(path, dtype={"최근접정류장ARS": str}, encoding="utf-8-sig")
        teams[no] = t
        row = targets.loc[no]
        team_xy = to_xy(t["경도"], t["위도"])
        csv_xy = row[["x", "y"]].to_numpy(float)
        rep = np.hypot(*(team_xy - csv_xy).T)
        print(f"\n=== 군집 {no} : 행 {len(t)}개 (팀 CSV {row['취약건물수']}개), {t['군집ID'].unique().tolist()} ===")
        print(f"평균 : 정류장 {t['최근접정류장거리_m'].mean():.2f} m, 경사 {t['경사도'].mean():.2f} 도, 고도 {t['고도_m'].mean():.2f} m")
        print(f"팀 CSV 좌표 ↔ 목록 평균 {np.hypot(*(team_xy.mean(axis=0) - csv_xy)):.1f} m, ↔ 목록 안 가장 가까운 건물 {rep.min():.3f} m (건물ID {t['건물ID'].iat[rep.argmin()]})")

        # 팀 건물 한 채에 건물 한 채씩 짝을 짓고, MATCH_M보다 먼 짝은 같은 건물로 보지 않는다.
        cost = np.hypot(team_xy[:, None, 0] - xy[all_idx, 0], team_xy[:, None, 1] - xy[all_idx, 1])
        near = np.flatnonzero(cost.min(axis=0) <= 100)
        ti, hi = linear_sum_assignment(cost[:, near])
        gaps = cost[:, near][ti, hi]
        good = gaps <= MATCH_M
        at = np.full(len(t), -1)
        at[ti[good]] = all_idx[near[hi[good]]]
        print(f"위치 짝짓기 : 거리 중앙값 {np.median(gaps):.2f} m, 최대 {gaps.max():.2f} m, 짝을 못 찾은 팀 건물 {int((at < 0).sum())}개 {t['건물ID'][at < 0].tolist()}")
        found = at[at >= 0]
        print(f"팀 건물의 동·용도 : {b['법정동'].iloc[found].value_counts().to_dict()}, {b['용도'].iloc[found].value_counts().to_dict()}")

        c = pd.DataFrame({"i": sel[lab >= 0], "lab": lab[lab >= 0]})
        centers = c.assign(x=xy[c["i"], 0], y=xy[c["i"], 1]).groupby("lab")[["x", "y"]].mean()
        mine_lab = centers.index[np.argmin(np.hypot(centers["x"] - team_xy[:, 0].mean(), centers["y"] - team_xy[:, 1].mean()))]
        mine = set(c.loc[c["lab"] == mine_lab, "i"].tolist())
        team = set(found.tolist())
        print(f"내 목록 {len(mine)}개와 대조 : 양쪽 {len(mine & team)}개, 팀 목록에만 {len(team - mine)}개, 내 목록에만 {len(mine - team)}개, 내 중심 ↔ 팀 목록 평균 {np.hypot(*(xy[sorted(mine)].mean(axis=0) - team_xy.mean(axis=0))):.1f} m")
        both = [i for i, k in enumerate(at) if k in mine]
        k = at[both]
        if both:
            print(f"양쪽 건물의 값 차이 최대 : 경사 {np.abs(slope[k] - t['경사도'].to_numpy()[both]).max():.3f} 도, 고도 {np.abs(ex.sample(xy[k], z, tr, dem_crs) - t['고도_m'].to_numpy()[both]).max():.3f} m, 정류장 {np.abs(dist[k] - t['최근접정류장거리_m'].to_numpy()[both]).max():.3f} m")
        for i, kk in enumerate(at):
            if kk >= 0 and kk not in mine:
                r = t.iloc[i]
                print(f"[팀 목록에만] 건물ID {r['건물ID']} : {b['법정동'].iat[kk]} {b['지번'].iat[kk]} / {b['용도'].iat[kk]}")
                print(f"  팀 값 : 경사 {r['경사도']:.2f}, 고도 {r['고도_m']:.2f}, 정류장 {r['최근접정류장거리_m']:.1f} m, ARS {r['최근접정류장ARS']}")
                print(f"  내 값 : 경사 {slope[kk]:.2f}, 고도 {ex.sample(xy[[kk]], z, tr, dem_crs)[0]:.2f}, 정류장 {dist[kk]:.1f} m")
                print(f"  두 좌표 차이 {np.hypot(*(xy[kk] - team_xy[i])):.2f} m, DEM 칸 : 내 좌표 {cell(xy[kk])}, 팀 좌표 {cell(team_xy[i])}, 팀 좌표로 뽑은 경사 {ex.sample(team_xy[[i]], slopes['gradient'], tr, dem_crs)[0]:.2f}")
        for kk in sorted(mine - team):
            print(f"[내 목록에만] {b['법정동'].iat[kk]} {b['지번'].iat[kk]} / 경사 {slope[kk]:.2f}, 정류장 {dist[kk]:.1f} m")



if __name__ == "__main__":
    main()
