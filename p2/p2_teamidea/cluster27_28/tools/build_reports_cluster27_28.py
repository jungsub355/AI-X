"""군집 27 정류장 재구성, 군집 28, 통합 원형 노선 보고서를 저장된 결과로 만들고 PDF까지 만든다.

사용 (p2 가상환경) : build_reports_cluster27_28.py
입력 : p2/tools/_work/cluster27_*.pkl, cluster28_*.pkl, cluster2728_*.pkl
주의 : 보고서 이름이 v1로 고정이라 다시 실행하면 v1을 덮어쓴다. 내용이 바뀌면 이름의 버전을 올린 뒤 실행한다.
"""
import pickle
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
P2 = TOOLS.parents[2]
sys.path.insert(0, str(TOOLS))
import cluster27_figs as figs  # noqa: E402

REP = TOOLS.parents[1] / "reports"
WORK = P2 / "tools" / "_work"
TMP = WORK / "report_pdf"
TMP.mkdir(exist_ok=True)
load = lambda n: pickle.load(open(WORK / n, "rb"))
R27, S27 = load("cluster27_route.pkl"), load("cluster27_stops.pkl")
R28, S28 = load("cluster28_route.pkl"), load("cluster28_stops.pkl")
RL, SL = load("cluster2728_route.pkl"), load("cluster2728_stops.pkl")
N27 = "p2_군집27_정류장재구성_보고서_v1_2026-11-05"
N28 = "p2_군집28_마을버스노선설계_보고서_v1_2026-11-05"
NL = "p2_군집27_28_통합원형노선_보고서_v1_2026-11-05"


def row_of(st, res, key, rank=0, wide=True):
    table = res["ok"] if key == "본 순위" else res["turn_ok"]
    n = int(table.iloc[rank]["번호"])
    frame = st[key]["wide_scored" if wide else "scored"].set_index("번호")
    return table.iloc[rank], frame.loc[n], st[key]["wide" if wide else "plans"][n]


def gap(plan):
    v = np.concatenate([np.diff(p["위치"].to_numpy()) for _, p in plan.groupby("방향")])
    return float(np.median(v)), float(v.max())


def stop_table(plan, role=True):
    head = "| 번호 | 방향 | km | 정류장 | 구분 |" + (" 역할 |" if role else "") + " 300 m 인구 | 300 m 건물 | 판단 |"
    rule = "|---:|---|---:|---|---|" + ("---|" if role else "") + "---:|---:|---|"
    rows = [head, rule]
    for i, r in enumerate(plan.itertuples(), 1):
        mark = f"**{r.판단}**" if r.판단 != "유지" else "유지"
        role_cell = f" {r.역할} |" if role else ""
        rows.append(f"| {i} | {r.방향} | {r.km:.2f} | {r.이름} | {r.구분} |{role_cell} {r.인구:,.0f} | {r.건물} | {mark} |")
    return "\n".join(rows)


def ids(plan, mask):
    return ", ".join(str(i + 1) for i in plan.index[mask]) or "없음"


def road_text(c):
    return " → ".join(f"{n} {m:,.0f} m" for n, m in c["도로순서"] if m >= 200)


def overlap_text(c):
    return ", ".join(f"{n} {m:,.0f} m({m / c['길이'] * 100:.0f}%)" for m, n, _ in c["겹침"][:6]) or "없음"


def save_fig(fn, *a, **k):
    fn(*a, **k)
    plt.close("all")


def build(name, text):
    md = REP / "md" / f"{name}.md"
    md.write_text(text, encoding="utf-8")
    r = subprocess.run([sys.executable, str(P2 / "tools" / "md_to_pdf.py"), str(md), str(TMP)], capture_output=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"PDF 실패 {name} : {r.stderr[-800:]} {r.stdout[-300:]}")
    target = REP / "pdf" / f"{name}.pdf"
    shutil.copy2(TMP / f"{name}.pdf", target)
    data = target.read_bytes()
    print(name, f"{len(data):,} bytes, 쪽 수", len(re.findall(rb"/Type\s*/Page[^s]", data)), "/ ~ 포함" if "~" in text else "")


# ---------- 군집 27 정류장 재구성 ----------
img = REP / "images" / N27
img.mkdir(parents=True, exist_ok=True)
save_fig(figs.fig_stop_map, R27, S27, "본 순위", img, "wide", "fig1_main_map.png")
save_fig(figs.fig_stop_strip, R27, S27, "본 순위", img, "wide", "fig2_main_strip.png")
save_fig(figs.fig_stop_map, R27, S27, "회차 가정", img, "wide", "fig3_turn_map.png")
save_fig(figs.fig_stop_strip, R27, S27, "회차 가정", img, "wide", "fig4_turn_strip.png")
tm, wm, pm = row_of(S27, R27, "본 순위")
tt, wt, pt = row_of(S27, R27, "회차 가정")
_, fm, full_m = row_of(S27, R27, "본 순위", wide=False)
_, ft, full_t = row_of(S27, R27, "회차 가정", wide=False)
core_m, core_t = pm[pm["역할"] == "핵심"], pt[pt["역할"] == "핵심"]
gm, gt = gap(pm), gap(pt)
top_w = S27["본 순위"]["wide_rate"]
top_t = S27["회차 가정"]["wide_rate"]
extra_m, extra_t = pm[pm["판단"] != "유지"], pt[pt["판단"] != "유지"]
weak_m = pm[(pm["판단"] == "유지") & (pm["인구"] <= 100)]
real_p90 = np.percentile(R27["route_attrs"]["간격"], 90)
real_share = float((R27["route_attrs"]["간격"] <= 500).mean())
text27 = f"""# 군집 27 정류장 재구성

**정류장 간격을 500 m로 넓히고 핵심 정류장을 남긴 결과**

- 데이터 기준 : 2022년 4월, 도로망은 국가 표준노드링크 2022-05-11판, 군집 건물은 팀 목록 9개
- 작성일 : 2026-11-05 (v1)
- 도구 : `p2_teamidea/cluster27_28/tools/cluster27_stops.py`, `cluster27_figs.py`
- 앞선 보고서 : `p2_군집27_마을버스노선설계_보고서_v3_정류장상세_2026-11-05`. 노선 선정과 점수 체계는 이 보고서에 있다.

> **한눈에 보기**
>
> - **정류장이 약 절반으로 줄어든다.** 광화문 왕복은 {len(full_m)}곳에서 {len(pm)}곳, 군집 앞 회차를 가정한 경복궁역은 {len(full_t)}곳에서 {len(pt)}곳이다.
> - **군집 건물 9개는 그대로 모두 300 m 안에 있다.** 평균 보행 시간은 광화문 {fm['보행 전']:.2f}분에서 {wm['보행 전']:.2f}분, 경복궁역 {ft['보행 전']:.2f}분에서 {wt['보행 전']:.2f}분이다.
> - **핵심 정류장** 은 광화문 {len(core_m)}곳, 경복궁역 {len(core_t)}곳이고, 군집 앞 구간을 채우는 신규 정류장이다. 경복궁역은 군집 앞까지만 가므로 수가 적다.
> - **더 자를 후보** 는 광화문 {len(extra_m)}곳, 경복궁역 {len(extra_t)}곳이다.
> - **순위는 그대로다.** 광화문 왕복 {wm['S 후']:.1f}점(유지율 {top_w.iloc[0] * 100:.1f}%), 군집 앞 회차 가정의 경복궁역 {wt['S 후']:.1f}점(유지율 {top_t.iloc[0] * 100:.1f}%)이다.

## 1. 다시 세는 방법

방향마다 다음 순서로 정류장을 고른다.

1. **고정** : 양 끝 정류장과 **핵심 정류장** 을 먼저 고정한다. 핵심은 군집 건물마다 그 방향에서 가장 가까운 정류장이다. 군집 앞의 빈틈을 채우는 신규 정류장이 여기에 든다.
2. **간격 채우기** : 고정된 정류장 사이가 500 m를 넘으면 앞에서부터 나아간다. 앞 정류장에서 {150}–500 m 안에 2022년 기존 정류장이 있으면 그중 가장 먼 곳을 쓰고, 없으면 남은 거리를 고르게 나눈 자리에 신규를 넣는다.
3. **추가 삭제 후보 표시** : 핵심과 양 끝을 뺀 정류장 중 300 m 안 인구가 100명 이하이거나, 빼도 300 m 안 정류장을 잃는 인구가 10명 이하인 곳을 표시한다. 표시만 하고 자르지는 않았다.

2022년 마을버스의 정류장 구간 중 {real_share * 100:.0f}%가 500 m 이하이고 90% 값은 {real_p90:.0f} m다. 500 m 간격은 실제 마을버스보다 넓은 쪽이다.

## 2. 결과

| 항목 | 광화문 왕복 (본 순위 1위) | 경복궁역 (군집 앞 회차 가정 1위) |
|---|---:|---:|
| 노선 길이 | {tm['길이']:,.0f} m | {tt['길이']:,.0f} m |
| 이전 정류장 (v3) | {len(full_m)}곳 (기존 {fm['기존']}, 신규 {fm['신규']}) | {len(full_t)}곳 (기존 {ft['기존']}, 신규 {ft['신규']}) |
| **500 m 재구성** | **{len(pm)}곳 (기존 {wm['기존']}, 신규 {wm['신규']})** | **{len(pt)}곳 (기존 {wt['기존']}, 신규 {wt['신규']})** |
| 그중 핵심 | {len(core_m)}곳 | {len(core_t)}곳 |
| 추가 삭제 후보 | {len(extra_m)}곳 | {len(extra_t)}곳 |
| 후보까지 자르면 | {wm['유지 기존'] + wm['유지 신규']}곳 (기존 {wm['유지 기존']}, 신규 {wm['유지 신규']}) | {wt['유지 기존'] + wt['유지 신규']}곳 (기존 {wt['유지 기존']}, 신규 {wt['유지 신규']}) |
| 간격 중앙값 / 최대 | {gm[0]:.0f} m / {gm[1]:.0f} m | {gt[0]:.0f} m / {gt[1]:.0f} m |
| 군집 건물 300 m 포함 | {wm['포함 전'] * 100:.0f}% | {wt['포함 전'] * 100:.0f}% |
| 평균 보행 시간 (지금 {R27['t_before'].mean():.1f}분) | {wm['보행 전']:.2f}분 | {wt['보행 전']:.2f}분 |
| 정류장 300 m 평균 인구 | {wm['인구 전']:,.0f}명 | {wt['인구 전']:,.0f}명 |
| 노선 점수 S (재구성 / 후보 제외) | {wm['S 전']:.1f} / {wm['S 후']:.1f} | {wt['S 전']:.1f} / {wt['S 후']:.1f} |

보행 시간은 직선 거리 기준이다. 정류장을 줄여도 점수가 크게 변하지 않는 이유는, 포함 비율이 그대로이고 수요 점수가 원래 매우 낮기 때문이다.

![그림 1. 광화문 왕복 노선의 재구성 정류장](../images/{N27}/fig1_main_map.png)

![그림 2. 광화문 왕복 노선의 정류장과 주변 인구](../images/{N27}/fig2_main_strip.png)

![그림 3. 군집 앞 회차를 가정한 경복궁역 노선의 재구성 정류장](../images/{N27}/fig3_turn_map.png)

![그림 4. 경복궁역 노선의 정류장과 주변 인구](../images/{N27}/fig4_turn_strip.png)

## 3. 핵심 정류장

- **광화문 왕복** : 번호 {ids(pm, pm['역할'] == '핵심')}이다. 모두 군집 앞 북악산로의 신규 정류장이다.
- **경복궁역** : 번호 {ids(pt, pt['역할'] == '핵심')}이다. 회차 지점 양쪽의 신규 정류장이다.

핵심 정류장도 위치는 계산값이다. 실제로 설 수 있는 자리인지는 확인이 필요하다.

## 4. 더 자를 수 있는 정류장

- **광화문 왕복(인구 적음)** : 번호 {ids(pm, pm['판단'].str.contains('인구 적음'))}이다. 군집을 지나 회차 지점으로 가는 구간에 있고, 300 m 안 인구가 100명 이하다.
- **광화문 왕복(겹침)** : 번호 {ids(pm, pm['판단'].str.contains('겹침'))}이다. 빼도 300 m 안 정류장을 잃는 인구가 10명 이하다.
- **경복궁역(겹침)** : 번호 {ids(pt, pt['판단'].str.contains('겹침'))}이다. 기존 정류장인 청운중학교다.
- **판단이 필요한 정류장** : 광화문 왕복의 번호 {ids(pm, (pm['역할'] == '핵심') & (pm['인구'] <= 100))}는 300 m 안 인구가 100명 이하이지만 군집 건물에 가장 가까워 남겼다. 번호 {ids(pm, (pm['역할'] == '양 끝') & (pm['인구'] <= 100))}은 회차 지점의 양 끝이라 남겼고 인구가 적다.

광화문 왕복의 회차 쪽 약한 정류장은 표준노드링크에서 돌 수 있는 지점까지 가야 해서 생긴다. 군집 앞에서 돌 수 있으면 이 구간이 사라진다.

## 5. 정류장 표

번호는 그림과 같다. 인구는 용도가 빈 건물까지 나눈 값이다.

### 5-1. 광화문 왕복

{stop_table(pm)}

### 5-2. 군집 앞 회차를 가정한 경복궁역

{stop_table(pt)}

## 6. 한계

- 신규 정류장 위치는 계산값이고, 실제로 설 수 있는지 보지 않았다.
- 군집 앞 회차는 아직 확인하지 않은 가정이다. 경로 도로의 너비는 사용자가 로드뷰로 확인했다.
- 간격을 넓히면 건물 포함은 유지되지만, 군집 밖 주민의 걷는 거리는 늘어난다. 이 효과는 재지 않았다.
- 수요 근거가 약한 점과 2025년 집계구 경계를 쓴 점은 앞선 보고서와 같다.

**출처** : 표의 파일과 스크립트 실행 결과, 사용자의 로드뷰 확인.
"""
build(N27, text27)

# ---------- 군집 28 ----------
img = REP / "images" / N28
img.mkdir(parents=True, exist_ok=True)
for fn, f in ((figs.fig_hubs, "fig2_hubs.png"), (figs.fig_routes, "fig3_routes.png"), (figs.fig_score, "fig5_score.png"), (figs.fig_stability, "fig7_stability.png")):
    save_fig(fn, R28, img)
t8, w8, p8 = row_of(S28, R28, "본 순위")
_, f8, full8 = row_of(S28, R28, "본 순위", wide=False)
c8 = R28["cands"][int(t8["번호"])]
save_fig(figs.fig_coverage, R28, p8, f"군집 28 건물 {round(w8['포함 전'] * 70)}개 / 70개가 1위 노선 정류장 300 m 안에 든다", img, "fig4_coverage.png")
save_fig(figs.fig_stop_map, R28, S28, "본 순위", img, "wide", "fig8_stops_map.png")
save_fig(figs.fig_stop_strip, R28, S28, "본 순위", img, "wide", "fig9_stops_strip.png")
ok8 = R28["ok"]
hub_rows = "\n".join(f"| {i} | {r['이름']} | {r['구']} | {r['H']:.3f} | {r['도로 거리']:,.0f} | {r['노선수']} | {'있음' if pd.notna(r['역']) else '없음'} |" for i, (_, r) in enumerate(R28["passed"].head(5).iterrows(), 1))
score_rows = "\n".join(f"| {i} | {r['허브이름']} | {r['길이']:,.0f} | {r['포함'] * 100:.0f}% | {r['E']:.2f} | {r['C']:.2f} | {r['K']:.2f} | **{r['S']:.1f}** | {r['중복'] * 100:.0f}% |" for i, (_, r) in enumerate(ok8.head(5).iterrows(), 1))
g8 = gap(p8)
text28 = f"""# 군집 28 마을버스 노선 설계

**1위 노선(경복궁역 왕복)과 정류장 구성**

- 데이터 기준 : 2022년 4월, 도로망은 국가 표준노드링크 2022-05-11판, 군집 건물은 팀 목록 `군집28 취약건물.csv` 70개
- 작성일 : 2026-11-05 (v1)
- 도구 : `p2_teamidea/cluster27_28/tools/cluster28_route_search.py`, `cluster27_route_search.py`, `cluster27_stops.py`, `cluster27_figs.py`
- 점수 체계 : 군집 27과 같다. 식과 기준값은 `p2_군집27_마을버스노선설계_보고서_v3_정류장상세_2026-11-05` 4–5절에 있다.

> **한눈에 보기**
>
> - **1위는 경복궁역 왕복 노선이다.** 전체 {t8['길이']:,.0f} m, {t8['S']:.1f}점이고, 경복궁역 허브는 가중치를 바꿔도 100.0%에서 1위다. 다만 후보 단위 유지율은 {t8['유지율'] * 100:.1f}%다.
> - **표준노드링크 도로만으로는 군집을 절반도 덮지 못한다.** 1위 노선의 300 m 안 건물은 {w8['포함 전'] * 100:.0f}%다. 군집 안쪽에 표준노드링크 도로가 없어 주변을 지나가기 때문이고, 어떤 노선을 골라도 도로 점으로 덮을 수 있는 건물이 70개 중 {R28['reachable']}개뿐이다.
> - **기존 마을버스 점유는 없다.** 겹치는 노선은 {overlap_text(c8)}이고, 군집 구간과는 겹치지 않는다.
> - **평균 보행 시간은 {R28['t_before'].mean():.1f}분에서 {w8['보행 전']:.1f}분으로 줄어든다.** 직선 거리 기준이고, 군집 건물 전체의 평균이다.
> - **확인이 남았다.** 인왕산로 일부 링크에 차량 제한 항목이 있고, 경로 도로의 너비는 아직 확인하지 않았다.

## 1. 군집 28

- **건물** : 부암동 단독주택 70개, 범위는 동서 400 m × 남북 649 m다. 평균 정류장 거리 383.88 m, 경사 14.52도, 고도 160.88 m이고, 경사와 고도는 발표자료와 같다.
- **대조** : 이 분석에서 따로 찾은 70개 중 69개가 팀 목록과 같다. 부암동 382-70은 정류장 거리가 팀 300.1 m, 이 분석 299.2 m여서 갈렸고, 부암동 338-24가 팀 목록에 없는 이유는 확인하지 못했다.
- **주변 300 m (건물 378개)** : 용도 값이 있는 건물 기준 단독주택 91%이고, 사용승인일이 있는 건물의 58%가 1970년 이전이다. 오래된 단독주택 밀집지다.
- **주변 500 m (건물 961개)** : 단독주택 75%, 공동주택 11%(연면적 42%)다. 청운동(183개)과 서대문구 홍제동(72개)까지 걸친다.
- **지금 상태** : 건물 300 m 안에 2022년 마을버스 정류장이 없다. 시내버스 정류장(부암동주민센터.무계원 등)까지 평균 384 m이고 경사가 가파르다.

## 2. 허브

서울 허브 2,640곳 중 도로 거리 한도(6,391 m) 안에 {R28['n_range']}곳이 있고, **{len(R28['passed'])}곳이 통과 조건을 넘었다.**

| 순위 | 허브 | 구 | H | 도로 거리(m) | 시내버스 노선 | 지하철 |
|---:|---|---|---:|---:|---:|---|
{hub_rows}

![그림 1. 허브 점수 상위 15곳](../images/{N28}/fig2_hubs.png)

경복궁역은 군집 28에서 가장 가까운 허브이고 점수도 1위라, 규정의 "가장 가까운 철도역"과 맞다. 군집 27의 경복궁역 안과 허브가 같다.

## 3. 노선 후보와 점수

군집 안쪽에 도로가 없어, 건물을 300 m 안에 가장 많이 넣는 도로 점을 통과 지점으로 골랐다. 후보는 허브 → 통과 지점(1–3곳) → 허브다.

| 통과 지점 | 도로 | 새로 덮는 건물 |
|---:|---|---:|
| 1 | 인왕산로 | 31개 |
| 2 | 자하문로 | 5개 |
| 3 | 인왕산로 | 1개 |

경로 {R28['n_raw']:,}개에서 같은 경로를 빼니 {len(R28['cands'])}개이고, 마을버스 중복 50% 이상 {len(R28['table']) - len(ok8)}개를 빼 {len(ok8)}개를 비교했다. 탈락한 곳은 대부분 홍제역, 무악재역, 녹번역 쪽이다.

| 순위 | 허브 | 길이(m) | 포함 | E | C | K | S | 중복 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
{score_rows}

![그림 2. 1위 노선과 다른 허브의 최고 후보](../images/{N28}/fig3_routes.png)

![그림 3. 노선 점수 상위 후보의 구성](../images/{N28}/fig5_score.png)

![그림 4. 허브 묶음별 1위 유지율](../images/{N28}/fig7_stability.png)

**1위 경로(200 m 이상 도로, 차례대로)** : {road_text(c8)}

수요 회귀의 교차 검증 R²는 0.055로 낮아, 군집 27과 같이 정류장 300 m 안 평균 인구로 대체했다. 1위 노선의 수요 점수는 {t8['수요']:.2f}로 낮다.

## 4. 건물 포함의 한계

![그림 5. 1위 노선 정류장 300 m 안과 밖의 건물](../images/{N28}/fig4_coverage.png)

1위 노선은 건물 {round(w8['포함 전'] * 70)}개를 덮고 나머지는 300 m 밖이다. 건물과 가장 가까운 표준노드링크 도로의 거리가 중앙값 약 280 m여서 생기는 한계다. 표준노드링크에 없는 안쪽 길이 실제로 있고 마을버스가 지날 수 있다면 포함은 늘 수 있지만, 이 자료로는 판단할 수 없다.

## 5. 기존 마을버스 점유

- **1위와 겹치는 노선** : {overlap_text(c8)}
- **후보 도로 30 m 안 마을버스 정류장** : {c8['겹침 정류장'][0]}곳, 노선 {', '.join(c8['겹침 정류장'][1]) or '없음'}
- **군집 구간** : 겹침 0 m, 군집 건물 300 m 안 2022년 마을버스 정류장 0곳

## 6. 정류장 구성

군집 27과 같은 방법으로 세었다. 간격 500 m는 군집 27 지시를 그대로 적용해 비교한 것이다.

| 항목 | 값 |
|---|---:|
| 간격 그대로의 구성 | {len(full8)}곳 (기존 {f8['기존']}, 신규 {f8['신규']}) |
| 겹침 정리 후 | {f8['유지 기존'] + f8['유지 신규']}곳 (기존 {f8['유지 기존']}, 신규 {f8['유지 신규']}) |
| **간격 500 m 재구성** | **{len(p8)}곳 (기존 {w8['기존']}, 신규 {w8['신규']}, 핵심 {int((p8['역할'] == '핵심').sum())})** |
| 추가 삭제 후보 | {int((p8['판단'] != '유지').sum())}곳 |
| 간격 중앙값 / 최대 | {g8[0]:.0f} m / {g8[1]:.0f} m |
| 포함, 평균 보행 | {w8['포함 전'] * 100:.0f}%, {w8['보행 전']:.2f}분 |

![그림 6. 1위 노선의 재구성 정류장](../images/{N28}/fig8_stops_map.png)

![그림 7. 1위 노선의 정류장과 주변 인구](../images/{N28}/fig9_stops_strip.png)

{stop_table(p8)}

## 7. 한계와 확인할 것

1. **차량 제한** : 1위 경로의 인왕산로 약 265 m 링크에 `REST_VEH` 값 4가 있다. 뜻은 확인하지 못했다. 2위 노선(5,681 m, {ok8.iloc[1]['S']:.1f}점)에는 이 항목이 없어, 제한이 버스에 해당하면 2위를 쓴다.
2. **도로 너비** : 인왕산로, 사직로, 자하문로35길의 너비를 로드뷰로 봐야 한다.
3. **건물 포함** : 표준노드링크 밖의 길은 반영하지 못했다.
4. **신규 정류장** : 위치는 계산값이다.
5. **수요와 규정** : 수요 근거가 약하고, 2022년 당시 법령과 운영지침 원문은 확인하지 못했다. 2025년 집계구 경계를 쓴 점은 군집 27과 같다.

**출처** : 표의 파일과 스크립트 실행 결과. 발표자료와의 대조는 2조 중간발표 PDF를 읽은 앞선 작업의 결과다.
"""
build(N28, text28)

# ---------- 통합 원형 ----------
img = REP / "images" / NL
img.mkdir(parents=True, exist_ok=True)
save_fig(figs.fig_loop, RL, img, "fig1_loop.png")
okl = RL["ok"]
first = okl.iloc[0]
second = [r for _, r in okl.iloc[1:].iterrows() if r["허브이름"] != first["허브이름"]][0]
rank2 = int((okl["S"] > second["S"]).sum())
_, wl1, pl1 = row_of(SL, RL, "본 순위", 0)
_, wl2, pl2 = row_of(SL, RL, "본 순위", rank2)
save_fig(figs.fig_stop_map, RL, SL, "본 순위", img, "wide", "fig2_first_map.png", 0)
save_fig(figs.fig_stop_map, RL, SL, "본 순위", img, "wide", "fig3_second_map.png", rank2)
save_fig(figs.fig_stop_strip, RL, SL, "본 순위", img, "wide", "fig4_second_strip.png", rank2)
save_fig(figs.fig_coverage, RL, pl2, f"경복궁역 원형 노선 : 두 군집 건물 79개 중 {round(wl2['포함 전'] * 79)}개가 정류장 300 m 안에 든다", img, "fig5_coverage.png")
c1, c2 = RL["cands"][int(first["번호"])], RL["cands"][int(second["번호"])]


def stages(c):
    path = c["경로"]
    cum = np.r_[0, np.cumsum(np.hypot(*(path[1:] - path[:-1]).T))]
    ratio = c["길이"] / cum[-1]
    out = {}
    for no, homes in RL["homes_of"].items():
        near = np.hypot(path[:, None, 0] - homes[:, 0], path[:, None, 1] - homes[:, 1]).min(axis=1) <= 300
        at = cum[near] * ratio / 1000
        out[no] = (at.min(), at.max()) if len(at) else (float("nan"), float("nan"))
    return out


s1, s2 = stages(c1), stages(c2)
import geopandas as gpd  # noqa: E402
import shapely  # noqa: E402

import extract_cluster27_28 as ex  # noqa: E402

gu = gpd.read_file(ex.GU).to_crs(ex.METRIC)
gu_col = max((c for c in gu.columns if c != "geometry"), key=lambda c: int(gu[c].astype(str).str.contains("종로구").sum()))


def ward_share(c):
    path = c["경로"]
    step = np.hypot(*(path[1:] - path[:-1]).T)
    out = {}
    for _, g in gu.iterrows():
        inside = shapely.contains_xy(g.geometry, path[:-1, 0], path[:-1, 1])
        if inside.any():
            out[g[gu_col]] = float(step[inside].sum() / step.sum())
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


ward2 = ward_share(c2)
ward_text = ", ".join(f"{k} {v * 100:.0f}%" for k, v in ward2.items())
print("구별 길이 :", ward_text)


def cover_each(plan):
    keep = plan[plan["판단"] == "유지"][["x", "y"]].to_numpy()
    return {no: float((np.hypot(h[:, None, 0] - keep[:, 0], h[:, None, 1] - keep[:, 1]).min(axis=1) <= 300).mean()) for no, h in RL["homes_of"].items()}


cover1, cover2 = cover_each(pl1), cover_each(pl2)
rows_l = "\n".join(f"| {i} | {r['허브이름']} | {r['길이']:,.0f} | {r['E']:.2f} | {r['C']:.2f} | {r['K']:.2f} | **{r['S']:.1f}** | {r['중복'] * 100:.0f}% | {r['종로구'] * 100:.0f}% |" for i, (_, r) in enumerate(okl.iterrows(), 1))
_, _, p28a = row_of(S28, R28, "본 순위")
limit = float(np.percentile(RL["route"]["전체"], 90))
share = float((RL["route"]["전체"] >= c2["길이"]).mean())
sep_len = tt["길이"] + t8["길이"]
g1, g2 = gap(pl1), gap(pl2)
textL = f"""# 군집 27·28 통합 원형 노선

**회차 지점 없이 두 군집을 한 방향으로 도는 노선**

- 데이터 기준 : 2022년 4월, 도로망은 국가 표준노드링크 2022-05-11판, 군집 건물은 팀 목록 79개(군집 27 9개, 군집 28 70개)
- 작성일 : 2026-11-05 (v1)
- 도구 : `p2_teamidea/cluster27_28/tools/cluster2728_loop.py`, `cluster27_stops.py`, `cluster27_figs.py`
- 점수 체계 : 군집 27, 28 보고서와 같다.

> **한눈에 보기**
>
> - **회차 없는 원형 노선을 만들 수 있다.** 경로는 허브 → 인왕산로(군집 28) → 북악산로(군집 27) → 대사관로 → 삼청로 → 허브다. 되돌아가는 지점이 없고, 간 길을 다시 달리는 구간은 약 1%다.
> - **점수 1위는 광화문({first['길이']:,.0f} m, {first['S']:.1f}점), 가장 짧은 노선은 경복궁역({second['길이']:,.0f} m, {second['S']:.1f}점)이다.** 두 노선의 경로는 거의 같고, 군집 포함도 같다.
> - **길이 한도를 넘는다.** 원형 후보는 모두 2022년 마을버스 90% 값({limit:,.0f} m)보다 길다. 경복궁역 노선보다 긴 2022년 마을버스는 {share * 100:.0f}%뿐이다. 평가를 위해 이 보고서에서만 한도를 넓혔다.
> - **군집 28 포함이 낮다.** 500 m 재구성 기준으로 군집 27은 {cover2[27] * 100:.0f}%, 군집 28은 {cover2[28] * 100:.0f}%를 덮는다.
> - **구 경계를 넘는다.** 경복궁역 노선의 구별 길이는 {ward_text}다. 규정상 근거가 필요하다.

## 1. 만든 방법

- **순서** : 허브 → 군집 28 통과 지점 → 군집 27 통과 지점 → 허브, 그리고 27과 28의 순서를 바꾼 경우를 모두 만들었다.
- **오는 길** : 간 길 25 m 안의 도로 비용을 10배로 올려 다른 길을 찾았다.
- **원형 조건** : 되돌아가는 지점 0곳, 간 길을 다시 달리는 비율 25% 이하다.
- **허브** : 두 군집을 합쳐 잰 허브 점수 상위 15곳이다.
- **길이 한도** : 한도 안의 원형 후보가 없어, 이 보고서에서만 가장 짧은 후보의 1.1배까지 넓혀 비교했다. 노선 점수의 길이 항목에는 그대로 불리하게 반영된다.

후보 88개 중 원형 조건을 만족하는 16개에서 같은 경로를 빼면 {len(RL['cands'])}개다. 길이 한도 안(12,781 m)에 든 후보 55개는 모두 같은 길을 되짚어 돌아오는 지점이 있어 원형이 아니었다.

## 2. 후보와 점수

| 순위 | 허브 | 길이(m) | E | C | K | S | 마을버스 중복 | 종로구 안 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
{rows_l}

![그림 1. 원형 노선과 진행 방향](../images/{NL}/fig1_loop.png)

- **광화문 경로** : {road_text(c1)}
- **경복궁역 경로** : {road_text(c2)}
- **점수 차이** : 군집 포함과 길이 부담이 비슷해서, 환승 노선이 많은 광화문이 앞선다. 다만 경복궁역이 {first['길이'] - second['길이']:,.0f} m 짧고 두 군집 각각의 1위 허브이기도 하다. 그래서 그림과 정류장은 두 노선을 함께 보인다.

## 3. 타는 사람에게 생기는 차이

한 방향으로만 돌기 때문에, 내리는 곳에 따라 많이 돌아갈 수 있다. 경복궁역 노선의 위치(허브에서 달린 거리)는 다음과 같다.

| 구간 | 경복궁역 노선 | 광화문 노선 |
|---|---:|---:|
| 군집 28 구간 | {s2[28][0]:.1f}–{s2[28][1]:.1f} km | {s1[28][0]:.1f}–{s1[28][1]:.1f} km |
| 군집 27 구간 | {s2[27][0]:.1f}–{s2[27][1]:.1f} km | {s1[27][0]:.1f}–{s1[27][1]:.1f} km |
| 전체 | {c2['길이'] / 1000:.1f} km | {c1['길이'] / 1000:.1f} km |

- **군집 28 주민** : 허브로 가려면 군집 27과 삼청로를 돌아 허브로 온다.
- **군집 27 주민** : 허브까지 대사관로와 삼청로를 지나야 한다. 올 때는 군집 28을 거쳐 온다.
- **양방향 운행** : 차량을 두 배로 쓰면 이 문제가 줄어든다. 이 비용은 재지 않았다.

**따로 운행과 비교** : 군집 27 회차 가정의 경복궁역 노선 {tt['길이']:,.0f} m와 군집 28 경복궁역 노선 {t8['길이']:,.0f} m를 더하면 {sep_len:,.0f} m다. 원형 노선은 {second['길이']:,.0f} m로 비슷한 길이에 두 군집을 잇지만, 위의 돌아가는 문제가 생긴다. 다만 군집 27 앞 회차가 불가능하면 이 비교는 성립하지 않고, 이때는 군집 27 노선이 {tm['길이']:,.0f} m로 길어진다.

## 4. 기존 마을버스 점유

- **광화문 노선과 겹치는 노선** : {overlap_text(c1)}
- **경복궁역 노선과 겹치는 노선** : {overlap_text(c2)}
- **군집 구간** : 어느 쪽도 겹침 0 m이고, 군집 건물 300 m 안에 2022년 마을버스 정류장이 없다.

두 노선 모두 "이미 점유"(50% 이상)에는 해당하지 않는다. 삼청로 구간은 종로11과 겹친다.

## 5. 정류장 구성

군집 27 재구성과 같은 방법으로 간격 500 m로 세었다.

| 항목 | 경복궁역 노선 | 광화문 노선 |
|---|---:|---:|
| 재구성 정류장 | {len(pl2)}곳 (기존 {wl2['기존']}, 신규 {wl2['신규']}) | {len(pl1)}곳 (기존 {wl1['기존']}, 신규 {wl1['신규']}) |
| 그중 핵심 | {int((pl2['역할'] == '핵심').sum())}곳 | {int((pl1['역할'] == '핵심').sum())}곳 |
| 추가 삭제 후보 | {int((pl2['판단'] != '유지').sum())}곳 | {int((pl1['판단'] != '유지').sum())}곳 |
| 후보까지 자르면 | {wl2['유지 기존'] + wl2['유지 신규']}곳 | {wl1['유지 기존'] + wl1['유지 신규']}곳 |
| 간격 중앙값 / 최대 | {g2[0]:.0f} m / {g2[1]:.0f} m | {g1[0]:.0f} m / {g1[1]:.0f} m |
| 군집 27 포함 / 군집 28 포함 | {cover2[27] * 100:.0f}% / {cover2[28] * 100:.0f}% | {cover1[27] * 100:.0f}% / {cover1[28] * 100:.0f}% |
| 평균 보행 시간 (지금 {RL['t_before'].mean():.1f}분) | {wl2['보행 전']:.2f}분 | {wl1['보행 전']:.2f}분 |

정류장은 진행 방향 오른쪽의 기존 정류장만 쓴다.

![그림 2. 광화문 원형 노선의 재구성 정류장](../images/{NL}/fig2_first_map.png)

![그림 3. 경복궁역 원형 노선의 재구성 정류장](../images/{NL}/fig3_second_map.png)

![그림 4. 경복궁역 원형 노선의 정류장과 주변 인구](../images/{NL}/fig4_second_strip.png)

![그림 5. 경복궁역 원형 노선 정류장 300 m 안과 밖의 건물](../images/{NL}/fig5_coverage.png)

### 경복궁역 노선의 정류장

{stop_table(pl2)}

## 6. 판단

- **장점** : 회차 공간을 찾지 않아도 되고, 한 노선이 두 군집을 잇는다. 군집 27 앞 회차가 안 되는 경우의 대안이 된다.
- **단점** : 2022년 마을버스 대부분보다 길고, 한 방향 운행이라 돌아가는 승객이 생기며, 구 경계를 넘는다. 군집 28 포함도 낮다.
- **점수** : 원형 후보는 길이 부담 때문에 군집별 왕복 후보({tt['S']:.1f}점, {t8['S']:.1f}점)보다 낮다. 건물 기준이 달라 직접 비교는 참고용이다.

## 7. 한계와 확인할 것

1. **도로 너비** : 대사관로, 삼청로, 인왕산로의 너비를 로드뷰로 봐야 한다. 북악산로 동쪽 구간도 포함된다.
2. **차량 제한** : 인왕산로 약 272 m 링크에 `REST_VEH` 값 4가 있다. 뜻은 확인하지 못했다.
3. **허브 범위** : 상위 15곳만 계산했다. 다른 허브의 원형 후보는 보지 않았다.
4. **회전 제한** : 표준노드링크의 회전 제한 자료를 적용하지 않았다.
5. **구 경계** : 종로구 밖을 지나는 근거와 2022년 당시 규정을 확인해야 한다.
6. **수요** : 수요 근거가 약한 점은 두 군집 보고서와 같다.

**출처** : 표의 파일과 스크립트 실행 결과.
"""
build(NL, textL)
print("핵심 값", len(full_m), len(pm), len(full_t), len(pt), len(pl1), len(pl2), len(p8))
