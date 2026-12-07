. D:\dsh\dy\env.ps1 | Out-Null
$ErrorActionPreference = 'Continue'
$py = $env:PY
$mk = 'D:\dsh\dy\engine\make_video.py'
$jobs = @(
  @{s='heat';  p='east'},
  @{s='sleep'; p='keys'},
  @{s='hpv';   p='cine'},
  @{s='flood'; p='guitar'},
  @{s='contra';p='play'}
)
foreach ($j in $jobs) {
  "########## $($j.s) palette=$($j.p) $(Get-Date -Format HH:mm:ss)"
  & $py $mk "D:\dsh\dy\out\$($j.s)" --skip copy,audio,board --score $j.p 2>&1
  "########## $($j.s) exit=$LASTEXITCODE"
}
# handholding 的 mix.wav 是旧迭代代码混的（-12.7 LUFS），画面没问题：只重混一遍再换音轨
"########## handholding 重混 + 换轨 $(Get-Date -Format HH:mm:ss)"
& $py $mk "D:\dsh\dy\out\handholding" --skip copy,audio,board,qa,render,scan --score play 2>&1
"mix exit=$LASTEXITCODE"
& $py 'D:\dsh\dy\engine\remux_audio.py' handholding 2>&1
"########## handholding exit=$LASTEXITCODE"
"########## ALL DONE $(Get-Date -Format HH:mm:ss)"
