# -*- coding: utf-8 -*-
import io

ps1 = r'''$ErrorActionPreference = 'Stop'
$root = 'D:\u8fdc\u7a0b\u4f20\u8f93\VocaFlash\backend\frontend\assets'
$tutPath = Join-Path $root 'tutorials.js'
$blockPath = 'D:\u8fdc\u7a0b\u4f20\u8f93\VocaFlash\backend\scripts\_coach_block.js'

$tut = [IO.File]::ReadAllText($tutPath)
$block = [IO.File]::ReadAllText($blockPath)

$marker = "  renderList();`n})();"
if (-not $tut.Contains($marker)) { throw 'marker not found' }
$tut = $tut.Replace($marker, $block + "`n" + $marker)

$oldHook = "      window.addEventListener(`"scroll`", onScroll);`n      window.scrollTo({ top: 0 });`n    }).catch((e) => {"
$newHook = "      window.addEventListener(`"scroll`", onScroll);`n      window.scrollTo({ top: 0 });`n      if (d.cards.some((c) => c.type === `"hook`" || c.type === `"model`")) launchCoach(d);`n    }).catch((e) => {"
if (-not $tut.Contains($oldHook)) { throw 'hook not found' }
$tut = $tut.Replace($oldHook, $newHook)

$utf8 = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText($tutPath, $tut, $utf8)
Write-Output ('injected size=' + $tut.Length)
'''
# \uXXXX 转成真中文字符，再用 utf-8-sig(BOM) 写盘，保证 PS5.1 按 UTF-8 读
ps1 = ps1.encode('utf-8').decode('unicode_escape') if False else ps1
# 手动替换转义
import re
def unesc(m):
    return chr(int(m.group(1), 16))
ps1 = re.sub(r'\\u([0-9a-fA-F]{4})', unesc, ps1)
io.open(r"scripts\_inject_tutorials.ps1", "w", encoding="utf-8-sig", newline="\n").write(ps1)
print("ps1 written with BOM")
