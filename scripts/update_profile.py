#!/usr/bin/env python3
"""Met à jour les parties vivantes du profil GitHub de DaffyDuke.

- les derniers billets de L'Imp'Rock Scénette (flux RSS SPIP) dans README.md ;
- les cartes de statistiques assets/stats-{light,dark}.svg (API GitHub) ;
- l'horodatage de dernière mise à jour dans README.md.

Bibliothèque standard uniquement. En cas d'échec réseau, rien n'est modifié.
"""

from __future__ import annotations

import base64
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "tools" / "src" / "fonts"
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

GITHUB_USER = "DaffyDuke"
API = "https://api.github.com"
FEED_URL = "https://www.coincoin.fr.eu.org/spip.php?page=backend"
PARIS = ZoneInfo("Europe/Paris")
USER_AGENT = "DaffyDuke-profile/1.0 (+https://github.com/DaffyDuke)"

MOIS = (
    "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc.",
)

LANG_COLORS = {
    "CSS": "#563D7C",
    "TypeScript": "#3178C6",
    "JavaScript": "#E8C547",
    "Shell": "#89E051",
    "Vim Script": "#199F4B",
    "HTML": "#E34C26",
    "Python": "#3572A5",
    "Go": "#00ADD8",
    "Perl": "#0298C3",
    "Makefile": "#427819",
    "Ruby": "#9B1C31",
}
LANG_ORDER = tuple(LANG_COLORS)
OTHER_LANG_COLOR = "#8B98AD"

THEMES = {
    "light": {
        "bg": "#FBF7F2",
        "border": "#E8DCCD",
        "ink": "#162447",
        "ink2": "#33496B",
        "muted": "#5E6E86",
        "faint": "#7F8C9C",
        "accent": "#D9601A",
        "divider": "#E8DCCD",
        "track": "#EDE4D9",
    },
    "dark": {
        "bg": "#101B34",
        "border": "#263A63",
        "ink": "#F5F8FC",
        "ink2": "#C9D7EC",
        "muted": "#9DB0CC",
        "faint": "#7D90AE",
        "accent": "#FF8A45",
        "divider": "#263A63",
        "track": "#1B2B4C",
    },
}


# --- réseau ---------------------------------------------------------------


def http_get(url: str, accept: str | None = None, attempts: int = 2) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API):
        headers["Authorization"] = f"Bearer {token}"
        headers["X-GitHub-Api-Version"] = "2022-11-28"

    last_error: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            last_error = RuntimeError(f"GET {url} -> HTTP {exc.code} {exc.reason}")
            if exc.code < 500 and exc.code != 429:
                break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = RuntimeError(f"GET {url} -> {exc}")
        if attempt + 1 < attempts:
            time.sleep(2)
    raise last_error or RuntimeError(f"GET {url} -> échec inconnu")


def api(path: str):
    raw = http_get(API + path, accept="application/vnd.github+json")
    return json.loads(raw)


def api_list(path: str) -> list:
    items: list = []
    page = 1
    separator = "&" if "?" in path else "?"
    while True:
        chunk = api(f"{path}{separator}per_page=100&page={page}")
        items.extend(chunk)
        if len(chunk) < 100:
            return items
        page += 1


# --- dates ----------------------------------------------------------------


def fr_date(moment: datetime) -> str:
    return f"{moment.day} {MOIS[moment.month - 1]} {moment.year}"


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def format_int(value: int) -> str:
    return f"{value:,}".replace(",", "\u202f")


# --- statistiques GitHub --------------------------------------------------


def collect_stats() -> dict:
    user = api(f"/users/{GITHUB_USER}")
    repos = api_list(f"/users/{GITHUB_USER}/repos?type=owner&sort=updated")
    events = api(f"/users/{GITHUB_USER}/events/public?per_page=1")

    counts: dict[str, int] = {}
    for repo in repos:
        language = repo.get("language")
        if language:
            counts[language] = counts.get(language, 0) + 1

    ranked = sorted(
        counts,
        key=lambda lang: (-counts[lang], LANG_ORDER.index(lang) if lang in LANG_ORDER else 99, lang.lower()),
    )
    top = sorted(ranked[:5], key=lambda lang: LANG_ORDER.index(lang) if lang in LANG_ORDER else 99)
    segments = [(lang, counts[lang]) for lang in top]
    others = sum(counts.values()) - sum(count for _, count in segments)
    if others:
        segments.append(("autres", others))

    last_activity = None
    if events:
        last_activity = parse_iso(events[0]["created_at"])
    else:
        pushed = [parse_iso(repo["pushed_at"]) for repo in repos if repo.get("pushed_at")]
        if pushed:
            last_activity = max(pushed)

    return {
        "repos": int(user["public_repos"]),
        "gists": int(user["public_gists"]),
        "followers": int(user["followers"]),
        "stars": sum(int(repo.get("stargazers_count", 0)) for repo in repos),
        "forks": sum(1 for repo in repos if repo.get("fork")),
        "segments": segments,
        "typed_total": sum(counts.values()),
        "last_activity": fr_date(last_activity.astimezone(PARIS)) if last_activity else None,
    }


# --- carte de statistiques SVG -------------------------------------------


def font_css() -> str:
    rules = []
    for family, weight, filename in (
        ("DM Sans", 400, "DMSans-Regular.woff2"),
        ("DM Sans", 700, "DMSans-Bold.woff2"),
        ("IBM Plex Mono", 400, "IBMPlexMono-Regular.woff2"),
    ):
        encoded = base64.b64encode((FONTS_DIR / filename).read_bytes()).decode("ascii")
        rules.append(
            f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{encoded}) format('woff2');}}"
        )
    return "".join(rules)


def stats_svg(stats: dict, theme: str, fonts: str) -> str:
    palette = THEMES[theme]
    c = palette
    sans = "font-family=\"'DM Sans',sans-serif\""
    mono = "font-family=\"'IBM Plex Mono',monospace\""

    columns = (60, 330, 600, 870)
    numbers = (
        format_int(stats["repos"]),
        format_int(stats["gists"]),
        format_int(stats["followers"]),
        format_int(stats["stars"]),
    )
    labels = ("DÉPÔTS PUBLICS", "GISTS PUBLICS", "FOLLOWERS", "ÉTOILES REÇUES")
    forks = stats["forks"]
    captions = (
        f"dont {forks} forks assumés" if forks else "tout faits maison",
        "pense-bêtes & one-liners",
        "merci à vous",
        "la hype, doucement" if stats["stars"] < 20 else "la hype, sérieusement",
    )

    blocks = []
    for x, number, label, caption in zip(columns, numbers, labels, captions):
        blocks.append(
            f'<text x="{x}" y="154" {sans} font-weight="700" font-size="58" fill="{c["ink"]}">{number}</text>'
            f'<text x="{x}" y="184" {sans} font-weight="700" font-size="15.5" letter-spacing="1.2" fill="{c["muted"]}">{xml_escape(label)}</text>'
            f'<text x="{x}" y="207" {sans} font-weight="400" font-size="14.5" fill="{c["faint"]}">{xml_escape(caption)}</text>'
        )

    bar_x, bar_y, bar_width, bar_height = 60, 276, 1080, 12
    total = max(stats["typed_total"], 1)
    cursor = float(bar_x)
    bar_parts = []
    legend_parts = []
    for index, (name, count) in enumerate(stats["segments"]):
        color = LANG_COLORS.get(name, OTHER_LANG_COLOR)
        width = bar_width * count / total
        bar_parts.append(
            f'<rect x="{cursor:.2f}" y="{bar_y}" width="{width:.2f}" height="{bar_height}" '
            f'fill="{color}" stroke="{c["bg"]}" stroke-width="1.5"/>'
        )
        cursor += width
        lx = bar_x + index * 180
        legend_parts.append(
            f'<circle cx="{lx + 5}" cy="306" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 18}" y="311" {sans} font-weight="400" font-size="14.5" fill="{c["ink2"]}">{xml_escape(f"{name} {count}")}</text>'
        )

    meta = (
        f"dernière activité publique : {stats['last_activity']}"
        if stats["last_activity"]
        else "aucune activité publique récente"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="330" viewBox="0 0 1200 330" role="img" aria-label="Statistiques GitHub de DaffyDuke">
<style>{fonts}</style>
<rect x="1" y="1" width="1198" height="328" rx="24" fill="{c["bg"]}" stroke="{c["border"]}" stroke-width="2"/>
<circle cx="46" cy="52" r="6" fill="{c["accent"]}"/>
<circle cx="66" cy="52" r="6" fill="#478AC9"/>
<circle cx="86" cy="52" r="6" fill="{c["muted"]}" opacity="0.55"/>
<text x="108" y="58" {mono} font-size="18" fill="{c["accent"]}">$ github-stats --user DaffyDuke</text>
<text x="1152" y="58" text-anchor="end" {mono} font-size="14.5" fill="{c["muted"]}">{xml_escape(meta)}</text>
<line x1="40" y1="84" x2="1160" y2="84" stroke="{c["divider"]}" stroke-width="1.5"/>
{"".join(blocks)}
<line x1="40" y1="232" x2="1160" y2="232" stroke="{c["divider"]}" stroke-width="1.5"/>
<text x="60" y="262" {sans} font-weight="700" font-size="13.5" letter-spacing="1.2" fill="{c["muted"]}">LANGAGES PRINCIPAUX (PAR DÉPÔT)</text>
<text x="1140" y="262" text-anchor="end" {sans} font-weight="400" font-size="14" fill="{c["faint"]}">{stats["typed_total"]} dépôts avec un langage</text>
<defs><clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="{bar_height}" rx="6"/></clipPath></defs>
<rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="{bar_height}" rx="6" fill="{c["track"]}"/>
<g clip-path="url(#barClip)">{"".join(bar_parts)}</g>
{"".join(legend_parts)}
</svg>
"""


# --- flux du blog ---------------------------------------------------------


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chunks: list[str] = []

    def handle_data(self, data: str) -> None:
        self.chunks.append(data)


JUNK_RE = re.compile(
    r"(estimated reading time\s*:\s*(?:<\s*1|\d+)\s*min\.?|[-–—]+\s*(?:Permalien|6-\s*Webographie))",
    re.IGNORECASE,
)


def plain_text(fragment: str) -> str:
    parser = _TextExtractor()
    parser.feed(fragment)
    parser.close()
    return re.sub(r"\s+", " ", "".join(parser.chunks)).strip()


def clean_inline(text: str) -> str:
    text = plain_text(html.unescape(text))
    text = JUNK_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip(" -–—·|")


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:–—-")
    return cut + "…"


def first_sentence(text: str, limit: int) -> str:
    match = re.match(r"(.+?\.)(?:\s|$)", text)
    candidate = match.group(1) if match else text
    return truncate(candidate, limit)


def parse_feed_date(value: str | None) -> datetime | None:
    if not value:
        return None
    value = value.strip()
    try:
        parsed = parse_iso(value)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo("UTC"))
    return parsed.astimezone(PARIS)


def collect_billets(limit: int = 5) -> list[tuple[str, str, datetime | None]]:
    raw = http_get(FEED_URL, accept="application/rss+xml, application/xml;q=0.9")
    raw = raw.lstrip(b"\xef\xbb\xbf \t\r\n")
    root = ET.fromstring(raw)

    entries: list[tuple[str, str, datetime | None]] = []
    for item in root.findall("./channel/item"):
        link = (item.findtext("link") or "").strip()
        if not link:
            continue
        title = clean_inline(item.findtext("title") or "")
        description = clean_inline(item.findtext("description") or "")
        if not title or re.fullmatch(r"Sans-titre[-\s]*\d*", title, re.IGNORECASE):
            title = first_sentence(description, 82)
        if not title:
            continue
        date_raw = item.findtext("{http://purl.org/dc/elements/1.1/}date") or item.findtext("pubDate")
        entries.append((truncate(title, 82), link, parse_feed_date(date_raw)))
        if len(entries) >= limit:
            break
    return entries


def escape_markdown(text: str) -> str:
    return re.sub(r"([\\`*_{}\[\]()<>#+!|])", r"\\\1", text)


def billets_markdown(entries: list[tuple[str, str, datetime | None]]) -> str:
    if not entries:
        return "_Le flux est momentanément muet — même les crons ont droit au repos._"
    lines = []
    for title, link, date in entries:
        when = f" — {fr_date(date)}" if date else ""
        lines.append(f"- [{escape_markdown(title)}]({link.replace(' ', '%20')}){when}")
    return "\n".join(lines)


# --- README ---------------------------------------------------------------


def replace_block(text: str, marker: str, content: str, multiline: bool = True) -> str:
    pattern = re.compile(rf"<!-- {marker}:START -->.*?<!-- {marker}:END -->", re.DOTALL)
    if not pattern.search(text):
        raise RuntimeError(f"marqueur {marker} introuvable dans README.md")
    if multiline:
        replacement = f"<!-- {marker}:START -->\n{content}\n<!-- {marker}:END -->"
    else:
        replacement = f"<!-- {marker}:START -->{content}<!-- {marker}:END -->"
    return pattern.sub(lambda _match: replacement, text)


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    try:
        stats = collect_stats()
        billets = collect_billets(limit=5)
    except Exception as exc:  # noqa: BLE001 - on veut un message clair et un code d'échec
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1

    fonts = font_css()
    for theme in ("light", "dark"):
        changed = write_if_changed(ASSETS / f"stats-{theme}.svg", stats_svg(stats, theme, fonts))
        print(f"stats-{theme}.svg : {'mis à jour' if changed else 'inchangé'}")

    now = datetime.now(PARIS)
    stamp = f"{fr_date(now)} à {now:%H}h{now:%M}"
    readme = README.read_text(encoding="utf-8")
    readme = replace_block(readme, "BILLETS", billets_markdown(billets))
    readme = replace_block(readme, "MAJ", stamp, multiline=False)
    changed = write_if_changed(README, readme)
    print(f"README.md : {'mis à jour' if changed else 'inchangé'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
