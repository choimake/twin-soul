"""test_*.py が共通で使う補助と見本ページ。名前を test で始めないので、unittest discover はテストとして読まない。

1 本だけ動かすときは -p でファイルを絞る:
    python3 -I -m unittest discover -s skills/tech-intro/scripts -p test_rules_content.py
"""

from __future__ import annotations

from htmldoc import DocParser, Node, walk


def parse(html: str) -> Node:
    parser = DocParser()
    parser.feed(html)
    return parser.root


def find(root: Node, key: str) -> Node:
    """タグ名か class 名が key に一致する最初の要素を返す。"""
    return next(node for node in walk(root) if node.tag == key or key in node.classes)


def page(body: str, *, toc_html: str | None = None, head_extra: str = "") -> str:
    toc = toc_html or '<aside class="toc"><a href="#why">なぜ要るか</a></aside>'
    return f"""<!DOCTYPE html>
<html lang="ja"><head>{head_extra}</head><body><article>{body}</article>{toc}</body></html>"""


PASS_HTML = page(
    """
    <ul data-goals><li>処理の流れを説明できる</li></ul>
    <details data-scope>対象と前提</details>
    <h2 id="why">なぜ要るか</h2>
    <figure>
    <svg viewBox="0 0 260 60">
      <line x1="90" y1="30" x2="160" y2="30"/>
      <rect x="10" y="10" width="80" height="40"/>
      <rect x="160" y="10" width="80" height="40"/>
    </svg>
    </figure>
    <details><a href="https://example.com/">出典</a></details>
    <div data-quiz>どこに送る？<button>次の箱</button><button>最初の箱</button></div>
    """,
)
