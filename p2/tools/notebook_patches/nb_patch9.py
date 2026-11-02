"""prototype 노트북 Q9·Q10 셀 바로 아래에 원자료 지표 셀(구별 직결 없는 출근 인원 합)을 넣는다 (2026-11-03).

사용 : python nb_patch9.py <노트북 경로>   (사본으로 먼저 시험한다. 셀 번호는 뒤에 nb_number_cells.py로 다시 매긴다)
- 16-1절 Q9 코드 셀 아래 : 버스 직결이 없는 쌍의 출근 인원 합
- 16-2절 Q10 코드 셀 아래 : 버스·지하철 모두 직결이 없는 쌍의 출근 인원 합
- 원본을 한 글자도 다르지 않게 다시 만들 수 있을 때만 쓴다(들여쓰기 1, 한글 그대로, CRLF 유지).
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
NB = Path(sys.argv[1])

MD_BUS = '''#### 16-1 원자료 지표 : 구별로 버스 직결이 없는 출근 인원 합

- 공백 지수는 직결 노선이 0개인 쌍 때문에 +1이 필요하고, 그 +1이 값을 좌우한다. 그래서 나누지 않고 **직결 노선이 없는 구 쌍의 출근 인원을 구별로 더한다.** 단위는 명이다.
- 출발 합은 그 구에서 나가는 쪽, 도착 합은 그 구로 들어오는 쪽이고, 합계는 둘을 더한 값이다.
- 비교용이다. 18절 흐름 표와 20절 요약은 공백 지수를 그대로 쓴다.
- 결과 : 버스 직결이 없는 쌍은 52개, 출근 인원은 하루 35,600명이다. 합계는 **강동 16,383명**(출발 10,357 + 도착 6,026), **송파 11,811명**이 뚜렷하게 많고 3위 마포는 5,166명이다.
  - 공백 지수 상위 30쌍의 출발지 수(강동 8, 노원 4)와 같은 방향이지만, 합으로 보면 송파도 강동과 같은 묶음으로 드러난다.
'''

CODE_BUS ='''def unlinked_sum(pairs):
    """구 쌍(출발, 도착)의 출근 인원을 구별로 더한다."""
    t = pd.DataFrame({'출발 합': pairs.groupby(level=0)['출근 하루인원'].sum(),
                      '도착 합': pairs.groupby(level=1)['출근 하루인원'].sum(),
                      '출발 쌍 수': pairs.groupby(level=0).size(),
                      '도착 쌍 수': pairs.groupby(level=1).size()}).reindex(GU).fillna(0)
    t['합계'] = t['출발 합'] + t['도착 합']
    return t.sort_values('합계', ascending=False)


no_bus_sum = unlinked_sum(od_gap[od_gap['직결 노선 수'] == 0])
gap30 = od_gap[od_gap['중심거리km'] >= 5].nlargest(30, '공백 지수')     # 비교 : 18절과 같은 공백 지수 상위 30쌍
no_bus_sum['공백 상위 30쌍 출발'] = gap30.groupby(level=0).size().reindex(no_bus_sum.index, fill_value=0)
no_bus_sum['공백 상위 30쌍 도착'] = gap30.groupby(level=1).size().reindex(no_bus_sum.index, fill_value=0)
print(f"버스 직결이 없는 쌍 {int(no_bus_sum['출발 쌍 수'].sum())}개, 출근 인원 합 {no_bus_sum['출발 합'].sum():,.0f}명/일")
no_bus_sum.round(0).astype(int).head(10)'''

MD_BOTH = '''#### 16-2 원자료 지표 : 구별로 버스·지하철 모두 직결이 없는 출근 인원 합

- 16-1 원자료 지표와 같은 방법을 버스와 지하철이 모두 없는 쌍에 쓴다.
- 비교용이다. 18절 흐름 표와 20절 요약은 공백 지수를 그대로 쓴다.
- 결과 : 모두 없는 쌍은 34개, 출근 인원은 하루 19,335명이다. 합계는 **강동 9,365명**, 송파 4,673명, 강북 4,559명 순이다. 지하철을 고려해도 강동이 가장 많고, 2위의 약 2배다.
'''

CODE_BOTH ='''both_sum = unlinked_sum(no_direct)
print(f"버스·지하철 모두 직결이 없는 쌍 {int(both_sum['출발 쌍 수'].sum())}개, 출근 인원 합 {both_sum['출발 합'].sum():,.0f}명/일")
both_sum.round(0).astype(int).head(10)'''


def lines(src):
    parts = src.split('\n')
    return [p + '\n' for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def md(cid, src):
    return {'cell_type': 'markdown', 'id': cid, 'metadata': {}, 'source': lines(src)}


def code(cid, src):
    return {'cell_type': 'code', 'id': cid, 'metadata': {}, 'source': lines(src), 'execution_count': None, 'outputs': []}


INSERT = {'7a127f54': [md('a9f10c01', MD_BUS), code('a9f10c02', CODE_BUS)],     # 16-1 Q9 코드 셀
          '1fe5e42e': [md('a9f10c03', MD_BOTH), code('a9f10c04', CODE_BOTH)]}   # 16-2 Q10 코드 셀

raw = NB.read_bytes()
text = raw.decode('utf-8')
crlf = '\r\n' in text
body = text.replace('\r\n', '\n')
nb = json.loads(body)
if json.dumps(nb, ensure_ascii=False, indent=1) + '\n' != body:
    sys.exit('중단 : 원본 형식을 그대로 다시 만들지 못한다. 쓰지 않았다')
ids = [c['id'] for c in nb['cells']]
assert not {c['id'] for new in INSERT.values() for c in new} & set(ids), '이미 넣은 셀이 있다'
assert all(k in ids for k in INSERT), '기준 셀이 없다'

cells = []
for c in nb['cells']:
    cells.append(c)
    cells.extend(INSERT.get(c['id'], []))
nb['cells'] = cells
out = json.dumps(nb, ensure_ascii=False, indent=1) + '\n'
NB.write_bytes((out.replace('\n', '\r\n') if crlf else out).encode('utf-8'))
print(f'{NB.name} : 셀 {len(ids)}개 → {len(cells)}개')
