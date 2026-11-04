# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/app.css'
t = open(p, encoding='utf-8').read()
add = r'''
/* 量化通关：达标进度条 */
.goal-zone { display: flex; align-items: center; gap: 10px; }
.goal-bar { width: 120px; height: 10px; border-radius: 999px; background: var(--panel-3);
  border: 1px solid var(--border-strong); overflow: hidden; }
.goal-fill { height: 100%; border-radius: 999px;
  background: linear-gradient(90deg, var(--accent), var(--accent-hi));
  box-shadow: 0 0 10px rgba(232,168,56,.5); transition: width .5s var(--ease); }
.goal-num { font-size: 12px; font-weight: 800; color: var(--accent-hi); white-space: nowrap; }
.btn-ok { background: linear-gradient(180deg, #7be33a, var(--ok) 55%, #4aa802);
  box-shadow: 0 6px 0 var(--ok-edge), 0 14px 30px rgba(88,204,2,.3); color: #0c2404; }
.btn-ok:hover { filter: brightness(1.07); }
.btn:disabled { opacity: .5; cursor: not-allowed; }
'''
t += add
open(p, 'w', encoding='utf-8').write(t)
print('goal css added')
