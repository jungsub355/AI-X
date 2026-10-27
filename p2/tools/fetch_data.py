"""공공데이터 내려받기 (표준 라이브러리만). HTTPS 인증서 검증은 urllib 기본값(검증함)을 그대로 쓴다.

사용 : python fetch_data.py <작업> <저장 경로>
  subway2022 : 서울 열린데이터광장 OA-12914 CARD_SUBWAY_MONTH_2022.csv (seq 113)
  road2022   : 국토교통 통계누리 2022년말 기준 도로현황조서(원본)_최종.zip
  people2022h1 : 서울 열린데이터광장 OA-14991 행정동 단위 서울 생활인구(내국인) LOCAL_PEOPLE_DONG_2022_상반기.zip (seq 2223, 310MB)
  page <url> : 페이지 원문 저장(다운로드 링크 확인용)
"""
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
CTX = ssl.create_default_context()          # 인증서·호스트 이름 검증 켜짐
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}


def fetch(url, out, data=None, referer=None):
    headers = dict(UA)
    if referer:
        headers['Referer'] = referer
    body = urllib.parse.urlencode(data).encode('utf-8') if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method='POST' if data else 'GET')
    with urllib.request.urlopen(req, context=CTX, timeout=300) as r:
        final = r.geturl()
        host = urllib.parse.urlparse(final).hostname
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, 'wb') as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        print(f'최종 주소 : {final}')
        print(f'호스트 : {host} (.go.kr 여부 {host.endswith(".go.kr")}), 상태 {r.status}, 형식 {r.headers.get("Content-Type")}, '
              f'첨부 이름 {r.headers.get("Content-Disposition")}')
        print(f'저장 : {out} ({out.stat().st_size:,} bytes)')


task = sys.argv[1]
if task == 'subway2022':
    fetch('https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false', sys.argv[2],
          data={'infId': 'OA-12914', 'seqNo': '', 'seq': '113', 'infSeq': '3'},
          referer='https://data.seoul.go.kr/dataList/OA-12914/S/1/datasetView.do')
elif task == 'people2022h1':
    fetch('https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false', sys.argv[2],
          data={'infId': 'OA-14991', 'seqNo': '', 'seq': '2223', 'infSeq': '3'},
          referer='https://data.seoul.go.kr/dataList/OA-14991/S/1/datasetView.do')
elif task == 'road2022':
    name = '2022년말 기준 도로현황조서(원본)_최종.zip'
    q = urllib.parse.urlencode({'oFileName': name, 'rFileName': name, 'midpath': '/stat_file/'})
    fetch('https://stat.molit.go.kr/portal/common/downLoadFile.do?' + q, sys.argv[2],
          referer='https://stat.molit.go.kr/portal/cate/statMetaView.do?hRsId=59')
elif task == 'page':
    fetch(sys.argv[2], sys.argv[3])
elif task == 'stdstation':
    # 공공데이터포털 전국도시철도역사정보표준데이터(15013205, 내부 pk 15093755) : 열 정보 → 데이터 JSON → CSV
    import csv
    import json
    base, pk = 'https://www.data.go.kr', (sys.argv[3] if len(sys.argv) > 3 else '15013205')
    ref = 'https://www.data.go.kr/data/15013205/standard.do'
    tmp = Path(sys.argv[2]).with_suffix('.header.json')
    fetch(f'{base}/download/columList.json?pk={pk}&ext=CSV', tmp, referer=ref)
    header = json.loads(tmp.read_text(encoding='utf-8'))
    tv = header['tableVO']
    UA['X-Requested-With'] = 'XMLHttpRequest'
    tmp2 = Path(sys.argv[2]).with_suffix('.data.json')
    rows = []
    for page in (1, 0):                      # 첫 페이지 번호가 0인지 1인지 둘 다 시도
        q = urllib.parse.urlencode({'colNmList': tv['colNmList'], 'totalCount': header['totalCount'],
                                    'svcTableNm': tv['svcTableNm'], 'perPage': 1000, 'page': page}, doseq=True)
        fetch(f'{base}/download/standard.json?publicDataPk={pk}&{q}', tmp2, referer=ref)
        body = json.loads(tmp2.read_text(encoding='utf-8'))
        rows = body['data'] if isinstance(body, dict) and 'data' in body else body
        if rows:
            break
    cols_en = [c['columCode'] for c in header['columList']]
    cols_kr = [c['columNm'] for c in header['columList']]
    with open(sys.argv[2], 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols_kr)
        for r in rows:
            w.writerow([r.get(c, r.get(c.lower(), r.get(c.upper(), ''))) for c in cols_en])
    print(f"표준데이터 : {header.get('fileName')} / 전체 {header['totalCount']}행 → {len(rows)}행 저장, 열 {cols_kr}")
