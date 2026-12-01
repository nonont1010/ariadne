#!/usr/bin/env python3
"""Deterministic SVG (+ PNG) brand kit and architecture diagrams for Ariadne."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_ASSETS = ROOT / "docs" / "assets"
EXAMPLES = DOCS_ASSETS / "examples"
ICONS = DOCS_ASSETS / "icons"
PLUGIN_ASSETS = ROOT / "assets"

NEON = "#00e5ff"
NEON_BLUE = "#38bdf8"
EMERALD = "#00ff9d"
VOID = "#050811"
PANEL = "#0b1326"
TEXT = "#f0f6fc"
MUTED = "#94a3b8"


def hex_points(cx: float, cy: float, r: float, rotate_deg: float = -90.0) -> str:
    pts: list[str] = []
    for i in range(6):
        ang = math.radians(rotate_deg + i * 60.0)
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    return " ".join(pts)


def svg_defs() -> str:
    return f"""
  <defs>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="3.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M32 0H0V32" fill="none" stroke="{NEON}" stroke-opacity="0.12" stroke-width="1"/>
    </pattern>
    <linearGradient id="panelGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1428"/>
      <stop offset="100%" stop-color="#070d1c"/>
    </linearGradient>
  </defs>
"""


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}")


def rasterize(svg_path: Path, png_path: Path) -> None:
    inkscape = shutil.which("inkscape")
    magick = shutil.which("magick") or shutil.which("convert")
    if inkscape:
        subprocess.run(
            [
                inkscape,
                str(svg_path),
                "--export-type=png",
                f"--export-filename={png_path}",
                "--export-dpi=192",
            ],
            check=True,
            capture_output=True,
        )
    elif magick:
        subprocess.run(
            [magick, "-background", "none", str(svg_path), str(png_path)],
            check=True,
            capture_output=True,
        )
    else:
        print("WARN: no inkscape/magick; skipping PNG", file=sys.stderr)
        return
    print(f"wrote {png_path.relative_to(ROOT)}")


def square_emblem(size: int = 512) -> str:
    cx = cy = size / 2
    outer = hex_points(cx, cy, size * 0.37)
    inner = hex_points(cx, cy, size * 0.26, rotate_deg=-60.0)
    spokes = []
    for i in range(6):
        ang = math.radians(-90 + i * 60)
        x2 = cx + (size * 0.26) * math.cos(ang)
        y2 = cy + (size * 0.26) * math.sin(ang)
        spokes.append(
            f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{NEON_BLUE}" stroke-width="3" stroke-opacity="0.85"/>'
        )
    nodes = []
    for i in range(6):
        ang = math.radians(-90 + i * 60)
        x = cx + (size * 0.37) * math.cos(ang)
        y = cy + (size * 0.37) * math.sin(ang)
        nodes.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{VOID}" '
            f'stroke="{NEON}" stroke-width="3" filter="url(#glow)"/>'
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
{svg_defs()}
  <rect width="{size}" height="{size}" fill="{VOID}"/>
  <rect width="{size}" height="{size}" fill="url(#grid)"/>
  <polygon points="{outer}" fill="none" stroke="{NEON}" stroke-width="4" filter="url(#glow)"/>
  <polygon points="{inner}" fill="none" stroke="{NEON_BLUE}" stroke-width="2.5"
           stroke-dasharray="10 6"/>
  {"".join(spokes)}
  <rect x="{cx - 28}" y="{cy - 28}" width="56" height="56" rx="6"
        fill="{PANEL}" stroke="{EMERALD}" stroke-width="3" filter="url(#glow)"
        transform="rotate(45 {cx} {cy})"/>
  <circle cx="{cx}" cy="{cy}" r="10" fill="{EMERALD}" filter="url(#glow)"/>
  {"".join(nodes)}
</svg>
"""


def hero_banner() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 360" width="1200" height="360">
{svg_defs()}
  <rect width="1200" height="360" fill="{VOID}"/>
  <rect width="1200" height="360" fill="url(#grid)"/>
  <rect x="24" y="24" width="1152" height="312" rx="18" fill="url(#panelGrad)"
        stroke="{NEON}" stroke-width="1.75" opacity="0.96"/>
  <!-- emblem (scaled hex core) -->
  <g transform="translate(160,180)">
    <polygon points="{hex_points(0, 0, 95)}" fill="none" stroke="{NEON}" stroke-width="3.5" filter="url(#glow)"/>
    <polygon points="{hex_points(0, 0, 62, -60)}" fill="none" stroke="{NEON_BLUE}" stroke-width="2" stroke-dasharray="8 5"/>
    <rect x="-22" y="-22" width="44" height="44" rx="4" fill="{PANEL}" stroke="{EMERALD}" stroke-width="2.5"
          transform="rotate(45)" filter="url(#glow)"/>
    <circle cx="0" cy="0" r="8" fill="{EMERALD}" filter="url(#glow)"/>
  </g>
  <text x="420" y="130" fill="{TEXT}" font-family="ui-monospace, 'Cascadia Code', Menlo, Consolas, monospace"
        font-size="64" font-weight="700" letter-spacing="6">ARIADNE</text>
  <text x="420" y="178" fill="{NEON}" font-family="ui-monospace, Menlo, Consolas, monospace"
        font-size="22" letter-spacing="2">ECASKP · PHASE 1 DETERMINISTIC CORE</text>
  <text x="420" y="230" fill="{MUTED}" font-family="system-ui, -apple-system, 'Segoe UI', sans-serif"
        font-size="18">Graph-backed configuration · IaC · CI/CD · blast-radius pathfinding</text>
  <g font-family="ui-monospace, Menlo, Consolas, monospace" font-size="14">
    <rect x="420" y="260" width="150" height="36" rx="8" fill="#07101f" stroke="{EMERALD}" stroke-width="1.5"/>
    <text x="440" y="283" fill="{EMERALD}">v0.1.0</text>
    <rect x="586" y="260" width="180" height="36" rx="8" fill="#07101f" stroke="{NEON}" stroke-width="1.5"/>
    <text x="606" y="283" fill="{NEON}">LLM: DISABLED</text>
    <rect x="782" y="260" width="200" height="36" rx="8" fill="#07101f" stroke="{NEON_BLUE}" stroke-width="1.5"/>
    <text x="802" y="283" fill="{NEON_BLUE}">8 capabilities</text>
  </g>
</svg>
"""


def category_icon(name: str, glyph: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <rect x="4" y="4" width="56" height="56" rx="12" fill="#070d1c" stroke="{NEON}" stroke-width="1.75"/>
  <path d="M12 20H52M12 32H52M12 44H52M20 12V52M32 12V52M44 12V52"
        fill="none" stroke="{NEON}" stroke-opacity="0.12" stroke-width="1"/>
  {glyph}
</svg>
"""


CATEGORY_GLYPHS = {
    "schema": f'<path d="M18 40 L32 18 L46 40 Z" fill="none" stroke="{EMERALD}" stroke-width="2.5" stroke-linejoin="round"/><circle cx="32" cy="34" r="3" fill="{NEON}"/>',
    "graph": f'<circle cx="20" cy="22" r="4" fill="none" stroke="{NEON}" stroke-width="2.5"/><circle cx="44" cy="22" r="4" fill="none" stroke="{NEON}" stroke-width="2.5"/><circle cx="32" cy="44" r="4" fill="none" stroke="{EMERALD}" stroke-width="2.5"/><path d="M24 24 L28 40 M40 24 L36 40 M24 22 H40" fill="none" stroke="{NEON_BLUE}" stroke-width="2"/>',
    "temporal": f'<circle cx="32" cy="32" r="16" fill="none" stroke="{NEON}" stroke-width="2.5"/><path d="M32 20 V32 L42 38" fill="none" stroke="{EMERALD}" stroke-width="2.5" stroke-linecap="round"/>',
    "ingest": f'<path d="M18 22 H46 V42 H18 Z" fill="none" stroke="{NEON}" stroke-width="2.5"/><path d="M24 28 H40 M24 34 H36" stroke="{NEON_BLUE}" stroke-width="2"/><path d="M32 46 V54 M26 50 L32 54 L38 50" fill="none" stroke="{EMERALD}" stroke-width="2.5" stroke-linecap="round"/>',
    "drift": f'<path d="M18 40 L28 20 L38 40" fill="none" stroke="{NEON}" stroke-width="2.5"/><path d="M26 40 L36 20 L46 40" fill="none" stroke="{EMERALD}" stroke-width="2.5" stroke-opacity="0.9"/><path d="M22 46 H42" stroke="{NEON_BLUE}" stroke-width="2"/>',
    "pathfind": f'<circle cx="18" cy="32" r="4" fill="{NEON}"/><circle cx="46" cy="18" r="4" fill="{EMERALD}"/><circle cx="46" cy="46" r="4" fill="{NEON_BLUE}"/><path d="M22 32 L42 20 M22 32 L42 44" fill="none" stroke="{NEON}" stroke-width="2.5" stroke-linecap="round"/>',
    "cli": f'<rect x="14" y="16" width="36" height="32" rx="4" fill="none" stroke="{NEON}" stroke-width="2.5"/><path d="M20 28 L26 32 L20 36" fill="none" stroke="{EMERALD}" stroke-width="2.5" stroke-linecap="round"/><path d="M30 36 H42" stroke="{NEON_BLUE}" stroke-width="2.5" stroke-linecap="round"/>',
    "security": f'<path d="M32 14 L46 20 V34 C46 42 32 48 32 48 C32 48 18 42 18 34 V20 Z" fill="none" stroke="{NEON}" stroke-width="2.5"/><path d="M26 32 L30 36 L38 26" fill="none" stroke="{EMERALD}" stroke-width="2.5" stroke-linecap="round"/>',
}


def architecture_overview() -> str:
    boxes = [
        (40, 40, 240, 70, "Ingest Plugins", "Terraform · CodePipeline"),
        (320, 40, 240, 70, "Core Schema", "URI · Nodes · Edges · Provenance"),
        (600, 40, 240, 70, "Property Graph", "networkx MultiDiGraph"),
        (880, 40, 240, 70, "Bitemporal Store", "SQLite snapshots"),
        (180, 180, 320, 80, "Drift Analytics", "DRIFTED_FROM · hash_payload"),
        (560, 180, 320, 80, "Pathfinding", "blast_radius · shortest_path"),
        (320, 300, 480, 70, "CLI (Typer)", "ingest · drift · blast-radius · LLM DISABLED"),
    ]
    rects = []
    for x, y, w, h, title, sub in boxes:
        rects.append(
            f"""
  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{PANEL}" stroke="{NEON}" stroke-width="1.75"/>
  <text x="{x + 18}" y="{y + 30}" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="16" font-weight="700">{title}</text>
  <text x="{x + 18}" y="{y + 52}" fill="{MUTED}" font-family="system-ui, sans-serif" font-size="13">{sub}</text>
"""
        )
    arrows = f"""
  <path d="M280 75 H320" stroke="{NEON_BLUE}" stroke-width="2" marker-end="url(#arrow)"/>
  <path d="M560 75 H600" stroke="{NEON_BLUE}" stroke-width="2" marker-end="url(#arrow)"/>
  <path d="M840 75 H880" stroke="{NEON_BLUE}" stroke-width="2" marker-end="url(#arrow)"/>
  <path d="M440 110 V180" stroke="{EMERALD}" stroke-width="2" marker-end="url(#arrow)"/>
  <path d="M720 110 V180" stroke="{EMERALD}" stroke-width="2" marker-end="url(#arrow)"/>
  <path d="M340 260 V300" stroke="{NEON}" stroke-width="2" marker-end="url(#arrow)"/>
  <path d="M720 260 V300" stroke="{NEON}" stroke-width="2" marker-end="url(#arrow)"/>
"""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 400" width="100%" height="auto">
{svg_defs()}
  <defs>
    <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
      <path d="M0,0 L6,3 L0,6 Z" fill="{NEON_BLUE}"/>
    </marker>
  </defs>
  <rect width="1160" height="400" fill="{VOID}"/>
  <rect width="1160" height="400" fill="url(#grid)"/>
  <text x="40" y="28" fill="{NEON}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="14" letter-spacing="2">ARIADNE ARCHITECTURE · PHASE 1</text>
  {"".join(rects)}
  {arrows}
</svg>
"""


def ingest_workflow() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 280" width="100%" height="auto">
{svg_defs()}
  <rect width="1000" height="280" fill="{VOID}"/>
  <rect width="1000" height="280" fill="url(#grid)"/>
  <text x="32" y="36" fill="{NEON}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="14">INGEST WORKFLOW</text>
  <rect x="40" y="70" width="200" height="100" rx="12" fill="{PANEL}" stroke="{NEON}" stroke-width="1.75"/>
  <text x="56" y="110" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="15">Terraform plan JSON</text>
  <text x="56" y="138" fill="{MUTED}" font-family="system-ui, sans-serif" font-size="12">resource_changes[]</text>
  <rect x="300" y="70" width="200" height="100" rx="12" fill="{PANEL}" stroke="{NEON_BLUE}" stroke-width="1.75"/>
  <text x="316" y="110" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="15">TerraformPlanParser</text>
  <text x="316" y="138" fill="{MUTED}" font-family="system-ui, sans-serif" font-size="12">mode==managed only</text>
  <rect x="560" y="70" width="200" height="100" rx="12" fill="{PANEL}" stroke="{EMERALD}" stroke-width="1.75"/>
  <text x="576" y="110" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="15">IngestResult</text>
  <text x="576" y="138" fill="{MUTED}" font-family="system-ui, sans-serif" font-size="12">nodes + edges</text>
  <rect x="780" y="70" width="180" height="100" rx="12" fill="{PANEL}" stroke="{NEON}" stroke-width="1.75"/>
  <text x="796" y="110" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="15">PropertyGraph</text>
  <text x="796" y="138" fill="{MUTED}" font-family="system-ui, sans-serif" font-size="12">apply_ingest()</text>
  <text x="40" y="220" fill="{MUTED}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13">$ uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json</text>
  <text x="40" y="248" fill="{EMERALD}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13">→ {{"nodes":3,"edges":2}}</text>
</svg>
"""


def blast_radius_workflow() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 300" width="100%" height="auto">
{svg_defs()}
  <rect width="1000" height="300" fill="{VOID}"/>
  <rect width="1000" height="300" fill="url(#grid)"/>
  <text x="32" y="36" fill="{NEON}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="14">BLAST-RADIUS PATHFINDING</text>
  <circle cx="160" cy="150" r="36" fill="{PANEL}" stroke="{NEON}" stroke-width="2.5" filter="url(#glow)"/>
  <text x="160" y="155" text-anchor="middle" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11">internet</text>
  <circle cx="420" cy="150" r="36" fill="{PANEL}" stroke="{EMERALD}" stroke-width="2.5" filter="url(#glow)"/>
  <text x="420" y="155" text-anchor="middle" fill="{TEXT}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="11">S3 logs</text>
  <path d="M196 150 H384" stroke="{NEON_BLUE}" stroke-width="2.5" marker-end="url(#arr)"/>
  <defs>
    <marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
      <path d="M0,0 L6,3 L0,6 Z" fill="{NEON_BLUE}"/>
    </marker>
  </defs>
  <text x="240" y="130" fill="{MUTED}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="12">ALLOWS_INGRESS / ROUTES_TO</text>
  <text x="40" y="240" fill="{MUTED}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="13">$ uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo</text>
  <text x="40" y="268" fill="{EMERALD}" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="12">→ ["urn:ecaskp:aws:…:aws_s3_bucket.logs","urn:ecaskp:network:internet"]</text>
</svg>
"""


def main() -> int:
    DOCS_ASSETS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    ICONS.mkdir(parents=True, exist_ok=True)
    PLUGIN_ASSETS.mkdir(parents=True, exist_ok=True)

    hero = DOCS_ASSETS / "logo.svg"
    write(hero, hero_banner())
    rasterize(hero, DOCS_ASSETS / "logo.png")

    icon = square_emblem(512)
    for path in (
        DOCS_ASSETS / "icon.svg",
        PLUGIN_ASSETS / "logo.svg",
    ):
        write(path, icon)
        rasterize(path, path.with_suffix(".png"))

    for name, glyph in CATEGORY_GLYPHS.items():
        write(ICONS / f"icon-{name}.svg", category_icon(name, glyph))
        rasterize(ICONS / f"icon-{name}.svg", ICONS / f"icon-{name}.png")

    for name, builder in (
        ("architecture-overview", architecture_overview),
        ("ingest-workflow", ingest_workflow),
        ("blast-radius-workflow", blast_radius_workflow),
    ):
        svg = EXAMPLES / f"{name}.svg"
        write(svg, builder())
        rasterize(svg, EXAMPLES / f"{name}.png")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
