#!/usr/bin/env python3
"""Génère les bannières SVG et les badges du profil GitHub.

Usage : python3 tools/build_assets.py
Les sources (polices sous-ensembles, photos, icônes Simple Icons) sont dans
tools/src/. Les fichiers produits vont dans assets/.
"""

from __future__ import annotations

import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "src"
OUT = ROOT / "assets"

INK_LIGHT = "#162447"
ACCENT = "#EC6E21"


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


FONTS = {
    "dm": ("DM Sans", 400, "DMSans-Regular.woff2"),
    "dm_bold": ("DM Sans", 700, "DMSans-Bold.woff2"),
    "mono": ("IBM Plex Mono", 400, "IBMPlexMono-Regular.woff2"),
}


def font_css(names: tuple[str, ...]) -> str:
    rules = []
    for name in names:
        family, weight, filename = FONTS[name]
        uri = data_uri(SRC / "fonts" / filename, "font/woff2")
        rules.append(
            f"@font-face{{font-family:'{family}';font-style:normal;"
            f"font-weight:{weight};src:url({uri}) format('woff2');}}"
        )
    return "".join(rules)


FONT_CSS = font_css(("dm", "dm_bold", "mono"))
FONT_CSS_BADGE = font_css(("dm_bold",))
AVATAR = data_uri(SRC / "img" / "avatar-360.jpg", "image/jpeg")
SERVERS = data_uri(SRC / "img" / "banner-servers.jpg", "image/jpeg")
NAME = "Olivier « DaffyDuke » Duquesne"
EYEBROW = "$ finger daffyduke"
SUBTITLE = "Consultant SRE &amp; DevSecOps — Techsys"
INFO = "Lille · Hauts-de-France · uptime 2009 → aujourd'hui"


def banner_desktop(dark: bool) -> str:
    if dark:
        bg0, bg1 = "#0C1529", "#162447"
        ink, ink2, muted, accent = "#F5F8FC", "#C9D7EC", "#A8BAD6", "#FF8A45"
        dot, glow_orange, glow_blue = "#22335A", 0.16, 0.14
        photo_overlay = 0.30
    else:
        bg0, bg1 = "#FAF6F0", "#F3ECE3"
        ink, ink2, muted, accent = "#162447", "#33496B", "#5E6E86", "#D9601A"
        dot, glow_orange, glow_blue = "#E4D8CB", 0.10, 0.08
        photo_overlay = 0.0

    accent_name = "#FF8A45" if dark else "#D9601A"
    overlay_rect = (
        f'<rect x="1060" y="0" width="540" height="420" fill="{bg0}" opacity="{photo_overlay}"/>'
        if photo_overlay
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="420" viewBox="0 0 1600 420" role="img" aria-label="{NAME}, consultant SRE et DevSecOps chez Techsys à Lille">
<defs>
<style>{FONT_CSS}</style>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{bg0}"/>
  <stop offset="1" stop-color="{bg1}"/>
</linearGradient>
<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">
  <circle cx="2" cy="2" r="1.7" fill="{dot}"/>
</pattern>
<radialGradient id="glowO" cx="0" cy="1" r="1">
  <stop offset="0" stop-color="{ACCENT}" stop-opacity="{glow_orange}"/>
  <stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>
</radialGradient>
<radialGradient id="glowB" cx="1" cy="0" r="1">
  <stop offset="0" stop-color="#478AC9" stop-opacity="{glow_blue}"/>
  <stop offset="1" stop-color="#478AC9" stop-opacity="0"/>
</radialGradient>
<linearGradient id="fade" x1="1080" y1="0" x2="1360" y2="0" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#000"/>
  <stop offset="1" stop-color="#fff"/>
</linearGradient>
<mask id="photoMask" maskUnits="userSpaceOnUse" x="1060" y="0" width="540" height="420">
  <rect x="1060" y="0" width="540" height="420" fill="url(#fade)"/>
</mask>
<clipPath id="avatarClip"><circle cx="212" cy="210" r="124"/></clipPath>
</defs>

<rect width="1600" height="420" fill="url(#bg)"/>
<rect width="1600" height="420" fill="url(#dots)" opacity="0.8"/>
<rect width="900" height="420" fill="url(#glowO)"/>
<rect x="900" y="0" width="700" height="420" fill="url(#glowB)"/>

<!-- photo serveurs -->
<g mask="url(#photoMask)">
  <image href="{SERVERS}" x="1060" y="0" width="540" height="420" preserveAspectRatio="xMidYMid slice"/>
  {overlay_rect}
</g>

<!-- avatar -->
<image href="{AVATAR}" x="88" y="86" width="248" height="248" clip-path="url(#avatarClip)"/>
<circle cx="212" cy="210" r="127.5" fill="none" stroke="{ACCENT}" stroke-width="5"/>
<circle cx="212" cy="210" r="141" fill="none" stroke="{ACCENT}" stroke-width="1.5" opacity="0.35"/>

<!-- texte -->
<text x="388" y="128" font-family="'IBM Plex Mono',monospace" font-size="18" letter-spacing="2.5" fill="{accent}">{EYEBROW}</text>
<text x="388" y="202" font-family="'DM Sans',sans-serif" font-weight="700" font-size="52" fill="{ink}">Olivier <tspan fill="{accent_name}">« DaffyDuke »</tspan> Duquesne</text>
<text x="388" y="254" font-family="'DM Sans',sans-serif" font-weight="400" font-size="27" fill="{ink2}">{SUBTITLE}</text>
<text x="388" y="300" font-family="'IBM Plex Mono',monospace" font-size="19" fill="{muted}">{INFO}</text>

<!-- liseré bas -->
<rect x="0" y="412" width="150" height="8" fill="{ACCENT}"/>
<rect x="150" y="412" width="64" height="8" fill="#478AC9"/>
</svg>
"""


def banner_mobile(dark: bool) -> str:
    if dark:
        bg0, bg1 = "#0C1529", "#162447"
        ink, ink2, muted, accent = "#F5F8FC", "#C9D7EC", "#A8BAD6", "#FF8A45"
        dot, glow_orange, glow_blue = "#22335A", 0.16, 0.14
        photo_overlay = 0.30
    else:
        bg0, bg1 = "#FAF6F0", "#F3ECE3"
        ink, ink2, muted, accent = "#162447", "#33496B", "#5E6E86", "#D9601A"
        dot, glow_orange, glow_blue = "#E4D8CB", 0.10, 0.08
        photo_overlay = 0.0

    accent_name = "#FF8A45" if dark else "#D9601A"
    overlay_rect = (
        f'<rect x="0" y="392" width="720" height="168" fill="{bg0}" opacity="{photo_overlay}"/>'
        if photo_overlay
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="720" height="560" viewBox="0 0 720 560" role="img" aria-label="{NAME}, consultant SRE et DevSecOps chez Techsys à Lille">
<defs>
<style>{FONT_CSS}</style>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{bg0}"/>
  <stop offset="1" stop-color="{bg1}"/>
</linearGradient>
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">
  <circle cx="2" cy="2" r="1.5" fill="{dot}"/>
</pattern>
<radialGradient id="glowO" cx="0" cy="0.5" r="1">
  <stop offset="0" stop-color="{ACCENT}" stop-opacity="{glow_orange}"/>
  <stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>
</radialGradient>
<linearGradient id="fade" x1="0" y1="392" x2="0" y2="552" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#000"/>
  <stop offset="1" stop-color="#fff"/>
</linearGradient>
<mask id="photoMask" maskUnits="userSpaceOnUse" x="0" y="392" width="720" height="168">
  <rect x="0" y="392" width="720" height="168" fill="url(#fade)"/>
</mask>
<clipPath id="avatarClip"><circle cx="360" cy="106" r="62"/></clipPath>
</defs>

<rect width="720" height="560" fill="url(#bg)"/>
<rect width="720" height="392" fill="url(#dots)" opacity="0.8"/>
<rect width="520" height="560" fill="url(#glowO)"/>

<!-- photo serveurs -->
<g mask="url(#photoMask)">
  <image href="{SERVERS}" x="0" y="392" width="720" height="168" preserveAspectRatio="xMidYMid slice"/>
  {overlay_rect}
</g>

<!-- avatar -->
<image href="{AVATAR}" x="298" y="44" width="124" height="124" clip-path="url(#avatarClip)"/>
<circle cx="360" cy="106" r="63.75" fill="none" stroke="{ACCENT}" stroke-width="2.5"/>
<circle cx="360" cy="106" r="70.5" fill="none" stroke="{ACCENT}" stroke-width="1" opacity="0.35"/>

<!-- texte -->
<text x="360" y="214" text-anchor="middle" font-family="'IBM Plex Mono',monospace" font-size="17" letter-spacing="2" fill="{accent}">{EYEBROW}</text>
<text x="360" y="272" text-anchor="middle" font-family="'DM Sans',sans-serif" font-weight="700" font-size="44" fill="{ink}">Olivier <tspan fill="{accent_name}">« DaffyDuke »</tspan> Duquesne</text>
<text x="360" y="314" text-anchor="middle" font-family="'DM Sans',sans-serif" font-weight="400" font-size="21" fill="{ink2}">{SUBTITLE}</text>
<text x="360" y="352" text-anchor="middle" font-family="'IBM Plex Mono',monospace" font-size="14.5" fill="{muted}">{INFO}</text>

<!-- liseré bas -->
<rect x="0" y="554" width="150" height="6" fill="{ACCENT}"/>
<rect x="150" y="554" width="64" height="6" fill="#478AC9"/>
</svg>
"""


# --- badges ---------------------------------------------------------------

# largeur du texte mesurée dans Chromium avec DM Sans Bold 16px
BADGES = [
    ("mastodon", "Mastodon", 68),
    ("rss", "Le blog", 51),
    ("linkedin", "LinkedIn", 64),
    ("x", "X", 12),
    ("soundcloud", "SoundCloud", 85),
    ("flickr", "Flickr", 42),
    ("stackoverflow", "Stack Overflow", 106),
    ("wikipedia", "Wikipédia", 71),
]


def icon_path(slug: str) -> str:
    svg = (SRC / "icons" / f"{slug}.svg").read_text(encoding="utf-8")
    match = re.search(r'\bd="([^"]+)"', svg)
    if not match:
        raise ValueError(f"icône introuvable : {slug}")
    return match.group(1)


def badge(slug: str, label: str, text_width: int) -> str:
    width = 14 + 20 + 8 + text_width + 16
    d = icon_path(slug)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="38" viewBox="0 0 {width} 38" role="img" aria-label="{label}">
<style>{FONT_CSS_BADGE}</style>
<rect x="0.75" y="0.75" width="{width - 1.5}" height="36.5" rx="18.25" fill="#162447" stroke="{ACCENT}" stroke-width="1.5"/>
<svg x="14" y="9" width="20" height="20" viewBox="0 0 24 24"><path d="{d}" fill="{ACCENT}"/></svg>
<text x="42" y="24.8" font-family="'DM Sans',sans-serif" font-weight="700" font-size="16" fill="#F5F8FC">{label}</text>
</svg>
"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    badges_dir = OUT / "badges"
    badges_dir.mkdir(exist_ok=True)

    for dark, suffix in ((False, "light"), (True, "dark")):
        (OUT / f"banner-desktop-{suffix}.svg").write_text(banner_desktop(dark), encoding="utf-8")
        (OUT / f"banner-mobile-{suffix}.svg").write_text(banner_mobile(dark), encoding="utf-8")

    for slug, label, text_width in BADGES:
        name = {"aboutdotme": "aboutme"}.get(slug, slug)
        (badges_dir / f"{name}.svg").write_text(badge(slug, label, text_width), encoding="utf-8")

    print("Assets générés dans", OUT)


if __name__ == "__main__":
    main()
