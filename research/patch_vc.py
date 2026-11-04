import io
p = "research/verify_cartoon.js"
s = io.open(p, encoding="utf-8").read()
s = s.replace('await p.fill("#q", "pizza");', 'await p.fill("#q", "royal promise");')
s = s.replace('results = await p.evaluate(() => ({', 'results = await p.evaluate(() => ({')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("patched")
