# 把改过旁白的两条重新配音+重渲（heat / hpv 的口径修正）
$ErrorActionPreference = 'Continue'
. D:\dsh\dy\env.ps1
$PY = $env:PY

foreach ($one in @(
    @{ slug = 'heat'; score = 'east' },
    @{ slug = 'hpv';  score = 'cine' }
)) {
    $s = $one.slug
    Write-Output "########## $s 重配音+重渲  $(Get-Date -Format 'HH:mm:ss')"
    & $PY -X utf8 D:\dsh\dy\engine\make_video.py "D:\dsh\dy\out\$s" --skip copy,board --score $one.score 2>&1
    Write-Output "########## $s exit=$LASTEXITCODE"
}
Write-Output "########## DONE $(Get-Date -Format 'HH:mm:ss')"
