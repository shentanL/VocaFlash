$ErrorActionPreference = 'Stop'
$scripts = $PSScriptRoot
$backend = Split-Path $PSScriptRoot -Parent
$path = Join-Path $backend 'frontend\assets\study.js'
$cfgPath = Join-Path $scripts '_study_patch.json'
$cfg = [IO.File]::ReadAllText($cfgPath, [Text.Encoding]::UTF8) | ConvertFrom-Json
$t = [IO.File]::ReadAllText($path)
foreach ($k in @('old1','old2')) {
  $o = $cfg.$k; $n = $cfg.($k -replace 'old','new')
  if (-not $t.Contains($o)) { throw ('anchor not found: ' + $k) }
  $t = $t.Replace($o, $n)
}
Set-Content -Path $path -Value $t -Encoding UTF8 -NoNewline
Write-Output ('study.js patched size=' + $t.Length)
