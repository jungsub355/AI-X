"""노선명 보정 전/후로 5~8번 인사이트에 쓰인 수치를 다시 계산 (읽기 전용)
- 보정 전 수치가 기존 인사이트와 같으면 계산 방식이 맞다는 확인이 됨
- 보정 로직은 노트북에 추가한 보정 셀과 동일
"""
import os
import re

import pandas as pd

pd.set_option('display.width', 200)
pd.set_option('display.max_rows', 100)

dirpath = './rawfiles/'
files = [f for f in os.listdir(dirpath) if f.startswith('CARD_SUBWAY_MONTH')]
base = pd.concat([pd.read_csv(dirpath + f) for f in files]).reset_index(drop=True)


def fix_lines(raw):
    """노트북 보정 셀과 같은 로직"""
    raw = raw.copy()
    geo = pd.read_csv(dirpath + '지하철노선위경도정보2.csv')
    geo = geo[geo['역지역'] == '수도권']
    geo_lines = geo.groupby('역이름')['호선'].apply(set)
    key = ['사용일자', '노선명', '역명']
    card_pairs = set(zip(raw['노선명'], raw['역명']))

    def candidates(label, station):
        name = re.sub(r'\(.*\)', '', station).strip()
        lines = geo_lines.get(name, set()) - {label}
        return {l for l in lines if (l, station) not in card_pairs}

    prev_line = raw['노선명'].shift(1)
    next_line = raw['노선명'].shift(-1)
    dup = raw.duplicated(key, keep=False)
    new_line = raw['노선명'].copy()
    for (d, label, station), g in raw[dup].groupby(key):
        cand = candidates(label, station)
        used, assign = set(), {}
        for i in g.index:
            for nb in (prev_line[i], next_line[i]):
                if nb in cand and nb not in used:
                    assign[i] = nb
                    used.add(nb)
                    break
        if len(assign) == len(g):
            used.discard(assign.pop(g['승차총승객수'].idxmax()))
        for i, nb in assign.items():
            new_line[i] = nb
        left = g.index.difference(list(assign))
        rest = cand - used
        if len(left) == 2 and len(rest) == 1:
            new_line[g.loc[left, '승차총승객수'].idxmin()] = rest.pop()
    raw['노선명'] = new_line
    return raw


def prep(raw):
    """노트북의 전처리(사용일자 변환, 요일)와 동일"""
    raw = raw.copy()
    raw['사용일자'] = pd.to_datetime(raw['사용일자'], format='%Y%m%d')
    raw['요일'] = raw['사용일자'].dt.dayofweek.map(dict(enumerate('월화수목금토일')))
    raw['주말'] = raw['요일'].isin(['토', '일'])
    return raw


def station_daily(raw, line, col='승차총승객수'):
    """노선 하나의 (날짜, 역) 하루 값 (히트맵과 같은 방식: 같은 날짜/역은 합침)"""
    df = raw[raw['노선명'] == line]
    return df.groupby(['사용일자', '주말', '요일', '역명'], as_index=False)[col].sum()


def report(raw, title):
    print('=' * 30, title, '=' * 30)
    lines = [f'{i}호선' for i in range(1, 10)]

    # ---- 5번 ----
    print('\n[5] 노선+역명 기준 승차 상위 10')
    print(raw.groupby(['노선명', '역명'])['승차총승객수'].sum().sort_values(ascending=False).head(10).to_string())
    share = raw.groupby('노선명')['승차총승객수'].sum() / raw['승차총승객수'].sum() * 100
    print('\n[5] 노선별 승차 비중 상위 5 (%)')
    print(share.sort_values(ascending=False).head(5).round(1).to_string())
    seoul = raw[raw['역명'] == '서울역'].groupby('노선명')['승차총승객수'].sum()
    print('\n[5] 서울역 노선별 승차 합계\n' + seoul.to_string())

    # ---- 6번 ----
    print('\n[6] 노선별: 요일 1위 / 주말÷평일 하루평균 비율 / 평일 하루평균 1위 역')
    all_st = []
    for line in lines:
        sd = station_daily(raw, line)
        line_day = sd.groupby(['사용일자', '주말', '요일'], as_index=False)['승차총승객수'].sum()
        top_dow = line_day.groupby('요일')['승차총승객수'].mean().idxmax()
        wk = line_day.groupby('주말')['승차총승객수'].mean()
        st = sd.groupby(['역명', '주말'])['승차총승객수'].mean().unstack()
        st['비율'] = st[True] / st[False]
        st['노선'] = line
        all_st.append(st)
        top_st = st[False].idxmax()
        print(f'  {line}: 요일1위={top_dow}, 주말/평일={wk[True] / wk[False]:.2f}, '
              f'평일1위={top_st}({st.loc[top_st, False]:,.0f}명)')
    st = pd.concat(all_st)
    print('\n[6] 역별 주말/평일 비율 낮은 7개')
    print(st.sort_values('비율').head(7)[['노선', False, True, '비율']].round(2).to_string())
    print('\n[6] 역별 주말/평일 비율 1.1 이상')
    print(st[st['비율'] >= 1.1].sort_values('비율', ascending=False)[['노선', False, True, '비율']].round(2).to_string())

    # ---- 7번 ----
    l1 = raw[raw['노선명'] == '1호선']
    off = l1.groupby('역명')['하차총승객수'].sum().sort_values(ascending=False)
    on = l1.groupby('역명')['승차총승객수'].sum()
    print('\n[7] 1호선 하차 상위 10 (하차/승차 비율)')
    t = pd.DataFrame({'하차': off.head(10), '하차/승차': (off / on).loc[off.head(10).index].round(2)})
    print(t.to_string())
    print(f'  1호선 역 수: {l1["역명"].nunique()}, 상위10 하차 비중: {off.head(10).sum() / off.sum() * 100:.1f}%')
    s1 = st[st['노선'] == '1호선'].sort_values('비율')
    print('  1호선 주말/평일 비율 낮은 3개:', s1['비율'].head(3).round(2).to_dict())

    # ---- 8번 ----
    l2 = raw[raw['노선명'] == '2호선']
    on2 = l2.groupby('역명')['승차총승객수'].sum().sort_values(ascending=False)
    print('\n[8] 2호선 승차 상위 10')
    print(on2.head(10).to_string())
    print(f'  1-2위 차이: {(on2.iloc[0] - on2.iloc[1]) / on2.iloc[0] * 100:.1f}%, '
          f'역 수: {len(on2)}, 상위10 비중: {on2.head(10).sum() / on2.sum() * 100:.1f}%')
    print(f'  최하위: {on2.index[-1]} {on2.iloc[-1]:,.0f}명 (1위의 1/{on2.iloc[0] / on2.iloc[-1]:.0f})')
    s2 = st[st['노선'] == '2호선']
    for name in ['강남', '잠실', on2.index[0]]:
        print(f'  {name}: 평일 하루평균 {s2.loc[name, False]:,.0f}, 주말 {s2.loc[name, True]:,.0f}')
    print()


before = prep(base)
after = prep(fix_lines(base))
report(before, '보정 전 (기존 인사이트와 같아야 함)')
report(after, '보정 후')
