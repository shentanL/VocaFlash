# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/index.js'
t = open(p, encoding='utf-8').read()
old = '  function renderMainCard(diagDone, curStage, stagesList, pathState) {'
new = '  function renderMainCard(diagDone, curStage, stagesList, pathState, pstat) {'
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('pstat param fixed')
