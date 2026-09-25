"""환승역 노선명 오표기 보정 규칙 검증용 스크립트 (노트북 수정 전 확인용)

규칙: (사용일자, 노선명, 역명)이 중복된 행 중에서
      앞 행과 뒤 행의 노선명이 같고, 그 노선이 현재 표기와 다르면 → 그 노선으로 고친다.
      예) 8호선 몽촌토성 / 2호선 잠실 / 8호선 석촌  →  8호선 잠실

확인 항목
1. 규칙 적용 후 남는 중복 수
2. 바뀐 (표기노선 → 새노선, 역명) 목록과, 새노선이 위경도 파일상 그 역의 노선인지
3. 남은 중복 목록 (규칙으로 못 고친 역)
4. 잠실 전/후 비교
"""
import os
import re

import pandas as pd

pd.set_option('display.width', 200)
pd.set_option('display.max_rows', 200)

dirpath = './rawfiles/'
files = [f for f in os.listdir(dirpath) if f.startswith('CARD_SUBWAY_MONTH')]  # 노트북과 같은 방식

raw = pd.concat([pd.read_csv(dirpath + f) for f in files]).reset_index(drop=True)
key = ['사용일자', '노선명', '역명']
print('전체 행:', len(raw), '/ 중복 키 행:', raw.duplicated(key, keep=False).sum())

# ---- 위경도 파일: 역별로 지나는 노선 ----
geo = pd.read_csv(dirpath + '지하철노선위경도정보2.csv')
geo = geo[geo['역지역'] == '수도권']
geo_lines = geo.groupby('역이름')['호선'].apply(set)

def strip_paren(s):
    return re.sub(r'\(.*\)', '', s).strip()

# ---- 규칙 적용 (개선) ----
# 후보 = 위경도상 그 역을 지나는 노선 - 현재 표기 노선
# 중복 행의 앞 행 또는 뒤 행 노선이 후보에 있으면 그 노선으로 고침 (앞 행 우선)
prev_line = raw['노선명'].shift(1)
next_line = raw['노선명'].shift(-1)
dup = raw.duplicated(key, keep=False)

# 카드 데이터에 이미 자기 행이 있는 (노선, 역)은 후보에서 제외 (예: 1호선 청량리, 1호선 서울역)
card_pairs = set(zip(raw['노선명'], raw['역명']))

def candidates(label, station):
    lines = geo_lines.get(strip_paren(station), set()) - {label}
    return {l for l in lines if (l, station) not in card_pairs}

# 같은 (날짜, 표기노선, 역) 묶음 단위로 처리
#  규칙1: 앞/뒤 행 노선이 후보에 있으면 그 노선으로 (한 노선은 한 행에만)
#  - 묶음 전체가 옮겨지면 승차가 가장 많은 행은 원래 노선으로 되돌림 (자기 노선 행 1개는 남김)
#  규칙2: 남은 행이 2개이고 남은 후보가 1개면 → 승차가 작은 행을 그 노선으로
fixed = raw.copy()
rule = pd.Series('', index=raw.index)
for (d, label, station), g in raw[dup].groupby(key):
    cand = candidates(label, station)
    used = set()
    assign = {}
    for i in g.index:
        for nb in (prev_line[i], next_line[i]):
            if nb in cand and nb not in used:
                assign[i] = nb
                used.add(nb)
                break
    if len(assign) == len(g):   # 전부 옮겨지면 가장 큰 행은 원래 노선으로
        keep = g['승차총승객수'].idxmax()
        used.discard(assign.pop(keep))
    for i, nb in assign.items():
        fixed.at[i, '노선명'] = nb
        rule[i] = '규칙1'
    left_rows = g.index.difference(list(assign))
    rest = cand - used
    if len(left_rows) == 2 and len(rest) == 1:
        i = g.loc[left_rows, '승차총승객수'].idxmin()
        fixed.at[i, '노선명'] = rest.pop()
        rule[i] = '규칙2'

fix = rule != ''
print('[규칙1: 앞뒤 행] 고친 행:', (rule == '규칙1').sum())
print('[규칙2: 남은 후보 1개] 고친 행:', (rule == '규칙2').sum())
print('적용 후 중복 키 행:', fixed.duplicated(key, keep=False).sum())
r2 = pd.DataFrame({'표기노선': raw.loc[rule == '규칙2', '노선명'], '새노선': fixed.loc[rule == '규칙2', '노선명'],
                   '역명': raw.loc[rule == '규칙2', '역명']}).value_counts()
print('\n[규칙2로 바뀐 목록]\n' + r2.to_string())

# 같은 (날짜, 역)에서 원래 표기 노선 행이 하나도 안 남은 경우 (자기 노선 행까지 옮겨버린 경우)
orig = raw[dup].groupby(key).size().rename('원래행수')
kept = raw[dup & ~fix].groupby(key).size()   # 안 바뀐 행 = 원래 표기 그대로
lost = orig.index.difference(kept.index)
print('자기 노선 행이 모두 옮겨진 (날짜,노선,역) 수:', len(lost))
if len(lost):
    print(pd.Series([(l, s) for _, l, s in lost]).value_counts().head(20))

changes = (pd.DataFrame({'표기노선': raw.loc[fix, '노선명'],
                         '새노선': fixed.loc[fix, '노선명'],
                         '역명': raw.loc[fix, '역명']})
           .value_counts().reset_index(name='행수'))
changes['위경도상_노선'] = changes['역명'].map(lambda s: ','.join(sorted(geo_lines.get(strip_paren(s), []))))
changes['위경도와_일치'] = [n in geo_lines.get(strip_paren(s), set())
                        for n, s in zip(changes['새노선'], changes['역명'])]
print('\n=== 바뀐 목록 ===')
print(changes.sort_values(['표기노선', '역명']).to_string(index=False))
print('\n위경도와 불일치 건:', (~changes['위경도와_일치']).sum())

# ---- 남은 중복 ----
left = fixed[fixed.duplicated(key, keep=False)]
if len(left):
    s = (left.groupby(['노선명', '역명'])
             .agg(행수=('사용일자', 'size'), 일수=('사용일자', 'nunique'),
                  최소승차=('승차총승객수', 'min'), 최대승차=('승차총승객수', 'max')))
    s['위경도상_노선'] = [','.join(sorted(geo_lines.get(strip_paren(st), []))) for _, st in s.index]
    print('\n=== 규칙으로 못 고친 중복 ===')
    print(s.to_string())

# ---- 잠실 전/후 ----
for name, d in [('보정 전', raw), ('보정 후', fixed)]:
    j = d[d['역명'] == '잠실'].groupby('노선명')['승차총승객수'].agg(['size', 'mean']).round(0)
    print(f'\n[{name}] 잠실\n{j}')
