"""최종 선정 4개 노선을 회차지점과 함께 그린다. map_build.py의 그리기 함수를 그대로 쓴다."""
from pathlib import Path

NEW = "p2_군집27_28_점수식디벨롭_허브분리_보고서_v2_최종선정_2026-11-10"
src = (Path(__file__).resolve().parent / "map_build.py").read_text(encoding="utf-8")
head = src.split('figure("fig1_cluster27_main.png"')[0]
OLD = "p2_군집27_28_점수식디벨롭_허브분리_보고서_v1_2026-11-10"
assert OLD in head
exec(compile(head.replace(OLD, NEW), "map_build_head", "exec"), globals())


def final(name, title, d, items):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.6))
    for ax, (t, cls) in zip(axes, items):
        panel(ax, d, t, cls)
        r, xy = t["row"], t["xy"]
        hub = d["hubs"].loc[r["허브키"]]
        far = int(np.argmax(np.hypot(xy[:, 0] - hub["x"], xy[:, 1] - hub["y"])))
        ax.scatter(xy[far, 0], xy[far, 1], s=95, marker="X", color=INK, edgecolor="#fcfcfb", linewidth=.8, zorder=11)
        ax.annotate("회차지점", (xy[far, 0], xy[far, 1]), xytext=(9, 9), textcoords="offset points", fontsize=9.5, fontweight="bold", color=INK, zorder=12, bbox=dict(facecolor="#fcfcfb", edgecolor="none", alpha=.85, pad=1.2))
        if cls == "소규모":
            ax.set_title(ax.get_title(loc="left").replace("소규모 허브 :", "소규모 허브(우선 채택) :"), loc="left", fontsize=10.5, fontweight="bold", color=INK)
    handles = [Line2D([], [], color=BLUE, lw=2.2, label="대규모 허브 노선"), Line2D([], [], color=ORANGE, lw=2.2, label="소규모 허브 노선"),
               Line2D([], [], marker="o", ls="", ms=6, mfc="#fcfcfb", mec=MUTED, mew=1.4, label="기존 정류장 경유"), Line2D([], [], marker="o", ls="", ms=7.5, mfc=MUTED, mec=INK, mew=.8, label="신규 정류장"),
               Line2D([], [], marker="o", ls="", ms=5.5, mfc=INK, mec="#fcfcfb", label="군집 건물"), Line2D([], [], marker="*", ls="", ms=13, mfc=MUTED, mec=INK, mew=.8, label="허브"), Line2D([], [], marker="X", ls="", ms=9, mfc=INK, mec="#fcfcfb", label="회차지점")]
    fig.legend(handles=handles, loc="lower center", ncols=7, frameon=False, fontsize=9.2)
    fig.suptitle(title, x=.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout(rect=(0, .05, 1, .96))
    fig.savefig(IMG / name, dpi=170, bbox_inches="tight")
    plt.close(fig)
    print("그림", IMG / name)


final("fig1_cluster27_final.png", "군집 27 최종 노선 : 군집 앞 회차를 가정하지 않은 왕복", DATA[A], [(top(A, None, "소규모") if False else DATA[A]["tops"][(None, "소규모")][0], "소규모"), (DATA[A]["tops"][(None, "대규모")][0], "대규모")])
final("fig2_cluster28_final.png", "군집 28 최종 노선 : 소규모는 포함 53% 조건, 대규모는 포함 조건 없음", DATA[C], [(DATA[C]["tops"][(c53, "소규모")][0], "소규모"), (DATA[C]["tops"][(None, "대규모")][0], "대규모")])
