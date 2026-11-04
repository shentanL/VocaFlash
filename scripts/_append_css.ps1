$ErrorActionPreference = 'Stop'
$scripts = $PSScriptRoot
$backend = Split-Path $PSScriptRoot -Parent
$assets = Join-Path $backend 'frontend\assets'
$cssPath = Join-Path $assets 'app.css'
$srcPath = Join-Path $scripts '_coach_style.css'
$css = [IO.File]::ReadAllText($srcPath)
Add-Content -Path $cssPath -Value $css -Encoding UTF8
Write-Output ('css appended, new size=' + (Get-Item $cssPath).Length)
