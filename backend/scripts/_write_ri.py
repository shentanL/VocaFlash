# -*- coding: utf-8 -*-
import io
ps1 = r'''$ErrorActionPreference = 'Stop'
$scripts = $PSScriptRoot
$backend = Split-Path $PSScriptRoot -Parent
$assets = Join-Path $backend 'frontend\assets'
$tutPath = Join-Path $assets 'tutorials.js'
$blobPath = Join-Path $scripts '_tut_restore.js'
$blockPath = Join-Path $scripts '_coach_block.js'

$blob = [IO.File]::ReadAllText($blobPath)
$blob = $blob -replace "`r?`n", "`r`n"
$block = [IO.File]::ReadAllText($blockPath)

$marker = "  renderList();`r`n})();"
if (-not $blob.Contains($marker)) { throw 'marker not found' }
$tut = $blob.Replace($marker, $block + "`r`n  renderList();`r`n})();")

$oldHook = "      window.addEventListener(`"scroll`", onScroll);`r`n      window.scrollTo({ top: 0 });`r`n    }).catch((e) => {"
$newHook = "      window.addEventListener(`"scroll`", onScroll);`r`n      window.scrollTo({ top: 0 });`r`n      if (d.cards.some((c) => c.type === `"hook`" || c.type === `"model`")) launchCoach(d);`r`n    }).catch((e) => {"
if (-not $tut.Contains($oldHook)) { throw 'hook not found' }
$tut = $tut.Replace($oldHook, $newHook)

Set-Content -Path $tutPath -Value $tut -Encoding UTF8 -NoNewline
Write-Output ('injected size=' + $tut.Length)
'''
io.open(r"scripts\_restore_inject.ps1", "w", encoding="utf-8-sig", newline="\n").write(ps1)
print("written")
