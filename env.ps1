# 每天开工前先点源这个文件：  . D:\dsh\dy\env.ps1
$Root = $PSScriptRoot

# 1) ffmpeg 9.1（自带 ffprobe）。系统里那个 ImageMagick 的 ffmpeg 3.4 没有 ffprobe，必须让本目录优先
$env:PATH = (Join-Path $Root 'bin') + ';' + $env:PATH

# 2) 两个 Python 环境
$env:PY    = Join-Path $Root '.venv\Scripts\python.exe'                              # 渲染/文案/配音
$env:SAU_PY= Join-Path $Root 'vendor\social-auto-upload\.venv\Scripts\python.exe'    # 抖音发布（patchright）
if (-not (Test-Path $env:PY))     { $env:PY     = (Get-Command python).Source }
if (-not (Test-Path $env:SAU_PY)) { $env:SAU_PY = $null }

# 3) 抖音自动化用的独立浏览器配置（不要复用日常 Chrome）
$env:DOUYIN_PROFILE = Join-Path $Root 'profile\douyin'
$env:DOUYIN_WORKDIR = Join-Path $Root 'out'
# $env:DOUYIN_NICKNAME = '改成你的抖音昵称'   # 设了就核对账号，防发错号（强烈建议设）
New-Item -ItemType Directory -Force -Path $env:DOUYIN_PROFILE, $env:DOUYIN_WORKDIR | Out-Null

# 4) 渲染引擎的脚本目录
$env:DY_ENGINE = Join-Path $Root 'engine'

# 5) Lemo-Opuscar：风格库 / 真乐器采样 / Kokoro 离线配音 / 阅读时长检查
if (-not $env:LEMO_OPUSCAR_HOME) { $env:LEMO_OPUSCAR_HOME = Join-Path $HOME 'lemo-opuscar' }
$env:LEMO_PY = Join-Path $env:LEMO_OPUSCAR_HOME '.venv\Scripts\python.exe'
$env:LEMO_NODE = $env:LEMO_OPUSCAR_HOME          # node 工具要在这底下跑（core/render/*.mjs）
if (-not $env:PLAYWRIGHT_CHROME) {
  # 库自带的那版没下下来时，用本机已有的 headless shell 顶上
  $chs = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'ms-playwright') -Recurse -Filter 'chrome-headless-shell.exe' -ErrorAction SilentlyContinue |
         Select-Object -First 1
  if ($chs) { $env:PLAYWRIGHT_CHROME = $chs.FullName }
}
# 装齐了就把默认配音/配乐打开；缺任何一样 make_video.py 会自动退回 edge-tts / 不配乐
if ((Test-Path $env:LEMO_PY) -and (Test-Path (Join-Path $env:LEMO_OPUSCAR_HOME 'core\audio\instruments'))) {
  if (-not $env:TTS_BACKEND)     { $env:TTS_BACKEND = 'edge' }    # 中文默认仍用 edge-tts（有逐句时间戳、更活）；要离线就设 kokoro
  if (-not $env:SCORE_PALETTE)   { $env:SCORE_PALETTE = 'play' }  # keys/play/cine/east/guitar/off
}

function New-Video {                             # 出一条新片： New-Video 选题目录名
    param([Parameter(Mandatory)][string]$Slug, [string]$Score, [string]$Backend, [switch]$Strict, [switch]$NoReadcheck)
    $argv = @((Join-Path $env:DOUYIN_WORKDIR $Slug))
    if ($Score)        { $argv += @('--score', $Score) }
    if ($Backend)      { $argv += @('--backend', $Backend) }
    if ($Strict)       { $argv += '--strict' }
    if ($NoReadcheck)  { $argv += '--no-readcheck' }
    & $env:PY (Join-Path $env:DY_ENGINE 'make_video.py') @argv
}
function Read-Check {                            # 单独跑 Lemo 的阅读时长检查： Read-Check handholding
    param([Parameter(Mandatory)][string]$Slug)
    $d = Join-Path $env:DOUYIN_WORKDIR $Slug
    if (-not (Test-Path (Join-Path $d 'index.html'))) { Write-Warning "缺 $d\index.html，先跑一次 build_page"; & $env:PY (Join-Path $env:DY_ENGINE 'build_page.py') (Join-Path $d 'storyboard.json') (Join-Path $d 'audio\timing.json') (Join-Path $d 'page.html') }
    Push-Location $env:LEMO_OPUSCAR_HOME
    node core/render/readcheck.mjs $d --size 1080x1920 --step 0.1
    Pop-Location
}
function Get-Style {                             # 按关键词找 Lemo 画风： Get-Style 数据
    param([string]$Pattern)
    $f = Join-Path $env:LEMO_OPUSCAR_HOME 'styles\README.md'
    if (-not (Test-Path $f)) { Write-Warning "找不到 $f"; return }
    if ($Pattern) { Select-String -Path $f -Pattern $Pattern -SimpleMatch | ForEach-Object { $_.Line } }
    else { Get-Content $f -TotalCount 60 }
}
function Check-Douyin {                          # 看登录态还在不在
    if ($env:SAU_PY) { & $env:SAU_PY (Join-Path $Root 'vendor\social-auto-upload\social_auto_upload.py') douyin check --account main }
    else { Write-Host 'SAU 环境缺失，先跑 setup.ps1' }
}
function Login-Douyin {                          # 弹浏览器扫码（窗口会自己跳出来，手机抖音扫）
    if ($env:SAU_PY) { & $env:SAU_PY (Join-Path $Root 'vendor\social-auto-upload\social_auto_upload.py') douyin login --account main }
    else { Write-Host 'SAU 环境缺失，先跑 setup.ps1' }
}

Write-Host "PY=$env:PY"
Write-Host "SAU_PY=$env:SAU_PY"
Write-Host "ffmpeg=$(Get-Command ffmpeg | Select-Object -ExpandProperty Source)"
Write-Host "可用命令： New-Video <slug> / Check-Douyin / Login-Douyin"
