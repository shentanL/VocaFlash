# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/tutorials.js'
t = open(p, encoding='utf-8').read()
old = '''    apiGet("/api/grammar/tutorials/" + id + "/lesson").then((d) => {
      const rp = document.createElement("div");'''
new = '''    apiGet("/api/grammar/tutorials/" + id + "/lesson").then((d) => {
      if (!d || !d.cards) throw new Error("教程不存在");
      const rp = document.createElement("div");'''
assert old in t
t = t.replace(old, new)
# 找 openLesson 的结束（"读完了，打卡" 后的 </div> 拼接结尾），加 .catch
# 用 doneBtn 后的收尾定位
old2 = '''        + (isDone(d.id) ? "再读一遍，温故知新" : "读完了，打卡") + "</button></div>"
        + "</div>";'''
new2 = '''        + (isDone(d.id) ? "再读一遍，温故知新" : "读完了，打卡") + "</button></div>"
        + "</div>";
    }).catch(() => {
      // 教程 id 失效（题库调整后）→ 回目录，不白屏
      toast("这篇教程暂时找不到了，已回到目录", "err");
      history.replaceState(null, "", location.pathname);
      renderList();
    });'''
assert old2 in t
t = t.replace(old2, new2)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('openLesson catch added')
