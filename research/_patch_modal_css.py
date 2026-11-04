# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/app.css'
t = open(p, encoding='utf-8').read()
add = r'''
/* 打卡结果弹窗 */
.quest-modal { text-align: center; padding: 30px 26px 26px; max-width: 420px; }
.qm-icon { width: 74px; height: 74px; border-radius: 50%; margin: 0 auto 16px;
  display: grid; place-items: center; }
.qm-icon.ok { background: rgba(88,204,2,.14); border: 2px solid var(--ok); color: var(--ok-hi);
  box-shadow: 0 0 30px rgba(88,204,2,.35); animation: modalPop .5s var(--bounce); }
.qm-icon.warn { background: rgba(232,168,56,.14); border: 2px solid var(--accent); color: var(--accent-hi);
  box-shadow: 0 0 30px rgba(232,168,56,.35); animation: modalPop .5s var(--bounce); }
.qm-title { font-family: var(--head); font-size: 21px; font-weight: 800; margin-bottom: 8px; }
.qm-desc { color: var(--dim); font-size: 14px; line-height: 1.7; margin-bottom: 20px; }
@keyframes modalPop { 0% { transform: scale(.4); opacity: 0; } 100% { transform: scale(1); opacity: 1; } }
'''
t += add
open(p, 'w', encoding='utf-8').write(t)
print('modal css added')
