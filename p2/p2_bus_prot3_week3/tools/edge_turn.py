"""간선별 누적, 운행횟수, 한 대당 인원 : 하루 전체와 06–09시, 10–15시, 16–19시만 계산한다. 시간 단위로 나누지 않는다.

운행횟수 = OA-21220(2022년 4월)에서 그 노선이 간선의 출발 정류장을 지난 횟수, 30일 평균(하루당, 시간대는 그 시간대 합).
누적 = 간선가중치_실측_노선별.csv의 값(하차 보정 끔). 같은 구간을 지나는 노선은 누적과 운행횟수를 각각 더한다.
한 대당 인원 = 누적 ÷ 운행횟수.
결과 : ../outputs/ (csv, 표와 지도 html, 모두 git 무시)
"""
import json
import os
import sys
import zipfile
from pathlib import Path

import folium
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
P2 = Path(__file__).resolve().parents[2]
WORK = Path(__file__).resolve().parents[1] / 'outputs'
HTML = WORK
N_DAYS, TOP_TABLE, MIN_TRIPS = 30, 20, 10     # MIN_TRIPS : 한 대당 인원 순위에 넣는 최소 운행횟수(그 시간대, 하루 평균)
BANDS = {'하루 전체': range(24), '06–09시': range(6, 10), '10–15시': range(10, 16), '16–19시': range(16, 20)}
pd.set_option('display.width', 240)
pd.set_option('display.max_columns', 40)
pd.set_option('display.unicode.east_asian_width', True)

# ---------------- 1. 운행횟수
with zipfile.ZipFile(P2 / 'rawfiles' / 'tpss_sta_route_hturn_202204.zip') as z, z.open(z.infolist()[0]) as f:
    t = pd.read_csv(f, encoding='cp949', dtype={'노선_ID': str, '정류장_ID': str, '정류장_순서': str, '기준_날짜': str})
t = t[t['버스운행횟수_일'].notna()]
for b, hours in BANDS.items():
    t[b] = t[[f'버스운행횟수_{x:02d}시' for x in hours]].fillna(0).sum(axis=1)
t['순번'] = pd.to_numeric(t['정류장_순서'], errors='coerce')
turn = t.groupby(['노선_ID', '정류장_ID', '순번'])[list(BANDS)].sum().div(N_DAYS).reset_index()
print(f"운행횟수 행 {len(t):,}개 → (노선, 정류장, 순서) {len(turn):,}개. 일 합계와 시간 합이 다른 행 {(t['버스운행횟수_일'] != t['하루 전체']).mean():.2%}")

# ---------------- 2. 노선별 간선에 붙이기 : 노선, 출발 정류장, 순번이 모두 맞으면 그 값, 아니면 같은 노선·정류장의 평균
r = pd.read_csv(WORK / '간선가중치_실측_노선별.csv', encoding='utf-8-sig', dtype={'ROUTE_ID': str, '노선번호': str, '출발ID': str, '도착ID': str})
keep = ['ROUTE_ID', '노선번호', '순번', '출발ID', '도착ID', *[f'누적 {b}' for b in BANDS]]
r = r[keep]
exact = r.merge(turn.rename(columns={'노선_ID': 'ROUTE_ID', '정류장_ID': '출발ID', **{b: f'운행 {b}' for b in BANDS}}),
                on=['ROUTE_ID', '출발ID', '순번'], how='left')
loose = turn.groupby(['노선_ID', '정류장_ID'])[list(BANDS)].mean().reset_index().rename(
    columns={'노선_ID': 'ROUTE_ID', '정류장_ID': '출발ID', **{b: f'느슨 {b}' for b in BANDS}})
exact = exact.merge(loose, on=['ROUTE_ID', '출발ID'], how='left')
is_exact = exact['운행 하루 전체'].notna()
is_loose = ~is_exact & exact['느슨 하루 전체'].notna()
for b in BANDS:
    exact[f'운행 {b}'] = exact[f'운행 {b}'].fillna(exact[f'느슨 {b}'])
print(f"노선별 간선 {len(exact):,}개 : 순번까지 일치 {is_exact.mean():.2%}, 노선·정류장만 일치 {is_loose.mean():.2%}, 운행횟수 없음 {(~is_exact & ~is_loose).mean():.2%}")
print(f"  운행횟수 없는 간선의 누적 합 비중 {exact.loc[~is_exact & ~is_loose, '누적 하루 전체'].abs().sum() / exact['누적 하루 전체'].abs().sum():.2%}, "
      f"노선 상위 {exact.loc[~is_exact & ~is_loose, '노선번호'].value_counts().head(8).to_dict()}")

# 노선 안에서 정류장마다 운행횟수가 크게 다른지
per = exact.groupby('ROUTE_ID')['운행 하루 전체'].agg(['min', 'median', 'max'])
print(f"노선 안 운행횟수 (최대 ÷ 중앙값) 중앙값 {(per['max'] / per['median']).median():.2f}, 1.5배 넘는 노선 {((per['max'] / per['median']) > 1.5).mean():.1%}")

# ---------------- 3. 정류장 쌍으로 합치기
base = pd.read_csv(WORK / '간선가중치_실측_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
info = base[['출발ID', '도착ID', '노선 수', '구간m', '출발 정류장', '도착 정류장', '출발 구', '도착 구', '출발 경도', '출발 위도', '도착 경도', '도착 위도']]
VAL = [f'{k} {b}' for k in ('누적', '운행') for b in BANDS]
edge = exact[exact['운행 하루 전체'].notna()].groupby(['출발ID', '도착ID'])[VAL].sum().reset_index().merge(info, on=['출발ID', '도착ID'])
for b in BANDS:
    edge[f'대당 {b}'] = edge[f'누적 {b}'] / edge[f'운행 {b}'].where(edge[f'운행 {b}'] > 0)
edge.to_csv(WORK / '간선가중치_운행횟수_전체.csv', index=False, encoding='utf-8-sig')
inner = edge[(edge['출발 구'] != '서울 밖') & (edge['도착 구'] != '서울 밖')]
print(f"정류장 쌍 간선 {len(edge):,}개 (전체 표 {len(base):,}개), 양 끝 서울 안 {len(inner):,}개")

print('\n===== 요약 (정류장 쌍 간선)')
rows = []
for k in ('누적', '운행', '대당'):
    for b in BANDS:
        s = edge[f'{k} {b}'].dropna()
        rows.append({'값': k, '시간대': b, '중앙값': s.median(), '90%': s.quantile(.9), '99%': s.quantile(.99), '최대': s.max(), '최소': s.min()})
print(pd.DataFrame(rows).round(1).to_string(index=False))
print('\n한 대당 인원 점검 :')
for b in BANDS:
    v, n = edge[f'대당 {b}'], edge[f'운행 {b}']
    print(f"  {b} : 운행 0 간선 {(n == 0).sum()}개, 음수 {(v < 0).mean():.1%}, 60명 초과 {(v > 60).sum()}개, "
          f"운행 {MIN_TRIPS}회 미만 간선 {(n < MIN_TRIPS).mean():.1%}, 누적·운행 순위 상관 ρ = {stats.spearmanr(edge[f'누적 {b}'], n)[0]:.3f}")
    print(f"     전체 합 기준 대당 {edge[f'누적 {b}'].sum() / n.sum():.1f}명")
print('\n운행 필터 없는 한 대당 인원 상위 8개 (하루 전체) :')
print(inner.nlargest(8, '대당 하루 전체')[['출발 정류장', '도착 정류장', '출발 구', '노선 수', '누적 하루 전체', '운행 하루 전체', '대당 하루 전체']].round(1).to_string(index=False))
for b in BANDS:
    print(f'\n===== {b} 한 대당 인원 상위 8개 (운행 {MIN_TRIPS}회 이상)')
    print(inner[inner[f'운행 {b}'] >= MIN_TRIPS].nlargest(8, f'대당 {b}')[['출발 정류장', '도착 정류장', '출발 구', '노선 수', f'누적 {b}', f'운행 {b}', f'대당 {b}']].round(1).to_string(index=False))
print('\n143번 앞 3개 구간 점검 :')
print(exact[exact['노선번호'] == '143'].head(3)[['순번', '누적 하루 전체', '운행 하루 전체', '누적 06–09시', '운행 06–09시']].round(1).to_string(index=False))

# ---------------- 4. 상위 20개 표
MEASURE = {'누적': '누적', '운행횟수': '운행', '한 대당 인원': '대당'}
tables = {}
for label, k in MEASURE.items():
    for b in BANDS:
        src = inner[inner[f'운행 {b}'] >= MIN_TRIPS] if k == '대당' else inner
        tables[f'{label}|{b}'] = [[x['출발 정류장'], x['도착 정류장'], x['출발 구'], int(x['노선 수']), round(x[f'누적 {b}']), round(x[f'운행 {b}'], 1),
                                   None if pd.isna(x[f'대당 {b}']) else round(x[f'대당 {b}'], 1)] for _, x in src.nlargest(TOP_TABLE, f'{k} {b}').iterrows()]
radio = lambda name, items: ' '.join(f'<label><input type="radio" name="{name}" value="{x}"{" checked" if i == 0 else ""}> {x}</label>' for i, x in enumerate(items))
page = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>간선 누적과 운행횟수</title>
<style>
:root {{ --fg: #1f2933; --bg: #ffffff; --line: #d8dee4; --mark: #fdecea; --muted: #52606d; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg: #e4e7eb; --bg: #1f2933; --line: #3e4c59; --mark: #5c2b29; --muted: #9aa5b1; }} }}
body {{ font-family: 'Malgun Gothic', sans-serif; color: var(--fg); background: var(--bg); margin: 16px; }}
.controls {{ margin: 8px 0; }} label {{ margin-right: 12px; white-space: nowrap; }} .wrap {{ overflow-x: auto; }}
table {{ border-collapse: collapse; font-size: 14px; }} th, td {{ border-bottom: 1px solid var(--line); padding: 5px 8px; }}
.n {{ text-align: right; font-variant-numeric: tabular-nums; }} .on {{ background: var(--mark); font-weight: 700; }}
p {{ color: var(--muted); font-size: 13px; line-height: 1.6; max-width: 900px; }}
</style></head><body>
<h2>간선 누적과 운행횟수 상위 {TOP_TABLE}개</h2>
<div class="controls"><b>기준</b> {radio('m', list(MEASURE))}</div>
<div class="controls"><b>시간대</b> {radio('b', list(BANDS))}</div>
<div class="wrap"><table id="t"></table></div>
<p>2022년 4월 30일 평균, 양 끝이 서울 안인 간선. 누적 = 노선 첫 정류장부터 누적한 (승차 − 하차), 명/일, 하차 보정 끔. 운행횟수 = 출발 정류장을 지난 횟수(OA-21220), 회/일.
한 대당 인원 = 누적 ÷ 운행횟수이고, 그 시간대 운행이 하루 평균 {MIN_TRIPS}회 미만인 간선은 순위에서 뺐다(분모가 작아 값이 튀기 때문). 같은 구간을 지나는 노선은 누적과 운행횟수를 각각 더했다.
시간대 값은 그 시간대 전체의 합이고, 06–09시·16–19시는 4시간, 10–15시는 6시간이다. 누적은 승하차 인원으로 추정한 값으로, 실제 재차 인원과 대조하지 않았다.</p>
<script>
var D = {json.dumps(tables, ensure_ascii=False)}, COL = {{'누적': 4, '운행횟수': 5, '한 대당 인원': 6}};
function val(n) {{ return document.querySelector('input[name=' + n + ']:checked').value; }}
function fmt(v) {{ return v === null ? '' : v.toLocaleString(); }}
function render() {{
  var m = val('m'), rows = D[m + '|' + val('b')], c = COL[m], on = function (i) {{ return i === c ? ' on' : ''; }};
  var h = '<tr><th class="n">순위</th><th>출발</th><th>도착</th><th>출발 구</th><th class="n">노선 수</th><th class="n' + on(4) + '">누적</th><th class="n' + on(5) + '">운행횟수</th><th class="n' + on(6) + '">한 대당 인원</th></tr>';
  rows.forEach(function (r, i) {{
    h += '<tr><td class="n">' + (i + 1) + '</td><td>' + r[0] + '</td><td>' + r[1] + '</td><td>' + r[2] + '</td><td class="n">' + r[3] + '</td>';
    [4, 5, 6].forEach(function (j) {{ h += '<td class="n' + on(j) + '">' + fmt(r[j]) + '</td>'; }});
    h += '</tr>';
  }});
  document.getElementById('t').innerHTML = h;
}}
document.querySelectorAll('input[type=radio]').forEach(function (e) {{ e.addEventListener('change', render); }});
render();
</script></body></html>
'''
(HTML / '간선_누적_운행횟수_상위20표.html').write_text(page, encoding='utf-8')

# ---------------- 5. 지도
PLAIN = ['#08519c', '#3182bd', '#6baed6', '#fdae61', '#f46d43', '#d73027', '#7f0000']
POS = ['#fecc5c', '#fd8d3c', '#f03b20', '#bd0026', '#67000d']
NEG = ['#9ecae1', '#3182bd', '#08306b']
GRAY = '#9e9e9e'
Q_PLAIN, Q_POS, Q_NEG = [25, 50, 75, 90, 97, 99.5], [50, 75, 90, 97], [50, 90]
m = edge.dropna(subset=['출발 위도', '출발 경도', '도착 위도', '도착 경도']).copy()
SUB = [b for b in BANDS if b != '하루 전체']


def scale_of(v, signed, zero=1):
    v = v[~np.isnan(v)]
    if signed:
        return {'pos': np.percentile(v[v >= zero], Q_POS).round(2).tolist(), 'neg': np.percentile(-v[v <= -zero], Q_NEG).round(2).tolist()}
    return {'cuts': np.percentile(v[v > 0], Q_PLAIN).round(2).tolist()}


scale = {'누적': {'band': scale_of(m[[f'누적 {b}' for b in SUB]].to_numpy().ravel(), True), 'day': scale_of(m['누적 하루 전체'].to_numpy(), True)},
         '운행횟수': {'band': scale_of(m[[f'운행 {b}' for b in SUB]].to_numpy().ravel(), False), 'day': scale_of(m['운행 하루 전체'].to_numpy(), False)}}
per_bus = scale_of(m[[f'대당 {b}' for b in BANDS]].to_numpy().ravel(), True, zero=0.1)
scale['한 대당 인원'] = {'band': per_bus, 'day': per_bus}
print('\n지도 색 구간 :', scale)
names = pd.unique(pd.concat([m['출발 정류장'], m['도착 정류장']]).fillna('이름 없음')).tolist()
idx = {n: i for i, n in enumerate(names)}
order = list(BANDS)
rows = [[round(x['출발 위도'], 5), round(x['출발 경도'], 5), round(x['도착 위도'], 5), round(x['도착 경도'], 5),
         idx[x['출발 정류장'] if pd.notna(x['출발 정류장']) else '이름 없음'], idx[x['도착 정류장'] if pd.notna(x['도착 정류장']) else '이름 없음'],
         [int(round(x[f'누적 {b}'])) for b in order], [round(x[f'운행 {b}'], 1) for b in order]] for _, x in m.iterrows()]
load_dotenv(P2 / '.env')
CARTO_KEY = (os.environ.get('CARTO_KEY') or os.environ.get('CARTO_KEYS') or '').strip().strip('"').strip("'")
if not CARTO_KEY:
    sys.exit('p2/.env에 CARTO 키가 없다')
# OpenStreetMap 타일은 Referer 없는 요청에 Access blocked 그림을 돌려보내므로 쓰지 않는다. HTML 안에 키가 들어가니 공유에 주의한다
fmap = folium.Map(location=[37.5502, 126.982], zoom_start=12, prefer_canvas=True,
                  tiles=f'https://basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={CARTO_KEY}',
                  attr='&copy; OpenStreetMap contributors &copy; CARTO')
radios = ' '.join(f'<label style="white-space:nowrap;"><input type="radio" name="measure" value="{x}"{" checked" if x == "한 대당 인원" else ""}> {x}</label>' for x in MEASURE)
fmap.get_root().html.add_child(folium.Element(
    '<div id="edgeLegend" style="position:fixed; top:12px; right:12px; z-index:9999; background:white; padding:8px 12px;'
    'border:1px solid #999; border-radius:4px; font-size:12px; max-width:230px;"></div>'
    '<div style="position:fixed; bottom:24px; left:50%; transform:translateX(-50%); z-index:9999; background:white;'
    'padding:8px 14px; border:1px solid #999; border-radius:6px; font-size:13px; width:min(620px, 88vw);">'
    f'<div style="margin-bottom:6px;"><b>기준</b> {radios}</div>'
    '<div style="display:flex; align-items:center; gap:10px;"><b id="edgeBand" style="width:70px;"></b>'
    '<input id="edgeSlider" type="range" min="0" max="3" step="1" value="0" style="flex:1;"></div></div>'))
js = """
document.addEventListener('DOMContentLoaded', function () {
  var map = __MAP__, E = __EDGES__, NAMES = __NAMES__, SCALE = __SCALE__, BANDS = __BANDS__;
  var PLAIN = __PLAIN__, POS = __POS__, NEG = __NEG__, GRAY = '__GRAY__';
  var NOTE = {'누적': '노선 첫 정류장부터 누적한 (승차 − 하차). 파랑 = 음수.', '운행횟수': '출발 정류장을 지난 버스 횟수.',
              '한 대당 인원': '누적 ÷ 운행횟수. 파랑 = 음수, 회색 = 운행 없음 또는 0에 가까움.'};
  var pos = 0, measure = '한 대당 인원';
  var slider = document.getElementById('edgeSlider'), label = document.getElementById('edgeBand'), legend = document.getElementById('edgeLegend');
  var group = L.layerGroup(), renderer = L.canvas({padding: 0.5});
  var lines = E.map(function (r) {
    var line = L.polyline([[r[0], r[1]], [r[2], r[3]]], {renderer: renderer, weight: 2.2, opacity: 0.9});
    line.bindTooltip(NAMES[r[4]] + ' → ' + NAMES[r[5]], {sticky: true});
    line.row = r;
    return line;
  });
  function value(r) {
    if (measure === '누적') return r[6][pos];
    if (measure === '운행횟수') return r[7][pos];
    return r[7][pos] > 0 ? r[6][pos] / r[7][pos] : null;
  }
  function colorOf(v) {
    var s = SCALE[measure][pos === 0 ? 'day' : 'band'], i, zero = measure === '한 대당 인원' ? 0.1 : 1;
    if (v === null) return GRAY;
    if (s.cuts) { if (v <= 0) return GRAY; for (i = s.cuts.length - 1; i >= 0; i--) if (v >= s.cuts[i]) return PLAIN[i + 1]; return PLAIN[0]; }
    if (Math.abs(v) < zero) return GRAY;
    if (v < 0) { for (i = s.neg.length - 1; i >= 0; i--) if (-v >= s.neg[i]) return NEG[i + 1]; return NEG[0]; }
    for (i = s.pos.length - 1; i >= 0; i--) if (v >= s.pos[i]) return POS[i + 1];
    return POS[0];
  }
  function swatches(colors) {
    return colors.map(function (c) { return '<span style="display:inline-block; width:22px; height:10px; background:' + c + ';"></span>'; }).join('');
  }
  function renderLegend() {
    var s = SCALE[measure].band;
    var bar = s.cuts ? '<div>낮음 ' + swatches(PLAIN) + ' 높음</div>' : '<div>음수 ' + swatches(NEG.slice().reverse()) + ' 0 ' + swatches([GRAY].concat(POS)) + ' 양수</div>';
    var note = measure === '한 대당 인원' ? '색 기준은 전체 간선과 네 칸 공통입니다.'
      : (pos === 0 ? '하루 전체는 값의 규모가 달라 따로 고정한 색 기준입니다.' : '색 기준은 전체 간선과 세 시간대 공통입니다. 시간대 전체 합(10–15시는 6시간, 나머지는 4시간).');
    legend.innerHTML = '<b>간선 ' + measure + '</b><br>' + NOTE[measure] + '<br>' + bar + '<div style="margin-top:4px; color:#555;">' + note + ' 2022년 4월 30일 평균.</div>';
  }
  function render() {
    label.textContent = BANDS[pos]; slider.value = pos;
    map.removeLayer(group);
    group.clearLayers();
    lines.slice().sort(function (a, b) { return Math.abs(value(a.row) || 0) - Math.abs(value(b.row) || 0); }).forEach(function (line) {
      line.setStyle({color: colorOf(value(line.row))});
      group.addLayer(line);
    });
    group.addTo(map);
    renderLegend();
  }
  document.querySelectorAll('input[name=measure]').forEach(function (r) {
    r.addEventListener('change', function () { measure = this.value; render(); });
  });
  slider.addEventListener('input', function () { pos = +slider.value; render(); });
  render();
});
"""
for key, val in {'__MAP__': fmap.get_name(), '__EDGES__': json.dumps(rows, ensure_ascii=False, separators=(',', ':')),
                 '__NAMES__': json.dumps(names, ensure_ascii=False), '__SCALE__': json.dumps(scale, ensure_ascii=False),
                 '__BANDS__': json.dumps(order, ensure_ascii=False), '__PLAIN__': json.dumps(PLAIN), '__POS__': json.dumps(POS),
                 '__NEG__': json.dumps(NEG), '__GRAY__': GRAY}.items():
    js = js.replace(key, val)
fmap.get_root().script.add_child(folium.Element(js))
fmap.save(HTML / '간선_누적_운행횟수_지도.html')
print(f"\n저장 : {HTML}")
