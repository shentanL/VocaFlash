# -*- coding: utf-8 -*-
"""文档内容提取：docx（zipfile 解析 XML，零依赖）/ pdf（PyMuPDF）/ txt。
供「练习 → 自建题库 → 文档导入」识别作业/试卷题目使用。
"""
import html
import io
import re
import zipfile


def _unescape(s: str) -> str:
    return html.unescape(s or "")


def docx_text(data: bytes) -> str:
    """提取 .docx 纯文本：按段落拆行，表格内文字也按行串出。"""
    z = zipfile.ZipFile(io.BytesIO(data))
    xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
    paras = re.findall(r"<w:p\b[^>]*>.*?</w:p>", xml, re.S)
    lines = []
    for pa in paras:
        parts = []
        for m in re.finditer(
            r"<w:t(?:\s[^>]*)?>(.*?)</w:t>|<w:tab\s*/>|<w:br\s*/>", pa, re.S
        ):
            if m.group(1) is not None:
                parts.append(m.group(1))
            elif m.group(0).startswith("<w:tab"):
                parts.append("  ")
            else:
                parts.append("\n")
        line = "".join(parts)
        line = re.sub(r"[ \t]{2,}", " ", line).strip()
        if not line:
            continue
        # 首行缩进识别：w:ind firstLine>0 的段落在行首加两个全角空格（标记段落边界）
        ind = re.search(r'<w:ind\b[^>]*w:firstLine="(\d+)"', pa)
        if ind and int(ind.group(1)) > 0 and not line.startswith("\u3000"):
            line = "\u3000\u3000" + line
        lines.append(line)
    return _unescape("\n".join(lines))


def pdf_text(data: bytes) -> str:
    """提取 .pdf 纯文本（PyMuPDF）。"""
    import fitz  # PyMuPDF

    doc = fitz.open(stream=data, filetype="pdf")
    try:
        return _unescape("\n".join(page.get_text() for page in doc))
    finally:
        doc.close()


def extract_text(filename: str, data: bytes) -> str:
    """按扩展名提取文档文本，返回空串表示不支持/无内容。"""
    ext = (filename or "").rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    if ext == "docx":
        return docx_text(data)
    if ext == "pdf":
        return pdf_text(data)
    if ext in ("txt", "md"):
        return data.decode("utf-8", errors="ignore")
    return ""
