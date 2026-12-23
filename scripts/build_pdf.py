#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Build the consolidated PDF edition from the repository Markdown.

Requires Google Chrome or Chromium plus ``pip install markdown-it-py pygments
pypdf``. Mermaid is loaded from a pinned CDN URL unless ``--mermaid`` names a
local copy of ``mermaid.min.js``.
"""

from __future__ import annotations

import argparse
import html
import os
import posixpath
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "security-hub-framework-design-for-5g-core-networks.pdf"
REPOSITORY = "https://github.com/rajibdash/Security-Hub-framework-design-for-5G-CN"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js"
TITLE = "Security Hub Framework Design for 5G Core Networks"
SOURCES = (
    ("README.md", "Repository overview and standards map"),
    ("docs/README.md", "Complete 5G Core Security Hub design"),
    ("docs/design/design-notes.md", "Implementation design notes"),
    ("docs/reference-synthesis.md", "Security reference synthesis"),
    ("docs/design/6g-access-stratum-security.md", "6G access-stratum security"),
    ("docs/design/6g-core-ai-infusion.md", "AI infusion in the 6G Core"),
    (
        "docs/design/agentic-ai-identity-framework.md",
        "Agentic AI identity and access management",
    ),
    (
        "docs/design/ota-bit-flip-simulation-design.md",
        "OTA bit-flip simulation software design",
    ),
    ("docs/guides/ai-agents.md", "AI agents and ML baseline"),
)

STYLE = """
@page { size: A4; margin: 18mm 16mm 18mm;
  @top-left { content: "Security Hub Framework"; font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; }
  @bottom-left { content: "Rajib Dash | EDITION_DATE"; font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; } }
@page cover { @top-left { content: none; } @bottom-left { content: none; } @bottom-right { content: none; } }
@page wide { size: A4 landscape; }
* { box-sizing: border-box; }
body { font: 10pt/1.5 Helvetica, Arial, sans-serif; color: #1c2733; margin: 0; }
.cover { page: cover; padding-top: 55mm; }
.cover h1 { font-size: 32pt; line-height: 1.15; border: 0; margin: 0 0 8mm; }
.cover .sub { font-size: 13pt; color: #44566a; margin-bottom: 40mm; }
.cover dt { font-size: 8pt; color: #5b6b7c; margin-top: 5mm; }
.cover dd { margin: 0; font-size: 11pt; }
.front, article { break-before: page; }
h1, h2, h3, h4, h5 { color: #12395f; line-height: 1.25; break-after: avoid; }
h1 { font-size: 21pt; border-bottom: 2px solid #12395f; padding-bottom: 3mm; margin-top: 0; }
h2 { font-size: 15pt; margin-top: 8mm; } h3 { font-size: 12pt; } h4, h5 { font-size: 10.5pt; }
p, li { orphans: 3; widows: 3; } a { color: #14599c; text-decoration: none; overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 4mm 0; }
th, td { border: 1px solid #c3ccd6; padding: 1.5mm 2mm; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th { background: #e8eef5; } thead { display: table-header-group; } tr { break-inside: avoid; }
code { font: 8.5pt Menlo, Consolas, monospace; background: #f1f4f7; overflow-wrap: anywhere; }
pre { background: #f6f8fa; border: 1px solid #d6dde5; padding: 3mm; font: 7.6pt/1.4 Menlo, Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { font: inherit; background: none; } pre.diagram-text { font-size: 6.6pt; white-space: pre; break-inside: avoid; }
blockquote { margin: 3mm 0; padding: 1mm 4mm; border-left: 3px solid #9db4cc; color: #44566a; }
figure { margin: 5mm 0; text-align: center; break-inside: avoid; }
figure svg { max-width: 100% !important; height: auto; max-height: 225mm; }
figure.wide { page: wide; break-before: page; break-after: page; margin: 0; }
figure.wide svg { width: 100%; max-height: 150mm; } figure h2, figure h3, figure h4 { text-align: left; margin-top: 0; }
.toc ol { list-style: none; padding-left: 0; } .toc ol ol { padding-left: 6mm; font-size: 9pt; }
.toc > ol > li { margin-top: 3mm; font-weight: bold; break-inside: avoid; } .toc ol ol li { font-weight: normal; }
"""

RENDER = """
(async () => {
  mermaid.initialize({startOnLoad: false, theme: 'default', flowchart: {useMaxWidth: true}});
  let index = 0;
  for (const figure of document.querySelectorAll('figure')) {
    try {
      const result = await mermaid.render('diagram' + index++, figure.textContent);
      figure.innerHTML = result.svg;
      const box = figure.querySelector('svg').viewBox.baseVal;
      if (box.width > 1300 && box.width > 1.5 * box.height) {
        figure.classList.add('wide');
        const heading = figure.previousElementSibling;
        if (heading && /^H[2-6]$/.test(heading.tagName)) figure.prepend(heading);
      }
    } catch (error) { document.body.dataset.failed = String(error); figure.textContent = 'DIAGRAM ERROR ' + error; }
  }
  document.body.dataset.rendered = index;
})();
"""


def slugify(text: str) -> str:
    """Match GitHub heading anchors closely enough for the repository links."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def document_id(source: str) -> str:
    return "doc-" + re.sub(r"[^a-z0-9]+", "-", source.lower()).strip("-")


def resolve_link(source: str, target: str, known: set[str]) -> str:
    if re.match(r"[a-z]+:", target):
        return target
    path, _, fragment = target.partition("#")
    resolved = (
        posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        if path
        else source
    )
    if unquote(resolved) in known:
        return f"#{document_id(resolved)}" + (f"--{fragment}" if fragment else "")
    kind = "tree" if path.endswith("/") else "blob"
    return f"{REPOSITORY}/{kind}/main/{resolved}"


def render_code(content: str, language: str) -> str:
    if language == "mermaid":
        return f"<figure>{html.escape(content)}</figure>"
    if language in ("", "text"):
        widest = max(map(len, content.splitlines()), default=0)
        css = ' class="diagram-text"' if widest > 90 else ""
        return f"<pre{css}><code>{html.escape(content)}</code></pre>"
    try:
        return highlight(content, get_lexer_by_name(language), HtmlFormatter())
    except ClassNotFound:
        return f"<pre><code>{html.escape(content)}</code></pre>"


def render_document(source: str, known: set[str]) -> tuple[str, list[tuple[str, str]]]:
    markdown = MarkdownIt("commonmark", {"html": True}).enable("table")
    markdown.add_render_rule(
        "fence",
        lambda _self, tokens, index, _options, _env: render_code(
            tokens[index].content, tokens[index].info.strip()
        ),
    )
    text = (ROOT / source).read_text(encoding="utf-8")
    # Badges are live web images; they carry no information in print.
    text = re.sub(r'^  <a href=.*<img .*\n', "", text, flags=re.MULTILINE)
    tokens = markdown.parse(text)
    prefix, seen, sections = document_id(source), {}, []
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            inline = tokens[index + 1]
            title = "".join(
                child.content
                for child in inline.children or []
                if child.type in ("text", "code_inline")
            )
            slug = slugify(title)
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            anchor = f"{prefix}--{slug}" + (f"-{count}" if count else "")
            token.attrSet("id", anchor)
            if token.tag == "h2":
                sections.append((anchor, title))
        for child in token.children or []:
            if child.type == "link_open":
                child.attrSet(
                    "href", resolve_link(source, str(child.attrGet("href")), known)
                )
    body = markdown.renderer.render(tokens, markdown.options, {})
    return f'<article id="{prefix}">{body}</article>', sections


def build_html(edition: str, mermaid: str) -> tuple[str, int]:
    known = {source for source, _ in SOURCES}
    articles, contents = [], []
    for source, label in SOURCES:
        article, sections = render_document(source, known)
        articles.append(article)
        items = "".join(
            f'<li><a href="#{anchor}">{html.escape(title)}</a></li>'
            for anchor, title in sections
        )
        contents.append(
            f'<li><a href="#{document_id(source)}">{html.escape(label)}</a>'
            f"<ol>{items}</ol></li>"
        )
    included = "".join(
        f"<tr><td>{html.escape(label)}</td><td><code>{source}</code></td></tr>"
        for source, label in SOURCES
    )
    body = "".join(articles)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title>
<style>{STYLE.replace("EDITION_DATE", edition)}{HtmlFormatter().get_style_defs(".highlight")}</style></head><body>
<section class="cover"><h1>{TITLE}</h1>
<div class="sub">Architecture, mission-critical security, AI-enabled operations, 6G research directions, and implementation guidance</div>
<dl><dt>Author</dt><dd>Rajib Dash</dd><dt>Edition</dt><dd>{edition}, draft technical design</dd>
<dt>Repository</dt><dd><a href="{REPOSITORY}">{REPOSITORY.removeprefix("https://")}</a></dd></dl></section>
<section class="front"><h2>About this edition</h2>
<p>This document consolidates the repository's Markdown documentation, including its diagrams, tables, and code examples. It is a research design and an isolated software prototype, not a production 5G security product or evidence of standards compliance.</p>
<p>Third-party reference PDFs are linked rather than reproduced. Check standards and external publications against the applicable edition before implementation.</p>
<table><thead><tr><th>Part</th><th>Source file</th></tr></thead><tbody>{included}</tbody></table></section>
<section class="front toc"><h2>Contents</h2><ol>{"".join(contents)}</ol></section>
{body}<script src="{html.escape(mermaid)}"></script><script>{RENDER}</script></body></html>"""
    return page, body.count("<figure>")


def find_browser() -> str:
    candidates = (
        os.environ.get("CHROME"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        *(shutil.which(name) for name in ("google-chrome", "chromium", "chrome")),
    )
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    raise SystemExit("Chrome or Chromium not found; set the CHROME variable")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the consolidated PDF edition.")
    parser.add_argument("--mermaid", type=Path, help="local mermaid.min.js")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    mermaid = args.mermaid.resolve().as_uri() if args.mermaid else MERMAID
    today = date.today()
    page, diagrams = build_html(f"{today.day} {today:%B %Y}", mermaid)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        source, raw = Path(directory) / "book.html", Path(directory) / "book.pdf"
        source.write_text(page, encoding="utf-8")
        browser = [
            find_browser(),
            "--headless=new",
            "--disable-gpu",
            "--allow-file-access-from-files",
            f"--user-data-dir={directory}/profile",
            "--virtual-time-budget=60000",
        ]
        subprocess.run(
            [
                *browser,
                "--no-pdf-header-footer",
                "--generate-pdf-document-outline",
                f"--print-to-pdf={raw}",
                source.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        reader = PdfReader(raw)
        text = "".join(page.extract_text() for page in reader.pages)
        if "DIAGRAM ERROR" in text or "flowchart LR" in text:
            raise SystemExit("at least one Mermaid diagram did not render")
        writer = PdfWriter(clone_from=reader)
        writer.add_metadata(
            {
                "/Title": TITLE,
                "/Author": "Rajib Dash",
                "/Subject": "Consolidated documentation for the 5G Core Security Hub",
            }
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        writer.write(args.output)
    print(f"Created {args.output}: {len(reader.pages)} pages, {diagrams} diagrams")


if __name__ == "__main__":
    main()
