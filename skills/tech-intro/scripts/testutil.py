"""test_*.py が共通で使う補助と見本ページ。名前を test で始めないので、unittest discover はテストとして読まない。

1 本だけ動かすときは -p でファイルを絞る:
    python3 -I -m unittest discover -s skills/tech-intro/scripts -p test_css.py
"""

from __future__ import annotations

from css import Sheet, parse_sheet, style_text
from htmldoc import DocParser, Node, walk


def parse(html: str) -> Node:
    parser = DocParser()
    parser.feed(html)
    return parser.root


def parse_page(html: str) -> tuple[Node, Sheet, str]:
    """木、style 要素から読んだ規則、style 要素の中身をまとめて返す。"""
    root = parse(html)
    css = style_text(root)
    return root, parse_sheet(css), css


def find(root: Node, key: str) -> Node:
    """タグ名か class 名が key に一致する最初の要素を返す。"""
    return next(node for node in walk(root) if node.tag == key or key in node.classes)


ENDING_BODY = """
<h2 id="x">チェックリスト</h2><p><dfn>topic</dfn> は名前である。</p>
<h2 id="y">確かめられなかったこと</h2>
<h2 id="z">確認クイズ</h2>
"""
ENDING_TOC = '<a href="#x">チェックリスト</a><a href="#y">確かめられなかったこと</a><a href="#z">確認クイズ</a>'
SCOPE_HTML = "<details data-scope><summary>対象とバージョン</summary><p>確認日 2026-10-07。</p></details>"


def page(
    body: str,
    css: str = "",
    *,
    toc_html: str | None = None,
    head_extra: str = "",
    ending: bool = False,
    scope: str | None = None,
) -> str:
    toc = toc_html or '<aside class="toc"><a href="#why">なぜ要るか</a></aside>'
    if scope is None and ending:
        scope = SCOPE_HTML
    if scope:
        body = scope + body
    if ending:
        body += ENDING_BODY
        toc = toc.replace("</aside>", ENDING_TOC + "</aside>")
    article = f"<article>{body}</article>"
    main = f"{article}{toc}"
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta name="viewport" content="width=device-width, initial-scale=1">{head_extra}<style>
.page {{ display: grid; grid-template-columns: minmax(0, 1fr) 220px; }}
{css}
@media (max-width: 820px) {{
  aside.toc {{ order: -1; }}
}}
</style></head><body><div class="page">{main}</div></body></html>"""


PASS_HTML = page(
    """
    <h2 id="why">なぜ要るか</h2>
    <figure data-fig="resume">
    <svg viewBox="0 0 260 60">
      <line x1="90" y1="30" x2="160" y2="30"/>
      <rect x="10" y="10" width="80" height="40"/>
      <rect x="160" y="10" width="80" height="40"/>
    </svg>
    </figure>
    """,
)
