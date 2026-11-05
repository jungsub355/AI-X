# Render every slide of reports/ppt/*.pptx to PNG with PowerPoint for visual review.
# Output : p2/tools/_work/deck_png (git ignored). Existing PNG files there are replaced.
$team = (Resolve-Path "$PSScriptRoot\..\..").Path
$s = Join-Path (Split-Path $team -Parent) "tools\_work\deck_png"
New-Item -ItemType Directory -Force $s | Out-Null
Get-ChildItem $s -File | Remove-Item -Force -Confirm:$false
$f = (Get-ChildItem "$team\reports\ppt\*.pptx" | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
$p = New-Object -ComObject PowerPoint.Application
$d = $p.Presentations.Open($f, -1, 0, 0)
foreach ($sl in $d.Slides) { $sl.Export("$s\s$('{0:d2}' -f $sl.SlideIndex).png", "PNG", 1300, 731) }
$d.Close()
$p.Quit()
"slides " + (Get-ChildItem $s).Count + " : " + $s
