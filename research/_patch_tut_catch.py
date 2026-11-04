# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/tutorials.js'
t = open(p, encoding='utf-8').read()
old = '''    }).catch((e) => { app.innerHTML = emptyState("alert", "教程加载失败", e.message); });
  }
  function onScroll() {'''
new = '''    }).catch((e) => {
      // 教程 id 失效（题库调整后）→ 回目录，不白屏也不卡死
      toast("这篇教程暂时找不到了，已回到目录", "err");
      history.replaceState(null, "", location.pathname);
      renderList();
    });
  }
  function onScroll() {'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('tut catch -> back to list')
