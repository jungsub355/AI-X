"""OA-21220 2022년 4월 운행횟수 zip을 받고 형식만 본다. 인증서 검증은 urllib 기본값(켜짐)을 쓰고, .go.kr이 아니면 저장하지 않는다."""
import io
import ssl
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parents[2] / 'rawfiles' / 'tpss_sta_route_hturn_202204.zip'
URL = 'https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false'
DATA = {'infId': 'OA-21220', 'seqNo': '', 'seq': '2204', 'infSeq': '3'}
REF = 'https://data.seoul.go.kr/dataList/OA-21220/S/1/datasetView.do'

if OUT.exists():
    print(f'이미 있음 : {OUT} ({OUT.stat().st_size:,} bytes)')
else:
    req = urllib.request.Request(URL, data=urllib.parse.urlencode(DATA).encode(), method='POST',
                                 headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'Referer': REF})
    with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=300) as r:
        host = urllib.parse.urlparse(r.geturl()).hostname
        print(f'최종 주소 : {r.geturl()}\n호스트 {host}, 상태 {r.status}, 형식 {r.headers.get("Content-Type")}, 첨부 이름 {r.headers.get("Content-Disposition")}')
        if not host.endswith('.go.kr'):
            sys.exit('호스트가 .go.kr이 아니라 저장하지 않는다')
        tmp = OUT.with_suffix('.part')
        with open(tmp, 'wb') as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    tmp.replace(OUT)
    print(f'저장 : {OUT} ({OUT.stat().st_size:,} bytes)')

with zipfile.ZipFile(OUT) as z:
    print('zip 검사 :', z.testzip() or '이상 없음')
    for i in z.infolist():
        name = i.filename if i.flag_bits & 0x800 else i.filename.encode('cp437').decode('cp949', 'replace')
        print(f'  {name} : {i.file_size:,} bytes')
    first = z.infolist()[0]
    with z.open(first) as f:
        head = f.read(4000)
for enc in ('utf-8-sig', 'cp949'):
    try:
        text = head.decode(enc, 'strict' if enc == 'cp949' else 'ignore')
        print(f'인코딩 시도 {enc} :')
        print('\n'.join(text.splitlines()[:6]))
        break
    except UnicodeDecodeError as err:
        print(f'{enc} 실패 : {err}')
