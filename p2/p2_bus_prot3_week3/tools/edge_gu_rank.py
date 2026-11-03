"""상위 20개 표와 같은 간선(양 끝 서울 안)으로 반대 방향 간선 비율과 구별 순위 합을 낸다.
구별 표는 ../outputs/구별_간선순위합.html로 저장한다(git 무시).

순위 : 시간대마다 전체 간선에 매긴다. 1위 = 가장 많음. 같은 값은 평균 순위.
출발 구 = 승차 순위의 합, 도착 구 = 하차 순위의 합.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parents[1] / 'outputs'
BANDS = ['하루 전체', '06–09시', '10–15시', '16–19시']
GU = ['종로구', '중구', '용산구', '성동구', '광진구', '동대문구', '중랑구', '성북구', '강북구', '도봉구',
      '노원구', '은평구', '서대문구', '마포구', '양천구', '강서구', '구로구', '금천구', '영등포구', '동작구',
      '관악구', '서초구', '강남구', '송파구', '강동구']
pd.set_option('display.width', 240)
pd.set_option('display.max_columns', 40)
pd.set_option('display.unicode.east_asian_width', True)

e = pd.read_csv(OUT / '간선가중치_실측_전체.csv', encoding='utf-8-sig', dtype={'출발ID': str, '도착ID': str})
inner = e[(e['출발 구'] != '서울 밖') & (e['도착 구'] != '서울 밖')].copy()
print(f'간선 {len(inner):,}개 (양 끝 서울 안)')

# ---------------- 반대 방향 간선
pairs = set(zip(inner['출발ID'], inner['도착ID']))
has_rev = np.array([(b, a) in pairs for a, b in zip(inner['출발ID'], inner['도착ID'])])
print(f"정확히 B → A가 있는 간선 {has_rev.sum():,}개 ({has_rev.mean():.1%}), 없는 간선 {(~has_rev).sum():,}개 ({(~has_rev).mean():.1%})")
top20 = inner.nlargest(20, '승차 하루 전체')
print(f"승차 상위 20개 중 정확한 반대 방향이 있는 간선 {sum((b, a) in pairs for a, b in zip(top20['출발ID'], top20['도착ID']))}개")
# 이름이 같은 정류장 쌍으로 비교 (길 건너 맞은편 정류장은 ID가 달라도 이름이 같거나 비슷한 경우가 많다)
names = set(zip(inner['출발 정류장'], inner['도착 정류장']))
has_rev_name = np.array([(b, a) in names for a, b in zip(inner['출발 정류장'], inner['도착 정류장'])])
print(f"정류장 이름 기준으로 B → A가 있는 간선 {has_rev_name.sum():,}개 ({has_rev_name.mean():.1%})")
print('예 (승차 상위 5개와 이름 기준 반대 방향 유무) :')
for _, r in top20.head(5).iterrows():
    print(f"  {r['출발 정류장']} → {r['도착 정류장']} : ID 기준 {'있음' if (r['도착ID'], r['출발ID']) in pairs else '없음'}, "
          f"이름 기준 {'있음' if (r['도착 정류장'], r['출발 정류장']) in names else '없음'}")


# ---------------- 구별 순위 합
def table(kind, side):
    out = {'간선 수': inner.groupby(f'{side} 구').size().reindex(GU)}
    for b in BANDS:
        rank = inner[f'{kind} {b}'].rank(ascending=False, method='average')
        out[f'합 {b}'] = rank.groupby(inner[f'{side} 구']).sum().reindex(GU)
        out[f'평균 {b}'] = rank.groupby(inner[f'{side} 구']).mean().reindex(GU)
    return pd.DataFrame(out)


for kind, side in [('승차', '출발'), ('하차', '도착')]:
    t = table(kind, side)
    print(f"\n===== {side} 구별 {kind} 순위 합 (1위 = 가장 많음, 합의 오름차순은 하루 전체 기준)")
    print(t[['간선 수', *[f'합 {b}' for b in BANDS]]].round(0).astype(int).sort_values(f'합 {BANDS[0]}').to_string())
    print(f"\n{side} 구별 평균 순위 (간선 수의 영향을 뺀 값)")
    print(t[[f'평균 {b}' for b in BANDS]].round(0).astype(int).sort_values(f'평균 {BANDS[0]}').to_string())
    print(f"간선 수와 합의 순위 상관 ρ = {stats.spearmanr(t['간선 수'], t[f'합 {BANDS[0]}'])[0]:.3f}")

# ---------------- html 표 : 열 제목을 누르면 정렬된다
HTML_DIR = OUT
HTML_DIR.mkdir(exist_ok=True)
COLS = ['간선 수', *[f'합 {b}' for b in BANDS], *[f'평균 {b}' for b in BANDS]]
data, rho = {}, {}
for kind, side in [('승차', '출발'), ('하차', '도착')]:
    t = table(kind, side)
    data[side] = [[g, *[int(round(t.loc[g, c])) for c in COLS]] for g in t.sort_values(f'합 {BANDS[0]}').index]
    rho[side] = round(stats.spearmanr(t['간선 수'], t[f'합 {BANDS[0]}'])[0], 3)
head = ''.join(f'<th class="n" data-c="{i + 1}">{c.replace("합 ", "합<br>").replace("평균 ", "평균 순위<br>")}</th>' for i, c in enumerate(COLS))
section = lambda side, kind: (f'<h2>{side} 구별 {kind} 순위 합</h2><p>간선을 {side} 구로 묶어 {kind} 순위를 더했다. 간선 수와 합(하루 전체)의 순위 상관 ρ = {rho[side]}.</p>'
                              f'<div class="wrap"><table id="t{side}"><thead><tr><th data-c="0">{side} 구</th>{head}</tr></thead><tbody></tbody></table></div>')
html = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>구별 간선 순위 합</title>
<style>
:root {{ --fg: #1f2933; --bg: #ffffff; --line: #d8dee4; --head: #f3f5f7; --muted: #52606d; --mean: #eef4fb; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg: #e4e7eb; --bg: #1f2933; --line: #3e4c59; --head: #323f4b; --muted: #9aa5b1; --mean: #2a3a4d; }} }}
body {{ font-family: 'Malgun Gothic', sans-serif; color: var(--fg); background: var(--bg); margin: 16px; }}
h1 {{ font-size: 22px; }} h2 {{ font-size: 17px; margin-top: 28px; }} p {{ color: var(--muted); font-size: 13px; line-height: 1.6; max-width: 900px; }}
.wrap {{ overflow-x: auto; }} table {{ border-collapse: collapse; font-size: 14px; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 5px 9px; white-space: nowrap; }} th {{ background: var(--head); cursor: pointer; }}
.n {{ text-align: right; font-variant-numeric: tabular-nums; }} td.mean {{ background: var(--mean); }}
</style></head><body>
<h1>구별 간선 순위 합</h1>
<p>2022년 4월 30일 평균. 양 끝이 서울 안인 간선 {len(inner):,}개 전체에 시간대별로 순위를 매겼다. 1위 = 가장 많음, 같은 값은 평균 순위. 승차는 출발 정류장, 하차는 도착 정류장의 값이고 승하차는 OA-12913 실측, 순번은 OA-1095다.
합이 작다고 그 구가 더 붐비는 것은 아니다. 합은 간선 수가 적은 구일수록 작아진다. 구끼리 비교할 때는 파란 칸의 평균 순위(간선당, 작을수록 앞 순위)를 본다. 열 제목을 누르면 정렬된다.</p>
{section('출발', '승차')}
{section('도착', '하차')}
<script>
var D = {json.dumps(data, ensure_ascii=False)};
function draw(side) {{
  document.querySelector('#t' + side + ' tbody').innerHTML = D[side].map(function (r) {{
    return '<tr><td>' + r[0] + '</td>' + r.slice(1).map(function (v, i) {{
      return '<td class="n' + (i >= 5 ? ' mean' : '') + '">' + v.toLocaleString() + '</td>'; }}).join('') + '</tr>';
  }}).join('');
}}
Object.keys(D).forEach(function (side) {{
  draw(side);
  var dir = {{}};
  document.querySelectorAll('#t' + side + ' th').forEach(function (th) {{
    th.addEventListener('click', function () {{
      var c = +th.dataset.c;
      dir[c] = !dir[c];
      D[side].sort(function (a, b) {{
        var x = c === 0 ? a[0].localeCompare(b[0], 'ko') : a[c] - b[c];
        return dir[c] ? x : -x;
      }});
      draw(side);
    }});
  }});
}});
</script></body></html>
'''
(HTML_DIR / '구별_간선순위합.html').write_text(html, encoding='utf-8')
print(f"\n표 저장 : {HTML_DIR / '구별_간선순위합.html'}")
