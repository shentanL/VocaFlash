import io
p = "backend/frontend/cartoon.html"
s = io.open(p, encoding="utf-8").read()
s = s.replace("<title>美漫学英语 · VocaFlash</title>", "<title>动漫剧场 · VocaFlash</title>")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("title updated")
