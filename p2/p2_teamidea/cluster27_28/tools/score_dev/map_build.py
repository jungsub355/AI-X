"""허브 종류별 1위 노선을 지도에 그린다. 보고서용 PNG와 CARTO 배경의 대화형 HTML을 만든다."""
import os
import pickle
import sys
from pathlib import Path

import folium
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from dotenv import load_dotenv
from matplotlib.lines import Line2D
from pyproj import Transformer

from common import CACHE, ex

sys.stdout.reconfigure(encoding="utf-8")
TEAM = Path(__file__).resolve().parents[3]
REPORT = "p2_군집27_28_점수식디벨롭_허브분리_보고서_v1_2026-11-10"
IMG = TEAM / "reports" / "images" / REPORT
HTML = TEAM / "cluster27_28" / "outputs" / "cluster27_28_허브분리_노선지도_2026-11-10.html"
IMG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 10, "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
BLUE, ORANGE, INK, MUTED, ROAD = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#c9c8c2"
COLOR = {"대규모": BLUE, "소규모": ORANGE}
with open(CACHE / "map_tops.pkl", "rb") as f:
    DATA = pickle.load(f)
A, B, C = "군집27 본 순위", "군집27 회차 가정", "군집28 본 순위"
covers = [k[0] for k in DATA[C]["tops"] if k[1] == "대규모"]
c46, c53 = covers[1], covers[2]


def frame(xy, homes, pad=350.0):
    pts = np.vstack([xy, homes])
    (x0, y0), (x1, y1) = pts.min(axis=0) - pad, pts.max(axis=0) + pad
    w, h = x1 - x0, y1 - y0
    if w < h * .9:
        d = (h * .9 - w) / 2
        x0, x1 = x0 - d, x1 + d
    elif h < w * .9:
        d = (w * .9 - h) / 2
        y0, y1 = y0 - d, y1 + d
    return x0, y0, x1, y1


def panel(ax, d, top, cls):
    if top is None:
        ax.axis("off")
        ax.text(.5, .5, "후보 없음", ha="center", va="center", transform=ax.transAxes, color=MUTED, fontsize=12)
        ax.set_title(f"{cls} 허브", loc="left", fontsize=11, fontweight="bold")
        return
    r, xy, plan = top["row"], top["xy"], top["plan"]
    color = COLOR[cls]
    x0, y0, x1, y1 = frame(xy, d["homes"])
    roads = d["roads"].cx[x0:x1, y0:y1]
    roads.plot(ax=ax, color=ROAD, linewidth=roads["LANES"].astype(float).clip(1, 4) * .4, zorder=1)
    ax.plot(*xy.T, color=color, linewidth=2.2, solid_capstyle="round", zorder=4)
    old, new = plan[plan["구분"] == "기존"], plan[plan["구분"] == "신규"]
    ax.scatter(old["x"], old["y"], s=30, facecolor="#fcfcfb", edgecolor=color, linewidth=1.4, zorder=6)
    ax.scatter(new["x"], new["y"], s=52, color=color, edgecolor=INK, linewidth=.8, zorder=7)
    ax.scatter(*d["homes"].T, s=26, color=INK, edgecolor="#fcfcfb", linewidth=.6, zorder=8)
    hub = d["hubs"].loc[r["허브키"]]
    ax.scatter(hub["x"], hub["y"], s=190, marker="*", color=color, edgecolor=INK, linewidth=.8, zorder=9)
    span = x1 - x0
    pts = np.vstack([xy[::3], plan[["x", "y"]].to_numpy()])
    hx, hy = float(hub["x"]), float(hub["y"])
    w, h = span * .17, span * .05
    spots = [(hx + span * .03, hy - h / 2, "left", "bottom"), (hx - span * .03 - w, hy - h / 2, "right", "bottom"), (hx - w / 2, hy + span * .03, "center", "bottom"), (hx - w / 2, hy - span * .03 - h, "center", "top")]
    busy = [int(((pts[:, 0] >= a) & (pts[:, 0] <= a + w) & (pts[:, 1] >= b) & (pts[:, 1] <= b + h)).sum()) for a, b, _, _ in spots]
    a, b, ha, va = spots[int(np.argmin(busy))]
    tx = {"left": a, "right": a + w, "center": a + w / 2}[ha]
    ty = b if va == "bottom" else b + h
    ax.text(tx, ty + (h / 2 if ha != "center" else 0), hub["이름"].split(".")[0], ha=ha, va="center" if ha != "center" else va, fontsize=10, fontweight="bold", color=INK, zorder=10, bbox=dict(facecolor="#fcfcfb", edgecolor="none", alpha=.85, pad=1.5))
    bar = 1000 if span > 3000 else 500
    ax.plot([x0 + span * .04, x0 + span * .04 + bar], [y0 + (y1 - y0) * .04] * 2, color=INK, linewidth=2, zorder=9)
    ax.text(x0 + span * .04 + bar / 2, y0 + (y1 - y0) * .06, f"{bar:,} m", ha="center", fontsize=8.5, color=INK, zorder=9)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f"{cls} 허브 : {r['허브']} {r['길이']:,.0f} m\n차량 {r['차량']:.1f}대, 정류장 {r['정류장']}곳(신규 {r['신규']}), 걷기 {r['보행전']:.1f}→{r['평균보행']:.1f}분, 포함 {r['포함'] * 100:.0f}%", loc="left", fontsize=10.5, fontweight="bold", color=INK)


def figure(name, title, pairs):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.4))
    for ax, (d, top, cls) in zip(axes, pairs):
        panel(ax, d, top, cls)
    handles = [Line2D([], [], color=BLUE, lw=2.2, label="대규모 허브 노선"), Line2D([], [], color=ORANGE, lw=2.2, label="소규모 허브 노선"),
               Line2D([], [], marker="o", ls="", ms=6, mfc="#fcfcfb", mec=MUTED, mew=1.4, label="기존 정류장 경유"), Line2D([], [], marker="o", ls="", ms=7.5, mfc=MUTED, mec=INK, mew=.8, label="신규 정류장"),
               Line2D([], [], marker="o", ls="", ms=5.5, mfc=INK, mec="#fcfcfb", label="군집 건물"), Line2D([], [], marker="*", ls="", ms=13, mfc=MUTED, mec=INK, mew=.8, label="허브")]
    fig.legend(handles=handles, loc="lower center", ncols=6, frameon=False, fontsize=9.5)
    fig.suptitle(title, x=.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout(rect=(0, .05, 1, .96))
    fig.savefig(IMG / name, dpi=170, bbox_inches="tight")
    plt.close(fig)
    print("그림", name)


def top(key, cover, cls):
    v = DATA[key]["tops"].get((cover, cls)) or []
    return v[0] if v else None


figure("fig1_cluster27_main.png", "군집 27 왕복 : 허브 종류별 1위 노선", [(DATA[A], top(A, None, "대규모"), "대규모"), (DATA[A], top(A, None, "소규모"), "소규모")])
figure("fig2_cluster27_turn.png", "군집 27 군집 앞 회차 가정 : 허브 종류별 1위 노선", [(DATA[B], top(B, None, "대규모"), "대규모"), (DATA[B], top(B, None, "소규모"), "소규모")])
figure("fig3_cluster28_free.png", "군집 28 포함 조건 없음 : 허브 종류별 1위 노선", [(DATA[C], top(C, None, "대규모"), "대규모"), (DATA[C], top(C, None, "소규모"), "소규모")])
figure("fig4_cluster28_tiers.png", "군집 28 포함률 조건별 : 46% 이상의 대규모 1위, 53% 이상의 소규모 1위", [(DATA[C], top(C, c46, "대규모"), "대규모"), (DATA[C], top(C, c53, "소규모"), "소규모")])

# ---------- 대화형 지도 ----------
load_dotenv(ex.HERE.parents[2] / ".env")
key = (os.environ.get("CARTO_KEY") or os.environ.get("CARTO_KEYS") or "").strip().strip('"').strip("'")
if not key:
    sys.exit("p2/.env에 CARTO 키가 없다")
to_ll = Transformer.from_crs(ex.METRIC, 4326, always_xy=True)
ll = lambda xy: [(b, a) for a, b in zip(*to_ll.transform(xy[:, 0], xy[:, 1]))]
center = (DATA[A]["center"] + DATA[C]["center"]) / 2
c_lat, c_lon = ll(center[None, :])[0]
fm = folium.Map(location=[c_lat, c_lon], zoom_start=14, prefer_canvas=True, tiles=None)
folium.TileLayer(tiles=f"https://basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={key}", name="배경 지도", attr="&copy; OpenStreetMap contributors &copy; CARTO", control=False).add_to(fm)


def add_route(label, d, t, cls, show):
    g = folium.FeatureGroup(name=label, show=show).add_to(fm)
    r, plan = t["row"], t["plan"]
    color = COLOR[cls]
    tip = f"{label} / 차량 {r['차량']:.1f}대, 정류장 {r['정류장']}곳(신규 {r['신규']}), 걷기 {r['보행전']:.1f}→{r['평균보행']:.1f}분, 포함 {r['포함'] * 100:.0f}%, S2 {r['S2']:.2f}"
    folium.PolyLine(ll(t["xy"]), color=color, weight=9 if cls == "대규모" else 3.5, opacity=.5 if cls == "대규모" else .95, tooltip=tip).add_to(g)
    for (lat, lon), (_, s) in zip(ll(plan[["x", "y"]].to_numpy()), plan.iterrows()):
        new = s["구분"] == "신규"
        folium.CircleMarker([lat, lon], radius=6 if new else 4.5, color="#0b0b0b" if new else color, weight=1.5, fill=True, fill_color=color if new else "#ffffff", fill_opacity=1, tooltip=f"{s['이름']} / {s['구분']} / {s['방향']} / {s['역할']}").add_to(g)
    hub = d["hubs"].loc[r["허브키"]]
    h_ll = ll(hub[["x", "y"]].to_numpy(float)[None, :])[0]
    folium.Marker(h_ll, tooltip=f"허브 : {hub['이름']} ({cls}, 시내 노선 {hub['노선수']}개, 지하철역 {'O' if str(hub['역']) != 'nan' else 'X'})", icon=folium.Icon(color="blue" if cls == "대규모" else "orange", icon="star")).add_to(g)


for no, key_ in ((27, A), (28, C)):
    layer = folium.FeatureGroup(name=f"군집 {no} 건물 {len(DATA[key_]['homes'])}개", show=True).add_to(fm)
    for lat, lon in ll(DATA[key_]["homes"]):
        folium.CircleMarker([lat, lon], radius=4, color="#ffffff", weight=1, fill=True, fill_color="#0b0b0b", fill_opacity=1, tooltip=f"군집 {no} 건물").add_to(layer)
for name_, data_key, cover, on in (("군집 27 왕복", A, None, True), ("군집 27 회차 가정", B, None, False), ("군집 28 조건 없음", C, None, True), ("군집 28 포함 46% 이상", C, c46, False), ("군집 28 포함 53% 이상", C, c53, False)):
    d = DATA[data_key]
    for cls in ("대규모", "소규모"):
        v = d["tops"].get((cover, cls)) or []
        if v:
            r = v[0]["row"]
            add_route(f"{name_} · {cls} 1위 : {r['허브']} {r['길이']:,.0f} m", d, v[0], cls, on)
v = DATA[A]["tops"][(None, "대규모")]
add_route(f"군집 27 왕복 · 대규모 2위(동률) : {v[1]['row']['허브']} {v[1]['row']['길이']:,.0f} m", DATA[A], v[1], "대규모", False)
legend = """<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:#fff;padding:8px 12px;border:1px solid #ccc;border-radius:4px;font:12px 'Malgun Gothic',sans-serif;line-height:1.7">
<b>허브 종류별 1위 노선</b><br><span style="display:inline-block;width:26px;height:8px;background:#2a78d6;opacity:.5;vertical-align:middle"></span> 대규모 허브 노선(넓은 선)<br><span style="display:inline-block;width:26px;height:3px;background:#eb6834;vertical-align:middle"></span> 소규모 허브 노선(얇은 선)<br>
○ 기존 정류장 경유 &nbsp; ● 신규 정류장(검은 테두리)<br>● 검은 작은 점 : 군집 건물 &nbsp; 깃발 : 허브<br>오른쪽 위에서 층을 켜고 끌 수 있다</div>"""
fm.get_root().html.add_child(folium.Element(legend))
folium.LayerControl(collapsed=False).add_to(fm)
fm.save(HTML)
print("지도", HTML, f"{HTML.stat().st_size / 1024:.0f}KB")
