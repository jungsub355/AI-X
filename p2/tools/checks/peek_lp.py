"""생활인구 2022년 4월 파일의 기준일·시간대·행정동코드 값 확인. 파일은 쓰지 않는다."""
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
RAW = Path(__file__).resolve().parents[2] / 'rawfiles'
with zipfile.ZipFile(RAW / 'LOCAL_PEOPLE_DONG_2022_상반기.zip') as z, z.open('LOCAL_PEOPLE_DONG_202204.csv') as f:
    lp = pd.read_csv(f, encoding='utf-8-sig', usecols=['기준일ID', '시간대구분', '행정동코드', '총생활인구수'],
                     dtype={'행정동코드': str})
print(lp.dtypes.to_dict())
print('행 수', len(lp))
for col in ['기준일ID', '시간대구분']:
    u = sorted(lp[col].unique())
    print(col, len(u), u[:5], '...', u[-5:])
print('행정동코드', lp['행정동코드'].nunique(), sorted(lp['행정동코드'].unique())[:5])
print(lp.groupby('기준일ID').size().describe())
