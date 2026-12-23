#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Keep the README contents list and structure tree up to date.
"""

import re
import subprocess
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]


def tree_paths(tree: str) -> set[str]:
    paths, parents = set(), []
    for line in tree.splitlines():
        match = re.match(r"((?:│   |    )*)[├└]── (\S+)", line)
        if not match:
            continue
        depth, name = len(match[1]) // 4, match[2]
        parents = parents[:depth] + [name.rstrip("/")]
        paths.add("/".join(parents))
    return paths


class ReadmeTests(TestCase):
    def setUp(self) -> None:
        self.text = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_table_of_contents_lists_every_heading(self) -> None:
        prose = re.sub(r"^```.*?^```", "", self.text, flags=re.S | re.M)
        expected = []
        for level, title in re.findall(r"^(##|###) (.+)$", prose, re.M):
            if title != "Table of Contents":
                anchor = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
                indent = "  " if level == "###" else ""
                expected.append(f"{indent}- [{title}](#{anchor})")
        contents = self.text.split("## Table of Contents")[1].split("\n## ")[0]
        self.assertEqual(contents.strip().splitlines(), expected)

    def test_structure_tree_matches_the_repository(self) -> None:
        try:
            tracked = subprocess.run(
                ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                cwd=ROOT, check=True, capture_output=True, text=True,
            ).stdout.splitlines()
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("requires a git checkout")
        expected = set()
        for name in tracked:
            parts = name.split("/")
            if not (ROOT / name).exists():
                continue
            if parts[0] == "references":
                parts = parts[:2]  # Individual PDFs are not listed
            expected.update("/".join(parts[:end]) for end in range(1, len(parts) + 1))
        tree = self.text.split("```text\n.\n")[1].split("```")[0]
        self.assertEqual(tree_paths(tree), expected)
