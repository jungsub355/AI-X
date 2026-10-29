import sys, zipfile
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
R = Path(sys.argv[1])
z = R / '2022년말_기준_도로현황조서(원본)_최종.zip'
with zipfile.ZipFile(z) as f:
    print('zip 손상 검사 :', f.testzip() or '이상 없음', '/ 파일', len(f.infolist()), '개')
    for i in f.infolist()[:8]:
        n = i.filename if i.flag_bits & 0x800 else i.filename.encode('cp437').decode('cp949', 'replace')
        print(f'  {i.file_size:>11,}  {n}')
for enc in ['utf-8-sig', 'cp949']:
    try:
        s = pd.read_csv(R / 'CARD_SUBWAY_MONTH_2022.csv', encoding=enc, index_col=False); break
    except UnicodeDecodeError: pass
else:
    sys.exit('지하철 : CARD_SUBWAY_MONTH_2022.csv를 utf-8-sig·cp949 어느 쪽으로도 읽지 못했다(손상 또는 다른 인코딩)')
print('지하철 :', enc, s.shape, list(s.columns)[:6])
d = s['사용일자'].astype(str)
apr = s[d.str.startswith('202204')]
print('  날짜 범위', d.min(), '~', d.max(), '/ 2022-04 행', len(apr), '/ 4월 역 수', apr['역명'].nunique(),
      '(노선·역 조합', apr[['노선명', '역명']].drop_duplicates().shape[0], ')')
t = pd.read_csv(R / '전국도시철도역사정보표준데이터.csv', encoding='utf-8-sig')
print('표준데이터 :', t.shape, '/ 좌표 빈칸', t['역위도'].isna().sum(), '/ 기준일', t['데이터기준일자'].min(), '~', t['데이터기준일자'].max())
print('  운영기관', t['운영기관명'].nunique(), '곳, 예:', t[['역사명', '노선명', '역위도', '역경도']].head(2).to_dict('records'))
