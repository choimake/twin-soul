"""章数や表現に依存せず、入門教材の要点、前提、出典、確認問題を調べる。"""

from __future__ import annotations

from htmldoc import Node, contains, visible_text, walk
from rules_layout import find_toc


def check_banned(root: Node, findings: list[str]) -> None:
    if "正本" in visible_text(root):
        findings.append("banned: 「正本」がある")


def check_intro(root: Node, findings: list[str]) -> None:
    goals = scope = False
    toc = find_toc(root)
    for node in walk(root):
        if node.tag == "h2" and (toc is None or not contains(toc, node)):
            break
        if "data-goals" in node.attrs:
            goals = any(item.tag == "li" and visible_text(item).strip() for item in walk(node))
        if node.tag == "details" and "data-scope" in node.attrs and visible_text(node).strip():
            scope = True
    else:
        findings.append("heading: 本文の章（h2）が無い")
    if not goals:
        findings.append("goals: 最初の章の前に要点のリスト（data-goals）が無い")
    if not scope:
        findings.append("scope: 最初の章の前に対象や版の注記（details data-scope）が無い")


def check_sources(root: Node, findings: list[str]) -> None:
    for node in walk(root):
        if node.tag != "details" or "data-scope" in node.attrs:
            continue
        if any(item.tag == "a" and item.attrs.get("href", "").startswith("https://") for item in walk(node)):
            return
    findings.append("sources: 出典の details に公式資料へのリンクが無い")


def check_quiz(root: Node, findings: list[str]) -> None:
    for node in walk(root):
        if "data-quiz" not in node.attrs or not visible_text(node).strip():
            continue
        if any(item.tag in {"button", "select"} or (
            item.tag == "input" and item.attrs.get("type") in {"radio", "checkbox"}
        ) for item in walk(node)):
            return
    findings.append("quiz: 確認クイズ（data-quiz）に設問と選択肢を置く")
