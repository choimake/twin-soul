"""図の有無の検査。"""

import unittest

from rules_figures import check_figure
from testutil import parse


class FigureTest(unittest.TestCase):
    def test_missing_or_empty_figure(self) -> None:
        for html in ('<p data-fig-skip="what need cast resume struct branch"></p>',
                     '<figure><figcaption>説明だけ</figcaption><svg></svg></figure>'):
            with self.subTest(html=html):
                findings = []
                check_figure(parse(html), findings)
                self.assertEqual(findings, ["figure: 主な動きを示す図（figure）が無い"])

    def test_figure_can_use_svg_or_html(self) -> None:
        for content in ('<svg><path d="M0 0L10 10"/></svg>', '<div>A → B</div>', '<pre>A → B</pre>'):
            with self.subTest(content=content):
                findings = []
                check_figure(parse("<figure>" + content + "</figure>"), findings)
                self.assertEqual(findings, [])
