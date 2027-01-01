"""全ルールを決まった順に呼び、指摘をまとめる。

ルールを足す手順:
1. rules_*.py の合う層に check_xxx() を書く。指摘は「id: 理由」の形で findings に足す
2. check_html() から呼ぶ。呼んだ順がそのまま出力の順になる
3. test_rules_*.py に合格と不合格のケースを足す。出力順は test_checks.py で確かめる
"""

from __future__ import annotations

from htmldoc import DocParser
from rules_content import check_banned, check_intro, check_quiz, check_sources
from rules_figures import check_figure
from rules_layout import check_external, check_toc


def check_html(html: str) -> list[str]:
    parser = DocParser()
    parser.feed(html)
    findings: list[str] = []
    check_external(html, findings)
    check_toc(parser.root, findings)
    check_banned(parser.root, findings)
    check_figure(parser.root, findings)
    check_intro(parser.root, findings)
    check_sources(parser.root, findings)
    check_quiz(parser.root, findings)
    return dedupe(findings)


def dedupe(findings: list[str]) -> list[str]:
    counts: dict[str, int] = {}
    order: list[str] = []
    for item in findings:
        if item not in counts:
            order.append(item)
            counts[item] = 0
        counts[item] += 1
    output = []
    for item in order:
        if counts[item] > 1:
            output.append(f"{item}（{counts[item]}箇所）")
        else:
            output.append(item)
    return output
