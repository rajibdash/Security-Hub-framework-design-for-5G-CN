#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Build the consolidated PDF edition from the repository Markdown.

Requires Google Chrome or Chromium plus ``pip install markdown-it-py pygments
pypdf``. Mermaid is loaded from a pinned CDN URL unless ``--mermaid`` names a
local copy of ``mermaid.min.js``. The document is printed repeatedly until the
page numbers in its contents list match the finished pages.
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
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token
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


@dataclass(frozen=True)
class Part:
    label: str
    title: str
    source: str
    summary: str
    sections: tuple[str, ...] = ()  # Level-two headings to print; empty means all

    @property
    def number(self) -> str:
        return self.label.split()[-1]

    @property
    def anchor(self) -> str:
        return f"part-{self.number.lower()}"


PARTS = (
    Part(
        "Part 1",
        "Overview and Background",
        "README.md",
        "Explains why a Security Hub is needed: operational resilience, AI-related "
        "cryptographic risk, and the move to post-quantum cryptography. It then lists "
        "the telecom security standards that the design builds on.",
        ("Overview", "Background", "Mission-Critical Standards"),
    ),
    Part(
        "Part 2",
        "Security Hub Design for 5G Core Networks",
        "docs/README.md",
        "The main design. It covers recommended technologies, layered controls, the 5G "
        "SA, EPC, and EN-DC network flows, zero-trust access, cyberphysical security, "
        "and a review of 5G control-plane and user-plane vulnerabilities.",
    ),
    Part(
        "Part 3",
        "Implementation Design Notes",
        "docs/design/design-notes.md",
        "Turns the design into components. It describes where the Hub sits, how it "
        "integrates with each network function, how data is handled, and how an "
        "untrusted device is held in a quarantine slice.",
    ),
    Part(
        "Part 4",
        "Agentic AI Identity and Access Management",
        "docs/design/agentic-ai-identity-framework.md",
        "Shows how AI agents receive verifiable identities, narrow and short-lived "
        "permissions, and coordinated revocation, and gives a phased plan for adding "
        "these controls around a 5G core.",
    ),
    Part(
        "Part 5",
        "6G Access-Stratum Security",
        "docs/design/6g-access-stratum-security.md",
        "Looks ahead to 6G radio security: 256-bit algorithms, authenticated "
        "encryption, protection of MAC control elements, signed system information "
        "against false base stations, and key separation.",
    ),
    Part(
        "Part 6",
        "AI Infusion in the 6G Core",
        "docs/design/6g-core-ai-infusion.md",
        "Compares AI placed inside network functions with a separate AI subsystem, and "
        "proposes how both can work together while each network function keeps its "
        "authority over network actions.",
    ),
    Part(
        "Part 7",
        "OTA Bit-Flip Simulation Design",
        "docs/design/ota-bit-flip-simulation-design.md",
        "Specifies a safe, isolated simulation of bit-flipping attacks on encrypted 5G "
        "traffic, with worked examples, outcome metrics, acceptance gates, and the "
        "status of the current implementation.",
    ),
    Part(
        "Part 8",
        "AI Agents and ML Baseline Guide",
        "docs/guides/ai-agents.md",
        "A practical guide to the prototype code: safety boundaries, components, "
        "training the baseline model, and running the demonstrations.",
    ),
    Part(
        "Part 9",
        "Conclusion",
        "docs/conclusion.md",
        "Summarizes what the design establishes, what the prototype shows, the limits "
        "of the work, and the recommended next steps.",
    ),
    Part(
        "Appendix A",
        "Security Reference Synthesis",
        "docs/reference-synthesis.md",
        "Summarizes the source publications, their limits, and what each one means for "
        "the Security Hub design.",
    ),
    Part(
        "Appendix B",
        "Repository Guide and Sources",
        "README.md",
        "Lists the commands for getting started, the files in the repository, and the "
        "reference links.",
        ("Getting Started", "Repository Structure", "Reference Material"),
    ),
)

STYLE = """
@page { size: A4; margin: 20mm 17mm 18mm;
  @top-left { content: "Security Hub Framework Design for 5G Core Networks"; font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; }
  @bottom-left { content: "Rajib Dash | EDITION_DATE"; font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; } }
@page cover { @top-left { content: none; } @bottom-left { content: none; } @bottom-right { content: none; } }
PART_PAGES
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
th, td { border: 1px solid #c3ccd6; padding: 1.2mm 2mm; text-align: left; vertical-align: top; overflow-wrap: anywhere; }
th { background: #e8eef5; } thead { display: table-header-group; } tr { break-inside: avoid; }
code { font: 8.5pt Menlo, Consolas, monospace; background: #f1f4f7; overflow-wrap: anywhere; }
pre { background: #f6f8fa; border: 1px solid #d6dde5; padding: 3mm; font: 7.6pt/1.4 Menlo, Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { font: inherit; background: none; } pre.diagram-text { font-size: 6.6pt; white-space: pre; break-inside: avoid; }
blockquote { margin: 3mm 0; padding: 1mm 4mm; border-left: 3px solid #9db4cc; color: #44566a; }
figure { margin: 5mm 0; text-align: center; break-inside: avoid; }
figure svg { max-width: 100% !important; height: auto; max-height: 205mm; }
figure .messageText { paint-order: stroke; stroke: #fff !important; stroke-width: 5px !important; }
p:has(+ figure) { break-after: avoid; }
figcaption { font-size: 8.5pt; color: #44566a; margin-top: 2mm; }
.opener { border-left: 5px solid #12395f; background: #eef3f8; padding: 6mm 7mm; margin-bottom: 8mm; break-inside: avoid; }
.opener .label { font-size: 10pt; color: #44566a; } .opener h1 { border: 0; margin: 1mm 0 3mm; padding: 0; font-size: 22pt; }
.opener p { margin: 0; } .opener .source { font-size: 8.5pt; color: #44566a; margin-top: 3mm; }
.toc a { display: flex; align-items: baseline; color: #1c2733; break-inside: avoid; }
.toc a i { flex: 1; min-width: 6mm; border-bottom: 1px dotted #8b9aab; margin: 0 2mm; }
.toc a b { font-weight: inherit; min-width: 7mm; text-align: right; }
.toc .part { font-weight: bold; color: #12395f; margin-top: 3.5mm; break-after: avoid; }
.diagrams .part { margin-top: 2mm; } .diagrams a { line-height: 1.35; }
.toc .l2 { padding-left: 6mm; font-size: 9.5pt; } .toc .l3 { padding-left: 14mm; font-size: 8.5pt; color: #44566a; }
.guide { font-size: 8pt; line-height: 1.35; } .guide td, .guide th { padding: 1.1mm 2mm; }
td.page { text-align: right; white-space: nowrap; }
"""

RENDER = """
(async () => {
  mermaid.initialize({startOnLoad: false, theme: 'default', flowchart: {useMaxWidth: true}});
  let index = 0;
  const draw = async source => {
    const {svg} = await mermaid.render('diagram' + index++, source);
    const holder = document.createElement('div');
    holder.innerHTML = svg;
    const box = holder.querySelector('svg').viewBox.baseVal;
    return {svg, scale: Math.min(1, 665 / box.width, 775 / box.height)};
  };
  // Move a box title to whichever side keeps it clear of the arrows.
  const clearTitles = svg => {
    const points = [];
    for (const path of svg.querySelectorAll('.edgePaths path')) {
      const matrix = path.getScreenCTM();
      for (let at = 0; at <= path.getTotalLength(); at += 3)
        points.push(path.getPointAtLength(at).matrixTransform(matrix));
    }
    for (const cluster of svg.querySelectorAll('.cluster')) {
      const label = cluster.querySelector('.cluster-label');
      const frame = cluster.querySelector('rect').getBBox();
      const place = label.transform.baseVal.getItem(0);
      const {e: center, f: top} = place.matrix;
      const right = frame.x + frame.width - label.getBBox().width - 8;
      const hits = x => {
        place.setTranslate(x, top);
        const box = label.getBoundingClientRect();
        return points.filter(p => p.x > box.left - 2 && p.x < box.right + 2
          && p.y > box.top && p.y < box.bottom).length;
      };
      const [best] = [center, frame.x + 8, right]
        .map(x => ({x, hits: hits(x)})).sort((a, b) => a.hits - b.hits);
      place.setTranslate(best.x, top);
    }
  };
  for (const target of document.querySelectorAll('figure .mermaid')) {
    try {
      const source = target.textContent;
      let best = await draw(source);
      // Print wide left-to-right flows top-down when that makes them larger.
      if (best.scale < 0.6 && /^\\s*flowchart LR/.test(source)) {
        const tall = await draw(source.replace('flowchart LR', 'flowchart TB'));
        if (tall.scale > best.scale) best = tall;
      }
      target.innerHTML = best.svg;
      const svg = target.querySelector('svg');
      // Slightly below full size, diagram text matches the body text.
      svg.style.width = svg.viewBox.baseVal.width * Math.min(0.78, best.scale) + 'px';
      clearTitles(svg);
    } catch (error) { target.textContent = 'DIAGRAM ERROR ' + error; }
  }
})();
"""


def slugify(text: str) -> str:
    """Match GitHub heading anchors closely enough for the repository links."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def section_anchor(source: str, slug: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", source.lower()).strip("-") + "--" + slug


def resolve_link(source: str, target: str, anchors: set[str]) -> str:
    """Point links at the matching place in the PDF, or else at the repository."""
    if re.match(r"[a-z]+:", target):
        return target
    path, _, fragment = target.partition("#")
    resolved = (
        posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        if path
        else source
    )
    if fragment and section_anchor(unquote(resolved), fragment) in anchors:
        return "#" + section_anchor(unquote(resolved), fragment)
    for part in PARTS:
        if not fragment and part.source == unquote(resolved) and not part.sections:
            return "#" + part.anchor
    kind = "tree" if path.endswith("/") else "blob"
    suffix = f"#{fragment}" if fragment else ""
    return f"{REPOSITORY}/{kind}/main/{resolved}{suffix}"


def render_code(content: str, language: str) -> str:
    if language in ("", "text"):
        lines = content.splitlines()
        wide = max(map(len, lines), default=0) > 90
        css = ' class="diagram-text"' if wide else ""
        # A block taller than a page has to be allowed to break.
        style = ' style="break-inside: auto"' if len(lines) > 60 else ""
        return f"<pre{css}{style}><code>{html.escape(content)}</code></pre>"
    try:
        return highlight(content, get_lexer_by_name(language), HtmlFormatter())
    except ClassNotFound:
        return f"<pre><code>{html.escape(content)}</code></pre>"


@dataclass(frozen=True)
class Entry:
    level: int
    anchor: str
    title: str


def heading_text(token: Token) -> str:
    return "".join(
        child.content
        for child in token.children or []
        if child.type in ("text", "code_inline")
    )


class Numbering:
    """Number headings within a part, keeping numbers the source already has."""

    def __init__(self, part: Part, titles: list[str]) -> None:
        self._prefix = part.number
        self._numbered = any(re.match(r"\d+\. ", title) for title in titles)
        self._section = self._subsection = 0

    def apply(self, level: int, title: str) -> str:
        if self._numbered:
            match = re.match(r"(\d+(?:\.\d+)?)\.? (.+)", title)
            return f"{self._prefix}.{match[1]} {match[2]}" if match else title
        if level == 2:
            self._section, self._subsection = self._section + 1, 0
            return f"{self._prefix}.{self._section} {title}"
        self._subsection += 1
        return f"{self._prefix}.{self._section}.{self._subsection} {title}"


def parse(part: Part) -> list[Token]:
    text = (ROOT / part.source).read_text(encoding="utf-8")
    # The part opener replaces the centered title, badges, and author line.
    text = re.sub(r"^<h1 .*</h1>\n", "", text)
    text = re.sub(r"^<p align.*?</p>\n", "", text, flags=re.MULTILINE | re.DOTALL)
    tokens = MarkdownIt("commonmark", {"html": True}).enable("table").parse(text)
    if not part.sections:
        return tokens
    grouped: dict[str, list[Token]] = {}
    current = None
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag == "h2":
            current = heading_text(tokens[index + 1])
        if current in part.sections:
            grouped.setdefault(current, []).append(token)
    return [token for name in part.sections for token in grouped[name]]


def heading_anchors(part: Part, tokens: list[Token]) -> dict[int, str]:
    seen: dict[str, int] = {}
    anchors = {}
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            slug = slugify(heading_text(tokens[index + 1]))
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            anchors[index] = section_anchor(
                part.source, slug + (f"-{count}" if count else "")
            )
    return anchors


def render_part(
    part: Part, tokens: list[Token], ids: dict[int, str], anchors: set[str]
) -> tuple[str, list[Entry], list[Entry]]:
    sections, diagrams = [], []
    numbering = Numbering(
        part, [heading_text(tokens[i + 1]) for i in ids if tokens[i].tag == "h2"]
    )
    heading = part.title
    for index, token in enumerate(tokens):
        if index in ids:
            token.attrSet("id", ids[index])
            heading = title = heading_text(tokens[index + 1])
            level = int(token.tag[1])
            if level <= 3:
                numbered = numbering.apply(level, title)
                if numbered != title:
                    text = Token("text", "", 0, content=numbered)
                    tokens[index + 1].children = [text]
                heading = re.sub(r"^[\dA-Z]+(\.\d+)+ ", "", numbered)
                # Unnumbered subsections, such as figure titles, would clutter the list.
                if level == 2 or numbered != title:
                    sections.append(Entry(level, ids[index], numbered))
        elif token.type == "fence" and token.info.strip() == "mermaid":
            anchor = f"{part.anchor}-diagram-{len(diagrams) + 1}"
            named = re.search(r"^\s*accTitle: (.+)$", token.content, re.MULTILINE)
            title = named[1] if named else heading
            repeats = sum(entry.title.startswith(title) for entry in diagrams)
            caption = title + (f" ({repeats + 1})" if repeats else "")
            diagrams.append(Entry(2, anchor, caption))
            token.type, token.content = "html_block", (
                f'<figure id="{anchor}"><div class="mermaid">'
                f"{html.escape(token.content)}</div>"
                f"<figcaption>{html.escape(caption)}</figcaption></figure>"
            )
        for child in token.children or []:
            if child.type == "link_open":
                href = resolve_link(part.source, str(child.attrGet("href")), anchors)
                child.attrSet("href", href)
    markdown = MarkdownIt("commonmark", {"html": True}).enable("table")
    markdown.add_render_rule(
        "fence",
        lambda _self, items, i, _options, _env: render_code(
            items[i].content, items[i].info.strip()
        ),
    )
    body = markdown.renderer.render(tokens, markdown.options, {})
    opener = (
        f'<div class="opener"><div class="label">{part.label}</div>'
        f"<h1>{html.escape(part.title)}</h1><p>{html.escape(part.summary)}</p>"
        f'<p class="source">Source: <code>{part.source}</code></p></div>'
    )
    article = (
        f'<article id="{part.anchor}" style="page: {part.anchor}">{opener}{body}</article>'
    )
    return article, sections, diagrams


class Book:
    """The rendered document; only the page numbers change between passes."""

    def __init__(self, edition: str, mermaid: str) -> None:
        self.edition, self.mermaid = edition, mermaid
        parsed = [(part, parse(part)) for part in PARTS]
        identifiers = [heading_anchors(part, tokens) for part, tokens in parsed]
        anchors = {anchor for ids in identifiers for anchor in ids.values()}
        self.parts = [
            (part, *render_part(part, tokens, ids, anchors))
            for (part, tokens), ids in zip(parsed, identifiers)
        ]
        self.diagrams = [entry for *_, found in self.parts for entry in found]
        self.anchors = [
            anchor
            for part, _, sections, found in self.parts
            for anchor in (part.anchor, *(e.anchor for e in (*sections, *found)))
        ]

    def html(self, pages: dict[str, int]) -> str:
        def row(css: str, anchor: str, title: str) -> str:
            return (
                f'<a class="{css}" href="#{anchor}"><span>{html.escape(title)}</span>'
                f"<i></i><b>{pages.get(anchor, 0)}</b></a>"
            )

        contents = "".join(
            row("part", part.anchor, f"{part.label}. {part.title}")
            + "".join(row(f"l{e.level}", e.anchor, e.title) for e in sections)
            for part, _, sections, _ in self.parts
        )
        figures = "".join(
            row("part", part.anchor, f"{part.label}. {part.title}")
            + "".join(row("l2", e.anchor, e.title) for e in found)
            for part, _, _, found in self.parts
            if found
        )
        glance = "".join(
            f'<tr><td><a href="#{part.anchor}">{part.label}</a></td>'
            f"<td><strong>{html.escape(part.title)}</strong><br>"
            f"{html.escape(part.summary)}</td>"
            f'<td class="page">{pages.get(part.anchor, 0)}</td></tr>'
            for part in PARTS
        )
        part_pages = "".join(
            f'@page {part.anchor} {{ @top-right {{ content: "{part.label}: '
            f'{part.title}"; font: 8pt Helvetica, Arial, sans-serif; color: #5b6b7c; }} '
            "@top-left { content: none; } }\n"
            for part in PARTS
        )
        style = STYLE.replace("EDITION_DATE", self.edition).replace(
            "PART_PAGES", part_pages
        )
        body = "".join(article for _, article, _, _ in self.parts)
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title>
<style>{style}{HtmlFormatter().get_style_defs(".highlight")}</style></head><body>
<section class="cover"><h1>{TITLE}</h1>
<div class="sub">Architecture, mission-critical security, AI-enabled operations, 6G research directions, and implementation guidance</div>
<dl><dt>Author</dt><dd>Rajib Dash</dd><dt>Edition</dt><dd>{self.edition}, draft technical design</dd>
<dt>Repository</dt><dd><a href="{REPOSITORY}">{REPOSITORY.removeprefix("https://")}</a></dd></dl></section>
<section class="front"><h2>About This Document</h2>
<p>This document proposes a Network Security Hub that assesses and clears devices before they access a 5G Core network. It describes the design, the supporting research, and a small software prototype.</p>
<p>It is a research design and an isolated prototype, not a production 5G security product or evidence of standards compliance. Check standards and external publications against the applicable edition before implementation.</p>
<p>Sections are numbered by part. Where the text of a part mentions another section by number, it means a section of the same part: "Section 5" in Part 7 is section 7.5.</p>
<h2>Document Guide</h2>
<table class="guide"><thead><tr><th style="width: 23mm">Part</th><th>What it covers</th><th style="width: 14mm">Page</th></tr></thead><tbody>{glance}</tbody></table></section>
<section class="front toc"><h2>Table of Contents</h2>{contents}</section>
<section class="front toc diagrams"><h2>List of Diagrams</h2>{figures}</section>
{body}<script src="{html.escape(self.mermaid)}"></script><script>{RENDER}</script></body></html>"""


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


def print_pdf(page: str, output: Path) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        source = Path(directory) / "book.html"
        source.write_text(page, encoding="utf-8")
        subprocess.run(
            [
                find_browser(),
                "--headless=new",
                "--disable-gpu",
                "--allow-file-access-from-files",
                f"--user-data-dir={directory}/profile",
                "--virtual-time-budget=60000",
                "--no-pdf-header-footer",
                "--generate-pdf-document-outline",
                f"--print-to-pdf={output}",
                source.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )


def page_numbers(reader: PdfReader, anchors: list[str]) -> dict[str, int]:
    destinations = reader.named_destinations
    pages = {}
    for anchor in anchors:
        destination = destinations.get(anchor) or destinations.get("/" + anchor)
        if destination is None:
            raise SystemExit(f"no page found for {anchor}")
        pages[anchor] = reader.get_destination_page_number(destination) + 1
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the consolidated PDF edition.")
    parser.add_argument("--mermaid", type=Path, help="local mermaid.min.js")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    mermaid = args.mermaid.resolve().as_uri() if args.mermaid else MERMAID
    today = date.today()
    book = Book(f"{today.day} {today:%B %Y}", mermaid)

    with tempfile.TemporaryDirectory() as directory:
        raw = Path(directory) / "book.pdf"
        pages = {anchor: 100 for anchor in book.anchors}
        for _ in range(4):
            print_pdf(book.html(pages), raw)
            reader = PdfReader(raw)
            found = page_numbers(reader, book.anchors)
            if found == pages:
                break
            pages = found
        else:
            raise SystemExit("page numbers did not settle")
        text = "".join(page.extract_text() for page in reader.pages)
        if "DIAGRAM ERROR" in text or re.search(r"flowchart (LR|TB)", text):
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
    print(
        f"Created {args.output}: {len(reader.pages)} pages, "
        f"{len(book.diagrams)} diagrams"
    )


if __name__ == "__main__":
    main()
