#!/usr/bin/env python3
"""Re-embed src/makedo.template.html into every bundled page.

The deployed pages (index.html and each route folder's index.html) are
self-contained bundles. Their components and runtime live in the
__bundler/manifest block and never change here; the app itself lives in
the __bundler/template block. This script swaps in the edited template.

Usage:  python3 scripts/build_bundles.py            # rebuild all pages
        python3 scripts/build_bundles.py --check    # verify they're in sync
New route folders are created from results/index.html when the template's
SLUG map names a route that has no folder yet.
"""
import json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "src" / "makedo.template.html"
BLOCK = re.compile(r'(<script type="__bundler/template">)(.*?)(</script>)', re.S)


def encode(tpl: str) -> str:
    # Matches the bundler's own encoding: raw UTF-8, with "</" escaped.
    return json.dumps(tpl, ensure_ascii=False).replace("</", "<\\u002F")


def routes(tpl: str):
    m = re.search(r"const SLUG = \{(.*?)\};", tpl)
    return [v for v in re.findall(r":\s*'([^']*)'", m.group(1)) if v]


def main():
    tpl = TEMPLATE.read_text()
    payload = encode(tpl)
    pages = [ROOT / "index.html"]
    for slug in routes(tpl):
        page = ROOT / slug / "index.html"
        if not page.exists():
            page.parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / "results" / "index.html", page)
            print("created", page.relative_to(ROOT))
        pages.append(page)

    check = "--check" in sys.argv
    stale = []
    for page in pages:
        html = page.read_text()
        m = BLOCK.search(html)
        if not m:
            sys.exit(f"no template block in {page}")
        # Keep any surrounding whitespace the file already had.
        lead = m.group(2)[: len(m.group(2)) - len(m.group(2).lstrip())]
        trail = m.group(2)[len(m.group(2).rstrip()):]
        new = html[: m.start(2)] + lead + payload + trail + html[m.end(2):]
        if new != html:
            stale.append(page)
            if not check:
                page.write_text(new)
    for p in stale:
        print(("stale " if check else "updated ") + str(p.relative_to(ROOT)))
    if check and stale:
        sys.exit(1)
    print(f"{len(pages)} pages, {len(stale)} {'stale' if check else 'changed'}")


if __name__ == "__main__":
    main()
