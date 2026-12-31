"""全ルールを決まった順に呼び、指摘をまとめる。

ルールを足す手順:
1. rules_*.py の合う層に check_xxx() を書く。指摘は「id: 理由」の形で findings に足す
2. check_html() から呼ぶ。呼んだ順がそのまま出力の順になる
3. test_rules_*.py に合格と不合格のケースを足す。test_checks.py の EVERY_RULE_HTML と RULE_ORDER にも足す
"""

from __future__ import annotations

from htmldoc import DocParser
from rules_content import (
    check_agent_skills,
    check_banned,
    check_endings,
    check_goals,
    check_scope,
    check_terms,
    check_volume,
)
from rules_figures import check_fig_roles
from rules_layout import check_external, check_toc


def check_html(html: str) -> list[str]:
    parser = DocParser()
    parser.feed(html)
    findings: list[str] = []
    check_external(html, findings)
    check_toc(parser.root, findings)
    check_banned(parser.root, findings)
    check_fig_roles(parser.root, findings)
    check_goals(parser.root, findings)
    check_scope(parser.root, findings)
    check_agent_skills(parser.root, findings)
    check_volume(parser.root, findings)
    check_endings(parser.root, findings)
    check_terms(parser.root, findings)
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
