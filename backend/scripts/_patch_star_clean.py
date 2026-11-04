# -*- coding: utf-8 -*-
import re, sys
path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")

# 1) 清掉所有 document.title 诊断行（含 try 包装）
text = re.sub(r"\s*try \{ document\.title = \"[^\"]*\"; \} catch \(e\) \{\}", "", text)
text = re.sub(r"\s*try \{ document\.title = \"[^\"]*\" \+ (?:err\.message|\(e\.message \|\| e\)); \} catch \(e\) \{\}", "", text)
# 上面可能没覆盖带拼接的，再统一清一次
text = re.sub(r"\s*try \{ document\.title = [^;]+; \} catch \(e\) \{\}", "", text)
text = re.sub(r"\s*try \{ document\.title = [^;]+; \} catch \(x\) \{\}", "", text)

# 2) load() 结束时设置总览 meta（复用 goOverview 文案）
old = """        updateChrome();
        try { document.title = "S5-frame"; } catch (e) {}
        requestAnimationFrame(frame);
        try { document.title = "STARJS-ALL-OK"; } catch (e) {}
      } catch (err) {
        try { document.title = "STARJS-THROW:" + err.message; } catch (e) {}
      }
    })"""
new = """        updateChrome();
        meta("总览 · " + families.length + " 个词根家族 · " + indies.length + " 个独立词 · 点家族星展开，悬停看义");
        requestAnimationFrame(frame);
      } catch (err) {
        meta("星链初始化失败：" + (err && err.message));
      }
    })"""
if old not in text:
    print("[WARN] load tail anchor not found — 手动检查")
else:
    text = text.replace(old, new, 1)

open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] cleaned diagnostics + overview meta")
