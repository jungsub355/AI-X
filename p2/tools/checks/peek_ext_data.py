"""02 노트북에 쓸 외부 자료의 구성 확인 : 생활인구 zip 목록·열, 정류소 위치·노선별 정류소 CSV 열, 행정동 경계 속성.

파일은 쓰지 않는다.
"""
import io
import json
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
AIX = Path(__file__).resolve().parents[3]
RAW = AIX / 'p2' / 'rawfiles'


def head(raw, n=3):
    for enc in ('utf-8-sig', 'cp949'):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text, enc = raw.decode('utf-8', 'replace'), 'utf-8(replace)'
    print(f'  인코딩 {enc}')
    for line in text.splitlines()[:n]:
        print('  ', line[:400])


with zipfile.ZipFile(RAW / 'LOCAL_PEOPLE_DONG_2022_상반기.zip') as z:
    infos = z.infolist()
    print(f'생활인구 zip : 파일 {len(infos)}개')
    for info in infos[:12]:
        name = info.filename if info.flag_bits & 0x800 else info.filename.encode('cp437').decode('cp949', 'replace')
        print(f'  {name}  {info.file_size / 1e6:.1f}MB')
    first = next(i for i in infos if not i.is_dir())
    with z.open(first) as f:
        head(f.read(4000))

for name in ['2022년각월1일기준_서울시버스정류소위치정보.csv', '2022년각월1일기준_서울시노선별정류소정보.csv']:
    print(f'\n{name}')
    with open(RAW / name, 'rb') as f:
        head(f.read(4000), 4)

geo = json.loads((AIX / 'p1' / 'rawfiles' / 'seoul_hangjeongdong_20190403.geojson').read_text(encoding='utf-8'))
print('\n행정동 경계 :', len(geo['features']), '개, 속성 예 :', geo['features'][0]['properties'])
