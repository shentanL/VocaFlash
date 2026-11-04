# -*- coding: utf-8 -*-
import io
ps1 = r'''$ErrorActionPreference = 'Stop'
$scripts = $PSScriptRoot
$backend = Split-Path $PSScriptRoot -Parent
$assets = Join-Path $backend 'frontend\assets'
$tutPath = Join-Path $assets 'tutorials.js'
$blobPath = Join-Path $scripts '_tut_restore.js'

$blob = [IO.File]::ReadAllText($blobPath)
# LF -> CRLF 与原工作树一致
$crlf = $blob -replace "`r?`n", "`r`n"
Set-Content -Path $tutPath -Value $crlf -Encoding UTF8 -NoNewline
Write-Output ('restored size=' + $crlf.Length)
'''
io.open(r"scripts\_restore_tut.ps1", "w", encoding="utf-8-sig", newline="\n").write(ps1)
print("written")
