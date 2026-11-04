# -*- coding: utf-8 -*-
import io

ps1 = r'''$ErrorActionPreference = 'Stop'
$scripts = $PSScriptRoot
$backend = Split-Path $PSScriptRoot -Parent
$assets = Join-Path $backend 'frontend\assets'
$tutPath = Join-Path $assets 'tutorials.js'
$blockPath = Join-Path $scripts '_coach_block.js'

$tut = [IO.File]::ReadAllText($tutPath)
$block = [IO.File]::ReadAllText($blockPath)

$marker = "  renderList();`r`n})();"
if (-not $tut.Contains($marker)) { throw 'marker not found' }
$tut = $tut.Replace($marker, $block + "`r`n  renderList();`r`n})();")

$oldHook = "      window.addEventListener(`"scroll`", onScroll);`r`n      window.scrollTo({ top: 0 });`r`n    }).catch((e) => {"
$newHook = "      window.addEventListener(`"scroll`", onScroll);`r`n      window.scrollTo({ top: 0 });`r`n      if (d.cards.some((c) => c.type === `"hook`" || c.type === `"model`")) launchCoach(d);`r`n    }).catch((e) => {"
if (-not $tut.Contains($oldHook)) { throw 'hook not found' }
$tut = $tut.Replace($oldHook, $newHook)

$utf8 = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText($tutPath, $tut, $utf8)
Write-Output ('injected size=' + $tut.Length)
'''
io.open(r"scripts\_inject_tutorials.ps1", "w", encoding="utf-8-sig", newline="\n").write(ps1)
print("written")
