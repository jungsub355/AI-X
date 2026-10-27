"""Q8(도로 차로-km 밀도와 지연)을 평일 지연 지수로 다시 계산해, 지금 노트북 값(모든 요일)과 비교한다.

도로 자료 읽기는 노트북 15-6절, 구 면적은 14-1절과 같은 계산이다. 지연 지수는 q4_weekday_test.py의 함수를 쓴다.
행정동 경계는 노트북과 같은 위치(AI-X/p1/rawfiles/)에서 읽는다. 파일은 쓰지 않는다.
"""
import io
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from q4_weekday_test import ALL_DAYS, GU, WEEKDAYS, delay_table, load_mv_all

AIX = Path(__file__).resolve().parents[3]
ROAD_ZIP = AIX / 'p2' / 'rawfiles' / '2022년말_기준_도로현황조서(원본)_최종.zip'
GEO_PATH = AIX / 'p1' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson'
M_PER_LON, M_PER_LAT = 88_200, 111_000   # 노트북 9-2절의 미터 근사
XNS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
       'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
LANE_COLS = {'D': 2, 'E': 4, 'F': 6, 'G': 8, 'H': 10}   # 2차로 이하, 4·6·8차로, 10차로 이상 (B 연장, C 포장도 소계)


def xlsx_sheet_rows(data, sheet_name):
    """xlsx 바이트에서 시트 하나의 행을 {열 문자: 값} 목록으로 읽는다(노트북 15-6절과 같음)."""
    book = zipfile.ZipFile(io.BytesIO(data))
    shared = [''.join(t.text or '' for t in si.iter(f'{{{XNS["m"]}}}t'))
              for si in ET.fromstring(book.read('xl/sharedStrings.xml')).findall('m:si', XNS)]
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(book.read('xl/_rels/workbook.xml.rels'))}
    sheet = next(s for s in ET.fromstring(book.read('xl/workbook.xml')).find('m:sheets', XNS) if s.get('name') == sheet_name)
    path = 'xl/' + rels[sheet.get(f'{{{XNS["r"]}}}id')].lstrip('/').removeprefix('xl/')
    rows = []
    for row in ET.fromstring(book.read(path)).iter(f'{{{XNS["m"]}}}row'):
        cells = {}
        for c in row.findall('m:c', XNS):
            v = c.find('m:v', XNS)
            text = v.text if v is not None else ''.join(t.text or '' for t in c.iter(f'{{{XNS["m"]}}}t'))
            cells[re.match(r'[A-Z]+', c.get('r')).group()] = shared[int(text)] if c.get('t') == 's' else text
        rows.append(cells)
    return rows


def zip_member(archive, keyword):
    """zip 안 파일 가운데 이름(cp949)에 keyword가 들어간 파일을 읽는다."""
    for info in archive.infolist():
        name = info.filename if info.flag_bits & 0x800 else info.filename.encode('cp437').decode('cp949')
        if keyword in name:
            return archive.read(info)
    raise KeyError(keyword)


def ring_area_km2(ring):
    x, y = ring[:, 0] * M_PER_LON, ring[:, 1] * M_PER_LAT
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2 / 1e6


def gu_area_km2():
    """노트북 14-1절과 같이 행정동 경계 다각형 면적을 구별로 더한다."""
    geo = json.loads(GEO_PATH.read_text(encoding='utf-8'))
    polys = []
    for feat in geo['features']:
        geom = feat['geometry']
        for rings in (geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]):
            polys.append((feat['properties']['adm_nm'], [np.asarray(ring, dtype=float) for ring in rings]))
    dong_area = pd.Series([ring_area_km2(rings[0]) - sum(ring_area_km2(h) for h in rings[1:]) for _, rings in polys],
                          index=[name for name, _ in polys]).groupby(level=0).sum()
    return dong_area.groupby(dong_area.index.str.split().str[1]).sum().reindex(GU)


def road_table():
    """노트북 15-6절과 같이 도로현황조서의 서울 특별시도·구도 차로별 연장을 구별로 모은다."""
    rows = []
    with zipfile.ZipFile(ROAD_ZIP) as archive:
        for kind, keyword in [('특별시도', '특별광역시도_현황'), ('구도', '구도_현황')]:
            for cells in xlsx_sheet_rows(zip_member(archive, keyword), '서울특별시'):
                if cells.get('A', '').strip() in GU:
                    rows.append({'자치구': cells['A'].strip(), '구분': kind, '연장m': float(cells['B']),
                                 '차로m': sum(float(cells.get(col) or 0) * lanes for col, lanes in LANE_COLS.items())})
    rows = pd.DataFrame(rows)
    print('구분별 구 수 :', rows.groupby('구분').size().to_dict(),
          '/ 연장(km) :', (rows.groupby('구분')['연장m'].sum() / 1000).round(0).to_dict())
    road = rows.groupby('자치구')[['연장m', '차로m']].sum().reindex(GU)
    road['차로km/km²'] = road['차로m'] / 1000 / gu_area_km2()
    return road


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    road = road_table()
    dens = road['차로km/km²']
    print('차로-km 밀도 상위 3 :', dens.nlargest(3).round(1).to_dict(), '/ 하위 3 :', dens.nsmallest(3).round(1).to_dict(),
          f"/ 강동 {dens['강동구']:.1f}")

    mv_all = load_mv_all()
    kinds = {}
    for name, days in [('모든 요일', ALL_DAYS), ('평일', WEEKDAYS)]:
        r = road.join(delay_table(mv_all, days)[3])
        print(f'\n[{name}]')
        for col in ['출근 지연', '퇴근 지연']:
            rho, p = stats.spearmanr(r['차로km/km²'], r[col])
            print(f'  차로-km 밀도 vs {col} : Spearman ρ = {rho:.2f}, p = {p:.4f}')
        wide, slow = r['차로km/km²'] >= r['차로km/km²'].median(), r['퇴근 지연'] >= r['퇴근 지연'].median()
        r['유형'] = np.select([wide & slow, wide & ~slow, ~wide & slow],
                            ['도로 넓음 · 퇴근 지연 큼', '도로 넓음 · 퇴근 지연 작음', '도로 좁음 · 퇴근 지연 큼'], '도로 좁음 · 퇴근 지연 작음')
        for kind, d in r.groupby('유형'):
            print(f"  {kind} : {', '.join(d.index)}")
        print('  출근 때 이동 시간이 가장 많이 줄어드는 구(출근 지연 하위 5) :', r['출근 지연'].nsmallest(5).round(3).to_dict())
        print(f"  강동 : 퇴근 지연 {r.loc['강동구', '퇴근 지연']:.3f}, {r.loc['강동구', '유형']}")
        kinds[name] = r['유형']

    moved = kinds['모든 요일'] != kinds['평일']
    print('\n유형이 바뀐 구 :', {g: f"{kinds['모든 요일'][g]} → {kinds['평일'][g]}" for g in moved[moved].index} or '없음')


if __name__ == '__main__':
    main()
