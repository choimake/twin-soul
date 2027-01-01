"""章数や図の分類を問わず、動きを説明する図があるかを調べる。"""

from __future__ import annotations

from htmldoc import Node, visible_text, walk


def check_figure(root: Node, findings: list[str]) -> None:
    for figure in walk(root):
        if figure.tag != "figure":
            continue
        for item in figure.elements():
            if item.tag == "figcaption":
                continue
            if visible_text(item).strip() or any(
                child.tag in {"path", "rect", "line", "circle", "polygon", "polyline", "img", "use"}
                for child in walk(item)
            ):
                return
    findings.append("figure: 主な動きを示す図（figure）が無い")
