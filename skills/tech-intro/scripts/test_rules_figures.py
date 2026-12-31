"""rules_figures.py のテスト。実行: python3 -I -m unittest discover -s skills/tech-intro/scripts"""

from __future__ import annotations

import unittest

from rules_figures import check_fig_roles
from testutil import parse


H2X4 = "<h2>a</h2><h2>b</h2><h2>c</h2><h2>d</h2>"


class FigRolesTest(unittest.TestCase):
    def run_rule(self, html: str) -> list[str]:
        root = parse(html)
        findings: list[str] = []
        check_fig_roles(root, findings)
        return findings

    def test_short_page_is_not_checked(self) -> None:
        self.assertEqual(self.run_rule("<h2>a</h2><h2>b</h2><h2>c</h2>"), [])

    def test_all_roles_present_or_skipped_passes(self) -> None:
        html = H2X4 + '<figure data-fig="what"></figure><figure data-fig="need"></figure><p data-fig-skip="cast, resume struct branch"></p>'
        self.assertEqual(self.run_rule(html), [])

    def test_missing_roles_fail(self) -> None:
        html = H2X4 + '<figure data-fig="what"></figure><p data-fig-skip="need"></p>'
        self.assertEqual(self.run_rule(html), ["fig-role: 図が無い役がある: cast, resume, struct, branch。話題が無くて省くなら、data-fig-skip にその役を書く"])
