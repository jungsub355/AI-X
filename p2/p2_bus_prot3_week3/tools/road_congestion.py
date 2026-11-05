"""간선을 표준노드링크 도로에 올려 혼잡을 다시 고른다. 숫자는 화면에 출력한다.
  기준 시간은 아침 06–09시(06·07·08·09시), 저녁 17–20시(17·18·19·20시)다. --legacy는 2026-11-05 보고서의 08시·18시 기준(통과 인원 16–19시)을 그대로 낸다.
  인접 혼잡 구간 : 승하차를 도로 조각에 합쳐 고른 구간
  통과 인원 구간 : 누적(구간을 지나는 인원 추정)을 도로 조각에 합쳐 고른 구간
  누적 혼잡 경로 : 승차 위주로 쌓이기 시작한 정류장 → 한번에 빠지는 정류장(또는 붙어 있는 두 정류장)까지의 노선 경로

서울 판정 : 구 경계로 서울 안이거나, 정류장 ID 앞 3자리가 서울 코드(100–124)면 서울로 본다. 간선의 양 끝과 누적 경로의 시작·빠지는 곳에 같은 규칙을 쓴다(사용자 결정 2026-11-05)

최고점 뒤 검사 : 누적 경로는 빠지는 인원 ÷ 최고로 쌓인 인원 ≥ 50%이고, 최고점 뒤에 먼저 내린 합 < 빠지는 인원이어야 한다(사용자 지시 2026-11-05)

사용 : road_congestion.py [--legacy] [--no-seoul-id] [--no-peak-check] [--map] [--figs <그림 폴더>] [--tables <표 폴더>]
  --no-peak-check : 최고점 뒤 검사를 하지 않는다. 2026-11-05 누적 v4 보고서의 결과를 그대로 낸다(--legacy, --no-seoul-id도 이 검사를 하지 않는다)
  --no-seoul-id : 구 경계로만 서울을 판정한다. 2026-11-05 인접 v4·누적 v3 보고서의 결과를 그대로 낸다(--legacy도 구 경계로만 판정한다)
  --map : outputs/도로기준_혼잡구간_경로_지도_06-09_17-20_최고점검사.html, --no-peak-check면 끝이 _서울ID포함인 파일, --no-seoul-id면 끝의 이름이 없는 파일, --legacy면 outputs/도로기준_혼잡구간_경로_지도.html (p2/.env의 CARTO 키 필요)
  --figs : 보고서 그림 / --tables : 보고서에 넣는 md 표 조각과 stats.json
입력 : outputs의 간선가중치_실측_전체·시간별·노선별, 간선가중치_운행횟수_전체(csv), p2/rawfiles의 노선별 정류소·시간대별 승하차·[2022-05-11]NODELINKDATA.zip
캐시 : p2/tools/_work/road_paths_seoulid.pkl, --legacy·--no-seoul-id는 road_paths.pkl (간선–도로 경로. 없으면 약 1분 걸려 다시 만든다)"""
import argparse
import json
import os
import pickle
import re
import struct
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.max_rows', 300, 'display.max_columns', 40, 'display.width', 250, 'display.max_colwidth', 50)
ap = argparse.ArgumentParser()
ap.add_argument('--legacy', action='store_true')
ap.add_argument('--no-seoul-id', action='store_true')
ap.add_argument('--no-peak-check', action='store_true')
ap.add_argument('--map', action='store_true')
ap.add_argument('--figs')
ap.add_argument('--tables')
args = ap.parse_args()
WEEK3 = Path(__file__).resolve().parents[1]
P2 = WEEK3.parent
OUT = WEEK3 / 'outputs'
WORK = P2 / 'tools' / '_work'
USE_SEOUL_ID = not (args.legacy or args.no_seoul_id)
USE_PEAK_CHECK = USE_SEOUL_ID and not args.no_peak_check
CACHE = WORK / ('road_paths_seoulid.pkl' if USE_SEOUL_ID else 'road_paths.pkl')
ROAD_ZIP = P2 / 'rawfiles' / '[2022-05-11]NODELINKDATA.zip'
N_DAYS = 30

# 도로 매칭 : 02 노트북 셀 23–24와 같은 값
DENSE_M, SNAP_M, SNAP_K = 40, 60, 12
COST = {'107': 1.1, '108': 1.2}
# 구간 선별 : 분석자가 정한 값
SHARE = 0.01          # 버스가 지나는 도로 길이의 상위 몫
TOP_N = 20
MIN_LEN = 100         # 이보다 짧은 구간은 순위에서 뺀다(m)
TURN_MAX = 60         # 같은 노선의 다음 간선으로 이을 때 허용하는 방향 변화(도)
REP_M = 100           # 대표값 : 구간 안에서 이 길이(m) 이상 유지되는 값
GROUP_M = 500         # 묶음 거리(기존 분석과 같음)
RATIO_OK = (0.7, 2.0) # 도로 길이 ÷ 직선 길이가 이 범위인 간선만 도로에 올린다
AM, PM = ('08시', '18시') if args.legacy else ('06–09시', '17–20시')
PASS_PM = '16–19시' if args.legacy else '17–20시'
ADJ = [f'승하차 {AM}', f'승하차 {PM}']
PASS = ['누적 06–09시', f'누적 {PASS_PM}', '누적 하루 전체']
TURNS = {'누적 06–09시': '운행 06–09시', f'누적 {PASS_PM}': f'운행 {PASS_PM}', '누적 하루 전체': '운행 하루 전체'}
# 누적 경로 : 앞 5개는 02 노트북과 같고, 뒤 값들을 더했다
MIN_DROP = 30         # 빠지는 인원(명/일)
MIN_RATIO = .5        # 빠지는 인원 ÷ 쌓인 인원
MIN_BOARD_STOPS = 3   # 쌓이는 동안 1명 이상 탄 정류장 수
MAX_BOARD_SHARE = .5  # 쌓이는 동안 한 정류장의 승차 비중 최대
MIN_SPIKE = 2         # 빠지는 인원 ÷ 앞뒤 2개 정류장 하차 최대
MAX_ALIGHT = .6       # 쌓임 시작 → 누적 최고점 사이 하차 ÷ 승차의 최대. 승차 위주로 쌓인 구간만 본다
RISE_TOL = .25        # 쌓임 시작을 찾을 때 허용하는 되돌림(오른 폭 대비)
PAIR_M = 500          # 두 정류장에 나눠 빠지는 경우 두 정류장 사이 거리 최대(m)
PAIR_MIN_SHARE = .25  # 두 정류장에 나눠 빠질 때 작은 쪽이 합에서 차지하는 최소 몫
MIN_PATH_M = 500      # 경로의 최소 도로 길이(m)
MIN_COVER = .8        # 경로 직선 길이 중 도로에 올라간 최소 몫
DROP_NEAR_M = 300     # 빠지는 정류장끼리 이 거리 안이면 같은 곳으로 본다
PATH_OVERLAP = .5     # 같은 곳으로 가는 경로끼리 도로가 이만큼 겹치면 한 경로군으로 본다
PEAK = [AM, PM]
HOURS_OF ={'08시': 1, '18시': 1, '06–09시': 4, '17–20시': 4}   # 앞의 인원 기준은 1시간 값이다. 여러 시간을 합칠 때는 시간 수를 곱한다

A_, F_ = 6378137.0, 1 / 298.257222101
E2 = F_ * (2 - F_)
EP2 = E2 / (1 - E2)
LAT0, LON0, FE, FN = np.radians(38.0), np.radians(127.0), 200000.0, 600000.0


def meridian(phi):
    e4, e6 = E2 ** 2, E2 ** 3
    return A_ * ((1 - E2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * phi - (3 * E2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * np.sin(2 * phi)
                 + (15 * e4 / 256 + 45 * e6 / 1024) * np.sin(4 * phi) - (35 * e6 / 3072) * np.sin(6 * phi))


def to_tm(lon, lat):
    phi, lam = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    n = A_ / np.sqrt(1 - E2 * np.sin(phi) ** 2)
    t, c, a = np.tan(phi) ** 2, EP2 * np.cos(phi) ** 2, (lam - LON0) * np.cos(phi)
    x = n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t ** 2 + 72 * c - 58 * EP2) * a ** 5 / 120)
    y = meridian(phi) - meridian(LAT0) + n * np.tan(phi) * (a ** 2 / 2 + (5 - t + 9 * c - 4 * c ** 2) * a ** 4 / 24 + (61 - 58 * t + t ** 2 + 600 * c - 330 * EP2) * a ** 6 / 720)
    return FE + x, FN + y


def to_lonlat(x, y):
    m = meridian(LAT0) + (np.asarray(y, float) - FN)
    mu = m / (A_ * (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256))
    e1 = (1 - np.sqrt(1 - E2)) / (1 + np.sqrt(1 - E2))
    p1 = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * np.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * np.sin(4 * mu) + (151 * e1 ** 3 / 96) * np.sin(6 * mu) + (1097 * e1 ** 4 / 512) * np.sin(8 * mu)
    c1, t1 = EP2 * np.cos(p1) ** 2, np.tan(p1) ** 2
    s = 1 - E2 * np.sin(p1) ** 2
    n1, r1 = A_ / np.sqrt(s), A_ * (1 - E2) / s ** 1.5
    d = (np.asarray(x, float) - FE) / n1
    lat = p1 - n1 * np.tan(p1) / r1 * (d ** 2 / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * EP2) * d ** 4 / 24 + (61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * EP2 - 3 * c1 ** 2) * d ** 6 / 720)
    lon = LON0 + (d - (1 + 2 * t1 + c1) * d ** 3 / 6 + (5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * EP2 + 24 * t1 ** 2) * d ** 5 / 120) / np.cos(p1)
    return np.degrees(lon), np.degrees(lat)


def seoul_id(ids):
    """정류장 ID 앞 3자리가 서울 코드(100–124)인가. --legacy·--no-seoul-id에서는 모두 아니다."""
    return pd.to_numeric(ids.astype(str).str[:3], errors='coerce').between(100, 124) & USE_SEOUL_ID


def turn_band():
    """간선의 17–20시 운행횟수(edge_turn.py와 같은 규칙). 16–19시도 계산해 기존 표와 같은지 확인한다. 결과는 _work에 캐시한다."""
    cache = WORK / 'road_turn_17-20.pkl'
    if cache.exists():
        return pickle.load(open(cache, 'rb'))
    bands = {'17–20시': range(17, 21), '16–19시': range(16, 20)}
    with zipfile.ZipFile(P2 / 'rawfiles' / 'tpss_sta_route_hturn_202204.zip') as z, z.open(z.infolist()[0]) as f:
        t = pd.read_csv(f, encoding='cp949', dtype={'노선_ID': str, '정류장_ID': str, '정류장_순서': str, '기준_날짜': str})
    t = t[t['버스운행횟수_일'].notna()]
    for b, hours in bands.items():
        t[b] = t[[f'버스운행횟수_{x:02d}시' for x in hours]].fillna(0).sum(axis=1)
    t['순번'] = pd.to_numeric(t['정류장_순서'], errors='coerce')
    tn = t.groupby(['노선_ID', '정류장_ID', '순번'])[list(bands)].sum().div(N_DAYS).reset_index()
    r = pd.read_csv(OUT / '간선가중치_실측_노선별.csv', encoding='utf-8-sig', dtype={'ROUTE_ID': str, '출발ID': str, '도착ID': str}, usecols=['ROUTE_ID', '순번', '출발ID', '도착ID'])
    ex = r.merge(tn.rename(columns={'노선_ID': 'ROUTE_ID', '정류장_ID': '출발ID'}), on=['ROUTE_ID', '출발ID', '순번'], how='left')
    lo = tn.groupby(['노선_ID', '정류장_ID'])[list(bands)].mean().reset_index().rename(columns={'노선_ID': 'ROUTE_ID', '정류장_ID': '출발ID', **{b: f'느슨 {b}' for b in bands}})
    ex = ex.merge(lo, on=['ROUTE_ID', '출발ID'], how='left')
    for b in bands:
        ex[b] = ex[b].fillna(ex[f'느슨 {b}'])
    e = ex[ex['17–20시'].notna()].groupby(['출발ID', '도착ID'])[list(bands)].sum().reset_index()
    old = pd.read_csv(OUT / '간선가중치_운행횟수_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str}, usecols=['출발ID', '도착ID', '운행 16–19시'])
    chk = e.merge(old, on=['출발ID', '도착ID'])
    print(f"운행횟수 16–19시 대조 : 간선 {len(chk):,}개, 차이 최대 {(chk['16–19시'] - chk['운행 16–19시']).abs().max():.6f}")
    out = e[['출발ID', '도착ID', '17–20시']].rename(columns={'17–20시': '운행 17–20시'})
    pickle.dump(out, open(cache, 'wb'))
    return out


def load_net():
    ids = {'출발ID': str, '도착ID': str}
    edge = pd.read_csv(OUT / '간선가중치_실측_전체.csv', encoding='utf-8-sig', dtype=ids)
    pm_h = [f'{x}시' for x in range(17, 21)]
    hour = pd.read_csv(OUT / '간선가중치_실측_시간별.csv', encoding='utf-8-sig', dtype=ids, usecols=['출발ID', '도착ID', '승차 08시', '하차 08시', '승차 18시', '하차 18시', *[f'{k} {h}' for k in ('승차', '하차', '누적') for h in pm_h]])
    for k in ('승차', '하차', '누적'):
        hour[f'{k} 17–20시'] = hour[[f'{k} {h}' for h in pm_h]].sum(axis=1)     # 누적은 시간별 값의 합이 시간대 값과 같다
    turn = pd.read_csv(OUT / '간선가중치_운행횟수_전체.csv', encoding='utf-8-sig', dtype=ids, usecols=['출발ID', '도착ID', '운행 하루 전체', '운행 06–09시', '운행 16–19시'])
    net = edge.merge(hour, on=['출발ID', '도착ID']).merge(turn, on=['출발ID', '도착ID'], how='left').merge(turn_band(), on=['출발ID', '도착ID'], how='left')
    net = net[((net['출발 구'] != '서울 밖') | seoul_id(net['출발ID'])) & ((net['도착 구'] != '서울 밖') | seoul_id(net['도착ID']))].dropna(subset=['출발 위도', '출발 경도', '도착 위도', '도착 경도', '구간m']).reset_index(drop=True)
    net['승하차 08시'] = net['승차 08시'] + net['하차 08시']
    net['승하차 18시'] = net['승차 18시'] + net['하차 18시']
    net['승하차 17–20시'] = net['승차 17–20시'] + net['하차 17–20시']
    return net


def build_paths(net):
    t0 = time.time()
    ex, ey = to_tm(pd.concat([net['출발 경도'], net['도착 경도']]), pd.concat([net['출발 위도'], net['도착 위도']]))
    x_min, x_max, y_min, y_max = ex.min() - 2000, ex.max() + 2000, ey.min() - 2000, ey.max() + 2000
    with zipfile.ZipFile(ROAD_ZIP) as z:
        shp, dbf = z.read('MOCT_LINK.shp'), z.read('MOCT_LINK.dbf')
    n_rec, head, rec = struct.unpack('<xxxxIHH', dbf[:12])
    fields, off, p = {}, 32, 1
    while dbf[off] != 0x0D:
        name, size = dbf[off:off + 11].split(b'\0')[0].decode(), dbf[off + 16]
        fields[name] = (p, p + size)
        p += size
        off += 32
    field = lambda row, name: row[fields[name][0]:fields[name][1]].decode('cp949', 'replace').strip()
    links, pos = [], 100
    for r in range(n_rec):
        size = struct.unpack('>i', shp[pos + 4:pos + 8])[0] * 2
        body = pos + 8
        xa, ya, xb, yb = struct.unpack('<4d', shp[body + 4:body + 36])
        if xb >= x_min and xa <= x_max and yb >= y_min and ya <= y_max:
            parts, points = struct.unpack('<2i', shp[body + 36:body + 44])
            pts = np.frombuffer(shp, '<f8', points * 2, body + 44 + 4 * parts).reshape(-1, 2)
            row = dbf[head + r * rec:head + (r + 1) * rec]
            links.append({'f': field(row, 'F_NODE'), 't': field(row, 'T_NODE'), '이름': field(row, 'ROAD_NAME'), '등급': field(row, 'ROAD_RANK'), 'pts': pts})
        pos = body + size
    node_id, node_x, node_y = {}, [], []

    def node_of(key, x, y):
        if key not in node_id:
            node_id[key] = len(node_x)
            node_x.append(x)
            node_y.append(y)
        return node_id[key]

    src, dst, length, cost, link_of = [], [], [], [], []
    for li, x in enumerate(links):
        pts, factor = x['pts'], COST.get(x['등급'], 1.0)
        prev = node_of(x['f'], *pts[0])
        last = len(pts) - 2
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            seg = float(np.hypot(x1 - x0, y1 - y0))
            n = max(1, int(np.ceil(seg / DENSE_M)))
            for k in range(1, n + 1):
                cur = node_of(x['t'], x1, y1) if (i == last and k == n) else node_of((li, i, k), x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n)
                step = max(seg / n, .01)
                src.append(prev); dst.append(cur); length.append(step); cost.append(step * factor); link_of.append(li)
                prev = cur
    road_xy = np.column_stack([node_x, node_y])
    road = pd.DataFrame({'u': src, 'v': dst, '길이': length, '비용': cost, 'link': link_of}).sort_values('비용').drop_duplicates(['u', 'v']).reset_index(drop=True)
    stops = pd.concat([net[[f'{s}ID', f'{s} 정류장', f'{s} 구', f'{s} 경도', f'{s} 위도']].set_axis(['ID', '이름', '구', '경도', '위도'], axis=1) for s in ['출발', '도착']]).drop_duplicates('ID').set_index('ID')
    stop_xy = np.column_stack(to_tm(stops['경도'], stops['위도']))
    dist, idx = cKDTree(road_xy).query(stop_xy, k=SNAP_K)
    n_road = len(road_xy)
    out_of = {s: n_road + 2 * i for i, s in enumerate(stops.index)}
    in_of = {s: n_road + 2 * i + 1 for i, s in enumerate(stops.index)}
    conn = []
    for i, s in enumerate(stops.index):
        ok = dist[i] <= SNAP_M
        if not ok.any():
            ok = np.arange(SNAP_K) == 0
        for d, r in zip(dist[i][ok], idx[i][ok]):
            conn.append((out_of[s], r, max(d, .01) * 1.5))
            conn.append((r, in_of[s], max(d, .01) * 1.5))
    conn = pd.DataFrame(conn, columns=['u', 'v', '비용']).drop_duplicates(['u', 'v'])
    size = n_road + 2 * len(stops)
    graph = csr_matrix((np.r_[road['비용'], conn['비용']], (np.r_[road['u'], conn['u']], np.r_[road['v'], conn['v']])), shape=(size, size))
    seg_of = {k: i for i, k in enumerate(zip(road['u'].tolist(), road['v'].tolist()))}
    stop_pos = {s: i for i, s in enumerate(stops.index)}
    road_m, paths = np.full(len(net), np.nan), [None] * len(net)
    pos_of = {k: i for i, k in enumerate(zip(net['출발ID'], net['도착ID']))}
    length_arr = road['길이'].to_numpy()
    for a, part in net.groupby('출발ID', sort=False):
        d_all, pred = dijkstra(graph, directed=True, indices=out_of[a], return_predecessors=True, limit=max(3000, 6 * part['구간m'].max()))
        for b in part['도착ID']:
            t = in_of[b]
            if not np.isfinite(d_all[t]):
                continue
            seq_ = [t]
            while seq_[-1] != out_of[a]:
                seq_.append(int(pred[seq_[-1]]))
            seq_ = seq_[::-1][1:-1]
            segs = np.array([seg_of[p] for p in zip(seq_[:-1], seq_[1:])], dtype=np.int64)
            snap = np.linalg.norm(stop_xy[stop_pos[a]] - road_xy[seq_[0]]) + np.linalg.norm(stop_xy[stop_pos[b]] - road_xy[seq_[-1]])
            i = pos_of[(a, b)]
            paths[i], road_m[i] = segs, length_arr[segs].sum() + snap
    print(f'도로 매칭 {time.time() - t0:.0f}초')
    return {'road': road[['u', 'v', '길이', 'link']], 'road_xy': road_xy, 'names': [x['이름'] if x['이름'] not in ('', '-') else '' for x in links],
            'paths': paths, 'road_m': road_m, 'stops': stops, 'stop_xy': stop_xy}


def load_seq():
    """02 노트북 셀 5와 같은 규칙으로 노선 순번과 시간대 승하차를 잇는다."""
    periods = {'08시': [8], '18시': [18], '06–09시': range(6, 10), '16–19시': range(16, 20), '17–20시': range(17, 21)}
    oa = pd.read_csv(P2 / 'rawfiles' / '2022년각월1일기준_서울시노선별정류소정보.csv', encoding='cp949', dtype=str,
                     usecols=['STDR_DE', 'ROUTE_ID', 'ROUTE_NM', 'STTN_SN', 'NODE_ID', 'STTN_NO', 'NODE_NM', 'CRDNT_X', 'CRDNT_Y'])
    oa = oa[oa['STDR_DE'] == '20220401'].copy()
    oa['STTN_SN'] = oa['STTN_SN'].astype(int)
    oa['경도'], oa['위도'] = pd.to_numeric(oa['CRDNT_X'], errors='coerce'), pd.to_numeric(oa['CRDNT_Y'], errors='coerce')
    oa = oa.sort_values(['ROUTE_ID', 'STTN_SN']).reset_index(drop=True)
    raw = pd.read_csv(P2 / 'rawfiles' / '2022년_버스노선별_정류장별_시간대별_승하차_인원_정보(04월).csv', encoding='cp949',
                      dtype={'버스정류장ARS번호': str, '노선번호': str, '표준버스정류장ID': str})
    on_col = lambda x: f'{x:02d}시승차총승객수' if x == 0 else f'{x}시승차총승객수'
    off_col = lambda x: f'{x:02d}시하차총승객수' if x == 0 else f'{x}시하차총승객수'
    vals = pd.DataFrame({f'{k} {c}': raw[[f(x) for x in hours]].sum(axis=1) / N_DAYS for c, hours in periods.items() for k, f in (('승차', on_col), ('하차', off_col))})
    h = pd.concat([raw[['노선번호', '노선명', '표준버스정류장ID']], vals], axis=1)
    h_nos = set(h['노선번호'])
    oa_names = oa['ROUTE_NM'].unique().tolist()
    name_map = {n: n for n in oa_names if n in h_nos}
    stripped = {n: re.sub(r'(?<=[0-9A-Z])[가-힣]+$', '', n) for n in oa_names if n not in h_nos}
    stripped = {n: s for n, s in stripped.items() if s != n and s in h_nos}
    counts = pd.Series(list(stripped.values()), dtype=str).value_counts()
    clash = {n: s for n, s in stripped.items() if s in name_map or counts[s] > 1}
    name_map.update({n: s for n, s in stripped.items() if n not in clash})
    used_ = set(name_map.values())
    for n in oa_names:
        if n not in h_nos and n not in stripped:
            cand = [x for x in h_nos - used_ if x.lstrip('0') == n]
            if len(cand) == 1:
                name_map[n] = cand[0]
    for no in sorted(set(clash.values())):
        cands = [n for n, s in clash.items() if s == no]
        groups = {nm: set(g['표준버스정류장ID']) for nm, g in h[h['노선번호'] == no].groupby('노선명')}
        node_sets = {n: set(oa.loc[oa['ROUTE_NM'] == n, 'NODE_ID']) for n in cands}
        jac = {nm: {n: len(ids & node_sets[n]) / len(ids | node_sets[n]) for n in cands} for nm, ids in groups.items()}
        pick = {nm: max(score, key=score.get) for nm, score in jac.items()}
        if len(groups) == len(cands) and len(set(pick.values())) == len(cands):
            for nm, n in pick.items():
                h.loc[(h['노선번호'] == no) & (h['노선명'] == nm), '노선번호'] = n
                name_map[n] = n
    oa['노선번호'] = oa['ROUTE_NM'].map(name_map)
    oa = oa[oa['노선번호'].notna()].reset_index(drop=True)
    h_sum = h.groupby(['노선번호', '표준버스정류장ID'])[list(vals.columns)].sum().reset_index()
    g = oa.groupby(['노선번호', 'NODE_ID'])
    oa['방문수'], oa['ID수'] = g['NODE_ID'].transform('size'), g['ROUTE_ID'].transform('nunique')
    oa['첫'] = oa['STTN_SN'] == oa.groupby('ROUTE_ID')['STTN_SN'].transform('min')
    oa['끝'] = oa['STTN_SN'] == oa.groupby('ROUTE_ID')['STTN_SN'].transform('max')
    g = oa.groupby(['노선번호', 'NODE_ID'])
    loop = (oa['방문수'] == 2) & (oa['ID수'] == 1) & g['첫'].transform('any') & g['끝'].transform('any')
    oa['승차몫'], oa['하차몫'] = 1 / oa['방문수'], 1 / oa['방문수']
    oa.loc[loop, '승차몫'], oa.loc[loop, '하차몫'] = oa.loc[loop, '첫'].astype(float), oa.loc[loop, '끝'].astype(float)
    seq = oa.merge(h_sum, how='left', left_on=['노선번호', 'NODE_ID'], right_on=['노선번호', '표준버스정류장ID'])
    shares = pd.DataFrame({c: seq[c].fillna(0) * seq['승차몫' if c.startswith('승차') else '하차몫'] for c in vals.columns})
    return pd.concat([seq.drop(columns=list(vals.columns)), shares], axis=1)


def find_legacy(seq, p):
    """02 노트북의 빠짐 지점 수를 다시 세어 같은 자료인지 확인한다."""
    n = 0
    for _, r in seq.groupby('ROUTE_ID', sort=False):
        r = r.sort_values('STTN_SN')
        b, a = r[f'승차 {p}'].to_numpy(), r[f'하차 {p}'].to_numpy()
        if len(r) < 4 or a.max() < MIN_DROP:
            continue
        load = np.cumsum(b - a)
        for k in range(1, len(r)):
            before = np.r_[0, load[:k]]
            low = int(np.argmin(before))
            stacked, board = before[-1] - before[low], b[low:k]
            around = np.r_[a[max(0, k - 2):k], a[k + 1:k + 3]]
            spike = a[k] / around.max() if len(around) and around.max() > 0 else np.inf
            if a[k] >= MIN_DROP and stacked > 0 and a[k] / stacked >= MIN_RATIO and (board >= 1).sum() >= MIN_BOARD_STOPS and board.sum() > 0 and board.max() / board.sum() <= MAX_BOARD_SHARE and spike >= MIN_SPIKE:
                n += 1
    return n


def find_routes(seq, p, max_alight=None):
    """노선별 누적 경로. 빠지는 정류장 전의 누적 최고점까지 올라가기 시작한 정류장을 쌓임 시작으로 본다.
    최고점 → 뒤로 가며 가장 낮은 지점을 찾고, 그보다 RISE_TOL(오른 폭 대비)을 넘게 높았던 지점을 만나면 멈춘다."""
    max_alight = MAX_ALIGHT if max_alight is None else max_alight
    min_drop, min_board = MIN_DROP * HOURS_OF[p], HOURS_OF[p]     # 빠지는 인원, 승차 정류장으로 치는 최소 승차
    out = []
    for rid, r in seq.groupby('ROUTE_ID', sort=False):
        r = r.sort_values('STTN_SN').reset_index(drop=True)
        n = len(r)
        b, a = r[f'승차 {p}'].to_numpy(), r[f'하차 {p}'].to_numpy()
        if n < 4 or a.max() < min_drop / 2:
            continue
        load = np.cumsum(b - a)
        xy = np.column_stack(to_tm(r['경도'].fillna(127), r['위도'].fillna(37.5)))
        hits = []
        for k in range(1, n):
            before = np.r_[0, load[:k]]             # before[j] = 정류장 j에 닿기 전까지의 누적
            low = int(np.argmin(before))
            pk = low + (len(before[low:]) - 1 - int(np.argmax(before[low:][::-1])))     # 가장 가까운 최고점
            if pk <= low:
                continue
            base, s = before[pk], pk
            for j in range(pk - 1, low - 1, -1):
                if before[j] < base:
                    base, s = before[j], j
                elif before[j] - base > RISE_TOL * (before[pk] - base):
                    break
            if s >= pk:
                continue
            board, off_b = b[s:pk], a[s:pk]
            stacked = before[-1] - before[s]        # 정류장 k에 닿을 때 시작 뒤로 남아 있는 인원
            if stacked <= 0 or board.sum() <= 0 or (board >= min_board).sum() < MIN_BOARD_STOPS or board.max() / board.sum() > MAX_BOARD_SHARE or off_b.sum() > max_alight * board.sum():
                continue
            for w in (1, 2):
                if k + w > n:
                    continue
                off = a[k:k + w].sum()
                if w == 2:
                    if min(a[k], a[k + 1]) < PAIR_MIN_SHARE * off or np.linalg.norm(xy[k] - xy[k + 1]) > PAIR_M:
                        continue
                around = np.r_[a[max(0, k - 2):k], a[k + w:k + w + 2]]
                spike = off / around.max() if len(around) and around.max() > 0 else np.inf
                # 최고점 뒤 검사 : 빠지는 인원을 최고로 쌓인 인원과 견주고, 최고점 뒤에 먼저 내린 합보다 많아야 "한번에" 빠진 것으로 본다
                after_ok = not USE_PEAK_CHECK or (off / (before[pk] - before[s]) >= MIN_RATIO and a[pk:k].sum() < off)
                if off >= min_drop and off / stacked >= MIN_RATIO and spike >= MIN_SPIKE and after_ok:
                    hits.append({'s': s, 'pk': pk, 'k': k, 'w': w, '하차': off, '쌓인 인원': stacked, '최고 쌓임': before[pk] - before[s], '빠짐 비율': off / stacked, '승차 정류장 수': int((board >= min_board).sum()),
                                 '최대 승차 비중': board.max() / board.sum(), '쌓이는 동안 하차÷승차': off_b.sum() / board.sum(), '주변 대비': spike})
                    break
        hits.sort(key=lambda x: -x['하차'])
        taken = []
        for h in hits:      # 같은 노선에서 겹치는 경로는 빠지는 인원이 큰 것만 남긴다
            lo, hi = h['s'], h['k'] + h['w'] - 1
            if any(min(hi, y) - max(lo, x) + 1 > .5 * min(hi - lo + 1, y - x + 1) for x, y in taken):
                continue
            taken.append((lo, hi))
            k, w, s = h['k'], h['w'], h['s']
            out.append({'노선': r['노선번호'].iat[0], 'ROUTE_ID': rid, '시작 정류장': r['NODE_NM'].iat[s], '시작ID': r['NODE_ID'].iat[s],
                        '빠지는 정류장': ' + '.join(r['NODE_NM'].iloc[k:k + w]), '빠짐ID': r['NODE_ID'].iat[k], '빠짐 방식': '한 정류장' if w == 1 else '두 정류장', '순번': r['STTN_SN'].iat[k],
                        '경유 정류장 수': k + w - s, '종점': k + w == n, 'ids': r['NODE_ID'].iloc[s:k + w].tolist(), '시작순번': s, '피크순번': h['pk'], '끝순번': k + w - 1, **h})
    return pd.DataFrame(out)


net = load_net()
if CACHE.exists():
    C = pickle.load(open(CACHE, 'rb'))
    assert len(C['paths']) == len(net)
else:
    C = build_paths(net)
    pickle.dump(C, open(CACHE, 'wb'))
road, road_xy, names, paths, stops, stop_xy = C['road'], C['road_xy'], C['names'], C['paths'], C['stops'], C['stop_xy']
net['도로m'], net['배율'] = C['road_m'], C['road_m'] / net['구간m'].clip(lower=1)
net['올림'] = net['배율'].between(RATIO_OK[0], RATIO_OK[1], inclusive='left') & pd.Series([p is not None and len(p) > 0 for p in paths])
L = road['길이'].to_numpy()
u_of, v_of = road['u'].to_numpy(), road['v'].to_numpy()
xy_u, xy_v = road_xy[u_of], road_xy[v_of]
n_seg = len(road)
seg_name = np.array(names, dtype=object)[road['link'].to_numpy()]
stree = cKDTree(stop_xy)
stop_names, stop_gu = stops['이름'].to_numpy(), stops['구'].to_numpy()
stop_at = {s: i for i, s in enumerate(stops.index)}
ID_ONLY = set(stops.index[stops['구'] == '서울 밖'])     # 구 경계로는 서울 밖이고 ID로 들어온 정류장
STATS = {'간선': len(net), '뺀 간선': int((~net['올림']).sum())}
print(f"간선 {len(net):,}개, 도로 길이·직선 길이 기준으로 뺀 간선 {(~net['올림']).sum()}개")

use = np.flatnonzero(net['올림'].to_numpy())
seg_i = np.concatenate([paths[i] for i in use])
edge_i = np.concatenate([np.full(len(paths[i]), i) for i in use])
pass_n = np.bincount(seg_i, minlength=n_seg)
used = pass_n > 0
STATS['도로km'] = round(L[used].sum() / 1000)
print(f"버스가 지나는 도로 {STATS['도로km']:,}km(방향별), 상위 {SHARE:.0%} = {L[used].sum() * SHARE / 1000:.1f}km")
for m in ADJ + PASS:
    STATS[f'뺀 값 몫 {m}'] = round(float(net.loc[~net['올림'], m].clip(lower=0).sum() / net[m].clip(lower=0).sum()) * 100, 2)
load = {}
for col in ADJ + PASS + list(TURNS.values()):
    v = np.zeros(n_seg)
    np.add.at(v, seg_i, net[col].fillna(0).to_numpy()[edge_i])
    load[col] = v
    want = (net[col].fillna(0).to_numpy()[use] * np.array([L[paths[i]].sum() for i in use])).sum()
    assert abs((v * L).sum() - want) < 1e-6 * max(abs(want), 1), col     # 조각 합 = 간선 합

# 구간을 잇는 조각 쌍 : 같은 간선 안 + 같은 노선의 다음 간선(방향 변화 TURN_MAX 이하)
rf = pd.read_csv(OUT / '간선가중치_실측_노선별.csv', encoding='utf-8-sig', dtype={'ROUTE_ID': str, '출발ID': str, '도착ID': str}, usecols=['ROUTE_ID', '순번', '출발ID', '도착ID']).sort_values(['ROUTE_ID', '순번'])
pos_edge = {k: i for i, k in enumerate(zip(net['출발ID'], net['도착ID']))}
same_next = (rf['ROUTE_ID'].values[:-1] == rf['ROUTE_ID'].values[1:]) & (rf['도착ID'].values[:-1] == rf['출발ID'].values[1:])
ok_edge = net['올림'].to_numpy()


def direction(p, tail):
    q = p[-3:] if tail else p[:3]
    d = road_xy[v_of[q[-1]]] - road_xy[u_of[q[0]]]
    return np.degrees(np.arctan2(d[1], d[0]))


seen, nx_a, nx_b = set(), [], []
for j in np.flatnonzero(same_next):
    a = pos_edge.get((rf['출발ID'].values[j], rf['도착ID'].values[j]))
    b = pos_edge.get((rf['출발ID'].values[j + 1], rf['도착ID'].values[j + 1]))
    if a is None or b is None or not ok_edge[a] or not ok_edge[b] or (a, b) in seen:
        continue
    seen.add((a, b))
    if abs((direction(paths[b], False) - direction(paths[a], True) + 180) % 360 - 180) <= TURN_MAX:
        nx_a.append(paths[a][-1]); nx_b.append(paths[b][0])
PAIR_A = np.r_[np.concatenate([paths[i][:-1] for i in use]), np.array(nx_a, dtype=np.int64)]
PAIR_B = np.r_[np.concatenate([paths[i][1:] for i in use]), np.array(nx_b, dtype=np.int64)]


def nearest_stop(p):
    return stop_names[stree.query(p)[1]]


def road_names(segs, n=3):
    s = pd.Series(L[segs]).groupby(seg_name[segs]).sum()
    s = s[s.index != ''].sort_values(ascending=False)
    return '·'.join(s.index[:n]) if len(s) else '(이름 없음)'


def select(col, share=SHARE):
    """값이 큰 도로 조각을 길이 몫까지 고르고, 버스가 이어 달리는 조각끼리 구간으로 묶어 대표값 순으로 낸다."""
    v = load[col]
    idx = np.flatnonzero(used)
    order = idx[np.argsort(-v[idx])]
    k = int(np.searchsorted(np.cumsum(L[order]), share * L[idx].sum())) + 1
    chosen = order[:k]
    sel = np.zeros(n_seg, bool)
    sel[chosen] = True
    pos = -np.ones(n_seg, int)
    pos[chosen] = np.arange(k)
    keep = sel[PAIR_A] & sel[PAIR_B]
    _, lab = connected_components(coo_matrix((np.ones(keep.sum()), (pos[PAIR_A[keep]], pos[PAIR_B[keep]])), shape=(k, k)), directed=True, connection='weak')
    rows = []
    for g in range(lab.max() + 1):
        segs = chosen[lab == g]
        length = L[segs].sum()
        if length < MIN_LEN:
            continue
        su, sv = set(u_of[segs]), set(v_of[segs])
        start = [s for s in segs if u_of[s] not in sv] or [segs[0]]
        end = [s for s in segs if v_of[s] not in su] or [segs[-1]]
        pa, pb = road_xy[u_of[start]], road_xy[v_of[end]]
        ia, ib = np.unravel_index(np.argmax(np.linalg.norm(pa[:, None] - pb[None], axis=2)), (len(pa), len(pb)))
        desc = segs[np.argsort(-v[segs])]
        rep = desc[min(int(np.searchsorted(np.cumsum(L[desc]), REP_M)), len(desc) - 1)]
        d = pb[ib] - pa[ia]
        rows.append({'도로': road_names(segs), '시작 부근': nearest_stop(pa[ia]), '끝 부근': nearest_stop(pb[ib]), '구': stop_gu[stree.query(pa[ia])[1]],
                     '길이m': length, '대표값': v[rep], '최댓값': v[segs].max(), '길이 평균': (v[segs] * L[segs]).sum() / length, '간선 수': pass_n[rep], 'peak': rep, 'segs': segs,
                     'mid': (pa[ia] + pb[ib]) / 2, 'heading': np.degrees(np.arctan2(d[1], d[0]))})
    t = pd.DataFrame(rows).sort_values('대표값', ascending=False).reset_index(drop=True)
    return t, v[chosen[-1]], k


def seg_flag(tbl):
    f = np.zeros(n_seg, bool)
    for s in tbl['segs']:
        f[s] = True
    return f


SEL, CMP = {}, []
for col in ADJ + PASS:
    whole, T, k = select(col)
    top = whole.head(TOP_N)
    SEL[col] = whole
    flag = seg_flag(top)
    old = net.nlargest(TOP_N, col)
    ov = [np.nan if paths[i] is None or len(paths[i]) == 0 else L[paths[i]][flag[paths[i]]].sum() / L[paths[i]].sum() for i in old.index]
    old_flag = np.zeros(n_seg, bool)
    for i in old.index:
        if paths[i] is not None and len(paths[i]):
            old_flag[paths[i]] = True
    new_only = [j + 1 for j, s in enumerate(top['segs']) if not old_flag[s].any()]
    alts = {}
    for sh in [.005, .02]:
        alt, _, _ = select(col, share=sh)
        f2 = seg_flag(alt.head(TOP_N))
        alts[sh] = L[flag & f2].sum() / L[flag].sum()
    dropped = old[np.nan_to_num(np.array(ov)) < .5]
    CMP.append({'기준': col, '기준값': T, '구간 수': len(whole), '구간 합계km': whole['길이m'].sum() / 1000, '가장 긴 구간km': whole['길이m'].max() / 1000, '상위 20 합계km': top['길이m'].sum() / 1000,
                '기존 유지': int((np.nan_to_num(np.array(ov)) >= .5).sum()), '기존 밀림': len(dropped), '새 구간': len(new_only), '새 구간 순위': new_only,
                '밀린 간선': [f"{a} → {b}" for a, b in zip(dropped['출발 정류장'], dropped['도착 정류장'])], '0.5% 기준': alts[.005], '2% 기준': alts[.02]})
    print(f"\n===== {col} : 기준값 {T:,.0f}, 구간 {len(whole)}개({whole['길이m'].sum() / 1000:.1f}km), 기존 상위 {TOP_N} 간선 중 유지 {CMP[-1]['기존 유지']}, 새 구간 {len(new_only)}개")
    print(top[['도로', '시작 부근', '끝 부근', '구', '길이m', '대표값', '최댓값', '간선 수']].round(0).to_string())


def groups_of(top, dist_m=GROUP_M):
    pts = [np.vstack([xy_u[s], xy_v[s]]) for s in top['segs']]
    n = len(top)
    adj = np.zeros((n, n), bool)
    for i in range(n):
        ti = cKDTree(pts[i])
        for j in range(i + 1, n):
            adj[i, j] = ti.query(pts[j])[0].min() <= dist_m
    return connected_components(adj, directed=False)[1]


# ── 누적 혼잡 경로 ──────────────────────────────
seq = load_seq()
ROUTES, GROUPS = {}, {}
xy_of = seq.drop_duplicates('NODE_ID').set_index('NODE_ID')[['경도', '위도']]


def stop_point(i):
    """정류장 좌표. 서울 안 간선이 없어 정류장 목록에 없는 곳(예 : 복정역환승센터4번승강장)은 노선 자료의 좌표를 쓴다."""
    return stop_xy[stop_at[i]] if i in stop_at else np.array(to_tm(xy_of.loc[i, '경도'], xy_of.loc[i, '위도']))


for p in PEAK:
    legacy = find_legacy(seq, '08시' if p == AM else '18시')
    sens = {m: find_routes(seq, p, m) for m in [.3, .4, .5, .6, .7, 1.0]}
    print(f'{p} 하차÷승차 기준별 경로 수 :', {m: len(x) for m, x in sens.items()}, '/ 7016 상명대 통과 :', {m: bool(len(x) and (x[(x['노선'] == '7016') & x['빠지는 정류장'].str.contains('상명대')]).shape[0]) for m, x in sens.items()})
    STATS[f'민감도 {p}'] = {str(m): len(x) for m, x in sens.items()}
    d = sens[MAX_ALIGHT].copy()
    raw_n = len(d)
    seg_lists, cover, road_len, gap_len = [], [], [], []
    for ids in d['ids']:
        parts, straight, covered, gap = [], 0.0, 0.0, 0.0
        for a, b in zip(ids[:-1], ids[1:]):
            la, lb = xy_of.loc[a], xy_of.loc[b]
            ax, ay = to_tm(la['경도'], la['위도'])
            bx, by = to_tm(lb['경도'], lb['위도'])
            m = float(np.hypot(bx - ax, by - ay))
            straight += m
            i = pos_edge.get((a, b))
            if i is not None and ok_edge[i]:
                parts.append(paths[i])
                covered += m
            else:
                gap += m
        segs = np.concatenate(parts) if parts else np.array([], dtype=np.int64)
        seg_lists.append(segs)
        cover.append(covered / straight if straight else 0)
        road_len.append(L[segs].sum())
        gap_len.append(gap)
    d['segs'], d['도로 몫'], d['경로m'] = seg_lists, cover, road_len
    # 표시용 경로 길이 : 도로에 못 올린 간선은 정류장 사이 직선 길이로 채운다. 선별(500m, 경로군 겹침)은 도로 길이(경로m)로 한다
    d['길이m'] = d['경로m'] + np.array(gap_len) if USE_PEAK_CHECK else d['경로m']
    d['도로'] = [road_names(s) if len(s) else '' for s in seg_lists]
    d['구'] = [stop_gu[stop_at[i]] if i in stop_at else '서울 밖' for i in d['빠짐ID']]
    in_seoul = (d['빠짐ID'].isin(stop_at) | seoul_id(d['빠짐ID'])) & (d['시작ID'].isin(stop_at) | seoul_id(d['시작ID']))
    raw7 =d[(d['노선'] == '7016') & d['빠지는 정류장'].str.contains('상명대')]
    STATS[f'7016 도로 전 {p}'] = raw7[['시작 정류장', '빠지는 정류장', '하차', '쌓인 인원', '도로 몫', '경로m', '쌓이는 동안 하차÷승차']].assign(서울안=in_seoul[raw7.index]).round(2).to_dict('records')
    STATS[f'제외 사유 {p}'] = {'도로 몫 부족': int((d['도로 몫'] < MIN_COVER).sum()), '시작이 정류장 목록 밖': int((~d['시작ID'].isin(stop_at)).sum()), '빠짐이 정류장 목록 밖': int((~d['빠짐ID'].isin(stop_at)).sum()),
                            '도로 몫 없음': int(d['도로 몫'].isna().sum()), '경로m 없음': int(d['경로m'].isna().sum()),
                            '목록 밖 예': d.loc[~in_seoul & (d['도로 몫'] >= MIN_COVER), ['노선', '시작 정류장', '시작ID', '빠지는 정류장', '빠짐ID', '하차']].round(0).head(40).to_dict('records'),
                            '좌표 빠진 예': d.loc[d['도로 몫'].isna(), ['노선', '시작 정류장', '빠지는 정류장', '하차']].round(0).to_dict('records')}
    off_road = int((~((d['도로 몫'] >= MIN_COVER) & in_seoul)).sum())     # 좌표가 없어 도로 몫을 못 구한 경로(NaN)도 센다
    short = int(((d['도로 몫'] >= MIN_COVER) & in_seoul & (d['경로m'] < MIN_PATH_M)).sum())
    d = d[(d['도로 몫'] >= MIN_COVER) & in_seoul & (d['경로m'] >= MIN_PATH_M)].reset_index(drop=True)
    ROUTES[p] = d
    by_id = d[d['시작ID'].isin(ID_ONLY) | d['빠짐ID'].isin(ID_ONLY) | ~d['시작ID'].isin(stop_at) | ~d['빠짐ID'].isin(stop_at)]     # 구 경계로만 판정하면 빠지는 경로
    STATS[f'ID로 들어온 경로 {p}'] = by_id.assign(경로m=by_id['길이m'])[['노선', '시작 정류장', '빠지는 정류장', '하차', '쌓인 인원', '빠짐 비율', '도로 몫', '경로m']].round(2).to_dict('records')
    # 경로군 : 빠지는 곳이 가깝고 도로가 겹치는 경로를 묶는다
    ex = np.array([stop_point(i) for i in d['빠짐ID']])
    n = len(d)
    r, c = [], []
    near = cKDTree(ex).query_pairs(DROP_NEAR_M)
    sets = [set(s.tolist()) for s in d['segs']]
    for a, b in near:
        common = sets[a] & sets[b]
        if common and L[list(common)].sum() >= PATH_OVERLAP * min(d['경로m'].iat[a], d['경로m'].iat[b]):
            r.append(a); c.append(b)
    _, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n)), directed=False)
    d['군'] = lab
    rows = []
    for g, part in d.groupby('군'):
        rep = part.loc[part['하차'].idxmax()]
        names_ = part.groupby('빠지는 정류장')['하차'].sum().sort_values(ascending=False)
        rows.append({'빠지는 곳': names_.index[0], '구': rep['구'], '시작(대표 노선)': rep['시작 정류장'], '대표 노선': rep['노선'], '노선 수': part['노선'].nunique(), '노선': ', '.join(sorted(set(part['노선']))),
                     '빠지는 인원': part['하차'].sum(), '쌓인 인원': part['쌓인 인원'].sum(), '빠짐 비율': part['하차'].sum() / part['쌓인 인원'].sum(), '최고 쌓임': part['최고 쌓임'].sum(), '경로m': rep['길이m'], '경유': rep['경유 정류장 수'], '승차 정류장': rep['승차 정류장 수'],
                     '쌓이는 동안 하차÷승차': rep['쌓이는 동안 하차÷승차'], '도로': rep['도로'], '종점 포함': bool(part['종점'].any()), '두 정류장': bool((part['빠짐 방식'] == '두 정류장').any()), '군': g})
    gt = pd.DataFrame(rows).sort_values('빠지는 인원', ascending=False).reset_index(drop=True)
    GROUPS[p] = gt
    STATS[p] = {'02 지점 수': legacy, '찾은 경로': raw_n, '도로 못 올림': off_road, '500m 미만': short, '남은 경로': n, '노선 수': int(d['노선'].nunique()), '경로군': len(gt), '두 정류장 경로': int((d['빠짐 방식'] == '두 정류장').sum()), '종점 경로': int(d['종점'].sum()),
                '경로m 중앙값': float(d['길이m'].median()), '경유 중앙값': float(d['경유 정류장 수'].median()), '15km 초과': int((d['길이m'] > 15000).sum()), '빠짐 100% 초과': int((d['빠짐 비율'] > 1).sum()), '승차 위주 0.3 이하': int((d['쌓이는 동안 하차÷승차'] <= .3).sum())}
    print(f"\n===== 누적 경로 {p} : 02 지점 {legacy}개, 찾은 경로 {raw_n}개, 도로에 못 올림 {off_road}, 500m 미만 {short} → 경로 {n}개({d['노선'].nunique()}노선), 경로군 {len(gt)}개, 두 정류장 {STATS[p]['두 정류장 경로']}, 종점 {STATS[p]['종점 경로']}, 길이 중앙값 {d['경로m'].median():.0f}m")
    print(gt.head(TOP_N)[['빠지는 곳', '구', '시작(대표 노선)', '대표 노선', '노선 수', '빠지는 인원', '쌓인 인원', '빠짐 비율', '경로m', '경유', '승차 정류장', '쌓이는 동안 하차÷승차', '도로', '종점 포함', '두 정류장']].round({'빠지는 인원': 0, '쌓인 인원': 0, '빠짐 비율': 2, '경로m': 0, '쌓이는 동안 하차÷승차': 2}).to_string())
    ex7 = d[(d['노선'] == '7016') & d['빠지는 정류장'].str.contains('상명대')]
    print('7016 상명대 :', ex7[['시작 정류장', '빠지는 정류장', '하차', '쌓인 인원', '빠짐 비율', '승차 정류장 수', '경로m', '쌓이는 동안 하차÷승차']].round(2).to_dict('records'))
    STATS[f'7016 {p}'] = ex7.assign(경로m=ex7['길이m'])[['시작 정류장', '빠지는 정류장', '하차', '쌓인 인원', '최고 쌓임', '빠짐 비율', '승차 정류장 수', '경유 정류장 수', '경로m', '쌓이는 동안 하차÷승차']].round(2).to_dict('records')
    rank_of = {g: i + 1 for i, g in enumerate(gt['군'])}
    STATS[f'ID로 들어온 경로 순위 {p}'] = [rank_of[d.at[i, '군']] for i in by_id.index]
    over = d[d['빠짐 비율'] > 1]
    STATS[f'100% 초과 중 최고 대비 100% 이하 {p}'] = int((over['하차'] <= over['최고 쌓임']).sum())
    STATS[f'도로 못 올린 간선을 직선으로 채운 경로 {p}'] = int((d['길이m'] > d['경로m'] + .5).sum())

# ── 표 조각 ─────────────────────────────────────
if args.tables:
    TB = Path(args.tables)
    TB.mkdir(parents=True, exist_ok=True)


    def md(path, head, rows, right):
        align = ['---:' if i in right else '---' for i in range(len(head))]
        text = '\n'.join(['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join(align) + ' |'] + ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows])
        (TB / path).write_text(text, encoding='utf-8')


    for col, name in zip(ADJ, ['adj08', 'adj18']):
        top = SEL[col].head(TOP_N)
        md(f'{name}.md', ['순위', '도로', '시작 부근 → 끝 부근', '구', '길이', '대표값', '최댓값', '간선 수'],
           [[i + 1, x['도로'], f"{x['시작 부근']} → {x['끝 부근']}", x['구'], f"{x['길이m']:,.0f}m", f"{x['대표값']:,.0f}", f"{x['최댓값']:,.0f}", x['간선 수']] for i, x in top.iterrows()], {0, 4, 5, 6, 7})
        lab = groups_of(top)
        sizes = pd.Series(lab).value_counts()
        rows = []
        for g in sizes[sizes >= 2].index:
            part = top[lab == g]
            rows.append([col.split()[1], len(part), f"{part['대표값'].sum():,.0f}", ' / '.join(f"{a} {b} → {c}" for a, b, c in zip(part['도로'], part['시작 부근'], part['끝 부근']))])
        (TB / f'{name}_groups.json').write_text(json.dumps({'묶음': int(lab.max() + 1), '2개 이상': rows, '300m': int(groups_of(top, 300).max() + 1), '1000m': int(groups_of(top, 1000).max() + 1)}, ensure_ascii=False), encoding='utf-8')
    for col, name in zip(PASS[:2], ['pass06', 'pass16']):
        top = SEL[col].head(TOP_N)
        tv = load[TURNS[col]][top['peak'].to_numpy()]
        md(f'{name}.md', ['순위', '도로', '시작 부근 → 끝 부근', '구', '길이', '대표값', '운행', '대당'],
           [[i + 1, x['도로'], f"{x['시작 부근']} → {x['끝 부근']}", x['구'], f"{x['길이m']:,.0f}m", f"{x['대표값']:,.0f}", f'{t_:,.0f}', f"{x['대표값'] / t_:.1f}"] for (i, x), t_ in zip(top.iterrows(), tv)], {0, 4, 5, 6, 7})
    md('cmp.md', ['기준', '기준값', '100m 이상 구간', '구간 합계', '가장 긴 구간', '기존 상위 20 간선 유지', '새 구간(상위 20 중)', '2% 기준에 포함', '0.5% 기준에 포함'],
       [[c['기준'], f"{c['기준값']:,.0f}", f"{c['구간 수']}개", f"{c['구간 합계km']:.1f}km", f"{c['가장 긴 구간km']:.1f}km", f"{c['기존 유지']}개", f"{c['새 구간']}개", f"{c['2% 기준']:.0%}", f"{c['0.5% 기준']:.0%}"] for c in CMP], {1, 2, 3, 4, 5, 6, 7, 8})
    for p, name in zip(PEAK, ['path08', 'path18']):
        gt = GROUPS[p].head(TOP_N)
        md(f'{name}.md', ['순위', '빠지는 곳', '구', '시작(대표 노선)', '대표 노선', '노선 수', '빠지는 인원', '쌓인 인원', '빠짐 비율', '경로 길이', '경유', '주요 도로', '비고'],
           [[i + 1, x['빠지는 곳'], x['구'], x['시작(대표 노선)'], x['대표 노선'], x['노선 수'], f"{x['빠지는 인원']:,.0f}", f"{x['쌓인 인원']:,.0f}", f"{min(x['빠짐 비율'], 1):.0%}", f"{x['경로m'] / 1000:.1f}km", x['경유'], x['도로'],
             ' '.join(t for t, f in [('종점', x['종점 포함']), ('두 정류장', x['두 정류장'])] + ([] if args.legacy else [('100% 초과', x['빠짐 비율'] > 1)]) if f) or ''] for i, x in gt.iterrows()], {0, 5, 6, 7, 8, 9, 10})
        if not args.legacy:   # 새 기준 표는 빠짐 비율을 100%로 자르지 않고 실제 값을 적는다
            text = (TB / f'{name}.md').read_text(encoding='utf-8').splitlines()
            for row, (_, x) in zip(range(2, len(text)), gt.iterrows()):
                cells = text[row].split(' | ')
                cells[8] = f"{x['빠짐 비율']:.0%}"
                if USE_PEAK_CHECK:   # 최고점 뒤 검사판은 최고로 쌓인 인원 대비 빠지는 몫도 적는다
                    cells.insert(9, f"{x['빠지는 인원'] / x['최고 쌓임']:.0%}")
                text[row] = ' | '.join(cells)
            if USE_PEAK_CHECK:
                for row, cell in ((0, '최고 쌓임 대비'), (1, '---:')):
                    cells = text[row].split(' | ')
                    cells.insert(9, cell)
                    text[row] = ' | '.join(cells)
            (TB / f'{name}.md').write_text('\n'.join(text), encoding='utf-8')
    # 앞선 새 경로 8건의 피할 간선이 새 상위 구간에 드는지
    eight = [('08시', '독산고개', '구로디지털단지역'), ('08시', '길음뉴타운', '미아리고개.미아리예술극장'), ('08시', '우신고등학교', '온수역'), ('18시', '신분당선강남역', '지하철2호선강남역'),
             ('18시', '구로디지털단지역', '문성초등학교'), ('18시', '삼선교.한성대학교.조소앙활동터', '돈암사거리.성신여대입구'), ('18시', '교육개발원입구', '양재역.서초문화예술회관'), ('18시', '신사역.푸른저축은행', '논현역')]
    rows = []
    band = {'08시': AM, '18시': PM}   # 후보는 08시·18시 간선으로 골랐고, 지금 기준 시간의 상위 구간과 대조한다
    for h, a, b in eight:
        f = seg_flag(SEL[f'승하차 {band[h]}'].head(TOP_N))
        cand = net[(net['출발 정류장'] == a) & (net['도착 정류장'] == b)]
        cand = cand.loc[cand[f'승하차 {band[h]}'].idxmax()] if len(cand) else None
        if cand is None:
            rows.append([h, f'{a} → {b}', '–', '찾지 못함'])
            continue
        p_ = paths[cand.name]
        share = L[p_][f[p_]].sum() / L[p_].sum() if p_ is not None and len(p_) else 0
        rows.append([h, f'{a} → {b}', f'{share:.0%}', '상위 구간 안' if share >= .5 else '상위 구간 밖'])
    md('eight.md', ['시간', '피할 간선', '새 상위 20 구간에 든 몫', '판정'], rows, {2})
    STATS['CMP'] = [{k: v for k, v in c.items()} for c in CMP]
    STATS['승하차 합'] = {c: float(net[c].sum()) for c in ADJ}
    # 판끼리 상위 20개 구간이 겹치는 길이를 잴 수 있게 조각 번호와 길이를 남긴다
    (TB / 'top_segs.json').write_text(json.dumps({c: {str(int(s)): float(L[s]) for s in np.flatnonzero(seg_flag(SEL[c].head(TOP_N)))} for c in ADJ + PASS[:2]}), encoding='utf-8')
    (TB / 'stats.json').write_text(json.dumps(STATS, ensure_ascii=False, indent=1, default=float), encoding='utf-8')
    print('표 :', TB)

# ── 그림 ────────────────────────────────────────
if args.figs:
    os.environ.setdefault('MPLCONFIGDIR', str(WORK / 'mplconfig'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.ticker
    from matplotlib.collections import LineCollection

    FIG = Path(args.figs)
    FIG.mkdir(parents=True, exist_ok=True)
    INK, MUTED, GRID, SURFACE = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
    BLUE, ORANGE = '#2a78d6', '#eb6834'
    plt.rcParams.update({'font.family': 'Malgun Gothic', 'axes.unicode_minus': False, 'font.size': 10, 'axes.edgecolor': GRID, 'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED,
                         'axes.titlesize': 11.5, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 150, 'savefig.bbox': 'tight'})
    bg = np.flatnonzero(used)
    # 서울 안 정류장 범위로 자른다(도로 그림이 한쪽으로 길게 늘어나는 것을 막는다)
    xs, ys = stop_xy[:, 0], stop_xy[:, 1]
    box = (np.percentile(xs, .1) - 1500, np.percentile(xs, 99.9) + 1500, np.percentile(ys, .1) - 1500, np.percentile(ys, 99.9) + 1500)


    def base(ax, title):
        ax.add_collection(LineCollection(np.stack([xy_u[bg], xy_v[bg]], 1), colors='#dcdbd7', linewidths=.35))
        ax.set_xlim(box[0], box[1]); ax.set_ylim(box[2], box[3])
        ax.set_aspect('equal')
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(title)


    def seg_panels(cols, titles, fname, suptitle):
        fig, axes = plt.subplots(1, 2, figsize=(11, 6.2))
        for ax, col, title in zip(axes, cols, titles):
            base(ax, title)
            top = SEL[col].head(TOP_N)
            for i, x in top.iterrows():
                s = x['segs']
                ax.add_collection(LineCollection(np.stack([xy_u[s], xy_v[s]], 1), colors=ORANGE, linewidths=2))
                if i < 10:
                    ax.annotate(str(i + 1), x['mid'], fontsize=8.5, color=INK, fontweight='bold', xytext=(3, 3), textcoords='offset points',
                                bbox=dict(boxstyle='round,pad=0.12', fc=SURFACE, ec='none', alpha=.85))
        fig.suptitle(suptitle, x=.02, ha='left', fontweight='bold', fontsize=12.5)
        fig.tight_layout(rect=(0, 0, 1, .95))
        fig.savefig(FIG / fname)
        plt.close(fig)


    seg_panels(ADJ, [f'{AM} 상위 20개 구간', f'{PM} 상위 20개 구간'], 'fig_adjacent.png', '인접 혼잡 구간 : 승하차를 도로 조각에 합쳐 고른 곳 (숫자는 순위)')
    seg_panels(PASS[:2], ['06–09시 상위 20개 구간', f'{PASS_PM} 상위 20개 구간'], 'fig_pass.png', '통과 인원 구간 : 아침에는 도심 쪽, 저녁에는 외곽 쪽 도로축이 올라온다')

    fig, axes = plt.subplots(1, 2, figsize=(11, 6.2))
    OFFSETS = [(4, 4), (-11, 4), (4, -12), (-11, -12), (14, 12), (-20, 12), (14, -20), (-20, -20), (24, 0), (-30, 0), (0, 26), (0, -30), (30, 24), (-36, 24), (30, -34), (-36, -34)]
    for ax, p in zip(axes, PEAK):
        base(ax, f'{p} 상위 20개 경로군(대표 노선)')
        placed = []
        gt, d = GROUPS[p].head(TOP_N), ROUTES[p]
        for i, x in gt.iterrows():
            part = d[d['군'] == x['군']]
            rep = part.loc[part['하차'].idxmax()]
            s = rep['segs']
            ax.add_collection(LineCollection(np.stack([xy_u[s], xy_v[s]], 1), colors=BLUE, linewidths=1.6))
            ax.scatter(*stop_point(rep['빠짐ID']), s=34, color=ORANGE, marker='s', edgecolor=SURFACE, lw=.8, zorder=5)
            if i < 10:
                # 빠지는 곳이 몰린 지역에서 순위 숫자끼리 가리지 않게, 비어 있는 방향을 골라 적는다
                at = stop_point(rep['빠짐ID'])
                px = ax.transData.transform(at)
                off = next(((dx, dy) for dx, dy in OFFSETS if all(np.hypot(*(px + np.array([dx, dy]) * fig.dpi / 72 - q)) > 15 for q in placed)), OFFSETS[-1])
                placed.append(px + np.array(off) * fig.dpi / 72)
                far = np.hypot(*off) > 12
                ax.annotate(str(i + 1), at, fontsize=8.5, color=INK, fontweight='bold', xytext=off, textcoords='offset points', arrowprops=dict(arrowstyle='-', color=MUTED, lw=.6, shrinkA=0, shrinkB=2) if far else None,
                            bbox=dict(boxstyle='round,pad=0.12', fc=SURFACE, ec='none', alpha=.85))
    axes[0].plot([], [], color=BLUE, lw=2, label='경로(쌓임 시작 → 빠지는 곳)' if USE_PEAK_CHECK else '쌓이는 경로')
    axes[0].scatter([], [], s=34, color=ORANGE, marker='s', label='빠지는 곳')
    axes[0].legend(loc='lower left', frameon=False)
    fig.suptitle('누적 혼잡 경로 : 승차 위주로 쌓여 한번에 빠지는 경로 (숫자는 1–10위)' if USE_PEAK_CHECK else '누적 혼잡 경로 : 승차 위주로 쌓여 한번에 빠지는 경로 (숫자는 빠지는 인원 순위)', x=.02, ha='left', fontweight='bold', fontsize=12.5)
    fig.tight_layout(rect=(0, 0, 1, .95))
    fig.savefig(FIG / 'fig_paths.png')
    plt.close(fig)

    for p in PEAK:
        gt, d = GROUPS[p].head(6), ROUTES[p]
        fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.2))
        for ax, (_, x) in zip(axes.ravel(), gt.iterrows()):
            part = d[d['군'] == x['군']]
            rep = part.loc[part['하차'].idxmax()]
            r = seq[seq['ROUTE_ID'] == rep['ROUTE_ID']].sort_values('STTN_SN').reset_index(drop=True)
            b, a = r[f'승차 {p}'].to_numpy(), r[f'하차 {p}'].to_numpy()
            load_ = np.cumsum(b - a)
            s, e = int(rep['시작순번']), int(rep['끝순번'])
            lo, hi = max(0, s - 4), min(len(r) - 1, e + 4)
            xs_ = np.arange(lo, hi + 1)
            ax.axvspan(s - .5, int(rep['피크순번']) - .5, color=BLUE, alpha=.10, lw=0)
            ax.bar(xs_, a[lo:hi + 1], width=.7, color=ORANGE, label='정류장 하차')
            base_ = load_[s - 1] if s > 0 else 0
            ax.plot(xs_, load_[lo:hi + 1] - base_, color=BLUE, lw=2, marker='o', ms=3.5, label='누적(쌓이기 시작 = 0)')
            ax.axhline(0, color=GRID, lw=1)
            ax.set_title(f"{rep['노선']} → {rep['빠지는 정류장'][:16]}", fontsize=10)
            ax.set_xlabel('노선 정류장 순서', fontsize=9)
            ax.set_ylabel('명/일', fontsize=9)
            ax.grid(axis='y', color=GRID, lw=.7)
            ax.tick_params(length=0, labelsize=8.5)
            ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='upper right', bbox_to_anchor=(.99, .99), ncol=2, frameon=False, fontsize=9)
        fig.suptitle(f'{p} 상위 6개 경로군의 대표 노선 : 파란 칸은 쌓이는 구간, 막대는 정류장 하차' if USE_PEAK_CHECK else f'{p} 상위 경로군의 대표 노선 : 파란 칸에서 쌓이고 뒤에서 한번에 빠진다', x=.02, ha='left', fontweight='bold', fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .95))
        fig.savefig(FIG / f'fig_curves_{p[:2]}.png')
        plt.close(fig)
    print('그림 :', FIG)

# ── 지도 ────────────────────────────────────────
if args.map:
    import folium
    from dotenv import load_dotenv

    load_dotenv(P2 / '.env')
    carto = (os.environ.get('CARTO_KEY') or os.environ.get('CARTO_KEYS') or '').strip().strip('"').strip("'")
    if not carto:
        sys.exit('p2/.env에 CARTO 키가 없어 지도를 만들지 않았다')
    fmap = folium.Map(location=[37.55, 126.98], zoom_start=12, tiles=None)
    folium.TileLayer(tiles=f'https://basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={carto}', attr='&copy; OpenStreetMap contributors &copy; CARTO', name='지도', control=False).add_to(fmap)


    def ll(xy):
        lon, lat = to_lonlat(xy[..., 0], xy[..., 1])
        return np.round(np.stack([lon, lat], -1), 5)


    def rank_icon(i, color, angle=None):
        arrow = f"<span style='display:inline-block;transform:rotate({-angle:.0f}deg);margin-left:2px'>&#10148;</span>" if angle is not None else ''
        return folium.DivIcon(html=f"<div style='font:700 11px Malgun Gothic,sans-serif;color:#fff;background:{color};border-radius:9px;padding:0 5px;white-space:nowrap;display:inline-block;line-height:17px'>{i}{arrow}</div>", icon_size=(44, 18), icon_anchor=(10, 9))


    def seg_layer(col, name, color, unit, show, turn=None):
        grp = folium.FeatureGroup(name=name, show=show)
        for i, x in SEL[col].head(TOP_N).iterrows():
            s = x['segs']
            coords = ll(np.stack([xy_u[s], xy_v[s]], 1)).tolist()
            tip = f"<b>{i + 1}위 {x['도로']}</b><br>{x['시작 부근']} → {x['끝 부근']}<br>길이 {x['길이m']:,.0f}m · 대표값 {x['대표값']:,.0f}{unit} · 최댓값 {x['최댓값']:,.0f}<br>대표 지점을 지나는 간선 {x['간선 수']}개"
            if turn:
                tv = load[turn][x['peak']]
                tip += f"<br>운행 {tv:,.0f}회 · 대당 {x['대표값'] / tv:.1f}명" if tv > 0 else ''
            folium.GeoJson({'type': 'Feature', 'properties': {}, 'geometry': {'type': 'MultiLineString', 'coordinates': coords}},
                           style_function=lambda _, c=color: {'color': c, 'weight': 5, 'opacity': .85}, tooltip=folium.Tooltip(tip)).add_to(grp)
            lat_lon = ll(np.asarray(x['mid']))
            folium.Marker([lat_lon[1], lat_lon[0]], icon=rank_icon(i + 1, color, x['heading']), tooltip=folium.Tooltip(tip)).add_to(grp)
        grp.add_to(fmap)


    def path_layer(p, name, show):
        grp = folium.FeatureGroup(name=name, show=show)
        gt, d = GROUPS[p].head(TOP_N), ROUTES[p]
        for i, x in gt.iterrows():
            part = d[d['군'] == x['군']].sort_values('하차', ascending=False)
            rep = part.iloc[0]
            for _, y in part.iloc[1:].iterrows():
                folium.PolyLine(ll(np.vstack([xy_u[y['segs']], xy_v[y['segs'][-1:]]]))[:, ::-1].tolist(), color='#7fb2e8', weight=2, opacity=.7,
                                tooltip=f"{y['노선']} : {y['시작 정류장']} → {y['빠지는 정류장']} (빠짐 {y['하차']:,.0f}명, 쌓임 {y['쌓인 인원']:,.0f}명)").add_to(grp)
            tip = (f"<b>{i + 1}위 {x['빠지는 곳']}</b> ({x['구']})<br>시작 : {x['시작(대표 노선)']} · 대표 노선 {x['대표 노선']}<br>빠지는 인원 {x['빠지는 인원']:,.0f}명 · 쌓인 인원 {x['쌓인 인원']:,.0f}명 · 빠짐 {(min(x['빠짐 비율'], 1) if args.legacy else x['빠짐 비율']):.0%}"
                   f"<br>경로 {x['경로m'] / 1000:.1f}km · 경유 {x['경유']}개 · {x['도로']}<br>노선 {x['노선 수']}개 : {x['노선']}")
            folium.PolyLine(ll(np.vstack([xy_u[rep['segs']], xy_v[rep['segs'][-1:]]]))[:, ::-1].tolist(), color='#2a78d6', weight=4.5, opacity=.9, tooltip=folium.Tooltip(tip)).add_to(grp)
            a, b = stop_point(rep['시작ID']), stop_point(rep['빠짐ID'])
            la, lb = ll(a), ll(b)
            folium.CircleMarker([la[1], la[0]], radius=6, color='#fff', weight=1.5, fill=True, fill_color='#2a78d6', fill_opacity=1, tooltip=f"시작 : {rep['시작 정류장']} ({rep['노선']})").add_to(grp)
            folium.Marker([lb[1], lb[0]], icon=rank_icon(i + 1, '#eb6834'), tooltip=folium.Tooltip(tip)).add_to(grp)
        grp.add_to(fmap)


    path_layer(AM, f'누적 혼잡 경로 {AM} (상위 20개 경로군)', True)
    path_layer(PM, f'누적 혼잡 경로 {PM} (상위 20개 경로군)', False)
    seg_layer(ADJ[0], f'인접 혼잡 구간 {AM} (상위 20개)', '#c2410c', '명', False)
    seg_layer(ADJ[1], f'인접 혼잡 구간 {PM} (상위 20개)', '#7c3aed', '명', False)
    seg_layer(PASS[0], '통과 인원 구간 06–09시 (상위 20개)', '#0f766e', '명', False, TURNS[PASS[0]])
    seg_layer(PASS[1], f'통과 인원 구간 {PASS_PM} (상위 20개)', '#b45309', '명', False, TURNS[PASS[1]])
    folium.LayerControl(collapsed=False).add_to(fmap)
    legend = """<div style="position:fixed;left:12px;bottom:20px;z-index:9999;background:#fff;border:1px solid #ccc;border-radius:6px;padding:8px 11px;font:12px Malgun Gothic,sans-serif;line-height:1.55;max-width:320px">
    <b>도로 기준 혼잡 지도</b> (2022년 4월 30일 평균, 명/일)<br>
    <b>누적 경로</b> : 파란 원에서 쌓이기 시작해 주황 숫자에서 빠진다. 굵은 선은 대표 노선, 옅은 선은 같은 경로군의 다른 노선<br>
    <b>인접 구간·통과 인원 구간</b> : 숫자는 순위, 화살표는 방향<br>오른쪽 위에서 층을 켜고 끈다. 선이나 표시에 마우스를 올리면 값이 나온다
    </div>"""
    fmap.get_root().html.add_child(folium.Element(legend))
    map_path = OUT / ('도로기준_혼잡구간_경로_지도.html' if args.legacy else '도로기준_혼잡구간_경로_지도_06-09_17-20.html' if args.no_seoul_id else '도로기준_혼잡구간_경로_지도_06-09_17-20_서울ID포함.html' if args.no_peak_check else '도로기준_혼잡구간_경로_지도_06-09_17-20_최고점검사.html')
    fmap.save(map_path)
    print(f'지도 : {map_path.name} ({map_path.stat().st_size / 1e6:.1f}MB)')
