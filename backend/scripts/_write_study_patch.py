# -*- coding: utf-8 -*-
import json, io

old1 = '''      if (!r.correct) {
        toast("记不住没关系，这轮还会再见它一次，看着答案再记一遍", "gold", 2600);
      }'''
new1 = '''      if (!r.correct) {
        toast("记不住没关系，这轮还会再见它一次" + (r.collected ? "（已自动加入生词本）" : "") + "，看着答案再记一遍", "gold", 2600);
      } else if (r.collected) {
        toast("模糊也收进生词本了，复习时再见它", "gold", 1800);
      }'''

old2 = '''        + (r.meaning ? '<div class="fb-row dim">' + esc(r.meaning) + "</div>" : "")
        + "</div>";'''
new2 = '''        + (r.meaning ? '<div class="fb-row dim">' + esc(r.meaning) + "</div>" : "")
        + (r.collected ? '<div class="fb-row dim">' + icon("book", 12) + " 已自动加入生词本</div>" : "")
        + "</div>";'''

json.dump({"old1": old1, "new1": new1, "old2": old2, "new2": new2},
          io.open(r"scripts\_study_patch.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("json written")
