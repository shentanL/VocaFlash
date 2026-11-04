# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/app.css'
t = open(p, encoding='utf-8').read()
anchor = ".q-passage { max-height: 280px; overflow-y: auto; padding: 18px 20px; font-size: 14px; line-height: 1.8;\n  color: var(--dim); white-space: pre-wrap; }"
assert anchor in t
add = anchor + '''
/* 错题本：题目原文/材料 可折叠区块 */
.wrong-ctx { margin-bottom: 10px; }
.ctx-toggle { display: inline-flex; align-items: center; gap: 6px; cursor: pointer;
  background: rgba(232,168,56,.08); border: 1px dashed rgba(232,168,56,.4);
  color: var(--accent); font-size: 12.5px; font-weight: 700; padding: 5px 10px;
  border-radius: 8px; transition: background .15s var(--ease); }
.ctx-toggle:hover { background: rgba(232,168,56,.16); }
.ctx-arrow { font-size: 11px; transition: transform .15s var(--ease); }
.ctx-body { margin-top: 8px; padding: 12px 14px; border-radius: 10px;
  background: var(--panel-3); border: 1px solid var(--border);
  font-size: 13px; line-height: 1.75; color: var(--dim); white-space: pre-wrap; max-height: 260px; overflow-y: auto; }'''
t = t.replace(anchor, add)
open(p, 'w', encoding='utf-8').write(t)
print('css ctx patched')
