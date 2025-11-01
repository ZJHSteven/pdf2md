# pip install pymupdf
import fitz
import re
from collections import Counter

BOLD_KEYS = ("bold","semibold","black","heavy","demi","bd")

def is_bold(span):
    font = (span.get("font") or "").lower()
    flags = int(span.get("flags", 0))
    # PyMuPDF 的 flags 通常 2 表示 Bold（不是绝对，但实测常见）
    return (flags & 2) != 0 or any(k in font for k in BOLD_KEYS)

def page_heading_levels(spans):
    # 用当前页的字号分布估计标题阈值（也可改成全书统计再全局一致）
    sizes = [round(s["size"],1) for s in spans if s["text"].strip()]
    if not sizes: return {}
    cnt = Counter(sizes).most_common()
    body_size = cnt[0][0]           # 出现最多的字号当“正文字号”
    # 经验阈值：比正文字号大 2pt 以上 = H2；大 4pt 以上 = H1
    return {"body": body_size, "h2": body_size+2, "h1": body_size+4}

def span_to_md(span, levels):
    txt = span["text"]
    if not txt.strip():
        return txt
    size = span["size"]
    # 标题启发（按行使用更稳，这里演示按 span）
    if size >= levels["h1"]:
        return f"# {txt.strip()}\n\n"
    if size >= levels["h2"]:
        return f"## {txt.strip()}\n\n"
    # 粗体：保留前后空白，但确保 ** 标记内不包含首尾空白（否则大多数 Markdown 解析器不会识别）
    if is_bold(span):
        # 捕获前导/后缀空白以在外部保留
        leading = re.match(r'^\s*', txt).group()
        trailing = re.search(r'\s*$', txt).group()
        inner = txt.strip()
        return f"{leading}**{inner}**{trailing}"
    return txt

def pdf_to_markdown(pdf_path, md_path):
    doc = fitz.open(pdf_path)
    out = []
    for page in doc:
        d = page.get_text("dict")
        spans_flat = []
        for block in d.get("blocks", []):
            if block.get("type") != 0:  # 非文字块
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    spans_flat.append(span)
        levels = page_heading_levels(spans_flat) if spans_flat else {}
        if not levels: 
            levels = {"body": 12, "h2": 14, "h1": 16}  # 兜底
        # 逐行输出，尽量保留换行
        for block in d.get("blocks", []):
            if block.get("type") != 0: 
                continue
            for line in block.get("lines", []):
                line_md = "".join(span_to_md(s, levels) for s in line.get("spans", []))
                out.append(line_md.rstrip())
            out.append("")  # 段落空行
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))

# 用法：
# pdf_to_markdown("book.pdf", "book.md")
if __name__ == "__main__":
    pdf_to_markdown("Medical Terminology 2 教材.pdf", "output.md")