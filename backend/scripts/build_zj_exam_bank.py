# -*- coding: utf-8 -*-
"""浙江专升本英语真题（2012/2013/2020，题目+答案解析完整配对）→ 合并进 exam_bank.json

来源（已下载到 scripts/tmp/zj_fetch/）:
  - 2012 题目: xinmai_2012_q.txt（新迈教育真题卷 PDF 文本，x_tolerance=1）
  - 2013 题目: xinmai_2013_q2.txt（新迈教育真题卷 PDF 文本，x_tolerance=1）
  - 2012/2013 答案解析: src_1.txt / src_2.txt（新迈教育《参考答案与解析》PDF 文本）
  - 2014 题目/答案: xinmai_q_unknown.txt / xinmai_ans_unknown.txt（新迈教育真题卷 PDF 文本）
  - 2015 题目: zsb_11079.html（浙江专升本官网真题卷；选词词库缺失用 renrendoc_2015.html 补）
  - 2015 答案: zsb_11080.html（浙江专升本官网参考答案，批量 1-5ADCDA 格式）
  - 2016 题目: zsb_11081.html（浙江专升本官网真题卷；选词词库+完形选项缺失）
  - 2016 词库/完形选项: educity_2016.html（教育城真题，词库 A-O + 完形 A-D 选项）
  - 2016 答案: renrendoc_2016_ans.html（人人文库《答案及评分标准》逐题解析）
  - 2020 题目: ../tmp/zj2022.html（233 网校，标题误标 2022 实为 2020 卷；第3/4篇阅读题号错位
    需重排，选词填空词库缺失用答案解析重建选项池）
  - 2020 答案解析: eol_2020_ans.html（教育在线《2020年6月浙江专升本考试英语参考答案》）
  - 2021/2022 题目+答案: zsb_11086/11087/11088/11089.html（浙江专升本官网）
  - 2023 题目: zsb_11090.html（浙江专升本官网）；2023 答案: exueshi_2023_ans.html（易学仕）
  - 2012 交叉校验: shangxueba_2012.html（上学吧，仅比对题量，不入库）

题型映射（浙江卷 Part I+II，共 55 道客观题）:
  - Part I Section A Format I 阅读理解（Passage One-Four, 1-20）→ reading
  - Part I Section A Format II 七选五（21-25）→ cloze（选项池 A-G）
  - Part I Section B 选词填空 Banked Cloze（26-35）→ cloze（选项池 A-O）
  - Part II Section A 完形填空（36-55，每题内嵌 4 选项）→ reading（每空一句+4选项）
  - Part II Section B 简答 / Part III 翻译 / Part IV 写作 → 非客观题，不入库

运行: cd backend; .venv\\Scripts\\python.exe scripts/build_zj_exam_bank.py
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
FETCH = BASE / "tmp" / "zj_fetch"
TMP = BASE / "tmp"
OUT = BASE.parent / "app" / "data" / "exam_bank.json"

# ---------- 通用工具 ----------

def html_to_lines(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", raw)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
                .replace("&gt;", ">").replace("&#39;", "'").replace("&quot;", '"'))
    return [l.strip() for l in text.split("\n") if l.strip()]


def txt_to_lines(path: Path) -> list[str]:
    return [l.strip() for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


HEADER_NOISE = ("浙江专升本考前", "欣迈专升本")


def clean_lines(lines: list[str]) -> list[str]:
    out = []
    for l in lines:
        if not l:
            continue
        if any(k in l for k in HEADER_NOISE):
            continue
        if re.fullmatch(r"[\d\s]+", l):
            continue
        if re.fullmatch(r"[—\-_=]{3,}", l):
            continue
        out.append(l)
    return out


def split_options(line: str, strict: bool = True) -> list[tuple[str, str]]:
    # 修正 PDF 提取的 'B .before'（字母与标点间多余空格）
    line = re.sub(r"\b([A-O]) \.", r"\1.", line)
    segs = re.split(r"(?=[A-O][)\.，。・,])", line)
    if not strict:
        segs = re.split(r"(?=[A-O](?:[)\.，。・,]|\s))", line)
    out = []
    for seg in segs:
        m = re.match(r"^([A-O])(?:[)\.，。・,]|\s)\s*(.+)$", seg)
        if m and m.group(2).strip() and len(m.group(2).strip()) >= 1:
            out.append((m.group(1), m.group(2).strip()))
    return out


def split_mc_options(line: str) -> list[tuple[str, str]]:
    """单选题选项拆分：标准 'A.xxx' 之外，兼容 'B Using'（字母+空格+大写）缺标点写法。
    兼容 OCR 粘连 'AA good speaker'（= A. A good speaker）。"""
    line = re.sub(r"^([A-D])\1(?=\s+[a-z])", r"\1. ", line)
    segs = split_options(line, strict=True)
    if len(segs) < 2:
        line2 = re.sub(r"(?<=\s)([A-D]) (?=[A-Z])", r"\1.", line)
        segs2 = split_options(line2, strict=True)
        if len(segs2) > len(segs):
            segs = segs2
    return segs


def parse_answers(text: str) -> dict[int, str]:
    """新迈答案解析: '1.B【解析】' / '24. F【解析】' / '31.A' 逐题格式"""
    answers: dict[int, str] = {}
    for m in re.finditer(r"(?m)^\s*(\d{1,3})\s*[.、．]\s*([A-O])\b", text):
        answers[int(m.group(1))] = m.group(2)
    return answers


def parse_eol_answers(text: str) -> tuple[dict[int, str], dict[int, str]]:
    """教育在线答案: '1-5 AABDD' 批量 + '1. [答案] A. Two' / '36. B. symbol' 逐题。
    返回 (题号->字母, 题号->选项文本)。"""
    letters: dict[int, str] = {}
    words: dict[int, str] = {}
    for m in re.finditer(r"(\d{1,3})\s*-\s*(\d{1,3})\s*([A-O]{3,5})", text):
        s, e, seq = int(m.group(1)), int(m.group(2)), m.group(3)
        for i, ch in enumerate(seq):
            if s + i <= e:
                letters[s + i] = ch
    for m in re.finditer(r"(?m)^\s*(\d{1,3})\s*[.、．]\s*(?:\[答案\])?\s*([A-O])\.?\s*(.*)$", text):
        no, letter, rest = int(m.group(1)), m.group(2), m.group(3).strip()
        letters[no] = letter
        if rest:
            words[no] = rest
    return letters, words


def parse_seq_answers(text):
    """批量答案: '1-5ADCDA' / '21-35CFAGDIFLHACBEMO' / '36-55CBADDBACDBACACDBDABC' → {no: letter}"""
    answers: dict[int, str] = {}
    for m in re.finditer(r"(\d{1,3})\s*-\s*(\d{1,3})\s*([A-O]{3,25})", text):
        s, e, seq = int(m.group(1)), int(m.group(2)), m.group(3)
        for i, ch in enumerate(seq):
            if s + i <= e:
                answers[s + i] = ch
    return answers


def parse_anspage_answers(lines: list[str], fill: dict[int, str] | None = None) -> dict[int, str]:
    """答案解析页: '1.D' / '11. C' / '15.C1'(去尾) / '10.A .' / '30.1'(=I) / '31.0'(=O)
    缺题号续行 '.D' → 补到最小空缺题号；fill 手动补源码缺失字母的题号。"""
    answers: dict[int, str] = {}
    for l in lines:
        m = (re.match(r"^(\d{1,3})([A-Oa-o])(?![A-Za-z0-9])", l)      # '35J' 题号字母紧贴
             or re.match(r"^(\d{1,3})[.、．]\s*([A-Oa-o0-9])(?![A-Za-z])", l))  # '6. C' '30.1'
        if m:
            no = int(m.group(1))
            let = m.group(2).upper()
            if let == "1":
                let = "I"
            elif let == "0":
                let = "O"
            if 1 <= no <= 60 and let in "ABCDEFGHIJKLMNO":
                answers[no] = let
            continue
        m2 = re.match(r"^[.、．]\s*([A-Oa-o0-9])(?![A-Za-z])", l)
        if m2:
            let = m2.group(1).upper()
            if let == "1":
                let = "I"
            elif let == "0":
                let = "O"
            for n in range(1, 56):
                if n not in answers:
                    answers[n] = let
                    break
    if fill:
        answers.update(fill)
    return answers


def parse_ansblob(text: str) -> dict[int, str]:
    """文档大段文本内嵌答案: 'Passage 11. C 【 解析】...36. B 【 解析】...' → {no: letter}
    先剥掉 'Passage N' 段标记（会粘连题号：'Passage 11. C' = Passage 1 + Q1.C）。"""
    text = re.sub(r"Passage\s*(\d)(?=(\d{1,2})\s*[.、．]\s*[A-O])", "", text, flags=re.I)
    text = re.sub(r"Passage\s*\d+\s*", " ", text, flags=re.I)
    answers: dict[int, str] = {}
    for m in re.finditer(r"(?<!\d)(\d{1,2})\s*[.、．]\s*([A-O])\s*【", text):
        no, let = int(m.group(1)), m.group(2)
        if 1 <= no <= 60:
            answers[no] = let
    return answers


def parse_wordbank_options(text: str) -> dict[str, str]:
    """词库选项: 'A. handle  B. though C. difference ...' / 'a) but b) courage ...' 或逐行 'A. back' → {A: 'handle', ...}"""
    text = re.sub(r"\d+_+\s*$", "", text.strip())  # 去掉行尾粘连的题号下划线（如 O. much26______）
    text = re.sub(r"[。．]", ".", text)
    opts: dict[str, str] = {}
    for seg in re.split(r"(?=[A-Oa-o][.、)）])", text):
        m = re.match(r"^([A-Oa-o])[.、)）]\s*(.+?)\s*$", seg)
        if m and m.group(2).strip():
            opts[m.group(1).upper()] = m.group(2).strip()
    return opts


def parse_educity_cloze_options(lines: list[str], start: int, end: int) -> dict[int, dict]:
    """教育城 2016 完形选项: '36、__________' 或 '2.37' / '38' 题头 + 随后 A-D 选项逐行 → {no: {A:..}}"""
    opts: dict[int, dict] = {}
    cur: int | None = None
    for l in lines[start:end]:
        mo = re.match(r"^([A-D])[.、)）]?\s*(.+)$", l)
        if mo and cur is not None:
            opts.setdefault(cur, {})[mo.group(1)] = mo.group(2).strip()
            continue
        m2 = re.match(r"^\d{1,2}[.、．]\s*(\d{1,2})$", l)
        if m2:
            cur = int(m2.group(1))
            continue
        m3 = re.search(r"(?<!\d)(\d{1,2})(?!\d)[、.．]?\s*_*$", l)
        if m3:
            n = int(m3.group(1))
            if 36 <= n <= 55:
                cur = n
    return {q: o for q, o in opts.items() if len(o) >= 2}


# ---------- 客观题区块解析 ----------

SECTION_MARKERS = (r"^Passage\s", r"^Format\s", r"^Section\s*B\b", r"^Part\s*II")


def next_marker(lines: list[str], start: int) -> int:
    for j in range(start, len(lines)):
        if any(re.match(p, lines[j]) for p in SECTION_MARKERS):
            return j
    return len(lines)


def parse_mc_block(lines: list[str], start: int, end: int,
                   answers: dict[int, str]) -> list[dict]:
    """单选/多选区块: N.题干 + A-D 选项（选项可同行/换行/与题干同行），到区块边界停止。"""
    questions: list[dict] = []
    cur: dict | None = None
    for l in lines[start:end]:
        if re.match(r"^Passage\s", l):
            break
        opts = split_mc_options(l)
        mq = re.match(r"^(\d{1,3})\s*[.、．]\s*(.*)$", l)
        m_ocr = re.match(r"^[Il]\s*(\d{1,3})[.、．]\s*(.*)$", l)  # OCR 'I 8.'
        m = mq or m_ocr
        if m:
            if cur and len(cur["options"]) >= 2:
                questions.append(cur)
            no = int(m.group(1))
            qtext = m.group(2)
            # 题干同行内嵌选项（如 '1. ... ? A.Two. B. Three C. Four'）→ 剥掉选项留题干
            m_inline = re.search(r"(?=[A-D][.、)）])", qtext)
            if m_inline:
                qtext = qtext[:m_inline.start()].strip()
            # 真题句首空格常被丢（'2. could cut air pollutant levels.'）→ 补 ____
            if qtext and re.match(r"^[a-z]", qtext) and not re.search(r"_{3,}", qtext):
                qtext = "____ " + qtext
            cur = {"no": no, "question": qtext, "options": {}, "answer": None}
            if opts:
                for k, v in opts:
                    cur["options"][k] = v
        elif opts and cur:
            for k, v in opts:
                cur["options"][k] = v
        elif cur and not opts:
            cur["question"] += " " + l
    if cur and len(cur["options"]) >= 2:
        questions.append(cur)
    for q in questions:
        ans = answers.get(q["no"])
        q["answer"] = ans if (ans and ans in q["options"]) else None
    return [q for q in questions if len(q["options"]) >= 2]


def split_blank_option_line(text: str) -> list[tuple[str | None, str]]:
    """'A.that B. it C.those D them' 或 'A) result B)symbol' 或 'doubtful B. regular...'
    拆成 (字母, 文本)，首项缺字母时返回 (None, 文本)。"""
    text = re.sub(r"□(?=\s*[.、)）])", "D", text)  # OCR: 'C.unbalanced□.unavoidable' 的 □=D
    parts = re.split(r"(?=[A-D](?:[.、)）]\s*|\s+))", text)
    out: list[tuple[str | None, str]] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        m = re.match(r"^([A-D])(?:[.、)）]\s*|\s+)(.+)$", p)
        if m:
            out.append((m.group(1), m.group(2).strip()))
        else:
            out.append((None, p))
    return out


def parse_blank_options(lines: list[str], start: int, end: int) -> dict[int, dict]:
    """完形每题选项: '36. A.speech B.scream C.noise D. talk'
    或 '36. A. disappointed' + 'B. surprised' 换行形式；首选项缺字母时补 A。
    兼容 '38 A. hopefully'（题号后无点）、'43A. age'（无空格）、'48A at'（字母后空格）、
    以及 '54. A.but ... D.because 55. A. bed ...'（两题挤一行）。"""
    result: dict[int, dict] = {}
    cur_no: int | None = None
    cur_opts: dict = {}

    def flush():
        nonlocal cur_no, cur_opts
        if cur_no is not None and len(cur_opts) >= 2:
            result[cur_no] = dict(cur_opts)
        cur_no = None
        cur_opts = {}

    def process_body(body: str, no: int):
        nonlocal cur_no, cur_opts
        flush()
        cur_no = no
        segs = split_blank_option_line(body)
        if segs and segs[0][0] is None:
            cur_opts["A"] = segs[0][1]
            segs = segs[1:]
        for k, v in segs:
            if k:
                cur_opts[k] = v

    for l in lines[start:end]:
        m = re.match(r"^(\d{1,3})\s*(?:[.、．]|\s*[A-D](?:[.、)）]|\s))", l)
        if m:
            no = int(m.group(1))
            # 去掉题号前缀（'54. ' / '38 ' / '43A.' / '48A'），剩余可能仍含下一题
            prefix = re.match(r"^\d{1,3}\s*[.、．]?\s*[A-D]?\s*[.、)）]?", l).group(0)
            content = l[len(prefix):]
            chunks = re.split(r"(?<!\d)(?=\d{1,3}\s*[.、．]\s*[A-D])", content)
            for ci, ch in enumerate(chunks):
                if not ch.strip():
                    continue
                if ci == 0:
                    process_body(ch, no)
                else:
                    m2 = re.match(r"(?<!\d)(\d{1,3})\s*[.、．]\s*[A-D]", ch)
                    if m2:
                        process_body(re.sub(r"^\d{1,3}\s*[.、．]\s*[A-D]\s*[.、)）]?", "", ch),
                                     int(m2.group(1)))
            continue
        if cur_no is not None:
            segs = split_blank_option_line(l)
            for k, v in segs:
                if k:
                    cur_opts[k] = v
    flush()
    return result


def strip_directions(passage: str, end_patterns: list[str]) -> str:
    """剥掉段落开头 Directions 残留（…Answer Sheet 1./…more than once 之后的正文）。"""
    best = -1
    for pat in end_patterns:
        m = re.search(pat, passage)
        if m and m.end() > best:
            best = m.end()
    if best > 0:
        passage = passage[best:]
    while True:
        new = re.sub(r"^[\s\.]+", "", passage)
        new = re.sub(r"^\([^)]*\)", "", new)
        new = re.sub(r"^\d+\s*\.?\s*", "", new)
        if new == passage:
            break
        passage = new
    return passage.strip()


def mark_blanks(passage: str, blanks: list[int]) -> str:
    """把 passage 中的填空序号统一成 _N_ 标记。
    先归一化混合写法（_N_ / _N / (N) / N），再按顺序贪心匹配: 遇到与下一个待填
    序号相同的独立数字即视为空位，避免正文数字（如 '50 or more diners'）冲突。"""
    passage = re.sub(r"_*\s*\((\d{1,3})\)\s*_*", lambda m: f"_{m.group(1)}_", passage)
    passage = re.sub(r"_+(\d{1,3})_", r"_\1_", passage)
    passage = re.sub(r"_+\s*(\d{1,3})\s*_+", r"\1", passage)
    next_b = 0
    def repl(m: re.Match) -> str:
        nonlocal next_b
        num = int(m.group(1))
        if next_b < len(blanks) and num == blanks[next_b]:
            next_b += 1
            return f"_{num}_"
        return m.group(0)
    return re.sub(r"(?<!\d)(\d{1,3})(?!\d)", repl, passage)


def sentence_with_blank(passage: str, no: int) -> str:
    """取出含 _N_ 空位的句子作为完形选择题干；
    目标空位显示 ____，句中其它空位用 … 占位避免剧透。"""
    marker = f"_{no}_"
    if marker not in passage:
        return f"第 {no} 空 ____"
    parts = re.split(r"(?<=[.!?。！？])(?=\s|_)", passage)
    for p in parts:
        if marker in p:
            p = re.sub(r"^[ \t]+", "", p)
            return re.sub(r"_(\d{1,3})_",
                          lambda m: "____" if int(m.group(1)) == no else "…",
                          p).strip()
    idx = passage.find(marker)
    return passage[max(0, idx - 40): idx + 60].strip()


# ---------- 整卷解析 ----------

def parse_zj_paper(lines: list[str], answers: dict[int, str], year: int, title: str,
                   answer_words: dict[int, str] | None = None,
                   wordbank_lines: list[str] | None = None,
                   cloze_options: dict[int, dict] | None = None) -> dict:
    lines = clean_lines(lines)
    n = len(lines)
    idx_passage = [i for i, l in enumerate(lines) if re.match(r"^Passage\s+\w+", l)]
    idx_format = [i for i, l in enumerate(lines)
                  if re.match(r"^Format\s*(?:Ⅱ|II|ll|H|T|2|11)", l)]
    idx_secb = [i for i, l in enumerate(lines) if re.match(r"^Section\s*B\b", l)]
    idx_cloze = [i for i, l in enumerate(lines)
                 if re.search(r"[Ss]e[ce]tion\s*A\b", l) and "Cloze" in l]
    idx_part2 = [i for i, l in enumerate(lines) if re.match(r"^Part\s*II\b", l)]
    idx_short = [i for i, l in enumerate(lines) if "Short Answer" in l]
    idx_nonselect = [i for i, l in enumerate(lines) if "非选择题部分" in l]

    sections: list[dict] = []

    # --- 阅读理解 Passage One-Four ---
    for pi, pidx in enumerate(idx_passage):
        p_end = next_marker(lines, pidx + 1)
        qi = None
        passage_lines = []
        for j in range(pidx + 1, p_end):
            if qi is None and re.search(r"Questions?\s*\d{1,3}\s*(?:to|-|—)", lines[j]):
                qi = j + 1
                continue
            if qi is not None:
                if re.match(r"^\d{1,3}\s*[.、．]", lines[j]) or re.match(r"^[Il]\s*\d{1,3}[.、．]", lines[j]):
                    break
                passage_lines.append(lines[j])
        if qi is None:
            continue
        passage = " ".join(passage_lines).strip()
        questions = parse_mc_block(lines, qi, p_end, answers)
        if not questions:
            continue
        # 题号错位修正（如 233 回忆版第3/4篇从 1/6 重新编号；2021 第3篇混合 1/12/13/14/5）
        # → 按顺序重排为 5n+1..5n+5
        expected_first = pi * 5 + 1
        for qi_idx, q in enumerate(questions):
            q["no"] = expected_first + qi_idx
        for q in questions:
            ans = answers.get(q["no"])
            q["answer"] = ans if (ans and ans in q["options"]) else None
        sections.append({
            "type": "reading",
            "title": f"Part I Section A Format I {lines[pidx][:40]}",
            "passage": passage,
            "questions": [q for q in questions if q["answer"]],
        })

    # --- Format II 七选五 (21-25) ---
    if idx_format:
        f_start = idx_format[0]
        f_end = idx_secb[0] if idx_secb else (idx_part2[0] if idx_part2 else n)
        opt_start = next((j for j in range(f_start, f_end)
                          if re.match(r"^[A-G][.、)）]", lines[j])), f_end)
        ps = f_start + 1
        for j in range(f_start + 1, opt_start):
            if re.search(r"Answer Sheet|blacken|the gaps|blanks\.", lines[j], re.I):
                ps = j + 1
                break
        passage = " ".join(lines[ps:opt_start])
        passage = strip_directions(passage, [r"Answer\s*Sheet"])
        # 'NN)' 与 'NN.' 两种空位写法
        passage = re.sub(r"(\d{1,3})\s*[)）]\s*_{2,}", lambda m: f"_{m.group(1)}_", passage)
        passage = re.sub(r"(?<!\d)(\d{1,3})\s*[)）](?!\d)", lambda m: f"_{m.group(1)}_", passage)
        passage = re.sub(r"(?<!\d)(\d{1,3})\.\s*_{2,}", lambda m: f"_{m.group(1)}_", passage)
        passage = re.sub(r"(?<!\d)(\d{1,3})\.\s*\.?\s+(?=[A-Z])",
                         lambda m: f"_{m.group(1)}_ ", passage)
        opts: list[dict] = []
        for j in range(opt_start, f_end):
            for k, v in split_options(lines[j], strict=True):
                opts.append({"key": k, "text": v})
        blank_nos = sorted({int(x) for x in re.findall(r"_(\d{1,3})_", passage)})
        if opts and blank_nos:
            sections.append({
                "type": "cloze", "title": "Part I Section A Format II 七选五（句意还原）",
                "options": opts, "passage": passage,
                "questions": [{"no": b, "answer": answers.get(b)} for b in blank_nos],
            })

    # --- Section B 选词填空 Banked Cloze (26-35) ---
    if idx_secb:
        b_start = idx_secb[0]
        b_end = idx_part2[0] if idx_part2 else (idx_cloze[0] if idx_cloze else n)
        opt_start = next((j for j in range(b_start, b_end)
                          if re.match(r"^[A-O][.、)）]", lines[j])), b_end)
        ps = b_start + 1
        for j in range(b_start + 1, opt_start):
            if re.search(r"Answer Sheet|blacken|once\.", lines[j], re.I):
                ps = j + 1
                break
        passage = " ".join(lines[ps:opt_start])
        passage = strip_directions(passage, [r"more than once"])
        blanks = [x for x in range(26, 36) if x in answers]
        passage = mark_blanks(passage, blanks)
        if wordbank_lines is not None:
            opts = [{"key": k, "text": v} for k, v in
                    sorted(parse_wordbank_options(" ".join(wordbank_lines)).items())]
        else:
            opts = []
            for j in range(opt_start, b_end):
                for k, v in split_options(lines[j], strict=False):
                    opts.append({"key": k, "text": v})
        # 回忆版缺词库时，用答案解析里的单词重建选项池（保留原字母）
        if not opts and answer_words:
            for bb in blanks:
                if answers.get(bb) and answer_words.get(bb):
                    opts.append({"key": answers[bb], "text": answer_words[bb]})
        blank_nos = sorted({int(x) for x in re.findall(r"_(\d{1,3})_", passage)})
        if opts and blank_nos:
            sections.append({
                "type": "cloze",
                "title": "Part I Section B 选词填空（Banked Cloze）",
                "options": opts, "passage": passage,
                "questions": [{"no": b, "answer": answers.get(b)} for b in blank_nos],
            })

    # --- Section A 完形填空 (36-55) → 每空一题(内嵌4选项) ---
    if idx_cloze:
        c_start = idx_cloze[0]
        c_end = next((j for j in idx_short if j > c_start), None)
        if c_end is None:
            c_end = next((j for j in idx_nonselect if j > c_start), n)
        opt_start = next((j for j in range(c_start, c_end)
                          if re.match(r"^\d{1,3}\s*[.、．]\s*[A-D](?:[.、)）]|\s)", lines[j])), c_end)
        ps = c_start + 1
        for j in range(c_start + 1, opt_start):
            if re.search(r"Answer Sheet|blacken", lines[j], re.I):
                ps = j + 1
                break
        passage = " ".join(lines[ps:opt_start])
        passage = strip_directions(passage, [r"Answer\s*Sheet"])
        blanks = [x for x in range(36, 56) if x in answers]
        passage = mark_blanks(passage, blanks)
        blank_opts = (cloze_options if cloze_options is not None
                      else parse_blank_options(lines, opt_start, c_end))
        questions = []
        for b in blanks:
            opts = blank_opts.get(b, {})
            if len(opts) < 2:
                continue
            ans = answers.get(b)
            questions.append({
                "no": b,
                "question": f"{sentence_with_blank(passage, b)}（完形填空）",
                "options": opts,
                "answer": ans if ans in opts else None,
            })
        if questions:
            sections.append({
                "type": "reading",
                "title": "Part II Section A 完形填空（每空 4 选 1）",
                "passage": passage,
                "questions": questions,
            })

    return {
        "source": f"{year}_浙江_新迈",
        "year": year, "province": "浙江", "title": title,
        "sections": sections,
    }


def parse_zj_2021_paper(lines: list[str], answers: dict[int, str], year: int, title: str) -> dict:
    """2021 新题型布局: Section A 阅读1-20 / Section B 七选五21-25 / Section C 选词26-35
    / Part II Section A 完形36-55。七选五空位为 '21..The' / '22.The' 写法；
    选词词库在 Section C 末尾 A-O 逐行。"""
    lines = clean_lines(lines)
    # 2021 Passage One 第1题题号在网页丢失（'What is a really beautiful way to grow up?' 前缺 '1.'）
    lines = [re.sub(r"^(What is a really beautiful way to grow up\?)", r"1. \1", l, flags=re.I)
             for l in lines]
    n = len(lines)
    idx_passage = [i for i, l in enumerate(lines) if re.match(r"^Passage\s+\w+", l)]
    idx_secb = [i for i, l in enumerate(lines) if re.match(r"^Section\s*B\b", l)]
    idx_secc = [i for i, l in enumerate(lines) if re.match(r"^Section\s*C\b", l) and "Cloze" in l]
    idx_cloze = [i for i, l in enumerate(lines)
                 if re.search(r"[Ss]e[ce]tion\s*A\b", l) and "Cloze" in l]
    idx_short = [i for i, l in enumerate(lines) if "Short Answer" in l]

    sections: list[dict] = []

    # --- 阅读理解 Passage One-Four (1-20) ---
    for pi, pidx in enumerate(idx_passage):
        p_end = next_marker(lines, pidx + 1)
        qi = None
        passage_lines = []
        for j in range(pidx + 1, p_end):
            if qi is None and re.search(r"Questions?\s*\d{1,3}\s*(?:to|-|—)", lines[j]):
                qi = j + 1
                continue
            if qi is not None:
                if re.match(r"^\d{1,3}\s*[.、．]", lines[j]) or re.match(r"^[Il]\s*\d{1,3}[.、．]", lines[j]):
                    break
                passage_lines.append(lines[j])
        if qi is None:
            continue
        passage = " ".join(passage_lines).strip()
        questions = parse_mc_block(lines, qi, p_end, answers)
        if not questions:
            continue
        expected_first = pi * 5 + 1
        for qi_idx, q in enumerate(questions):
            q["no"] = expected_first + qi_idx
        for q in questions:
            ans = answers.get(q["no"])
            q["answer"] = ans if (ans and ans in q["options"]) else None
        sections.append({
            "type": "reading",
            "title": f"Part I Section A {lines[pidx][:40]}",
            "passage": passage,
            "questions": [q for q in questions if q["answer"]],
        })

    # --- Section B 七选五 (21-25) ---
    if idx_secb:
        f_start = idx_secb[0]
        f_end = idx_secc[0] if idx_secc else (idx_cloze[0] if idx_cloze else n)
        opt_start = next((j for j in range(f_start, f_end)
                          if re.match(r"^[A-G][.、)）]", lines[j])), f_end)
        ps = f_start + 1
        for j in range(f_start + 1, opt_start):
            if re.search(r"Answer Sheet|blacken|the gaps|blanks\.", lines[j], re.I):
                ps = j + 1
                break
        passage = " ".join(lines[ps:opt_start])
        passage = strip_directions(passage, [r"Answer\s*Sheet"])
        # 空位: '21..The' / '22.The' / '21. ______'
        passage = re.sub(r"(?<!\d)(\d{1,3})\.\s*\.?\s*_+", lambda m: f"_{m.group(1)}_", passage)
        passage = re.sub(r"(?<!\d)(\d{1,3})\.\s*\.?\s+(?=[A-Z])",
                         lambda m: f"_{m.group(1)}_ ", passage)
        passage = re.sub(r"(?<!\d)(\d{1,3})\.(?=[A-Z])", lambda m: f"_{m.group(1)}_ ", passage)
        opts = []
        for j in range(opt_start, f_end):
            for k, v in split_options(lines[j], strict=True):
                opts.append({"key": k, "text": v})
        blank_nos = sorted({int(x) for x in re.findall(r"_(\d{1,3})_", passage)})
        # 缺失空位（如 2021 Q24 题号在网页丢失）→ 按顺序补在下一个段首
        for b in range(21, 26):
            if b not in blank_nos and b in answers:
                nxt = b + 1
                marker = f"_{nxt}_"
                if marker in passage:
                    passage = passage.replace(marker, f"_{b}_ {marker}", 1)
                    blank_nos = sorted({int(x) for x in re.findall(r"_(\d{1,3})_", passage)})
        if opts and blank_nos:
            sections.append({
                "type": "cloze", "title": "Part I Section B 七选五（句意还原）",
                "options": opts, "passage": passage,
                "questions": [{"no": b, "answer": answers.get(b)} for b in blank_nos],
            })

    # --- Section C 选词填空 (26-35) ---
    if idx_secc:
        c_start = idx_secc[0]
        c_end = idx_cloze[0] if idx_cloze else n
        opt_start = next((j for j in range(c_start, c_end)
                          if re.match(r"^[A-O][.、)）]", lines[j])), c_end)
        ps = c_start + 1
        for j in range(c_start + 1, opt_start):
            if re.search(r"Answer Sheet|blacken|once\.", lines[j], re.I):
                ps = j + 1
                break
        passage = " ".join(lines[ps:opt_start])
        passage = strip_directions(passage, [r"more than once"])
        blanks = [x for x in range(26, 36) if x in answers]
        passage = mark_blanks(passage, blanks)
        opts = []
        for j in range(opt_start, c_end):
            for k, v in split_options(lines[j], strict=False):
                opts.append({"key": k, "text": v})
        if opts and blanks:
            sections.append({
                "type": "cloze",
                "title": "Part I Section C 选词填空（Banked Cloze）",
                "options": opts, "passage": passage,
                "questions": [{"no": b, "answer": answers.get(b)} for b in blanks],
            })

    # --- Part II Section A 完形填空 (36-55) ---
    if idx_cloze:
        c_start = idx_cloze[0]
        c_end = next((j for j in idx_short if j > c_start), None) or n
        opt_start = next((j for j in range(c_start, c_end)
                          if re.match(r"^\d{1,3}\s*[.、．]?\s*[A-D](?:[.、)）]|\s)", lines[j])), c_end)
        ps = c_start + 1
        for j in range(c_start + 1, opt_start):
            if re.search(r"Answer Sheet|blacken", lines[j], re.I):
                ps = j + 1
                break
        passage = " ".join(lines[ps:opt_start])
        passage = strip_directions(passage, [r"Answer\s*Sheet"])
        blanks = [x for x in range(36, 56) if x in answers]
        passage = mark_blanks(passage, blanks)
        blank_opts = parse_blank_options(lines, opt_start, c_end)
        questions = []
        for b in blanks:
            opts = blank_opts.get(b, {})
            if len(opts) < 2:
                continue
            ans = answers.get(b)
            questions.append({
                "no": b,
                "question": f"{sentence_with_blank(passage, b)}（完形填空）",
                "options": opts,
                "answer": ans if ans in opts else None,
            })
        if questions:
            sections.append({
                "type": "reading",
                "title": "Part II Section A 完形填空（每空 4 选 1）",
                "passage": passage,
                "questions": questions,
            })

    return {
        "source": f"{year}_浙江_新迈",
        "year": year, "province": "浙江", "title": title,
        "sections": sections,
    }


# ---------- 主流程 ----------

def build() -> list[dict]:
    exams = []
    # 2012
    a2012 = parse_answers((FETCH / "src_1.txt").read_text(encoding="utf-8"))
    q2012 = txt_to_lines(FETCH / "xinmai_2012_q.txt")
    exams.append(parse_zj_paper(q2012, a2012, 2012,
                                "2012年浙江省专升本考试《英语》真题（题目+答案解析）"))
    # 2013
    a2013 = parse_answers((FETCH / "src_2.txt").read_text(encoding="utf-8"))
    q2013 = txt_to_lines(FETCH / "xinmai_2013_q2.txt")
    exams.append(parse_zj_paper(q2013, a2013, 2013,
                                "2013年浙江省专升本考试《英语》真题（题目+答案解析）"))
    # 2014（新迈教育真题卷 PDF：xinmai_q_unknown.txt / xinmai_ans_unknown.txt）
    a2014 = parse_answers((FETCH / "xinmai_ans_unknown.txt").read_text(encoding="utf-8"))
    q2014 = txt_to_lines(FETCH / "xinmai_q_unknown.txt")
    exams.append(parse_zj_paper(q2014, a2014, 2014,
                                "2014年浙江省专升本考试《英语》真题（题目+答案解析）"))
    # 2015（浙江专升本官网真题卷 zsb_11079；选词词库缺失用 renrendoc_2015 补齐；
    # 答案 zsb_11080 批量格式；完形 OCR '□.unavoidable' → D）
    a2015 = parse_seq_answers("\n".join(html_to_lines(FETCH / "zsb_11080.html")))
    q2015 = html_to_lines(FETCH / "zsb_11079.html")
    rr15 = " ".join(html_to_lines(FETCH / "renrendoc_2015.html"))
    wb15 = parse_wordbank_options(
        re.search(r"a\)\s*but.*?o\)\s*\d*[、.．]?\s*yourself", rr15, re.I | re.S).group(0))
    exams.append(parse_zj_paper(q2015, a2015, 2015,
                                "2015年浙江省专升本考试《英语》真题（题目+答案解析）",
                                wordbank_lines=[" ".join(f"{k}. {v}" for k, v in wb15.items())]))
    # 2016（浙江专升本官网真题卷 zsb_11081；选词词库+完形选项缺失，
    # 用教育城 educity_2016 补齐；答案 renrendoc_2016 逐题解析）
    a2016 = parse_ansblob(" ".join(html_to_lines(FETCH / "renrendoc_2016_ans.html")))
    q2016 = html_to_lines(FETCH / "zsb_11081.html")
    edu16 = html_to_lines(FETCH / "educity_2016.html")
    wb16 = parse_wordbank_options(edu16[220])
    cloze16 = parse_educity_cloze_options(edu16, 249, 349)
    exams.append(parse_zj_paper(q2016, a2016, 2016,
                                "2016年浙江省专升本考试《英语》真题（题目+答案解析）",
                                wordbank_lines=[" ".join(f"{k}. {v}" for k, v in wb16.items())],
                                cloze_options=cloze16))
    # 2019（浙江专升本官网真题卷 zsb_11084 + 希赛《近三年英语真题合集》逐题答案核对；
    # 官网缺 Passage One 题号行/词库选项、Passage Three 题号同行，逐项修正；
    # Q16 选项为数字 'A.1 B.2 C.3 D.6'（需 split_options 支持单字符值）；
    # 词库选项用爱真题 aipta_8617 补）
    a2019 = {}
    seq19 = "DDACABADBACBBDCCADCBEFAGCEBICKLGMNJCBDADBCBADCDACADBACB"
    for _i, _ch in enumerate(seq19):
        a2019[_i + 1] = _ch
    q2019 = []
    for _l in clean_lines(html_to_lines(FETCH / "zsb_11084.html")):
        if _l.strip() == "Passage One":
            q2019.append(_l)
            q2019.append("Questions 1 to 5 are based on the following passage.")
            continue
        _m = re.match(
            r"^(Passage Three)\s+(Questions\s+\d+\s+to\s+\d+\s+are based on the following passage[.:]?)$",
            _l.strip())
        if _m:
            q2019.append(_m.group(1))
            q2019.append(_m.group(2))
            continue
        q2019.append(_l)
    aipta19 = clean_lines(html_to_lines(FETCH / "aipta_8617.html"))
    _si = next(_i for _i, _l in enumerate(aipta19)
               if re.match(r"^Section\s*B\b", _l) and "Banked" in _l)
    _oi = next(_j for _j in range(_si, len(aipta19)) if re.match(r"^A[.、)）]", aipta19[_j]))
    _blk = []
    for _j in range(_oi, len(aipta19)):
        if re.match(r"^Part\s*(?:Ⅱ|II)", aipta19[_j]):
            break
        _blk.append(aipta19[_j])
    wb19 = parse_wordbank_options(" ".join(_blk))
    _e19 = parse_zj_paper(q2019, a2019, 2019,
                          "2019年浙江省专升本考试《英语》真题（题目+答案解析）",
                          wordbank_lines=[" ".join(f"{k}. {v}" for k, v in wb19.items())])
    _e19["source"] = "2019_浙江_官网+希赛答案"
    exams.append(_e19)

    # 2020（233 网校题目稿 + 教育在线答案解析；233 标题误标 2022，实为 2020 卷）
    a2020, w2020 = parse_eol_answers("\n".join(html_to_lines(FETCH / "eol_2020_ans.html")))
    q2020 = html_to_lines(TMP / "zj2022.html")
    exams.append(parse_zj_paper(q2020, a2020, 2020,
                                "2020年6月浙江省专升本考试《英语》真题（题目+答案解析）",
                                answer_words=w2020))
    # 2021（浙江专升本官网真题卷+答案；新题型布局；Q33 答案源码缺字母按解析补 D；
    # 完形 Q49 选项源码缺失，跳过该空）
    a2021 = parse_anspage_answers(html_to_lines(FETCH / "zsb_11087.html"), fill={33: "D"})
    q2021 = html_to_lines(FETCH / "zsb_11086.html")
    exams.append(parse_zj_2021_paper(q2021, a2021, 2021,
                                     "2021年浙江省专升本考试《英语》真题（题目+答案解析）"))
    # 2022（浙江专升本官网真题卷+答案；答案页 '30.1'=I '31.0'=O 由解析确认）
    a2022 = parse_anspage_answers(html_to_lines(FETCH / "zsb_11089.html"))
    q2022 = html_to_lines(FETCH / "zsb_11088.html")
    exams.append(parse_zj_paper(q2022, a2022, 2022,
                                "2022年浙江省专升本考试《英语》真题（题目+答案解析）"))
    # 2023（浙江专升本官网真题卷 zsb_11090 + 易学仕 exueshi 答案）
    a2023 = {}
    for l in html_to_lines(FETCH / "exueshi_2023_ans.html"):
        m = re.match(r"^(\d{1,3})\s*[.、．]?\s*\[答案\]\s*([A-Oa-o0-9])", l)
        if m:
            no, let = int(m.group(1)), m.group(2).upper()
            if let == "1":
                let = "I"
            elif let == "0":
                let = "O"
            if 1 <= no <= 60 and let in "ABCDEFGHIJKLMNO":
                a2023[no] = let
    q2023 = html_to_lines(FETCH / "zsb_11090.html")
    exams.append(parse_zj_paper(q2023, a2023, 2023,
                                "2023年浙江省专升本考试《英语》真题（题目+答案解析）"))
    # 交叉校验: 2012 题目数应与上学吧版本一致（55 道客观题）
    q_sxb = html_to_lines(FETCH / "shangxueba_2012.html")
    sxb_nos = {int(m.group(1)) for l in clean_lines(q_sxb)
               for m in [re.match(r"^(\d{1,3})\s*[.、．]\s*[A-D][.、)）]", l)] if m}
    zj_nos = {q["no"] for s in exams[0]["sections"] for q in s["questions"]}
    print(f"[校验] 上学吧 2012 客观题号: {len(sxb_nos)} 个; 解析入库题号: {len(zj_nos)} 个"
          f"; 差集: {sorted(sxb_nos - zj_nos)}")
    return exams


def main():
    exams = build()
    for e in exams:
        q_total = sum(len(s["questions"]) for s in e["sections"])
        answered = sum(1 for s in e["sections"] for q in s["questions"] if q.get("answer"))
        missing = [q["no"] for s in e["sections"] for q in s["questions"] if not q.get("answer")]
        print(f"{e['source']}: {len(e['sections'])} 节 {q_total} 题 | 带答案 {answered}"
              f" | 缺答案: {missing[:20]}")
        for s in e["sections"]:
            print(f"   - [{s['type']}] {s['title'][:45]} | {len(s['questions'])} 题"
                  f" | 题号: {[q['no'] for q in s['questions']][:12]}")
    bank = json.loads(OUT.read_text(encoding="utf-8"))
    bank = [e for e in bank if not e["source"].endswith("_新迈")]
    bank.extend(exams)
    bank.sort(key=lambda e: (e["province"], e["year"]))
    OUT.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    total_q = sum(sum(len(s["questions"]) for s in e["sections"]) for e in bank)
    print(f"-> {OUT.name}: {len(bank)} 套真题, {total_q} 题")


if __name__ == "__main__":
    main()
