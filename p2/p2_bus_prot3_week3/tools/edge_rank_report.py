"""운행횟수를 넣은 구별 순위 합과 간선 순위 정리 페이지. ../outputs/구별_간선순위합_운행횟수.html (git 무시)

기준 : 승차, 하차, 승차 ÷ 운행, 하차 ÷ 운행, 누적 ÷ 운행(한 대당 인원), 운행횟수.
순위 : 시간대마다 양 끝 서울 안 간선 전체에 매긴다. 1위 = 가장 많음, 같은 값은 평균 순위.
나눈 값은 그 시간대 운행이 하루 평균 10회 이상인 간선만 순위에 넣는다(분모가 작아 값이 튀는 것을 막는다).
"""
import json
import sys
from pathlib import Path

import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
P2 = Path(__file__).resolve().parents[2]
WORK = Path(__file__).resolve().parents[1] / 'outputs'
HTML = WORK
BANDS = ['하루 전체', '06–09시', '10–15시', '16–19시']
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
MIN_TRIPS, TOP_TABLE = 10, 20

base = pd.read_csv(WORK / '간선가중치_실측_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
turn = pd.read_csv(WORK / '간선가중치_운행횟수_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
e = base.merge(turn[['출발ID', '도착ID', *[f'운행 {b}' for b in BANDS]]], on=['출발ID', '도착ID'], how='left')   # 운행횟수가 없는 간선도 승차·하차 순위에는 남긴다
e = e[(e['출발 구'] != '서울 밖') & (e['도착 구'] != '서울 밖')].copy()
for b in BANDS:
    ok = e[f'운행 {b}'] >= MIN_TRIPS
    e[f'승차÷운행 {b}'] = (e[f'승차 {b}'] / e[f'운행 {b}']).where(ok)
    e[f'하차÷운행 {b}'] = (e[f'하차 {b}'] / e[f'운행 {b}']).where(ok)
    e[f'누적÷운행 {b}'] = (e[f'누적 {b}'] / e[f'운행 {b}']).where(ok)
print(f'간선 {len(e):,}개 (양 끝 서울 안)')
print('나눈 값 순위에 들어가는 간선 :', {b: int(e[f'승차÷운행 {b}'].notna().sum()) for b in BANDS})

# (이름, 값 열 앞머리, 묶는 구)
GROUPS = [('승차 → 출발 구', '승차', '출발'), ('하차 → 도착 구', '하차', '도착'),
          ('승차 ÷ 운행 → 출발 구', '승차÷운행', '출발'), ('하차 ÷ 운행 → 도착 구', '하차÷운행', '도착'),
          ('누적 ÷ 운행 → 출발 구', '누적÷운행', '출발'), ('누적 ÷ 운행 → 도착 구', '누적÷운행', '도착'),
          ('운행횟수 → 출발 구', '운행', '출발'), ('운행횟수 → 도착 구', '운행', '도착')]
gu_tables, mean_day = {}, {}
for name, col, side in GROUPS:
    t = pd.DataFrame({'간선 수': e[e[f'{col} 하루 전체'].notna()].groupby(f'{side} 구').size().reindex(GU, fill_value=0)})
    for b in BANDS:
        rank = e[f'{col} {b}'].rank(ascending=False, method='average')
        t[f'합 {b}'] = rank.groupby(e[f'{side} 구']).sum().reindex(GU)
        t[f'평균 {b}'] = rank.groupby(e[f'{side} 구']).mean().reindex(GU)
    mean_day[name] = t[f'평균 {BANDS[0]}']
    gu_tables[name] = {'rows': [[g, *[int(round(t.loc[g, c])) for c in t.columns]] for g in t.sort_values(f'평균 {BANDS[0]}').index],
                       'rho': round(stats.spearmanr(t['간선 수'], t[f'합 {BANDS[0]}'])[0], 3)}
    top = t[f'평균 {BANDS[0]}'].nsmallest(5).round(0).astype(int)
    print(f"{name} : 간선 수와 합의 ρ = {gu_tables[name]['rho']}, 평균 순위 상위 5 {top.to_dict()}")

print('\n평균 순위끼리 순위 상관 (하루 전체) :')
pairs = [('승차 → 출발 구', '승차 ÷ 운행 → 출발 구'), ('하차 → 도착 구', '하차 ÷ 운행 → 도착 구'),
         ('승차 → 출발 구', '운행횟수 → 출발 구'), ('승차 ÷ 운행 → 출발 구', '누적 ÷ 운행 → 출발 구')]
for a, c in pairs:
    print(f'  {a} vs {c} : ρ = {stats.spearmanr(mean_day[a], mean_day[c])[0]:.3f}')

# 기준별 평균 순위 상위 5개 구 요약
summary = []
for name, col, side in GROUPS:
    row = {'기준': name}
    for b in BANDS:
        s = e[f'{col} {b}'].rank(ascending=False, method='average').groupby(e[f'{side} 구']).mean().reindex(GU).nsmallest(5)
        row[b] = ', '.join(g[:-1] if g != '중구' else g for g in s.index)
    summary.append(row)
print(pd.DataFrame(summary).to_string(index=False))

# 간선 상위 20개
EDGE_KEYS = {'승차': '승차', '하차': '하차', '승차 ÷ 운행': '승차÷운행', '하차 ÷ 운행': '하차÷운행', '누적 ÷ 운행': '누적÷운행', '운행횟수': '운행'}
SHOW = ['승차', '하차', '누적', '운행', '승차÷운행', '하차÷운행', '누적÷운행']
edges = {}
for label, col in EDGE_KEYS.items():
    for b in BANDS:
        rows = []
        for _, r in e.nlargest(TOP_TABLE, f'{col} {b}').iterrows():
            vals = [None if pd.isna(r[f'{k} {b}']) else round(r[f'{k} {b}'], 1 if '÷' in k or k == '운행' else None) for k in SHOW]
            rows.append([r['출발 정류장'], r['도착 정류장'], r['출발 구'], r['도착 구'], int(r['노선 수']), *vals])
        edges[f'{label}|{b}'] = rows

radio = lambda name, items, on=0: ' '.join(
    f'<label><input type="radio" name="{name}" value="{x}"{" checked" if i == on else ""}> {x}</label>' for i, x in enumerate(items))
sum_head = ''.join(f'<th>{b}</th>' for b in BANDS)
sum_rows = ''.join(f"<tr><td>{r['기준']}</td>{''.join(f'<td>{r[b]}</td>' for b in BANDS)}</tr>" for r in summary)
page = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>구별 간선 순위 합</title>
<style>
:root {{ --fg: #1f2933; --bg: #ffffff; --line: #d8dee4; --head: #f3f5f7; --muted: #52606d; --mean: #eef4fb; --mark: #fdecea; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg: #e4e7eb; --bg: #1f2933; --line: #3e4c59; --head: #323f4b; --muted: #9aa5b1; --mean: #2a3a4d; --mark: #5c2b29; }} }}
body {{ font-family: 'Malgun Gothic', sans-serif; color: var(--fg); background: var(--bg); margin: 16px; }}
h1 {{ font-size: 22px; }} h2 {{ font-size: 17px; margin-top: 32px; }}
p {{ color: var(--muted); font-size: 13px; line-height: 1.6; max-width: 980px; }}
.controls {{ margin: 8px 0; line-height: 1.9; }} label {{ margin-right: 12px; white-space: nowrap; }}
.wrap {{ overflow-x: auto; }} table {{ border-collapse: collapse; font-size: 14px; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 5px 9px; white-space: nowrap; }} th {{ background: var(--head); }}
.sort th {{ cursor: pointer; }} .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
td.mean {{ background: var(--mean); }} .on {{ background: var(--mark); font-weight: 700; }}
</style></head><body>
<h1>구별 간선 순위 합 (운행횟수 포함)</h1>
<p>2022년 4월 30일 평균. 양 끝이 서울 안인 간선 {len(e):,}개에 시간대별로 순위를 매겼다. 1위 = 가장 많음, 같은 값은 평균 순위. 승하차는 OA-12913, 순번은 OA-1095, 운행횟수는 OA-21220이다.
나눈 값(÷ 운행)은 그 시간대 운행이 하루 평균 {MIN_TRIPS}회 이상인 간선만 순위에 넣었다. 승차는 출발 정류장, 하차는 도착 정류장의 값이고, 누적은 노선 첫 정류장부터 누적한 (승차 − 하차)로, 실제 재차 인원과 대조하지 않은 추정값이다.
시간대 값은 그 시간대 전체의 합이며 06–09시·16–19시는 4시간, 10–15시는 6시간이다.</p>

<h2>1. 기준별 평균 순위 상위 5개 구</h2>
<p>합은 간선 수가 적은 구일수록 작아지므로, 구끼리 비교할 때는 간선당 평균 순위를 본다.</p>
<div class="wrap"><table><tr><th>기준</th>{sum_head}</tr>{sum_rows}</table></div>

<h2>2. 구별 순위 합</h2>
<div class="controls"><b>기준</b> {radio('g', list(gu_tables))}</div>
<p id="note"></p>
<div class="wrap"><table id="gu" class="sort"></table></div>
<p>파란 칸 = 평균 순위. 작을수록 앞 순위다. 간선 수는 하루 전체 기준이고, 나눈 값의 시간대별 대상 간선은 운행 조건 때문에 조금 다르다. 열 제목을 누르면 정렬된다.</p>

<h2>3. 간선 순위 상위 {TOP_TABLE}개</h2>
<div class="controls"><b>기준</b> {radio('e', list(EDGE_KEYS))}</div>
<div class="controls"><b>시간대</b> {radio('b', BANDS)}</div>
<div class="wrap"><table id="edge"></table></div>

<script>
var G = {json.dumps(gu_tables, ensure_ascii=False)}, E = {json.dumps(edges, ensure_ascii=False)}, BANDS = {json.dumps(BANDS, ensure_ascii=False)};
var SHOW = ['승차', '하차', '누적', '운행횟수', '승차 ÷ 운행', '하차 ÷ 운행', '누적 ÷ 운행'];
function val(n) {{ return document.querySelector('input[name=' + n + ']:checked').value; }}
function fmt(v) {{ return v === null ? '' : v.toLocaleString(); }}
var sortCol = null, sortUp = true;
function drawGu() {{
  var name = val('g'), side = name.indexOf('출발') >= 0 ? '출발' : '도착', g = G[name], rows = g.rows.slice();
  if (sortCol !== null) rows.sort(function (a, b) {{
    var x = sortCol === 0 ? a[0].localeCompare(b[0], 'ko') : a[sortCol] - b[sortCol]; return sortUp ? x : -x; }});
  var h = '<tr><th data-c="0">' + side + ' 구</th><th class="n" data-c="1">간선 수</th>', c = 2;
  BANDS.forEach(function (b) {{ h += '<th class="n" data-c="' + c + '">합<br>' + b + '</th>'; c += 2; }});
  c = 3;
  BANDS.forEach(function (b) {{ h += '<th class="n" data-c="' + c + '">평균 순위<br>' + b + '</th>'; c += 2; }});
  h += '</tr>';
  rows.forEach(function (r) {{
    h += '<tr><td>' + r[0] + '</td><td class="n">' + r[1].toLocaleString() + '</td>';
    [2, 4, 6, 8].forEach(function (i) {{ h += '<td class="n">' + r[i].toLocaleString() + '</td>'; }});
    [3, 5, 7, 9].forEach(function (i) {{ h += '<td class="n mean">' + r[i].toLocaleString() + '</td>'; }});
    h += '</tr>';
  }});
  document.getElementById('gu').innerHTML = h;
  document.getElementById('note').textContent = name + '. 간선 수와 합(하루 전체)의 순위 상관 ρ = ' + g.rho + '.';
  document.querySelectorAll('#gu th').forEach(function (th) {{
    th.addEventListener('click', function () {{
      var c = +th.dataset.c; sortUp = sortCol === c ? !sortUp : true; sortCol = c; drawGu(); }});
  }});
}}
function drawEdge() {{
  var key = val('e'), rows = E[key + '|' + val('b')];
  var h = '<tr><th class="n">순위</th><th>출발</th><th>도착</th><th>출발 구</th><th>도착 구</th><th class="n">노선 수</th>';
  SHOW.forEach(function (s) {{ h += '<th class="n' + (s === key ? ' on' : '') + '">' + s + '</th>'; }});
  h += '</tr>';
  rows.forEach(function (r, i) {{
    h += '<tr><td class="n">' + (i + 1) + '</td><td>' + r[0] + '</td><td>' + r[1] + '</td><td>' + r[2] + '</td><td>' + r[3] + '</td><td class="n">' + r[4] + '</td>';
    SHOW.forEach(function (s, j) {{ h += '<td class="n' + (s === key ? ' on' : '') + '">' + fmt(r[5 + j]) + '</td>'; }});
    h += '</tr>';
  }});
  document.getElementById('edge').innerHTML = h;
}}
document.querySelectorAll('input[name=g]').forEach(function (e) {{ e.addEventListener('change', function () {{ sortCol = null; drawGu(); }}); }});
document.querySelectorAll('input[name=e], input[name=b]').forEach(function (e) {{ e.addEventListener('change', drawEdge); }});
drawGu(); drawEdge();
</script></body></html>
'''
(HTML / '구별_간선순위합_운행횟수.html').write_text(page, encoding='utf-8')
print(f"\n저장 : {HTML / '구별_간선순위합_운행횟수.html'}")
