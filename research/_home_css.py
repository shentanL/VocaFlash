import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/app.css', encoding='utf-8').read()
# 找首页相关类
for cls in ['cd-banner','hero ','path-hero','path-chain','path-node','path-dot','path-badge','path-link','path-name','path-score','word-supply','route-steps','quest-box','q-dots','q-dot','coach-welcome','resume-bar','page-head','quick-card','.wrap','skeleton','stagger','fadeUp','empty']:
    i = t.find(cls)
    if i >= 0:
        # 打印该选择器起的规则
        j = t.find('}', i)
        print(f'--- {cls} @ {i} ---')
        print(t[i:j+1][:300])
        print()
