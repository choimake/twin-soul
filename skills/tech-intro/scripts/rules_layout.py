"""外部読み込みと目次の検査。"""

from __future__ import annotations

import re

from htmldoc import Node, contains, norm_heading, visible_text, walk


CDN_HOSTS = ("unpkg.com", "cdn.jsdelivr.net", "cdnjs.cloudflare.com", "esm.sh")


def check_external(html: str, findings: list[str]) -> None:
    if re.search(r"<script\b[^>]*\bsrc\s*=", html, flags=re.I):
        findings.append("external: 外部 script がある。確認クイズの採点もファイル内に書く")
    if re.search(r"<link\b[^>]*\brel\s*=\s*['\"]stylesheet", html, flags=re.I):
        findings.append("external: 外部 stylesheet がある。CSS はファイル内に書く")
    for host in CDN_HOSTS:
        if host in html:
            findings.append(f"external: CDN がある ({host})")
    if re.search(r"\bmermaid(?:\.min)?\.js\b", html, flags=re.I) or re.search(
        r"class\s*=\s*['\"][^'\"]*\bmermaid\b", html, flags=re.I
    ):
        findings.append("external: Mermaid がある")


def find_toc(root: Node) -> Node | None:
    fallback = None
    for node in walk(root):
        if "toc" in node.classes:
            return node
        if node.attrs.get("aria-label") == "目次":
            fallback = fallback or node
    return fallback


def check_toc(root: Node, findings: list[str]) -> None:
    toc = find_toc(root)
    headings = [
        norm_heading(visible_text(node))
        for node in walk(root)
        if node.tag == "h2" and (toc is None or not contains(toc, node))
    ]
    if toc is None:
        if headings:
            findings.append("toc-text: 目次が無い")
        return
    links = [norm_heading(visible_text(node)) for node in walk(toc) if node.tag == "a"]
    if links != headings:
        findings.append(f"toc-text: 目次と見出しが違う。目次={links} 見出し={headings}")
