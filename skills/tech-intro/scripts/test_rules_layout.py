"""rules_layout.py のテスト。実行: python3 -I -m unittest discover -s skills/tech-intro/scripts"""

from __future__ import annotations

import unittest

from rules_layout import check_external, check_toc
from testutil import parse


ARTICLE = "<article><h2>1. なぜ要るか</h2><h2>構造</h2></article>"
TOC = '<aside class="toc"><a>なぜ要るか</a><a>構造</a></aside>'


class ExternalTest(unittest.TestCase):
    def run_rule(self, html: str) -> list[str]:
        findings: list[str] = []
        check_external(html, findings)
        return findings

    def test_inline_only_passes(self) -> None:
        self.assertEqual(self.run_rule("<script>run()</script><style>.a{}</style>"), [])

    def test_external_script_stylesheet_and_cdn(self) -> None:
        findings = self.run_rule(
            '<script src="https://cdn.jsdelivr.net/x.js"></script><link rel="stylesheet" href="a.css">'
        )
        self.assertEqual(
            findings,
            [
                "external: 外部 script がある。確認クイズの採点もファイル内に書く",
                "external: 外部 stylesheet がある。CSS はファイル内に書く",
                "external: CDN がある (cdn.jsdelivr.net)",
            ],
        )

    def test_mermaid_class(self) -> None:
        self.assertEqual(self.run_rule('<pre class="mermaid">graph</pre>'), ["external: Mermaid がある"])


class TocTest(unittest.TestCase):
    def run_rule(self, html: str) -> list[str]:
        root = parse(html)
        findings: list[str] = []
        check_toc(root, findings)
        return findings

    def test_matching_toc_passes(self) -> None:
        self.assertEqual(self.run_rule(ARTICLE + TOC), [])

    def test_no_headings_and_no_toc_passes(self) -> None:
        self.assertEqual(self.run_rule("<p>x</p>"), [])

    def test_missing_toc_fails(self) -> None:
        self.assertEqual(self.run_rule(ARTICLE), ["toc-text: 目次が無い"])

    def test_aria_label_toc_is_found(self) -> None:
        toc = '<nav aria-label="目次"><a>なぜ要るか</a><a>構造</a></nav>'
        self.assertEqual(self.run_rule(ARTICLE + toc), [])

    def test_toc_text_mismatch_fails(self) -> None:
        toc = '<aside class="toc"><a>なぜ要るか</a></aside>'
        self.assertEqual(
            self.run_rule(ARTICLE + toc),
            ["toc-text: 目次と見出しが違う。目次=['なぜ要るか'] 見出し=['なぜ要るか', '構造']"],
        )
