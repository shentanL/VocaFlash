$ErrorActionPreference = 'Stop'
$assets = 'D:\远程传输\VocaFlash\backend\frontend\assets'
$cssPath = Join-Path $assets 'app.css'
Add-Content -Path $cssPath -Value "`n.coach-ai { min-height: 44px; margin-top: 10px; width: 100%; }`n.coach-ai-out { border-color: var(--primary-deep) !important; }" -Encoding UTF8
Write-Output ('ai css appended, size=' + (Get-Item $cssPath).Length)
