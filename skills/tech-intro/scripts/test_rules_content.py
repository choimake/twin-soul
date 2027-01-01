"""短い教材でも要点、範囲、出典、クイズの欠落を見つける。"""

import unittest

from rules_content import check_banned, check_intro, check_quiz, check_sources
from testutil import PASS_HTML, parse


def issues(rule, html):
    findings = []
    rule(parse(html), findings)
    return [item.split(":", 1)[0] for item in findings]


class ContentTest(unittest.TestCase):
    def test_only_visible_text_is_checked(self) -> None:
        self.assertEqual(issues(check_banned, "<script>// 正本</script>"), [])
        self.assertEqual(issues(check_banned, "<p>正本</p>"), ["banned"])

    def test_intro_before_first_heading(self) -> None:
        self.assertEqual(issues(check_intro, PASS_HTML), [])
        self.assertEqual(issues(check_intro, "<h2>先頭</h2>" + PASS_HTML), ["goals", "scope"])

    def test_toc_heading_is_not_a_chapter(self) -> None:
        toc = '<nav aria-label="目次"><h2>目次</h2></nav>'
        intro = '<ul data-goals><li>要点</li></ul><details data-scope>対象</details>'
        self.assertEqual(issues(check_intro, toc + intro + "<h2>本文</h2>"), [])
        self.assertEqual(issues(check_intro, toc + intro), ["heading"])

    def test_intro_requires_content(self) -> None:
        html = "<ul data-goals><li> </li></ul><details data-scope></details><h2>仕組み</h2>"
        self.assertEqual(issues(check_intro, html), ["goals", "scope"])

    def test_scope_and_plain_links_are_not_sources(self) -> None:
        link = '<a href="https://example.com/">出典</a>'
        self.assertEqual(issues(check_sources, link), ["sources"])
        self.assertEqual(issues(check_sources, f"<details data-scope>{link}</details>"), ["sources"])
        self.assertEqual(issues(check_sources, f"<details>{link}</details>"), [])

    def test_quiz_requires_content_and_controls(self) -> None:
        for content in ("<h2>確認クイズ</h2>", '<input type="radio">', '問題<input type="hidden">'):
            self.assertEqual(issues(check_quiz, f"<section data-quiz>{content}</section>"), ["quiz"])
        for control in ('<input type="radio">', '<button>選ぶ</button>', '<select><option>A</option></select>'):
            self.assertEqual(issues(check_quiz, f"<div data-quiz>問題{control}</div>"), [])
