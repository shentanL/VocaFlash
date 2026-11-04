import io
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()
old = '''            def _key(e):
                import re
                m = re.findall(r"[Ss]?(\\d{1,2})[_ .-]?[Ee]?(\\d{0,2})", e["title"])
                nums = [int(x) for x in m[0]] if m else [0, 0]
                return nums'''
new = '''            def _key(e):
                import re
                m = re.findall(r"[Ss]?(\\d{1,2})[_ .-]?[Ee]?(\\d{0,2})", e["title"])
                nums = [int(x) for x in m[0] if x] if m else []
                while len(nums) < 2:
                    nums.append(0)
                return nums'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("_key fixed")
