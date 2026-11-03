"""구간(간선) 가중치 지도. edge_weight_measured.py가 만든 간선가중치_실측_전체.csv를 읽어 folium html을 만든다.

방식 5개는 라디오 버튼, 시간대 3개는 슬라이더로 고른다. 간선의 값은 숫자 대신 색으로만 보여 준다(마우스를 올리면 정류장 이름만 나온다).
색 구간은 방식마다 전체 간선과 세 시간대를 합쳐 한 번만 계산해 고정한다. 지도를 움직여도, 시간대를 바꿔도 같은 값은 같은 색이다.
"""
import json
import os
import sys
from pathlib import Path

import folium
import numpy as np
import pandas as pd
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parents[1] / 'outputs'
BANDS = ['06–09시', '10–15시', '16–19시']
MEASURES = ['승차', '하차', '승하차', '구간 차이', '누적']
SIGNED = {'구간 차이', '누적'}                    # 음수가 나올 수 있는 방식
Q_PLAIN = [25, 50, 75, 90, 97, 99.5]              # 음수가 없는 방식 : 7개 구간
Q_POS, Q_NEG = [50, 75, 90, 97], [50, 90]         # 음수가 있는 방식 : 양수 5개, 음수 3개 구간
ZERO = 1                                          # |값| < 1명은 0으로 보고 회색
PLAIN = ['#08519c', '#3182bd', '#6baed6', '#fdae61', '#f46d43', '#d73027', '#7f0000']
POS = ['#fecc5c', '#fd8d3c', '#f03b20', '#bd0026', '#67000d']
NEG = ['#9ecae1', '#3182bd', '#08306b']           # 0에 가까운 쪽부터
GRAY = '#9e9e9e'

e = pd.read_csv(OUT / '간선가중치_실측_전체.csv', encoding='utf-8-sig')
n_all = len(e)
coord = ['출발 위도', '출발 경도', '도착 위도', '도착 경도']
e = e.dropna(subset=coord)
print(f'간선 {n_all:,}개 중 좌표가 있어 그리는 간선 {len(e):,}개')

scale = {}
for m in MEASURES:
    v = e[[f'{m} {b}' for b in BANDS]].to_numpy().ravel()
    if m in SIGNED:
        pos, neg = v[v >= ZERO], -v[v <= -ZERO]
        scale[m] = {'pos': np.percentile(pos, Q_POS).round(1).tolist(), 'neg': np.percentile(neg, Q_NEG).round(1).tolist()}
    else:
        scale[m] = {'cuts': np.percentile(v[v >= ZERO], Q_PLAIN).round(1).tolist()}
    print(f'{m} 색 구간 : {scale[m]} / 값 0 근처 비중 {(np.abs(v) < ZERO).mean():.1%}, 음수 비중 {(v <= -ZERO).mean():.1%}')

names = pd.unique(pd.concat([e['출발 정류장'], e['도착 정류장']]).fillna('이름 없음')).tolist()
idx = {n: i for i, n in enumerate(names)}
rows = [[round(r['출발 위도'], 5), round(r['출발 경도'], 5), round(r['도착 위도'], 5), round(r['도착 경도'], 5),
         idx[r['출발 정류장'] if pd.notna(r['출발 정류장']) else '이름 없음'],
         idx[r['도착 정류장'] if pd.notna(r['도착 정류장']) else '이름 없음'],
         *[int(round(r[f'{m} {b}'])) for m in MEASURES for b in BANDS]] for _, r in e.iterrows()]

load_dotenv(Path(__file__).resolve().parents[2] / '.env')
CARTO_KEY = (os.environ.get('CARTO_KEY') or os.environ.get('CARTO_KEYS') or '').strip().strip('"').strip("'")
if not CARTO_KEY:
    sys.exit('p2/.env에 CARTO 키가 없다')
# OpenStreetMap 타일은 Referer 없는 요청에 Access blocked 그림을 돌려보내므로 쓰지 않는다. HTML 안에 키가 들어가니 공유에 주의한다
fmap = folium.Map(location=[37.5502, 126.982], zoom_start=12, prefer_canvas=True,
                  tiles=f'https://basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={CARTO_KEY}',
                  attr='&copy; OpenStreetMap contributors &copy; CARTO')
radios = ' '.join(f'<label style="white-space:nowrap;"><input type="radio" name="measure" value="{m}"{" checked" if m == "누적" else ""}> {m}</label>'
                  for m in MEASURES)
fmap.get_root().html.add_child(folium.Element(
    '<div id="edgeLegend" style="position:fixed; top:12px; right:12px; z-index:9999; background:white; padding:8px 12px;'
    'border:1px solid #999; border-radius:4px; font-size:12px; max-width:230px;"></div>'
    '<div style="position:fixed; bottom:24px; left:50%; transform:translateX(-50%); z-index:9999; background:white;'
    'padding:8px 14px; border:1px solid #999; border-radius:6px; font-size:13px; width:min(620px, 88vw);">'
    f'<div style="margin-bottom:6px;"><b>방식</b> {radios}</div>'
    '<div style="display:flex; align-items:center; gap:10px;">'
    '<button id="edgePlay" style="width:34px;">▶</button><b id="edgeBand" style="width:70px;"></b>'
    '<input id="edgeSlider" type="range" min="0" max="2" step="1" value="0" style="flex:1;"></div></div>'))

js = """
document.addEventListener('DOMContentLoaded', function () {
  var map = __MAP__, E = __EDGES__, NAMES = __NAMES__, SCALE = __SCALE__, BANDS = __BANDS__, MEASURES = __MEASURES__;
  var PLAIN = __PLAIN__, POS = __POS__, NEG = __NEG__, GRAY = '__GRAY__', ZERO = __ZERO__;
  var NOTE = {'승차': '출발 정류장에서 탄 인원', '하차': '도착 정류장에서 내린 인원', '승하차': '승차 + 하차',
              '구간 차이': '승차 − 하차. 빨강 = 승차가 많음, 파랑 = 하차가 많음',
              '누적': '노선 첫 정류장부터 누적한 (승차 − 하차). 구간을 지나는 인원 추정. 파랑 = 음수(승하차가 맞지 않는 구간)'};
  var band = 0, measure = '누적', timer = null;
  var slider = document.getElementById('edgeSlider'), label = document.getElementById('edgeBand'),
      play = document.getElementById('edgePlay'), legend = document.getElementById('edgeLegend');
  var group = L.layerGroup(), renderer = L.canvas({padding: 0.5});
  var lines = E.map(function (r) {
    var line = L.polyline([[r[0], r[1]], [r[2], r[3]]], {renderer: renderer, weight: 2.2, opacity: 0.9});
    line.bindTooltip(NAMES[r[4]] + ' → ' + NAMES[r[5]], {sticky: true});
    line.row = r;
    return line;
  });
  function value(r) { return r[6 + MEASURES.indexOf(measure) * BANDS.length + band]; }
  function colorOf(v) {
    var s = SCALE[measure], i;
    if (Math.abs(v) < ZERO) return GRAY;
    if (s.cuts) { for (i = s.cuts.length - 1; i >= 0; i--) if (v >= s.cuts[i]) return PLAIN[i + 1]; return PLAIN[0]; }
    if (v < 0) { for (i = s.neg.length - 1; i >= 0; i--) if (-v >= s.neg[i]) return NEG[i + 1]; return NEG[0]; }
    for (i = s.pos.length - 1; i >= 0; i--) if (v >= s.pos[i]) return POS[i + 1];
    return POS[0];
  }
  function swatches(colors) {
    return colors.map(function (c) { return '<span style="display:inline-block; width:22px; height:10px; background:' + c + ';"></span>'; }).join('');
  }
  function renderLegend() {
    var s = SCALE[measure], bar;
    if (s.cuts) bar = '<div>낮음 ' + swatches(PLAIN) + ' 높음</div>';
    else bar = '<div>음수 ' + swatches(NEG.slice().reverse()) + ' 0 ' + swatches([GRAY].concat(POS)) + ' 양수</div>';
    legend.innerHTML = '<b>간선 ' + measure + '</b><br>' + NOTE[measure] + '<br>' + bar +
      '<div style="margin-top:4px; color:#555;">색 기준은 전체 간선과 세 시간대 공통입니다. 2022년 4월 30일 평균, 시간대 전체 합(10–15시는 6시간, 나머지는 4시간).</div>';
  }
  function render() {
    label.textContent = BANDS[band]; slider.value = band;
    map.removeLayer(group);
    group.clearLayers();
    lines.slice().sort(function (a, b) { return Math.abs(value(a.row)) - Math.abs(value(b.row)); }).forEach(function (line) {
      line.setStyle({color: colorOf(value(line.row))});
      group.addLayer(line);
    });
    group.addTo(map);
  }
  document.querySelectorAll('input[name=measure]').forEach(function (r) {
    r.addEventListener('change', function () { measure = this.value; renderLegend(); render(); });
  });
  slider.addEventListener('input', function () { band = +slider.value; render(); });
  play.addEventListener('click', function () {
    if (timer) { clearInterval(timer); timer = null; play.textContent = '▶'; return; }
    play.textContent = '❚❚';
    timer = setInterval(function () { band = (band + 1) % BANDS.length; render(); }, 2000);
  });
  renderLegend(); render();
});
"""
for key, val in {'__MAP__': fmap.get_name(), '__EDGES__': json.dumps(rows, ensure_ascii=False, separators=(',', ':')),
                 '__NAMES__': json.dumps(names, ensure_ascii=False), '__SCALE__': json.dumps(scale, ensure_ascii=False),
                 '__BANDS__': json.dumps(BANDS, ensure_ascii=False), '__MEASURES__': json.dumps(MEASURES, ensure_ascii=False),
                 '__PLAIN__': json.dumps(PLAIN), '__POS__': json.dumps(POS), '__NEG__': json.dumps(NEG),
                 '__GRAY__': GRAY, '__ZERO__': str(ZERO)}.items():
    js = js.replace(key, val)
fmap.get_root().script.add_child(folium.Element(js))
path = OUT / '간선가중치_실측_지도.html'
fmap.save(path)
print(f'지도 저장 : {path} ({path.stat().st_size / 1e6:.1f}MB)')
