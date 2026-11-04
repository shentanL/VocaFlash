$ErrorActionPreference = 'Stop'
$assets = 'D:\远程传输\VocaFlash\backend\frontend\assets'
$cssPath = Join-Path $assets 'app.css'
$srcPath = 'D:\远程传输\VocaFlash\backend\scripts\_coach_style.css'
$css = [IO.File]::ReadAllText($srcPath)
Add-Content -Path $cssPath -Value $css -Encoding UTF8
Write-Output ('css appended, new size=' + (Get-Item $cssPath).Length)
