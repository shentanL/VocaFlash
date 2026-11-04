t = open(r'backend/frontend/assets/practice.js', encoding='utf-8').read()
old = 'icon("x", 15) + "结束本节</button></div>\''
new = 'icon("x", 15) + "结束本节</button></div>"'
assert old in t, 'pattern not found: ' + repr(old[-50:])
t = t.replace(old, new)
open(r'backend/frontend/assets/practice.js', 'w', encoding='utf-8', newline='').write(t)
print('fixed')
