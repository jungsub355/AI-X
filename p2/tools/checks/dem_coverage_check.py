"""공개DEM(90m) 도엽들이 서울 전체를 덮는지, 좌표 변환이 맞는지, 2022년판과 2025년판이 얼마나 다른지 확인한다.

1) 도엽마다 크기·좌표 범위·빈 값(NonInitializedValue)
2) 이름난 지점의 높이(남산·관악산·북한산 백운대·한강 반포)로 경위도 → UTM-K 변환 점검
3) 서울 행정동 경계 안 100m 격자 전부에 DEM 값이 있는지(구별)
4) 37608 도엽 2022년판 vs 2025년판 칸별 차이
파일은 쓰지 않는다.
"""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
AIX = Path(__file__).resolve().parents[3]
DEM_DIR = AIX / 'p2' / 'rawfiles' / 'dem'
GEO_PATH = AIX / 'p1' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson'
M_PER_LON, M_PER_LAT, CELL_M = 88_200, 111_000, 100


def read_hfa(zip_path):
    """zip 안의 ERDAS Imagine(.img) DEM을 읽는다(무압축 f32 블록만). (높이 배열, 왼쪽 위 칸 중심 x, y, 칸 크기, 빈 값)"""
    with zipfile.ZipFile(zip_path) as z:
        data = z.read(next(n for n in z.namelist() if n.lower().endswith('.img')))
    assert data[:15] == b'EHFA_HEADER_TAG'
    stack, nodes = [struct.unpack_from('<IIIHI', data, struct.unpack_from('<I', data, 16)[0])[2]], {}
    while stack:
        ptr = stack.pop()
        while ptr:
            nxt, _, _, child, dptr, _ = struct.unpack_from('<6I', data, ptr)
            nodes.setdefault(data[ptr + 88:ptr + 120].split(b'\0')[0].decode('latin1'), dptr)
            if child:
                stack.append(child)
            ptr = nxt
    w, h, _, ptype, bw, bh = struct.unpack_from('<iiHHii', data, nodes['Eimg_Layer'])
    assert ptype == 9, '자료형이 f32가 아님'
    p = nodes['Eprj_MapInfo']
    p += 8 + struct.unpack_from('<I', data, p)[0]              # 투영 이름 건너뜀
    ulx, uly = struct.unpack_from('<dd', data, p + 8)
    pw, ph = struct.unpack_from('<dd', data, p + 8 + 24 + 24)
    assert pw == ph
    q = nodes['Eimg_NonInitializedValue'] + 8
    _, _, dtype, _ = struct.unpack_from('<iiHH', data, q)
    nodata = struct.unpack_from('<d' if dtype == 10 else '<f', data, q + 12)[0]
    nblk = struct.unpack_from('<i', data, nodes['Edms_State'])[0]
    info = nodes['Edms_State'] + 14 + 8
    nbx = -(-w // bw)
    z = np.full((-(-h // bh) * bh, nbx * bw), np.nan, dtype=np.float32)
    for i in range(nblk):
        _, off, _, valid, comp = struct.unpack_from('<hIiHH', data, info + 14 * i)
        assert comp == 0, '압축된 블록'
        if valid:
            r, c = divmod(i, nbx)
            z[r * bh:(r + 1) * bh, c * bw:(c + 1) * bw] = np.frombuffer(data, '<f4', bw * bh, off).reshape(bh, bw)
    z = z[:h, :w]
    z[z == nodata] = np.nan
    return z, ulx, uly, pw, nodata


A_GRS, F_GRS = 6_378_137.0, 1 / 298.257222101


def to_utmk(lon, lat):
    """경위도(GRS80) → UTM-K(EPSG:5179 : 중앙 경선 127.5°, 원점 위도 38°, 축척 0.9996, 가산값 1,000,000 / 2,000,000)."""
    e2 = F_GRS * (2 - F_GRS)
    ep2 = e2 / (1 - e2)
    phi, lam = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))

    def merid(p):
        return A_GRS * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p
                        - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * np.sin(2 * p)
                        + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * np.sin(4 * p) - 35 * e2 ** 3 / 3072 * np.sin(6 * p))

    n = A_GRS / np.sqrt(1 - e2 * np.sin(phi) ** 2)
    t, c, a = np.tan(phi) ** 2, ep2 * np.cos(phi) ** 2, (lam - np.radians(127.5)) * np.cos(phi)
    x = 1_000_000 + 0.9996 * n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t ** 2 + 72 * c - 58 * ep2) * a ** 5 / 120)
    y = 2_000_000 + 0.9996 * (merid(phi) - merid(np.radians(38.0)) + n * np.tan(phi) * (
        a ** 2 / 2 + (5 - t + 9 * c + 4 * c ** 2) * a ** 4 / 24 + (61 - 58 * t + t ** 2 + 600 * c - 330 * ep2) * a ** 6 / 720))
    return x, y


def sample(sheets, lon, lat):
    """경위도 점마다 가장 가까운 DEM 칸의 높이. 여러 도엽에 걸치면 먼저 값이 있는 도엽을 쓴다."""
    x, y = to_utmk(lon, lat)
    out = np.full(len(x), np.nan)
    for z, ulx, uly, cell, _ in sheets:
        col, row = np.rint((x - ulx) / cell).astype(int), np.rint((uly - y) / cell).astype(int)
        ok = np.isnan(out) & (row >= 0) & (row < z.shape[0]) & (col >= 0) & (col < z.shape[1])
        out[ok] = z[row[ok], col[ok]]
    return out


MAIN, CHECK = '2022', '2025'          # 분석은 2022년판, 2025년판은 교차 검증·비교용
files = sorted(DEM_DIR.glob('*공개DEM*.zip'))
by_year = {MAIN: {}, CHECK: {}}
for f in files:
    sheet, year = re.search(r'_(\d{5})_img_(\d{4})', f.name).groups()
    z, ulx, uly, cell, nodata = read_hfa(f)
    print(f'{sheet} {year} : {z.shape[1]} × {z.shape[0]}칸, {cell:.0f}m, 왼쪽 위 칸 중심 ({ulx:,.0f}, {uly:,.0f}), '
          f'빈 값 {nodata}, 빈 칸 {np.isnan(z).mean():.1%}, 높이 {np.nanmin(z):.1f} ~ {np.nanmax(z):.1f}m')
    by_year.setdefault(year, {})[sheet] = (z, ulx, uly, cell, sheet)
sheets_main = list(by_year[MAIN].values())
sheets_check = list(by_year[CHECK].values())
print(f'{MAIN}년판 도엽 : {sorted(by_year[MAIN])} / {CHECK}년판 도엽 : {sorted(by_year[CHECK])}')

print(f'\n이름난 지점 높이({MAIN}년판 / {CHECK}년판, 가장 가까운 90m 칸) :')
for name, lon, lat, ref in [('남산 정상', 126.9882, 37.5512, '약 262m'), ('관악산 연주대', 126.9637, 37.4449, '약 629m'),
                            ('북한산 백운대', 126.9778, 37.6587, '약 836m'), ('한강 반포대교 부근 강변', 126.9960, 37.5130, '10m 안팎'),
                            ('서울시청', 126.9780, 37.5665, '약 30m 안팎')]:
    print(f'  {name} : {sample(sheets_main, [lon], [lat])[0]:.1f}m / {sample(sheets_check, [lon], [lat])[0]:.1f}m (참고 {ref})')

geo = json.loads(GEO_PATH.read_text(encoding='utf-8'))
polys = []
for feat in geo['features']:
    geom = feat['geometry']
    for rings in (geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]):
        rings = [np.asarray(r, dtype=float) for r in rings]
        pts = np.vstack(rings)
        polys.append((feat['properties']['adm_nm'], rings, (*pts.min(axis=0), *pts.max(axis=0))))
x0, y0 = min(b[0] for *_, b in polys), min(b[1] for *_, b in polys)
x1, y1 = max(b[2] for *_, b in polys), max(b[3] for *_, b in polys)
gx, gy = np.meshgrid(np.arange(x0, x1, CELL_M / M_PER_LON), np.arange(y0, y1, CELL_M / M_PER_LAT))
lon, lat = gx.ravel(), gy.ravel()
name = np.full(len(lon), '', dtype=object)
for nm, rings, (bx0, by0, bx1, by1) in polys:
    idx = np.where((lon >= bx0) & (lon <= bx1) & (lat >= by0) & (lat <= by1))[0]
    if len(idx) == 0:
        continue
    px, py = lon[idx, None], lat[idx, None]
    cross = np.zeros(len(idx), dtype=int)
    for ring in rings:
        xi, yi, xj, yj = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
        with np.errstate(divide='ignore', invalid='ignore'):
            cross += (((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi) + xi)).sum(axis=1)
    name[idx[cross % 2 == 1]] = nm
inside = name != ''
grid = pd.DataFrame({'자치구': pd.Series(name[inside]).str.split().str[1].values,
                     '높이': sample(sheets_main, lon[inside], lat[inside]),
                     '높이(비교)': sample(sheets_check, lon[inside], lat[inside])})
print(f"\n서울 격자 {len(grid):,}개 중 {MAIN}년판 DEM 값이 있는 격자 {grid['높이'].notna().sum():,}개 ({grid['높이'].notna().mean():.3%}), "
      f"{CHECK}년판 {grid['높이(비교)'].notna().mean():.3%}")
by_gu = grid.groupby('자치구').agg(격자=('높이', 'size'), 값있음=('높이', lambda s: s.notna().mean()), 최저=('높이', 'min'),
                                 중앙=('높이', 'median'), 최고=('높이', 'max'), 중앙_비교=('높이(비교)', 'median'))
print(by_gu.round(2).sort_values('값있음').to_string())
d = (grid['높이(비교)'] - grid['높이']).dropna()
rho = grid[['높이', '높이(비교)']].corr(method='spearman').iloc[0, 1]
gu_rho = by_gu[['중앙', '중앙_비교']].corr(method='spearman').iloc[0, 1]
print(f'서울 격자 {MAIN} vs {CHECK} : 순위 상관 {rho:.4f}, 차이 평균 {d.mean():+.2f}m, 절댓값 중앙값 {d.abs().median():.2f}m, '
      f'절댓값 95% {d.abs().quantile(0.95):.2f}m / 구별 중앙값의 순위 상관 {gu_rho:.4f}')

used = {}
x, y = to_utmk(lon[inside], lat[inside])
for z, ulx, uly, cell, sheet in sheets_main:
    col, row = np.rint((x - ulx) / cell).astype(int), np.rint((uly - y) / cell).astype(int)
    ok = (row >= 0) & (row < z.shape[0]) & (col >= 0) & (col < z.shape[1])
    ok[ok] = ~np.isnan(z[row[ok], col[ok]])
    used[sheet] = int(ok.sum())
print(f'{MAIN}년판 도엽별로 값을 줄 수 있는 서울 격자 수(겹침 포함) :', used)

print(f'\n도엽별 {MAIN} vs {CHECK} 칸 비교 :')
for sheet in sorted(set(by_year[MAIN]) & set(by_year[CHECK])):
    a, b = by_year[MAIN][sheet], by_year[CHECK][sheet]
    same = a[1:4] == b[1:4] and a[0].shape == b[0].shape
    both = ~np.isnan(a[0]) & ~np.isnan(b[0])
    dd = (b[0] - a[0])[both]
    print(f'  {sheet} : 같은 격자 {same}, 상관 {np.corrcoef(a[0][both], b[0][both])[0, 1]:.4f}, 차이 평균 {dd.mean():+.2f}m, '
          f'절댓값 중앙값 {np.median(np.abs(dd)):.2f}m, 절댓값 95% {np.percentile(np.abs(dd), 95):.2f}m, 최대 {np.abs(dd).max():.1f}m')
