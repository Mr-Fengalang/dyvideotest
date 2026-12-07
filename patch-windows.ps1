# Windows 适配补丁（幂等，可重复跑）
# 改 3 处，让 charles-video-maker 的抖音脚本在 Windows 上可用；上游 git pull 后重跑一次即可。
$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Dir  = Join-Path $Root 'vendor\charles-video-maker\skills\charles-video-maker\scripts'
$files = 'douyin_publish.py','douyin_stats.py','douyin_comments.py','douyin_radar.py'
foreach ($f in $files) {
  $p = Join-Path $Dir $f
  if (-not (Test-Path $p)) { Write-Host "跳过 $f（不存在）" -ForegroundColor Yellow; continue }
  $t = Get-Content $p -Raw -Encoding UTF8
  $o = $t
  # 1) macOS 的 Meta+a 在 Windows 会按到 Win 键 -> Control+a
  $t = $t -replace "pg\.keyboard\.press\('Meta\+a'\)", "pg.keyboard.press(os.environ.get('DOUYIN_SELECT_MOD', 'Control') + '+a')"
  # 2) UA 写死 macOS Chrome -> 可用环境变量覆盖，默认 Windows
  $t = $t -replace "(?s)UA = \('Mozilla/5\.0 \(Macintosh.*?Safari/537\.36'\)", "UA = os.environ.get('DOUYIN_UA', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36')"
  # 3) 默认仍开可见浏览器（首次扫码必须可见），DOUYIN_HEADLESS=1 时切无头
  $t = $t -replace "headless=False", "headless=(os.environ.get('DOUYIN_HEADLESS', '0') == '1')"
  if ($t -notmatch '\[windows-patch\]' -and $t -ne $o) {
    $t = "# [windows-patch] 由 patch-windows.ps1 打，上游 git pull 后需重跑`n" + $t
  }
  if ($t -ne $o) { Set-Content $p $t -Encoding UTF8 -NoNewline; Write-Host "已打补丁: $f" -ForegroundColor Green }
  else { Write-Host "无需改动: $f" }
}
Write-Host "`n校验：语法编译" -ForegroundColor Cyan
$py = if (Test-Path (Join-Path $Root '.venv\Scripts\python.exe')) { Join-Path $Root '.venv\Scripts\python.exe' } else { 'python' }
foreach ($f in $files) {
  $p = Join-Path $Dir $f
  if (Test-Path $p) { & $py -m py_compile $p; if ($LASTEXITCODE -ne 0) { Write-Host "语法错误: $f" -ForegroundColor Red } }
}
