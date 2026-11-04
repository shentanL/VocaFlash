import io
p = "backend/frontend/assets/cartoon.js"
s = io.open(p, encoding="utf-8").read()

# 1) progKey：返回不带 vf_ 的 key（store 会自动加 vf_）
old = '  function progKey(show, title) { return "vf_ep_" + encodeURIComponent(show + "|" + title); }'
new = '  function progKey(show, title) { return "ep_" + encodeURIComponent(show + "|" + title); }'
assert old in s
s = s.replace(old, new, 1)

# 2) allProgress：decode 后再按 | 拆分（store 存的 key 是 vf_ep_+enc）
old2 = '''          const raw = k.slice(6);
          const p = raw.indexOf("|");
          if (p > 0) {
            const show = decodeURIComponent(raw.slice(0, p));
            const title = decodeURIComponent(raw.slice(p + 1));'''
new2 = '''          const raw = decodeURIComponent(k.slice(6));
          const p = raw.indexOf("|");
          if (p > 0) {
            const show = raw.slice(0, p);
            const title = raw.slice(p + 1);'''
assert old2 in s
s = s.replace(old2, new2, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("prefix fixed")
