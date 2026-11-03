"""구간(간선) 가중치 지도 : 색 구간을 일정 간격으로 나눈 0–23시 지도. 혼자 튀는 간선을 찾는 용도다.

edge_weight_map_hourly.py(분위수 구간)와 슬라이더, 라디오 버튼, 색은 같고 색 구간 계산만 다르다. 두 스크립트는 서로 독립이다.
색 구간은 방식마다 자기 값의 최댓값(음수가 있는 방식은 양수·음수 각각의 최댓값)을 색 수만큼 똑같이 나눈다.
24개 시간은 한 기준을 함께 쓰고, 하루 전체 칸은 값의 규모가 달라 따로 계산한다.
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
HOURS = [f'{x:02d}시' for x in range(24)]
DAY = '하루 전체'
MEASURES = ['승차', '하차', '승하차', '구간 차이', '누적']
SIGNED = {'구간 차이', '누적'}
ZERO = 1
PLAIN = ['#08519c', '#3182bd', '#6baed6', '#fdae61', '#f46d43', '#d73027', '#7f0000']
POS = ['#fecc5c', '#fd8d3c', '#f03b20', '#bd0026', '#67000d']
NEG = ['#9ecae1', '#3182bd', '#08306b']
GRAY = '#9e9e9e'

base = pd.read_csv(OUT / '간선가중치_실측_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
hour = pd.read_csv(OUT / '간선가중치_실측_시간별.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
e = base.merge(hour, on=['출발ID', '도착ID'], validate='one_to_one')
n_all = len(e)
e = e.dropna(subset=['출발 위도', '출발 경도', '도착 위도', '도착 경도'])
print(f'간선 {n_all:,}개 중 좌표가 있어 그리는 간선 {len(e):,}개')


def values(m, cols):
    """방식 m의 값을 2차원 배열로 낸다."""
    on, off = e[[f'승차 {c}' for c in cols]].to_numpy(), e[[f'하차 {c}' for c in cols]].to_numpy()
    return {'승차': on, '하차': off, '승하차': on + off, '구간 차이': on - off,
            '누적': e[[f'누적 {c}' for c in cols]].to_numpy() if '누적' == m else None}[m]


def equal_cuts(top, n):
    """0부터 top까지를 n칸으로 똑같이 나눈 경계(n - 1개)."""
    return [round(float(top) * k / n, 1) for k in range(1, n)]


def make_scale(m, cols):
    v = values(m, cols).ravel()
    if m in SIGNED:
        return {'pos': equal_cuts(v.max(), len(POS)), 'neg': equal_cuts(-v.min(), len(NEG))}
    return {'cuts': equal_cuts(v.max(), len(PLAIN))}


scale = {m: make_scale(m, HOURS) for m in MEASURES}
scale_day = {m: make_scale(m, [DAY]) for m in MEASURES}
print('시간별 색 구간 :', scale)
print('하루 전체 색 구간 :', scale_day)


def share_by_color(m, cols, s):
    """간선·시간 값이 색 칸마다 몇 %인지 낸다(|값| < ZERO 제외)."""
    v = values(m, cols).ravel()
    v = v[np.abs(v) >= ZERO]
    if m in SIGNED:
        return {'양수': (np.bincount(np.searchsorted(s['pos'], v[v > 0], side='right'), minlength=len(POS)) / len(v)).round(4).tolist(),
                '음수': (np.bincount(np.searchsorted(s['neg'], -v[v < 0], side='right'), minlength=len(NEG)) / len(v)).round(4).tolist()}
    return (np.bincount(np.searchsorted(s['cuts'], v, side='right'), minlength=len(PLAIN)) / len(v)).round(4).tolist()


for m in MEASURES:
    print(f'{m} 색 칸별 비중 : 시간 {share_by_color(m, HOURS, scale[m])} / 하루 {share_by_color(m, [DAY], scale_day[m])}')

names = pd.unique(pd.concat([e['출발 정류장'], e['도착 정류장']]).fillna('이름 없음')).tolist()
idx = {n: i for i, n in enumerate(names)}
order = [*HOURS, DAY]
on_v = e[[f'승차 {c}' for c in order]].to_numpy().round().astype(int)
off_v = e[[f'하차 {c}' for c in order]].to_numpy().round().astype(int)
load_v = e[[f'누적 {c}' for c in order]].to_numpy().round().astype(int)
rows = [[round(a, 5), round(b, 5), round(c, 5), round(d, 5), idx[s if pd.notna(s) else '이름 없음'], idx[t if pd.notna(t) else '이름 없음'],
         on_v[i].tolist(), off_v[i].tolist(), load_v[i].tolist()]
        for i, (a, b, c, d, s, t) in enumerate(zip(e['출발 위도'], e['출발 경도'], e['도착 위도'], e['도착 경도'], e['출발 정류장'], e['도착 정류장']))]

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
    '<button id="edgePlay" style="width:34px;">▶</button><b id="edgeHour" style="width:70px;"></b>'
    '<input id="edgeSlider" type="range" min="0" max="24" step="1" value="8" style="flex:1;"></div></div>'))

js = """
document.addEventListener('DOMContentLoaded', function () {
  var map = __MAP__, E = __EDGES__, NAMES = __NAMES__, SCALE = __SCALE__, SCALE_DAY = __SCALE_DAY__;
  var PLAIN = __PLAIN__, POS = __POS__, NEG = __NEG__, GRAY = '__GRAY__', ZERO = __ZERO__, DAY = 24;
  var NOTE = {'승차': '출발 정류장에서 탄 인원', '하차': '도착 정류장에서 내린 인원', '승하차': '승차 + 하차',
              '구간 차이': '승차 − 하차. 빨강 = 승차가 많음, 파랑 = 하차가 많음',
              '누적': '노선 첫 정류장부터 누적한 (승차 − 하차). 파랑 = 음수. 1시간 단위 값은 버스가 한 시간 안에 노선을 다 돌지 못해 어긋남이 큽니다.'};
  var pos = 8, measure = '누적', timer = null;
  var slider = document.getElementById('edgeSlider'), label = document.getElementById('edgeHour'),
      play = document.getElementById('edgePlay'), legend = document.getElementById('edgeLegend');
  var group = L.layerGroup(), renderer = L.canvas({padding: 0.5});
  var lines = E.map(function (r) {
    var line = L.polyline([[r[0], r[1]], [r[2], r[3]]], {renderer: renderer, weight: 2.2, opacity: 0.9});
    line.bindTooltip(NAMES[r[4]] + ' → ' + NAMES[r[5]], {sticky: true});
    line.row = r;
    return line;
  });
  function value(r) {
    var on = r[6][pos], off = r[7][pos];
    if (measure === '승차') return on;
    if (measure === '하차') return off;
    if (measure === '승하차') return on + off;
    if (measure === '구간 차이') return on - off;
    return r[8][pos];
  }
  function colorOf(v) {
    var s = (pos === DAY ? SCALE_DAY : SCALE)[measure], i;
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
    legend.innerHTML = '<b>간선 ' + measure + ' (일정 간격)</b><br>' + NOTE[measure] + '<br>' + bar +
      '<div style="margin-top:4px; color:#555;">' + (pos === DAY
        ? '하루 전체 색 기준은 이 방식의 하루 전체 최댓값을 똑같이 나눈 값이고, 시간별 칸과 다른 기준입니다.'
        : '색 기준은 이 방식의 24개 시간 최댓값을 똑같이 나눈 값입니다.') + ' 2022년 4월 30일 평균.</div>';
  }
  function render() {
    label.textContent = pos === DAY ? '0–23시 전체' : (pos < 10 ? '0' : '') + pos + '시'; slider.value = pos;
    map.removeLayer(group);
    group.clearLayers();
    lines.slice().sort(function (a, b) { return Math.abs(value(a.row)) - Math.abs(value(b.row)); }).forEach(function (line) {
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
  play.addEventListener('click', function () {
    if (timer) { clearInterval(timer); timer = null; play.textContent = '▶'; return; }
    play.textContent = '❚❚';
    timer = setInterval(function () { pos = (pos + 1) % 25; render(); }, 1500);
  });
  render();
});
"""
for key, val in {'__MAP__': fmap.get_name(), '__EDGES__': json.dumps(rows, ensure_ascii=False, separators=(',', ':')),
                 '__NAMES__': json.dumps(names, ensure_ascii=False), '__SCALE__': json.dumps(scale, ensure_ascii=False),
                 '__SCALE_DAY__': json.dumps(scale_day, ensure_ascii=False), '__PLAIN__': json.dumps(PLAIN), '__POS__': json.dumps(POS),
                 '__NEG__': json.dumps(NEG), '__GRAY__': GRAY, '__ZERO__': str(ZERO)}.items():
    js = js.replace(key, val)
fmap.get_root().script.add_child(folium.Element(js))
path = OUT / '간선가중치_실측_지도_0-23시_일정간격.html'
fmap.save(path)
print(f'지도 저장 : {path} ({path.stat().st_size / 1e6:.1f}MB)')
