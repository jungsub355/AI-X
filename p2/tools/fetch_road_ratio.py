"""서울특별시 시정통계 「도로현황(도로율)」(stat.eseoul.go.kr, 표 DT_201004_K050002)을 CSV로 받는다(표준 라이브러리만).

범위 : 2022년, 합계 + 25개 구, 항목 3개(도로연장·도로면적·도로율). 통계표 화면에서 "통계표조회 → 다운로드 → CSV"를
누를 때의 요청 순서(페이지 열기 → 하위 분류 목록 classDivSelect.do → 파일 만들기 downGrid.do → 받기 downNormal.do)를
그대로 따른다. HTTPS 인증서 검증은 켜 두고, 응답마다 최종 호스트가 .go.kr인지 확인한다(아니면 멈춤).

사용 : python fetch_road_ratio.py <저장 폴더> [--name <파일 이름>] [--original] [--probe]
  --name     : 저장 이름을 정한다(기본은 서버가 붙인 `도로현황(도로율)_<받은 시각>.csv`). 다른 PC 파일과 이름을 맞출 때 쓴다.
  --original : 소수점을 "수록자료형식과 동일"로 받는다. 기본은 화면 기본값 "조회화면과 동일"(브라우저로 받은 파일과 같음).
  --probe    : 자치구 목록만 받아 보여 주고 끝낸다.
참고 : 받은 파일은 utf-8-sig(BOM 있음)다. 2026-10-29 gram에서 기본값으로 받은 파일은 1,025 bytes였다.
"""
import http.cookiejar
import json
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
BASE = 'https://stat.eseoul.go.kr'
PAGE = BASE + '/statHtml/statHtml.do?orgId=201&tblId=DT_201004_K050002'
OUT = Path(sys.argv[1])
CTX = ssl.create_default_context()          # 인증서·호스트 이름 검증 켜짐
jar = http.cookiejar.CookieJar()            # 세션 쿠키(downGrid.do가 만든 파일을 같은 세션에서 받는다)
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), urllib.request.HTTPSHandler(context=CTX))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'


def req(url, data=None, ajax=False):
    body = urllib.parse.urlencode(data, doseq=True).encode('utf-8') if data is not None else None
    h = {'User-Agent': UA, 'Referer': PAGE}
    if ajax:
        h['X-Requested-With'] = 'XMLHttpRequest'
    r = opener.open(urllib.request.Request(url, data=body, headers=h, method='POST' if body else 'GET'), timeout=120)
    host = urllib.parse.urlparse(r.geturl()).hostname
    raw = r.read()
    print(f'  {url.split("?")[0][len(BASE):]} → 호스트 {host} (.go.kr {host.endswith(".go.kr")}), 상태 {r.status}, '
          f'형식 {r.headers.get("Content-Type")}, {len(raw):,} bytes')
    if not host.endswith('.go.kr'):
        sys.exit(f'최종 호스트가 .go.kr이 아니다 : {host}')
    return r, raw


print('1. 페이지 열기')
req(PAGE)
print('2. 합계 아래 분류(자치구) 목록')
_, raw = req(BASE + '/statHtml/classDivSelect.do',
             {'orgId': '201', 'tblId': 'DT_201004_K050002', 'dataOpt': 'ko', 'language': 'ko', 'pub': '',
              'dbUser': 'NSI_IN_201.', 'st': '', 'obj_var_id': '', 'itmId': '001', 'lvl': '1', 'objVarId': 'A',
              'searchCondition': 'J'}, ajax=True)
items = json.loads(raw.decode('utf-8'))['result']
print(f'  자치구 {len(items)}개 : {items[0]["itmId"]} ~ {items[-1]["itmId"]}')
if '--probe' in sys.argv:
    sys.exit()

# 화면의 조회 조건(fieldList) : 시점 2022, 항목 T001~T003, 분류 001(합계) + 자치구
ids = ['001'] + [it['itmId'] for it in items]
field = [{'targetId': 'PRD', 'targetValue': '', 'prdValue': 'Y,2022,@'}]
field += [{'targetId': 'ITM_ID', 'targetValue': t, 'prdValue': ''} for t in ('T001', 'T002', 'T003')]
field += [{'targetId': 'OV_L1_ID', 'targetValue': i, 'prdValue': ''} for i in ids]
form = {'orgId': '201', 'tblId': 'DT_201004_K050002', 'language': 'ko', 'file': '', 'fieldList': json.dumps(field),
        'isFirst': 'N', 'contextPath': '/statHtml', 'statId': '2023935', 'pubLog': '0', 'viewKind': '2',
        'viewSubKind': '2_3', 'doAnal': 'N', 'dataOpt': 'ko', 'view': 'csv', 'existStblCmmtKor': 'Y',
        'existStblCmmtEng': 'N', 'periodStr': 'Y', 'tblNm': '도로현황(도로율)', 'dbUser': 'NSI_IN_201.',
        'usePivot': 'N', 'isChangedTableType': 'N', 'isChangedPeriodCo': 'N', 'isChangedPrdSort': 'N',
        'p_classAllChkYn': 'N', 'p_classAllSelectYn': 'N', 'reqCellCnt': str(len(ids) * 3), 'inheritYn': 'N',
        'rowAxis': 'A', 'colAxis': 'TIME,ITEM', 'classAllArr': json.dumps([{'objVarId': 'A', 'ovlSn': '1'}]),
        'tableType': 'default', 'dataOpt2': 'ko', 'enableLevelExpr': 'Y',
        'downGridFileType': 'csv', 'downGridCellMerge': 'Y', 'downGridMeta': 'Y', 'downSort': 'asc',
        'prdSort': 'asc'}
if '--original' in sys.argv:            # 소수점 : 수록자료형식과 동일
    form.update(pointType='original', periodCo='99')
else:                                   # 화면 기본값 : 조회화면과 동일
    form.update(pointType='screen', periodCo='')
print('3. 다운로드 파일 만들기(downGrid.do)')
_, raw = req(BASE + '/statHtml/downGrid.do', form, ajax=True)
try:
    server_name = json.loads(raw.decode('utf-8'))['file']
except (json.JSONDecodeError, KeyError):
    sys.exit('downGrid.do가 파일 이름을 주지 않았다(화면 구조가 바뀌었을 수 있음). 앞부분 : '
             + ' '.join(raw.decode('utf-8', 'replace').split())[:300])
form['file'] = server_name
print('4. 받기(downNormal.do)')
_, raw = req(BASE + '/statHtml/downNormal.do', form)
name = sys.argv[sys.argv.index('--name') + 1] if '--name' in sys.argv else server_name
OUT.mkdir(parents=True, exist_ok=True)
(OUT / Path(name).name).write_bytes(raw)
print(f'서버 파일 이름 : {server_name}')
print(f'저장 : {OUT / Path(name).name} ({len(raw):,} bytes)')
