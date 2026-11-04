# -*- coding: utf-8 -*-
p = r'backend/app/core/question_parser.py'
t = open(p, encoding='utf-8').read()

# 1) _split 增加 pending_ctx 收集：题号出现前的长文本视为共享材料
old = '''    questions = []
    cur = None  # {"no","marked","stem":[],"opts":{letter:[...]},"bbox":...}

    def flush():
        nonlocal cur
        if cur is not None:
            questions.append(cur)
        cur = None

    def new_q():
        nonlocal cur
        cur = {"no": None, "marked": None, "stem": [], "opts": {}, "bbox": None}'''
new = '''    questions = []
    cur = None  # {"no","marked","stem":[],"opts":{letter:[...]},"bbox":...}
    pending_ctx: list[str] = []   # 首题前的共享材料（阅读/完形原文）
    seen_question = False          # 是否已进入第一道题

    def flush():
        nonlocal cur
        if cur is not None:
            questions.append(cur)
        cur = None

    def new_q():
        nonlocal cur
        cur = {"no": None, "marked": None, "stem": [], "opts": {}, "bbox": None}'''
assert old in t
t = t.replace(old, new)

# 2) 题号分支：处理 pending_ctx -> 已进入题目
old = '''        qm = QSTART_RE.match(ln)
        if qm:
            no = int(qm.group(2))
            letter = (qm.group(1) or "").upper()
            rest = ln[qm.end():].strip()   # 题号同行剩余的题干（如 “()7. The reason why...”）
            if cur is not None and cur["no"] is None and not cur["opts"] and cur["stem"] \\
                    and _looks_like_stem(" ".join(cur["stem"])):
                # 题干先于题号出现（OCR 乱序）→ 把题号挂到当前题干上
                cur["no"] = no
                cur["marked"] = letter or None
                if rest:
                    cur["stem"].append(rest)
                if line is not None:
                    _union_bbox(cur, line)
                continue
            flush()
            cur = {"no": no, "marked": letter or None,
                   "stem": [rest] if rest else [], "opts": {}, "bbox": None}
            if line is not None:
                _union_bbox(cur, line)
            continue'''
new = '''        qm = QSTART_RE.match(ln)
        if qm:
            no = int(qm.group(2))
            letter = (qm.group(1) or "").upper()
            rest = ln[qm.end():].strip()   # 题号同行剩余的题干（如 “()7. The reason why...”）
            seen_question = True
            if cur is not None and cur["no"] is None and not cur["opts"] and cur["stem"] \\
                    and _looks_like_stem(" ".join(cur["stem"])):
                # 题干先于题号出现（OCR 乱序）→ 把题号挂到当前题干上
                cur["no"] = no
                cur["marked"] = letter or None
                if rest:
                    cur["stem"].append(rest)
                if line is not None:
                    _union_bbox(cur, line)
                continue
            flush()
            cur = {"no": no, "marked": letter or None,
                   "stem": [rest] if rest else [], "opts": {}, "bbox": None}
            if line is not None:
                _union_bbox(cur, line)
            continue'''
assert old in t
t = t.replace(old, new)

# 3) 普通行分支：题目开始前的长文本 -> pending_ctx；否则按原逻辑
old = '''        # 普通行
        if cur is None:
            new_q()
        if cur["opts"] and len(cur["opts"]) >= 4 and _looks_like_stem(ln):'''
new = '''        # 普通行
        if not seen_question:
            # 首题前：长文本 → 共享材料（pending_ctx）；短行/选项行跳过
            if re.match(r"^" + OPT_SEP, ln) or re.match(r"^\d{1,3}$", ln):
                continue
            if _looks_like_stem(ln):
                pending_ctx.append(ln)
            continue
        if cur is None:
            new_q()
        if cur["opts"] and len(cur["opts"]) >= 4 and _looks_like_stem(ln):'''
assert old in t
t = t.replace(old, new)

# 4) 输出阶段：把 pending_ctx 作为 context 挂到所有题
old = '''    out = []
    for q in questions:
        stem = _strip_noise(" ".join(q["stem"]))
        opts = {}
        for k, v in q["opts"].items():
            t = _clean_tail(" ".join(v))
            if t:
                opts[k] = t
        if not (stem or opts):
            continue
        if not opts and not _looks_like_stem(stem):
            continue
        marked = [q["marked"]] if q["marked"] else []
        item = {"no": q["no"], "question": stem, "options": opts,
                "marked_answers": marked}
        if q.get("bbox") is not None:
            item["bbox"] = q["bbox"]
        out.append(item)
    return out'''
new = '''    shared_ctx = " ".join(pending_ctx).strip() if pending_ctx else ""
    out = []
    for q in questions:
        stem = _strip_noise(" ".join(q["stem"]))
        opts = {}
        for k, v in q["opts"].items():
            t = _clean_tail(" ".join(v))
            if t:
                opts[k] = t
        if not (stem or opts):
            continue
        if not opts and not _looks_like_stem(stem):
            continue
        marked = [q["marked"]] if q["marked"] else []
        item = {"no": q["no"], "question": stem, "options": opts,
                "marked_answers": marked}
        if shared_ctx and len(shared_ctx) >= 20:
            item["context"] = shared_ctx
        if q.get("bbox") is not None:
            item["bbox"] = q["bbox"]
        out.append(item)
    return out'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('split ctx patched')
