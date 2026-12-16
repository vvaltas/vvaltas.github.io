"""Static checks for valtas.dev. Stdlib only. Run: python3 -I tests/check_site.py"""
import re
import subprocess
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"docs", "tests", ".superpowers", ".git"}


def published(pattern):
    """Files GitHub Pages will publish: skips excluded dirs and any path part starting with '_'."""
    out = []
    for p in sorted(ROOT.rglob(pattern)):
        parts = p.relative_to(ROOT).parts
        if parts[0] in SKIP_DIRS or any(part.startswith("_") for part in parts):
            continue
        out.append(p)
    return out


class Page(HTMLParser):
    """Collects every start tag as (tag, attrs dict)."""

    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, {k: (v or "") for k, v in attrs}))

    def classes(self, attrs):
        return attrs.get("class", "").split()


def page(path):
    return Page(path.read_text(encoding="utf-8"))


def css():
    return (ROOT / "assets/css/site.css").read_text(encoding="utf-8")


def css_flat():
    return re.sub(r"\s+", "", re.sub(r"/\*.*?\*/", "", css(), flags=re.S))


# ---------------- Task 1 ----------------

def test_cname():
    assert (ROOT / "CNAME").read_text().strip() == "valtas.dev", "CNAME must be exactly valtas.dev"


def test_config_excludes():
    cfg = (ROOT / "_config.yml").read_text()
    assert "exclude:" in cfg, "no exclude: list"
    for name in ("docs", "tests", "README.md", ".superpowers"):
        assert re.search(rf"^\s*-\s*['\"]?{re.escape(name)}['\"]?\s*$", cfg, re.M), f"{name} not excluded"


def test_fonts():
    fonts = ROOT / "assets/fonts"
    for f in ("schibsted-grotesk.woff2", "jetbrains-mono-400.woff2", "jetbrains-mono-500.woff2", "jetbrains-mono-600.woff2"):
        assert (fonts / f).read_bytes()[:4] == b"wOF2", f"{f} is not WOFF2"
    for f in ("OFL-schibsted-grotesk.txt", "OFL-jetbrains-mono.txt"):
        assert (fonts / f).is_file(), f"missing {f}"


def test_root_relative_assets():
    for p in published("*.html"):
        for tag, a in page(p).tags:
            for key in ("href", "src"):
                v = a.get(key, "")
                if "assets/" in v and not v.startswith("http"):
                    assert v.startswith("/assets/"), f"{p.relative_to(ROOT)}: {key}={v!r} is not root-relative"


URL = re.compile(r"https?://[^\s\"')<>]+")


def test_no_third_party():
    for p in published("*.html") + published("*.css") + published("*.js"):
        for url in URL.findall(p.read_text(encoding="utf-8")):
            host = urlparse(url).hostname
            assert host == "valtas.dev", f"{p.relative_to(ROOT)}: third-party URL {url}"


# ---------------- runner ----------------

def main():
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
        except FileNotFoundError as e:
            failed += 1
            print(f"FAIL {name}: missing file {e.filename}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
    if failed:
        print(f"{failed} of {len(tests)} checks failed")
        sys.exit(1)
    print(f"OK {len(tests)} checks")


if __name__ == "__main__":
    main()
