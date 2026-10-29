"""내려받은 파일 구성 확인 : 도로현황조서 zip 목록, 지하철 2022 CSV 앞부분과 4월 역 수."""
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
pd.set_option('display.width', 200)

with zipfile.ZipFile(Path(__file__).resolve().parents[2] / 'rawfiles' / '2022년말_기준_도로현황조서(원본)_최종.zip') as z:
    for info in z.infolist():
        name = info.filename
        if not info.flag_bits & 0x800:          # UTF-8 표시가 없으면 cp949로 다시 읽는다
            name = name.encode('cp437').decode('cp949', errors='replace')
        print(f'{info.file_size:>12,}  {name}')

sub = Path(__file__).resolve().parents[2] / 'rawfiles' / 'CARD_SUBWAY_MONTH_2022.csv'
raw = sub.read_bytes()[:400]
for enc in ['utf-8-sig', 'cp949']:
    try:
        print(enc, '→', raw.decode(enc).splitlines()[:3])
        break
    except UnicodeDecodeError:
        pass
