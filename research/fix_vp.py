import io
p = "research/verify_prog.js"
s = io.open(p, encoding="utf-8").read()
old = "  const r = await p.evaluate(() => ({\n    order,\n    continueCard"
new = "  const r = await p.evaluate(() => ({\n    continueCard"
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("patched")
