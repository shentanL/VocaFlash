# -*- coding: utf-8 -*-
import io
P = r"app\core\tutorial.py"
src = io.open(P, encoding="utf-8").read()
fixes = [
    ('re.compile(r"\\u53ef\\u9009[:\\uff1a]\\s*(.+)")', 're.compile(r"\u53ef\u9009[:\\uff1a]\\s*(.+)")'),
    ('re.compile(r"[\\uff0f/\\u3001,\\uff0c\\uff0c]+")', 're.compile(r"[\uff0f/\\u3001,\\uff0c\\uff0c]+")'),
    ('re.compile(r"^(\\u586b|\\u7528|\\u9009|\\u52a8\\u8bcd\\u539f\\u5f62|\\u53ef|\\u5e94)\\s*")', 're.compile(r"^(\\u586b|\\u7528|\\u9009|\\u52a8\\u8bcd\\u539f\\u5f62|\\u53ef|\\u5e94)\\s*")'),
]
# 更稳妥：直接替换文件中残留的转义字面量
raw_fixes = [
    ('\\u53ef\\u9009', '\u53ef\u9009'),
    ('\\u586b|\\u7528|\\u9009|\\u52a8\\u8bcd\\u539f\\u5f62|\\u53ef|\\u5e94', '\u586b|\u7528|\u9009|\u52a8\u8bcd\u539f\u5f62|\u53ef|\u5e94'),
]
for old, new in raw_fixes:
    if old in src:
        src = src.replace(old, new)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("fixed")
