"""이미 만든 HTML(folium 지도, 표)의 첫 화면을 Edge 헤드리스로 PNG 캡처한다. 지도를 새로 그리지 않는다.

사용 (p2 가상환경) :
  capture_html.py <html> [<html> ...] [--out <폴더>] [--size 1400,1000] [--budget 15000]
  capture_html.py --preset slider      # 2026-11-06 발표 PPT에 넣은, 슬라이드 바·단추가 있는 HTML 10개
출력 : 기본 p2/tools/_work/html_shots/<html 이름>.png (git 무시)
주의 : 지도 HTML에는 CARTO 키가 들어 있다. 캡처 이미지에는 키가 나오지 않지만 HTML 파일 자체는 공유하지 않는다.
슬라이더가 있는 지도는 HTML을 처음 열었을 때의 시간대 화면이 찍힌다(예 : 히트맵 00시, 격자·행정동 08시).
"""
import argparse
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
P2 = TOOLS.parent
PROTO, W3 = P2 / "p2_bus_prototype" / "outputs", P2 / "p2_bus_prot3_week3" / "outputs"
PRESETS = {
    "slider": [
        (PROTO / "01_시간대별_히트맵.html", "1400,1000"),
        (PROTO / "01_시간대별_격자지도.html", "1400,1000"),
        (PROTO / "01_행정동_시간대별_승하차지도.html", "1400,1000"),
        (W3 / "간선가중치_실측_지도.html", "1400,1000"),
        (W3 / "간선가중치_실측_지도_0-23시.html", "1400,1000"),
        (W3 / "간선가중치_실측_지도_0-23시_일정간격.html", "1400,1000"),
        (W3 / "간선_누적_운행횟수_지도.html", "1400,1000"),
        (W3 / "간선가중치_실측_상위20표.html", "1400,1500"),
        (W3 / "간선_누적_운행횟수_상위20표.html", "1400,1500"),
        (W3 / "구별_간선순위합_운행횟수.html", "1400,1500"),
    ],
}
EDGES = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"), Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", nargs="*", type=Path)
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--out", type=Path, default=TOOLS / "_work" / "html_shots")
    ap.add_argument("--size", default="1400,1000", help="창 크기 너비,높이 (--preset은 파일마다 정해진 크기)")
    ap.add_argument("--budget", type=int, default=15000, help="그리기를 기다리는 가상 시간(ms)")
    a = ap.parse_args()
    targets = [(Path(h).resolve(), a.size) for h in a.html] + (PRESETS[a.preset] if a.preset else [])
    if not targets:
        ap.error("HTML 경로나 --preset을 준다")
    edge = next((e for e in EDGES if e.exists()), None)
    if edge is None:
        sys.exit("Edge를 찾지 못했다")
    a.out.mkdir(parents=True, exist_ok=True)
    profile = TOOLS / "_work" / "edge_capture_profile"
    for src, size in targets:
        if not src.exists():
            print("없음 :", src)
            continue
        png = a.out / f"{src.stem}.png"
        try:
            subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}", f"--window-size={size}",
                            f"--virtual-time-budget={a.budget}", f"--screenshot={png}", src.as_uri()], check=True, timeout=180, capture_output=True)
            print(png.name, png.stat().st_size if png.exists() else "만들어지지 않음")
        except (subprocess.SubprocessError, OSError) as e:
            print(src.name, "실패 :", type(e).__name__)


if __name__ == "__main__":
    main()
