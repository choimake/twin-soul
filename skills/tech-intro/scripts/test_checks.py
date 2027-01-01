"""checks.py と入口 check-html.py のテスト。実行: python3 -I -m unittest discover -s skills/tech-intro/scripts"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from checks import check_html, dedupe
from testutil import PASS_HTML, page

SCRIPT = Path(__file__).resolve().parent / "check-html.py"


# checks.check_html() が呼ぶ順の id
RULE_ORDER = [
    "external",
    "toc-text",
    "banned",
    "figure",
    "goals",
    "scope",
    "sources",
    "quiz",
]

# 1 つの検査で複数の不足を指摘する場合も出力順を確かめる。
EVERY_RULE_HTML = page(
    "<h2>仕組み</h2><p>正本</p>",
    head_extra='<script src="x.js"></script>',
)


class DedupeTest(unittest.TestCase):
    def test_keeps_first_order_and_counts_repeats(self) -> None:
        self.assertEqual(dedupe(["a", "b", "a", "a"]), ["a（3箇所）", "b"])


class CheckHtmlTest(unittest.TestCase):
    def test_pass_html_has_no_findings(self) -> None:
        self.assertEqual(check_html(PASS_HTML), [])

    def test_empty_page_cannot_pass(self) -> None:
        ids = {item.split(":", 1)[0] for item in check_html("")}
        self.assertEqual(ids, {"heading", "goals", "scope", "figure", "sources", "quiz"})

    def test_headings_and_prose_are_not_capped(self) -> None:
        html = PASS_HTML.replace("なぜ要るか", "長い見出し" * 8)
        html = html.replace("</article>", "<p>" + "文" * 4100 + "</p></article>")
        self.assertEqual(check_html(html), [])

    def test_findings_follow_rule_order(self) -> None:
        ids = [item.split(":", 1)[0] for item in check_html(EVERY_RULE_HTML)]
        self.assertEqual(ids, RULE_ORDER)

    def test_layout_is_left_to_the_author(self) -> None:
        content = '<table><tr><td>1</td></tr></table><code>x</code>'
        html = PASS_HTML.replace("</article>", content + "</article>")
        self.assertEqual(check_html(html), [])


class CliTest(unittest.TestCase):
    """python3 -I で、別のカレントディレクトリから入口を呼ぶ。"""

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            return subprocess.run(
                [sys.executable, "-I", str(SCRIPT), *args], cwd=tmp, capture_output=True, text=True, check=False
            )

    def write(self, tmp: str, html: str) -> str:
        path = Path(tmp) / "page.html"
        path.write_text(html, encoding="utf-8")
        return str(path)

    def test_clean_page_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_cli(self.write(tmp, PASS_HTML))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_findings_exit_one_and_hedges_are_listed(self) -> None:
        html = PASS_HTML.replace(
            "</article>", "<p>正本</p><details><summary>出典</summary><p>It may run.</p></details></article>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, html)
            result = self.run_cli(path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stdout,
            f"{path}:\n  banned: 「正本」がある\n{path}: 強さの語を含む引用（合否に数えない）\n  なぜ要るか: It may run.\n",
        )

    def test_no_argument_is_usage_error(self) -> None:
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("check-html.py: error: the following arguments are required: html", result.stderr)
