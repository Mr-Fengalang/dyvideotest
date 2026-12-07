. D:\dsh\dy\env.ps1 | Out-Null
$map = [ordered]@{ handholding='play'; heat='east'; sleep='keys'; hpv='cine'; flood='guitar'; contra='play'; cycling='east' }
foreach($k in $map.Keys){
  "########## $k palette=$($map[$k]) $(Get-Date -Format HH:mm:ss)"
  & $env:PY D:\dsh\dy\engine\make_video.py "D:\dsh\dy\out\$k" --skip copy,audio,board --score $map[$k] 2>&1
  "########## $k exit=$LASTEXITCODE"
}
