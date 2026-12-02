"""Verify docs brand assets and GitHub Pages relative links."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
INDEX = DOCS / "index.html"
ASSETS = DOCS / "assets"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_md_viewer_exists() -> None:
    assert (ASSETS / "js" / "md-viewer.js").is_file()


def test_nojekyll_exists() -> None:
    assert (DOCS / ".nojekyll").is_file()


def test_required_brand_assets() -> None:
    for rel in (
        "logo.svg",
        "logo.png",
        "icon.svg",
        "icon.png",
        "examples/architecture-overview.svg",
        "examples/architecture-overview.png",
        "examples/ingest-workflow.svg",
        "examples/blast-radius-workflow.svg",
        "icons/icon-schema.svg",
        "icons/icon-graph.svg",
    ):
        path = ASSETS / rel
        assert path.is_file(), f"missing {rel}"


def test_svgs_are_well_formed() -> None:
    for svg in ASSETS.rglob("*.svg"):
        ET.parse(svg)


def test_pngs_have_magic() -> None:
    pngs = list(ASSETS.rglob("*.png")) + list((ROOT / "assets").glob("*.png"))
    assert pngs, "expected PNG assets"
    for png in pngs:
        assert png.read_bytes()[:8] == PNG_MAGIC, png


def test_plugin_square_logo_exists() -> None:
    assert (ROOT / "assets" / "logo.svg").is_file()
    assert (ROOT / "assets" / "logo.png").is_file()


def test_pages_index_links_resolve() -> None:
    html = INDEX.read_text(encoding="utf-8")
    assert "assets/js/md-viewer.js" in html
    for attr in re.findall(r'(?:src|href)="([^"#]+)"', html):
        if attr.startswith(("http://", "https://", "mailto:", "javascript:", "?")):
            continue
        if attr.startswith("#"):
            continue
        if "${" in attr:  # JS template literals inside the HTML page
            continue
        target = (DOCS / attr).resolve()
        assert target.exists(), f"Broken link in docs/index.html: {attr} -> {target}"


def test_docs_hub_markdown_files_exist() -> None:
    for name in (
        "purpose.md",
        "architecture.md",
        "running.md",
        "how-to.md",
        "EVIDENCE.md",
        "TESTING.md",
        "README.md",
        "usermanual/README.md",
        "usermanual/01-getting-started.md",
        "usermanual/07-troubleshooting-and-faq.md",
    ):
        assert (DOCS / name).is_file(), name
