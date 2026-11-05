# pptx를 PowerPoint로 열어 쪽마다 PNG로 내보낸다(눈으로 확인용).
# - 렌더링할 파일 경로를 직접 받는다. 수정 시각으로 파일을 고르지 않는다.
# - 그 파일만 닫는다. 실행 전에 PowerPoint가 이미 떠 있었으면 종료하지 않는다(열어 둔 다른 파일 보호).
# 사용 : powershell -File render_pptx.ps1 -Deck <pptx 경로> [-Out <폴더>] [-Width 1300]
# 기본 출력 : p2\tools\_work\deck_png (git 무시). 출력 폴더의 기존 PNG는 지운다.
param(
    [Parameter(Mandatory = $true)][string]$Deck,
    [string]$Out = (Join-Path $PSScriptRoot "_work\deck_png"),
    [int]$Width = 1300
)
$Deck = (Resolve-Path -LiteralPath $Deck).Path
New-Item -ItemType Directory -Force $Out | Out-Null
Get-ChildItem $Out -File -Filter "s*.png" | Remove-Item -Force -Confirm:$false
$wasRunning = @(Get-Process POWERPNT -ErrorAction SilentlyContinue).Count -gt 0
$p = New-Object -ComObject PowerPoint.Application
$d = $p.Presentations.Open($Deck, -1, 0, 0)
$height = [int]($Width * $d.PageSetup.SlideHeight / $d.PageSetup.SlideWidth)
foreach ($sl in $d.Slides) { $sl.Export((Join-Path $Out ("s{0:d2}.png" -f $sl.SlideIndex)), "PNG", $Width, $height) }
$d.Close()
if (-not $wasRunning -and $p.Presentations.Count -eq 0) { $p.Quit() }
"slides " + @(Get-ChildItem $Out -File -Filter "s*.png").Count + " : " + $Out + " (PowerPoint was running before: $wasRunning)"
