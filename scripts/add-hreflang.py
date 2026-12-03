#!/usr/bin/env python3
"""Insert hreflang links (vodds.bet <-> vodds.com <-> vodds.fr) after the canonical of mapped pages.

Source: "hreflang for vodds.com, vodds.fr, vodds.bet" -> sheet vodds.bet.
The same clusters are emitted on vodds.fr (scripts/add-hreflang.py) and on
vodds.com by the vodds_main theme (functions.php) - keep all maps in sync.

Idempotent: the block between the markers is replaced on every run.
Usage: python3 scripts/add-hreflang.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BET = "https://vodds.bet/"
COM = "https://vodds.com/"
FR = "https://vodds.fr/"

# pt slug -> (vodds.com path or None, vodds.fr path).
# None = the page has no vodds.com version: only fr + pt, no x-default.
# Pages left out of the map get their block removed.
CLUSTERS = {
    "": ("", ""),
    "casas-de-apostas/": ("bookmakers/", "bookmakers/"),
    "como-usar-vodds/": (None, "comment-utiliser-vodds/"),
    "comparador-de-odds/": ("odds-scanner/", "comparateur-de-cotes/"),
    "contacto/": ("contact-us/", "contact/"),
    "pagamentos/": ("payment-policy/", "paiements/"),
    "promocoes/": ("promotions/", "promotions/"),
    "sobre-nos/": ("about-us/", "a-propos/"),
    "termos-e-condicoes/": ("terms-and-conditions/", "conditions-generales/"),
}

START, END = "<!-- hreflang:start -->", "<!-- hreflang:end -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)
CANONICAL_RE = re.compile(r'^<link rel="canonical"[^>]*>\n', re.M)


def build_block(pt_slug, paths):
    com_path, fr_path = paths
    if com_path is None:
        alts = [("fr", FR + fr_path), ("pt", BET + pt_slug)]
    else:
        alts = [
            ("en", COM + com_path),
            ("ru", COM + "ru/" + com_path),
            ("es", COM + "es/" + com_path),
            ("fr", FR + fr_path),
            ("pt", BET + pt_slug),
            ("x-default", COM + com_path),
        ]
    lines = [f'<link rel="alternate" hreflang="{lang}" href="{url}">' for lang, url in alts]
    return "\n".join([START, *lines, END]) + "\n"


def file_for(pt_slug):
    return ROOT / pt_slug / "index.html" if pt_slug else ROOT / "index.html"


def main():
    mapped = {file_for(pt_slug) for pt_slug in CLUSTERS}
    for path in sorted({*ROOT.glob("*.html"), *ROOT.glob("*/index.html")} - mapped):
        html = path.read_text(encoding="utf-8")
        if START in html:
            path.write_text(BLOCK_RE.sub("", html), encoding="utf-8")
            print(f"{path.relative_to(ROOT)}: hreflang removed")

    for pt_slug, paths in CLUSTERS.items():
        block = build_block(pt_slug, paths)
        path = file_for(pt_slug)
        html = BLOCK_RE.sub("", path.read_text(encoding="utf-8"))
        canonical = CANONICAL_RE.search(html)
        if not canonical:
            raise SystemExit(f"no canonical in {path}")
        html = html[: canonical.end()] + block + html[canonical.end():]
        path.write_text(html, encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {block.count('hreflang=')} hreflang")


if __name__ == "__main__":
    main()
