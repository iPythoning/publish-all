#!/usr/bin/env python3
"""
Generate multi-platform content from a single Markdown blog post.
Outputs: WeChat Word (.docx), Zhihu Markdown, Xiaohongshu text.

Usage: python gen-formats.py <input.md> <output_dir> [--slug SLUG]
"""

import argparse
import io
import os
import re
import sys
import textwrap

import requests
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH


# ──────────────────────────────────────────────
# Markdown parsing helpers
# ──────────────────────────────────────────────

def extract_title(md: str) -> str:
    m = re.search(r'^# (.+)$', md, re.MULTILINE)
    return m.group(1).strip() if m else ''

def extract_description(md: str) -> str:
    """First blockquote or first plain paragraph after title."""
    lines = md.split('\n')
    found_title = False
    for line in lines:
        if line.startswith('# ') and not found_title:
            found_title = True
            continue
        if found_title and line.strip() and not line.startswith('#') and not line.startswith('---'):
            return re.sub(r'[>*_`\[\]]', '', line).strip()[:160]
    return ''

def extract_body(md: str) -> str:
    """Everything after the first # heading line."""
    lines = md.split('\n')
    start = 0
    for i, line in enumerate(lines):
        if line.startswith('# '):
            start = i + 1
            break
    return '\n'.join(lines[start:]).strip()

def generate_slug(title: str) -> str:
    slug = title.lower()
    slug = re.sub(r'[^\x00-\x7f]', ' ', slug)  # remove non-ascii
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'\s+', '-', slug.strip())
    slug = re.sub(r'-+', '-', slug).strip('-')
    return slug or f"post-{os.getpid()}"


# ──────────────────────────────────────────────
# WeChat Word (.docx) generator
# ──────────────────────────────────────────────

def fetch_qr(url: str) -> io.BytesIO | None:
    qr_url = f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data={url}"
    try:
        resp = requests.get(qr_url, timeout=10)
        if resp.status_code == 200:
            return io.BytesIO(resp.content)
    except:
        pass
    return None

class WechatDocBuilder:
    def __init__(self):
        self.doc = Document()
        style = self.doc.styles['Normal']
        style.font.name = '微软雅黑'
        style.font.size = Pt(15)
        style.font.color.rgb = RGBColor(0x3f, 0x3f, 0x3f)
        style.paragraph_format.space_after = Pt(10)
        style.paragraph_format.line_spacing = 1.75

    def add_heading(self, text, level=1):
        h = self.doc.add_heading(text, level=level)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)
        return h

    def add_quote(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1)
        run = p.add_run(text)
        run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        run.font.size = Pt(14)
        run.italic = True

    def add_qr(self, url, caption=""):
        img = fetch_qr(url)
        if img:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(img, width=Cm(4.5))
            if caption:
                cap = self.doc.add_paragraph(caption)
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in cap.runs:
                    r.font.size = Pt(12)
                    r.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

    def add_separator(self):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("— — —")
        run.font.color.rgb = RGBColor(0xcc, 0xcc, 0xcc)

    def build_from_markdown(self, md: str):
        title = extract_title(md)
        body = extract_body(md)

        # Title
        h = self.doc.add_heading(title, level=0)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in h.runs:
            run.font.size = Pt(22)
            run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

        # Process body line by line
        lines = body.split('\n')
        i = 0
        in_code_block = False
        code_buf = []

        while i < len(lines):
            line = lines[i]

            # Code blocks
            if line.strip().startswith('```'):
                if in_code_block:
                    # End code block
                    code_text = '\n'.join(code_buf)
                    p = self.doc.add_paragraph()
                    run = p.add_run(code_text)
                    run.font.name = 'Consolas'
                    run.font.size = Pt(12)
                    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                    code_buf = []
                    in_code_block = False
                else:
                    in_code_block = True
                i += 1
                continue

            if in_code_block:
                code_buf.append(line)
                i += 1
                continue

            # Separators
            if line.strip() == '---':
                self.add_separator()
                i += 1
                continue

            # Headings
            heading_match = re.match(r'^(#{1,4})\s+(.+)$', line)
            if heading_match:
                level = len(heading_match.group(1))
                self.add_heading(heading_match.group(2), level=min(level, 4))
                i += 1
                continue

            # QR code images
            img_match = re.match(r'^!\[(.+?)\]\((https://api\.qrserver\.com.+?)\)$', line)
            if img_match:
                caption = img_match.group(1)
                # Extract original URL from QR API URL
                qr_api_url = img_match.group(2)
                data_match = re.search(r'data=(.+?)(?:&|$)', qr_api_url)
                if data_match:
                    from urllib.parse import unquote
                    original_url = unquote(data_match.group(1))
                    self.add_qr(original_url, caption)
                i += 1
                continue

            # Regular images (skip non-QR images)
            if re.match(r'^!\[.*\]\(.*\)$', line):
                i += 1
                continue

            # Blockquotes
            if line.startswith('>'):
                quote_text = re.sub(r'^>\s*', '', line)
                quote_text = re.sub(r'[*_]', '', quote_text)
                if quote_text.strip():
                    self.add_quote(quote_text)
                i += 1
                continue

            # List items
            if re.match(r'^[-*]\s+', line):
                text = re.sub(r'^[-*]\s+', '• ', line)
                text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
                self.doc.add_paragraph(text)
                i += 1
                continue

            # Numbered list
            num_match = re.match(r'^(\d+)\.\s+(.+)$', line)
            if num_match:
                text = f"❶❷❸❹❺❻❼❽❾❿"
                idx = int(num_match.group(1)) - 1
                prefix = text[idx] if idx < len(text) else f"{num_match.group(1)}."
                content = re.sub(r'\*\*(.+?)\*\*', r'\1', num_match.group(2))
                p = self.doc.add_paragraph()
                run = p.add_run(f"{prefix} ")
                run.bold = True
                p.add_run(content)
                i += 1
                continue

            # Links
            if re.match(r'^\[.+\]\(.+\)$', line):
                link_match = re.match(r'^\[(.+?)\]\((.+?)\)$', line)
                if link_match:
                    p = self.doc.add_paragraph()
                    run = p.add_run(link_match.group(1))
                    run.font.color.rgb = RGBColor(0x1a, 0x6e, 0xd8)
                    run.underline = True
                i += 1
                continue

            # Regular paragraph
            if line.strip():
                clean = line.strip()
                p = self.doc.add_paragraph()
                # Handle inline bold
                parts = re.split(r'(\*\*.+?\*\*)', clean)
                for part in parts:
                    if part.startswith('**') and part.endswith('**'):
                        run = p.add_run(part[2:-2])
                        run.bold = True
                    else:
                        # Handle inline links
                        link_parts = re.split(r'(\[.+?\]\(.+?\))', part)
                        for lp in link_parts:
                            lm = re.match(r'\[(.+?)\]\((.+?)\)', lp)
                            if lm:
                                run = p.add_run(lm.group(1))
                                run.font.color.rgb = RGBColor(0x1a, 0x6e, 0xd8)
                            else:
                                # Handle inline italic
                                italic_parts = re.split(r'(\*.+?\*)', lp)
                                for ip in italic_parts:
                                    if ip.startswith('*') and ip.endswith('*') and not ip.startswith('**'):
                                        run = p.add_run(ip[1:-1])
                                        run.italic = True
                                    else:
                                        p.add_run(ip)

            i += 1

        # Footer
        self.add_separator()
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run('PulseAgent —— AI 驱动的一站式出海解决方案')
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

    def save(self, path: str):
        self.doc.save(path)


# ──────────────────────────────────────────────
# Zhihu Markdown generator
# ──────────────────────────────────────────────

def generate_zhihu(md: str) -> str:
    """Convert blog markdown to Zhihu-friendly markdown."""
    lines = md.split('\n')
    out = []
    skip_next_link = False

    for line in lines:
        # Remove QR code images → replace with nothing (link follows)
        if re.match(r'^!\[.*二维码.*\]\(https://api\.qrserver\.com.*\)$', line):
            continue

        # Remove standalone image links for QR
        if re.match(r'^!\[.*\]\(https://api\.qrserver\.com.*\)$', line):
            continue

        # Convert tool links to plain text with URL
        link_match = re.match(r'^\[(.+?)\]\((.+?)\)$', line)
        if link_match:
            text, url = link_match.group(1), link_match.group(2)
            if 'github.com' in url or 'pulseagent.io' in url:
                out.append(f'**{text}**：{url}')
                continue

        # Remove "扫码直达：" lines
        if '扫码直达' in line or '扫码使用' in line or '扫码打开' in line:
            continue

        # Keep everything else
        out.append(line)

    # Add Zhihu-specific footer
    out.append('')
    out.append('---')
    out.append('')
    out.append('> 本文首发于 [PulseAgent 博客](https://pulseagent.io/blog)，转载请注明出处。')

    return '\n'.join(out)


# ──────────────────────────────────────────────
# Xiaohongshu text generator
# ──────────────────────────────────────────────

def generate_xiaohongshu(md: str) -> str:
    """Convert blog to Xiaohongshu-friendly short text with emojis."""
    title = extract_title(md)

    note = f"""🔥 外贸人必存！3个免费AI工具，每个都能救命

做外贸最怕什么？
收到阿语询盘看不懂 😭
写开发信写到怀疑人生 😫
订阅海外SaaS多交一堆税 💸

PulseAgent 假期做了3个免费小工具，专治这些痛 👇

📌 工具1：多语言询盘回复
粘贴任何语言的询盘 → 3秒出专业回复
支持阿语/西语/法语等20+语言
每天免费5次！

📌 工具2：外贸话术生成器
8大场景一键出稿（开发信/催单/报价跟进…）
比ChatGPT更懂外贸，8种语言直接发
每天免费10次！

📌 工具3：美国免税州地址生成器
5个0%销售税州地址一键生成
订阅Notion/Figma/ChatGPT Plus 省税必备
完全免费无限用！

🔗 工具地址：pulseagent.io/tools
（评论区有直达链接~）

💡 PulseAgent 还要搞大事——免费开源AI建站产品即将上线，关注不迷路！

#外贸 #外贸人 #AI工具 #免费工具 #外贸新人 #询盘回复 #开发信 #B2B #跨境电商 #出海 #AI #数字化 #外贸工具 #效率工具"""

    return note


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='Generate multi-platform content from Markdown')
    parser.add_argument('input', help='Input markdown file')
    parser.add_argument('output_dir', help='Output directory')
    parser.add_argument('--slug', help='Custom slug (auto-generated if omitted)')
    args = parser.parse_args()

    with open(args.input, 'r', encoding='utf-8') as f:
        md = f.read()

    title = extract_title(md)
    slug = args.slug or generate_slug(title)
    os.makedirs(args.output_dir, exist_ok=True)

    print(f"📝 Title: {title}")
    print(f"🔗 Slug: {slug}")
    print(f"📂 Output: {args.output_dir}")
    print()

    # 1. WeChat Word
    print("📱 Generating WeChat Word doc...")
    builder = WechatDocBuilder()
    builder.build_from_markdown(md)
    docx_path = os.path.join(args.output_dir, f'微信订阅号-{slug}.docx')
    builder.save(docx_path)
    print(f"   ✅ {docx_path}")

    # 2. Zhihu Markdown
    print("📖 Generating Zhihu Markdown...")
    zhihu = generate_zhihu(md)
    zhihu_path = os.path.join(args.output_dir, f'知乎-{slug}.md')
    with open(zhihu_path, 'w', encoding='utf-8') as f:
        f.write(zhihu)
    print(f"   ✅ {zhihu_path}")

    # 3. Xiaohongshu
    print("📕 Generating Xiaohongshu text...")
    xhs = generate_xiaohongshu(md)
    xhs_path = os.path.join(args.output_dir, f'小红书-{slug}.txt')
    with open(xhs_path, 'w', encoding='utf-8') as f:
        f.write(xhs)
    print(f"   ✅ {xhs_path}")

    # 4. Original markdown copy
    md_path = os.path.join(args.output_dir, f'原文-{slug}.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"   ✅ {md_path}")

    print()
    print("🎉 All formats generated!")
    return slug

if __name__ == '__main__':
    slug = main()
    print(f"\nSLUG={slug}")
