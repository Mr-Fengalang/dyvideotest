# 抖音两性健康日更流水线 —— 环境准备（可重复执行）
# 用法： powershell -ExecutionPolicy Bypass -File setup.ps1 [-SkipChromium] [-SkipSkillInstall]
param(
  [switch]$SkipChromium,
  [switch]$SkipSkillInstall
)
$ErrorActionPreference = 'Stop'
$Root   = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$Venv   = Join-Path $Root '.venv'
$Py     = Join-Path $Venv 'Scripts\python.exe'
$Vendor = Join-Path $Root 'vendor'
$SkillDir = Join-Path $env:USERPROFILE '.claude\skills'

function Step($m) { Write-Host "`n=== $m ===" -ForegroundColor Cyan }
function Ok($m)   { Write-Host "  [ok] $m" }
function Warn($m) { Write-Host "  [!!] $m" -ForegroundColor Yellow }

Step '0. 基本工具'
"  git    : " + (& git --version 2>&1)
"  node   : " + (& node --version 2>&1)
"  ffmpeg : " + ((& ffmpeg -version 2>&1 | Select-Object -First 1))
$ff = (& ffmpeg -version 2>&1 | Select-Object -First 1)
if ($ff -match 'version\s+(\d+)') { if ([int]$Matches[1] -lt 5) { Warn 'ffmpeg 版本过旧（<5），本脚本会自动装独立版到 .\bin' } }

Step '1.5 独立 ffmpeg（装到 D 盘工作区，避免撞上 ImageMagick 里那个 3.4 且没有 ffprobe 的旧版）'
$BinDir = Join-Path $Root 'bin'
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null
if (-not (Test-Path (Join-Path $BinDir 'ffprobe.exe'))) {
  $zip = Join-Path $env:TEMP 'ffmpeg-essentials.zip'
  $url = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
  Ok "下载 $url（约 114MB，可能要几分钟）"
  & curl.exe -L -o $zip $url
  if (Test-Path $zip) {
    $tmp = Join-Path $env:TEMP 'ffm-extract'
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    Expand-Archive $zip $tmp -Force
    Get-ChildItem (Join-Path $tmp '*\bin') -ErrorAction SilentlyContinue | ForEach-Object {
      Copy-Item (Join-Path $_.FullName '*') $BinDir -Force
    }
    Remove-Item $zip, $tmp -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path (Join-Path $BinDir 'ffprobe.exe')) { Ok "已装 -> $BinDir" } else { Warn '解压后没找到 ffprobe.exe，请手动把 bin 目录放进 .\bin' }
  } else { Warn '下载失败，改用 winget install ffmpeg，或手动下载解压到 .\bin' }
} else { Ok "已有 .\bin\ffprobe.exe" }
$env:PATH = $BinDir + ';' + $env:PATH
"  ffprobe : " + ((& ffprobe -version 2>&1 | Select-Object -First 1))

Step '1. Python 虚拟环境'
if (-not (Test-Path $Py)) {
  $uv = Get-Command uv -ErrorAction SilentlyContinue
  if ($uv) { & uv venv $Venv --python 3.11 | Out-Null } else { & python -m venv $Venv }
}
Ok ("venv -> " + $Venv)
& $Py --version

Step '2. 依赖'
# 注意：uv venv 建出来的虚拟环境不带 pip，所以一律走 `uv pip install --python <venv 的 python>`
$pkgs = @('numpy','scipy','playwright','edge-tts','pillow','requests')
$uv0 = Get-Command uv -ErrorAction SilentlyContinue
if ($uv0) { & uv pip install --python $Py $pkgs } else { & $Py -m pip install --disable-pip-version-check -q ($pkgs -join ' ') }
foreach ($p in $pkgs) { & $Py -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('$p'.replace('-','_')) else 1)"; if ($LASTEXITCODE -eq 0) { Ok $p } else { Warn "$p 安装失败" } }

Step '3. 浏览器内核'
if ($SkipChromium) { Warn '已跳过 chromium 下载（check_env 会退回使用本机 Chrome/Edge）' }
else { & $Py -m playwright install chromium }

Step '4. 拉取 skill 仓库'
New-Item -ItemType Directory -Force -Path $Vendor | Out-Null
$repos = @{
  'charles-video-maker'    = 'https://github.com/anneheartrecord/charles-video-maker.git';
  'yuwen-publish-precheck' = 'https://github.com/yuwen-cool/yuwen-publish-precheck.git';
  'social-auto-upload'     = 'https://github.com/dreammis/social-auto-upload.git'
}
foreach ($k in $repos.Keys) {
  $p = Join-Path $Vendor $k
  if (Test-Path (Join-Path $p '.git')) { Ok "$k 已存在" }
  else { Push-Location $Vendor; & git clone --depth 1 $repos[$k] $k 2>&1 | Out-Null; Pop-Location; if (Test-Path $p) { Ok "已 clone $k" } else { Warn "$k clone 失败，检查网络" } }
}

Step '4b. social-auto-upload 独立 venv（发布通道，要求 python >=3.10,<3.13）'
$SauVenv = Join-Path $Vendor 'social-auto-upload\.venv'
$SauPy   = Join-Path $SauVenv 'Scripts\python.exe'
if (-not (Test-Path $SauPy)) {
  $uv = Get-Command uv -ErrorAction SilentlyContinue
  if ($uv) { & uv venv $SauVenv --python 3.11 | Out-Null } else { & python -m venv $SauVenv }
}
$sauReq = Join-Path $Vendor 'social-auto-upload\requirements.txt'
if (Test-Path $sauReq) {
  if ($uv0) { & uv pip install --python $SauPy -r $sauReq } else { & $SauPy -m pip install --disable-pip-version-check -q -r $sauReq }
  & uv pip install --python $SauPy patchright 2>&1 | Out-Null
  Ok "SAU 依赖已装（patchright 等）-> $SauVenv"
  if (-not $SkipChromium) { & $SauPy -m patchright install chromium }
} else { Warn "没找到 $sauReq，跳过（手动 uv pip install --python <venv> -r requirements.txt）" }

Step '5. 安装到本地 skill 目录'
if ($SkipSkillInstall) { Warn '跳过 skill 安装' }
else {
  New-Item -ItemType Directory -Force -Path $SkillDir | Out-Null
  $map = @(
    @{ name='charles-video-maker';    src=(Join-Path $Vendor 'charles-video-maker\skills\charles-video-maker') },
    @{ name='yuwen-publish-precheck'; src=(Join-Path $Vendor 'yuwen-publish-precheck') },
    @{ name='douyin-upload';          src=(Join-Path $Vendor 'social-auto-upload\skills\douyin-upload') }
  )
  foreach ($m in $map) {
    $dst = Join-Path $SkillDir $m.name
    if (Test-Path (Join-Path $dst 'SKILL.md')) { Ok "$($m.name) 已在 $dst" }
    elseif (Test-Path (Join-Path $m.src 'SKILL.md')) {
      New-Item -ItemType Directory -Force -Path $dst | Out-Null
      Copy-Item (Join-Path $m.src '*') $dst -Recurse -Force
      Ok "已安装 $($m.name) -> $dst"
    } else { Warn "$($m.src) 里没找到 SKILL.md" }
  }
  Warn '新装 skill 需要重开会话才会出现在技能列表里'
}

Step '6. 环境自检（skill 自带的 check_env.py）'
$check = Join-Path $Vendor 'charles-video-maker\skills\charles-video-maker\scripts\check_env.py'
if (Test-Path $check) { Push-Location (Split-Path $check); & $Py (Split-Path $check -Leaf); Pop-Location }

Step '7. 下一步（要你亲手做的三件事）'
$pub = Join-Path $Vendor 'charles-video-maker\skills\charles-video-maker\scripts\douyin_publish.py'
$sau = Join-Path $Vendor 'social-auto-upload\sau_cli.py'
@"
1) 登录态（发布通道，推荐）：扫码一次，cookie 落在 vendor\social-auto-upload\cookies\douyin_main.json
     cd '$(Join-Path $Vendor 'social-auto-upload')'
     & '$SauPy' '$sau' douyin login --account main
     & '$SauPy' '$sau' douyin check --account main
2) 或者先只做 dry 关卡模式（人工点发布，不要从 Chrome 搬 cookie）：
     `$env:DOUYIN_PROFILE  = '$Root\profile\douyin'
     `$env:DOUYIN_WORKDIR  = '$Root\out'
     `$env:DOUYIN_NICKNAME = '你的抖音昵称'      # 防发错号
     & '$Py' '$pub' <slug> now --dry
3) 试跑一条片（不发布）：在 DSH 里说「用 charles-video-maker 做一条抖音：主题 XXX，只做 --dry」
   注意：新号先纯人工养 5-7 天再让脚本接手发布（严打期 + 新号，别叠加风险）
"@ | Write-Host

Step '完成'
Write-Host ("工作目录：" + $Root)
Write-Host ("调研与方案：方案调研.md`n每日任务说明：daily-loop.md")
