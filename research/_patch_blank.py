# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
old = '''    out = out.replace(/([^>]|^)(\\d{1,2})(\\s)(?=[A-Za-z])/g, (m, pre, no, sp) => {
      const n = parseInt(no, 10);
      if (n < 1 || n > 99) return m;
      // 避免误伤普通数字（仅当附近有上下文题号池时高亮）——这里保守：只高亮 21-71 区间的空格
      if (n >= 21 && n <= 71 && !/[A-Za-z]/.test(pre)) {
        return pre + '<span class="passage-blank' + (n === curNo ? " cur" : "") + '" data-no="' + n + '">' + no + '</span>' + sp;
      }
      return m;
    });'''
new = '''    out = out.replace(/([^A-Za-z0-9>]|^)(\\d{1,2})(\\s*)(?=[,.;:!?)\\u201d\\u2019\\u3002\\uff0c\\uff1b\\uff1a\\uff01\\uff1f]|\\s|$)/g, (m, pre, no, sp) => {
      const n = parseInt(no, 10);
      if (n < 1 || n > 99) return m;
      // 完形/选词填空的空格题号：21-71 区间、前后非字母数字
      if (n >= 21 && n <= 71 && !/[A-Za-z0-9]/.test(pre)) {
        return pre + '<span class="passage-blank' + (n === curNo ? " cur" : "") + '" data-no="' + n + '">' + no + '</span>' + sp;
      }
      return m;
    });'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(t)
print('blank patched')
