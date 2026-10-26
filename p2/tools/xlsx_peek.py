"""zip 안의 xlsx 하나를 표준 라이브러리로 읽어 시트 목록과 앞부분 행을 보여 준다(openpyxl 없이)."""
import io
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}


def member_name(info):
    return info.filename if info.flag_bits & 0x800 else info.filename.encode('cp437').decode('cp949', errors='replace')


def col_index(ref):
    letters = re.match(r'[A-Z]+', ref).group()
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(data):
    """{시트 이름: [[셀 값, ...], ...]}"""
    z = zipfile.ZipFile(io.BytesIO(data))
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            shared.append(''.join(t.text or '' for t in si.iter(f'{{{NS["m"]}}}t')))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    target = {r.get('Id'): r.get('Target') for r in rels}
    sheets = {}
    for s in wb.find('m:sheets', NS):
        path = target[s.get(f'{{{NS["r"]}}}id')]
        path = 'xl/' + path.lstrip('/').removeprefix('xl/')
        rows = []
        for row in ET.fromstring(z.read(path)).iter(f'{{{NS["m"]}}}row'):
            vals = {}
            for c in row.findall('m:c', NS):
                v = c.find('m:v', NS)
                text = v.text if v is not None else ''.join(t.text or '' for t in c.iter(f'{{{NS["m"]}}}t'))
                if c.get('t') == 's' and text is not None:
                    text = shared[int(text)]
                vals[col_index(c.get('r'))] = text
            rows.append([vals.get(i, '') for i in range(max(vals) + 1)] if vals else [])
        sheets[s.get('name')] = rows
    return sheets


if __name__ == '__main__':
    zpath, pattern = Path(sys.argv[1]), sys.argv[2]
    n_rows = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    with zipfile.ZipFile(zpath) as z:
        info = next(i for i in z.infolist() if pattern in member_name(i))
        print('파일 :', member_name(info))
        for name, rows in read_xlsx(z.read(info)).items():
            print(f'== 시트 {name} ({len(rows)}행)')
            for r in rows[:n_rows]:
                print(' | '.join(str(x) for x in r[:20]))
