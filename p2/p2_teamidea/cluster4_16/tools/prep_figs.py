"""팀원 보고서 PDF에서 노선도 그림을 잘라 _work/cluster4_16/에 둔다(군집 4·16 도구의 입력).

사용 : <p2 파이썬> prep_figs.py <윤상혁 군집 15·16 심층분석 PDF> <김시은 군집 4 심층분석 PDF>
- 두 PDF를 p2/tools/render_pdf.ps1로 가로 4200 px 렌더링한 뒤(render_c16/, render_c4/), 쪽의 고정 영역을 자른다.
  - c16A_hi.png : 군집 15·16 PDF 6쪽 그림 5(안 A 노선도)
  - c16B_hi.png : 같은 PDF 7쪽 그림 6(안 B 노선도)
  - c4_zoom.png : 군집 4 PDF 12쪽 그림 11 왼쪽(관악08 - C015 연결경로)
- 자르는 영역은 2026-11-09판 PDF 기준이다. 판이 바뀌면 영역을 다시 맞춘다.
- 팀원 PDF는 리포에 없다(2026-11-10 세션 72509302에서 사용자가 올린 파일).
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402

RENDER = geo.P2 / "tools" / "render_pdf.ps1"
CROPS = {
    "c16A_hi.png": ("render_c16", "p06.png", (300, 2070, 2400, 3660)),
    "c16B_hi.png": ("render_c16", "p07.png", (380, 580, 3830, 3500)),
    "c4_zoom.png": ("render_c4", "p12.png", (1050, 3850, 1650, 4400)),
}

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
for pdf, folder in ((sys.argv[1], "render_c16"), (sys.argv[2], "render_c4")):
    out = geo.WORK / folder
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RENDER),
                    "-Pdf", str(Path(pdf).resolve()), "-Out", str(out), "-Width", "4200"], check=True)
for name, (folder, page, box) in CROPS.items():
    im = Image.open(geo.WORK / folder / page)
    if im.width != 4200:
        raise SystemExit(f"{folder}/{page} 가로가 {im.width} px이다(4200 px 기준)")
    im.crop(box).save(geo.WORK / name)
    print(f"{name} : {folder}/{page} {box} → {geo.WORK / name}")
