# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/app.css'
t = open(p, encoding='utf-8').read()
anchor = ".q-passage { max-height: 280px; overflow-y: auto; padding: 18px 20px; font-size: 14px; line-height: 1.8;\n  color: var(--dim); white-space: pre-wrap; }"
assert anchor in t
add = anchor + '''
/* 真题选项池（七选五/选词填空）与 passage 空格高亮 */
.opt-pool { }
.pool-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
.pool-opt { display: flex; align-items: center; gap: 10px; padding: 11px 14px; border-radius: 12px;
  border: 2px solid var(--border); border-bottom-width: 4px; background: var(--panel-2);
  cursor: pointer; text-align: left; font-size: 14px; font-weight: 600; color: var(--text); width: 100%;
  transition: border-color .16s var(--ease), background .16s var(--ease),
    transform .1s var(--ease), border-bottom-width .1s var(--ease); }
.pool-opt:hover:not(:disabled) { border-color: var(--primary-deep); background: var(--panel-3); }
.pool-opt:active:not(:disabled) { transform: translateY(2px); border-bottom-width: 2px; }
.pool-opt:disabled { cursor: default; }
.pool-opt.correct { border-color: var(--ok-edge); background: rgba(88,204,2,.1); }
.pool-opt.wrong { border-color: var(--danger-edge); background: rgba(255,107,107,.08); animation: shake .4s var(--ease); }
.passage-blank { display: inline-block; min-width: 34px; text-align: center; font-weight: 800;
  color: var(--accent); background: rgba(232,168,56,.12); border: 2px dashed rgba(232,168,56,.55);
  border-radius: 8px; padding: 1px 6px; margin: 0 2px; line-height: 1.4; }
.passage-blank.cur { background: rgba(232,168,56,.28); border: 2px solid var(--accent);
  box-shadow: 0 0 0 3px rgba(232,168,56,.18); color: #7a4d00; }
.nav-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; }'''
t = t.replace(anchor, add)
open(p, 'w', encoding='utf-8').write(t)
print('css patched')
