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
            if url.startswith("http://www.w3.org/"):
                continue  # XML namespace identifiers, never fetched
            host = urlparse(url).hostname
            assert host == "valtas.dev", f"{p.relative_to(ROOT)}: third-party URL {url}"


# ---------------- Task 2 ----------------

def css_rules(text=None):
    """Flatten CSS into (selector, declarations, enclosing at-rule or '') tuples. Handles one level of @media."""
    text = re.sub(r"/\*.*?\*/", "", css() if text is None else text, flags=re.S)
    out, i, ctx_stack = [], 0, []
    buf = ""
    while i < len(text):
        ch = text[i]
        if ch == "{":
            head = re.sub(r"\s+", " ", buf).strip()
            buf = ""
            if head.startswith("@media") or head.startswith("@supports"):
                ctx_stack.append(head)
                i += 1
                continue
            depth, j = 1, i + 1
            while depth:
                depth += {"{": 1, "}": -1}.get(text[j], 0)
                j += 1
            out.append((head, re.sub(r"\s+", "", text[i + 1:j - 1]), ctx_stack[-1] if ctx_stack else ""))
            i = j
            continue
        if ch == "}":
            if ctx_stack:
                ctx_stack.pop()
            buf = ""
        elif ch == ";" and not ctx_stack and buf.strip().startswith("@"):
            buf = ""
        else:
            buf += ch
        i += 1
    return out


TOKENS = {
    "--bg": "#0a0f14", "--surface": "#101820", "--line": "#1e2a36", "--grid": "#141d26",
    "--grid-hot": "#24384a", "--ink": "#e6eef5", "--soft": "#a9bccb", "--mute": "#6f8597",
    "--mint": "#4fe0b5", "--mint-dim": "rgba(79,224,181,.14)",
}


def test_tokens():
    root = [d for s, d, ctx in css_rules() if s == ":root" and not ctx]
    assert root, "no top-level :root rule"
    decls = "".join(root)
    for name, value in TOKENS.items():
        assert f"{name}:{value};" in decls + ";", f":root missing {name}:{value}"


def test_hex_only_in_root():
    for sel, decls, ctx in css_rules():
        if sel == ":root":
            continue
        hexes = re.findall(r"#[0-9a-fA-F]{3,8}\b", decls)
        if sel == "h1" and hexes == ["#fff"]:
            continue
        assert not hexes, f"hard-coded color {hexes} in {sel!r}"


def test_hiding_only_under_js():
    for sel, decls, ctx in css_rules():
        if "prefers-reduced-motion" in ctx:
            continue
        if re.search(r"opacity:0(;|$|!)", decls) or "stroke-dashoffset:1" in decls:
            for part in sel.split(","):
                part = part.strip()
                # Hover-only decoration (pseudo-elements, the aria-hidden card arrow) is not content.
                if "::" in part or part.endswith(".arrow"):
                    continue
                assert part.startswith(".js "), f"{part!r} hides content without html.js"


def test_reduced_motion_block():
    rm = [(s, d) for s, d, ctx in css_rules() if re.sub(r"\s", "", ctx) == "@media(prefers-reduced-motion:reduce)"]
    assert rm, "no @media (prefers-reduced-motion:reduce) block"
    joined = " ".join(d for _, d in rm)
    assert "animation:none" in joined and "transition:none" in joined, "reduced motion must disable animation and transition"
    assert any(".halo" in s and "opacity:.25" in d for s, d in rm), "reduced motion must show .halo at opacity .25"


def test_hover_guarded():
    for sel, decls, ctx in css_rules():
        if ":hover" in sel:
            assert re.sub(r"\s", "", ctx) == "@media(hover:hover)", f"{sel!r} hover not inside @media (hover:hover)"


# ---------------- Task 3 ----------------

def js():
    return (ROOT / "assets/js/site.js").read_text(encoding="utf-8")


def test_js_syntax():
    src = js()
    node = shutil.which("node")
    if not node:
        print("  note: node not found, test_js_syntax only checked the file exists")
        return
    r = subprocess.run([node, "--check", str(ROOT / "assets/js/site.js")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr.strip()
    assert src.strip(), "site.js is empty"


def test_js_mouse_only():
    src = js()
    assert "pointerType" in src and "'mouse'" in src, "grid glow must be limited to mouse pointers"


def test_js_reduced_motion():
    """Each page's head script sets html.js (the only thing site.js animates under) only when motion is allowed."""
    assert "root.classList.contains('js')" in js(), "site.js must only animate under html.js"
    for p in published("*.html") + [ROOT / "tools/_template/index.html"]:
        head = p.read_text(encoding="utf-8").split("</head>")[0]
        assert re.search(r"if\(!matchMedia\('\(prefers-reduced-motion: reduce\)'\)\.matches\)\{[^}]*classList\.add\('js'\)", head), \
            f"{p.relative_to(ROOT)}: html.js is not gated on prefers-reduced-motion"


# ---------------- Task 4 ----------------

def test_pages_link_shared_assets():
    for p in published("*.html"):
        tags = page(p).tags
        assert any(t == "link" and a.get("rel") == "stylesheet" and a.get("href") == "/assets/css/site.css" for t, a in tags), \
            f"{p.relative_to(ROOT)} does not link /assets/css/site.css"
        assert any(t == "script" and a.get("src") == "/assets/js/site.js" and "defer" in a for t, a in tags), \
            f"{p.relative_to(ROOT)} does not load /assets/js/site.js with defer"


def test_one_cursor():
    for p in published("*.html"):
        pg = page(p)
        n = sum("cursor" in pg.classes(a) for _, a in pg.tags)
        assert n == 1, f"{p.relative_to(ROOT)} has {n} cursors, needs exactly 1"


class Cards(HTMLParser):
    """Records, for each .card, its tag and whether an .arrow sits inside it."""

    def __init__(self, text):
        super().__init__()
        self.stack, self.cards = [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class", "") or ""
        if "card" in cls.split():
            self.cards.append({"tag": tag, "arrow": False})
            self.stack.append((tag, len(self.cards) - 1))
        elif self.stack:
            self.stack.append((tag, None))
            if "arrow" in cls.split():
                card = next(i for _, i in reversed(self.stack) if i is not None)
                self.cards[card]["arrow"] = True

    def handle_endtag(self, tag):
        while self.stack:
            t, _ = self.stack.pop()
            if t == tag:
                break


def test_cards():
    for p in published("*.html"):
        for c in Cards(p.read_text(encoding="utf-8")).cards:
            if c["tag"] == "a":
                assert c["arrow"], f"{p.relative_to(ROOT)}: a linked card has no arrow"
            else:
                assert not c["arrow"], f"{p.relative_to(ROOT)}: a card that links nowhere shows an arrow"


PAGES = {"https://valtas.dev/": "index.html",
         "https://valtas.dev/cv/": "cv/index.html",
         "https://valtas.dev/results/support-not-curvature/": "results/support-not-curvature/index.html"}


def ids_of(rel):
    return {a.get("id") for _, a in page(ROOT / rel).tags if a.get("id")}


def test_home_content():
    text = (ROOT / "index.html").read_text(encoding="utf-8")
    for needle in ("Vasili Valtas", "Prof. Julien Panetier", "on a team", "mailto:vasili@valtas.dev", "TPSSh",
                   "Support, not curvature", 'href="/cv/"', 'href="/results/support-not-curvature/"'):
        assert needle in text, f"index.html is missing {needle!r}"
    ids = ids_of("index.html")
    for name in ("projects", "about", "contact"):
        assert name in ids, f"home section id {name} missing"
    for name in ("results", "education", "skills"):
        assert name not in ids, f"#{name} belongs on its own page now, not the home page"


def test_cv_page():
    text = (ROOT / "cv/index.html").read_text(encoding="utf-8")
    for needle in ("Computational Chemistry concentration", "STEM Nova", "mailto:vasili@valtas.dev"):
        assert needle in text, f"cv page is missing {needle!r}"
    ids = ids_of("cv/index.html")
    for name in ("education", "experience", "skills", "honors", "service", "contact"):
        assert name in ids, f"cv page section id {name} missing"


def test_results_page():
    rel = "results/support-not-curvature/index.html"
    text = (ROOT / rel).read_text(encoding="utf-8")
    for needle in ("Any carbon support helps", "mailto:vasili@valtas.dev"):
        assert needle in text, f"results page is missing {needle!r}"
    table = re.search(r'<table class="sr-only">(.*?)</table>', text, re.S)
    assert table and len(re.findall(r"<td>", table.group(1))) == 10, "results page needs the sr-only table with 5 data rows"


def test_page_meta():
    for url, rel in PAGES.items():
        tags = page(ROOT / rel).tags
        meta = {a.get("property") or a.get("name"): a.get("content") for t, a in tags if t == "meta"}
        canon = [a.get("href") for t, a in tags if t == "link" and a.get("rel") == "canonical"]
        assert canon == [url], f"{rel}: canonical should be {url}, got {canon}"
        assert "<title>" in (ROOT / rel).read_text(encoding="utf-8"), f"{rel}: no <title>"
        for key in ("description", "og:title", "og:description"):
            assert meta.get(key), f"{rel}: missing {key}"
        assert meta.get("og:url") == url, f"{rel}: og:url should be {url}"


def test_internal_anchors_resolve():
    home_ids = ids_of("index.html")
    for p in published("*.html"):
        rel = str(p.relative_to(ROOT))
        own = ids_of(rel)
        for _, a in page(p).tags:
            href = a.get("href", "")
            if href.startswith("#") and len(href) > 1:
                assert href[1:] in own, f"{rel}: link {href} points at no id on the page"
            elif href.startswith("/#"):
                assert href[2:] in home_ids, f"{rel}: link {href} points at no id on the home page"


def test_no_thesis_numbers():
    """Unpublished thesis work is described in general terms only: no energies or other results in its card.
    (Mechanism-specific words are blocked by the owner's local pre-push hook, so they aren't listed in this public file.)"""
    text = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<div class="card" id="thesis">(.*?)</div>', text, re.S)
    assert m, "thesis card (id=thesis) not found"
    for unit in ("kcal", "eV", "Å", "kJ", "%"):
        assert unit not in m.group(1), f"thesis card mentions {unit!r}: keep it general"


def test_meta():
    meta = {a.get("property") or a.get("name"): a.get("content") for t, a in page(ROOT / "index.html").tags if t == "meta"}
    for key in ("og:title", "og:description", "og:url"):
        assert meta.get(key), f"missing {key}"
    assert meta.get("og:image") == "https://valtas.dev/assets/og.png", "og:image wrong"
    assert meta.get("twitter:card") == "summary_large_image", "twitter:card wrong"


# ---------------- Task 5 ----------------

def test_404():
    text = (ROOT / "404.html").read_text(encoding="utf-8")
    assert "no such file or directory" in text, "404 page lacks the error line"
    assert 'href="/"' in text, "404 page has no link home"


def test_og_png():
    import struct
    data = (ROOT / "assets/og.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "og.png is not a PNG"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (1200, 630), f"og.png is {w}x{h}, needs 1200x630"


def test_template_exists():
    text = (ROOT / "tools/_template/index.html").read_text(encoding="utf-8")
    assert re.search(r'vasili@valtas:~\$</span>\s*<span class="cmd"[^>]*>\./', text), "template prompt ./<tool> missing"
    assert "<!-- TOOL:" in text, "template has no <!-- TOOL: --> edit markers"


# ---------------- Task 6 (found in phone screenshots) ----------------

def test_prompt_command_kept_together():
    """A long command like `cat where-im-headed.txt` must move to its own line, not split at a hyphen."""
    assert any(sel == ".prompt .cmd" and "display:inline-block" in d for sel, d, ctx in css_rules()), \
        ".prompt .cmd must be inline-block"


def test_short_home_only_on_small_phones():
    """~/valtas.dev fits at 375-390px; only shorten it below that."""
    ctxs = [ctx for sel, d, ctx in css_rules() if sel == "nav.site .home span" and "display:none" in d]
    assert ctxs, "no rule shortens the home link"
    rem = float(re.search(r"max-width:\s*([\d.]+)rem", ctxs[0]).group(1))
    assert rem * 16 < 375, f"home link shortens below {rem * 16:.0f}px, should be under 375px"


# ---------------- review fixes ----------------

def specificity(sel):
    """(ids, classes+attrs+pseudo-classes, elements) for one simple CSS selector."""
    sel = re.sub(r"::[\w-]+", " E", sel)
    ids = len(re.findall(r"#[\w-]+", sel))
    cls = len(re.findall(r"\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+", sel))
    els = len(re.findall(r"(?:^|[\s>+~])([a-zA-Z][\w-]*|E)", sel))
    return (ids, cls, els)


def test_card_hover_lift_wins():
    """Review #1: the stagger rule's transform:none must not beat the hover lift for JS visitors."""
    rules = css_rules()
    resting = [(specificity(p.strip()), i) for i, (s, d, ctx) in enumerate(rules) for p in s.split(",")
               if "transform:none" in d and ".card" in p and ":hover" not in p and ".empty" not in p]
    lifts = [(specificity(p.strip()), i) for i, (s, d, ctx) in enumerate(rules) for p in s.split(",")
             if "translateY(-3px)" in d and ":hover" in p and ".card" in p]
    assert lifts, "no card hover lift rule"
    best = max(lifts)
    for spec, i in resting:
        assert best > (spec, i), f"a resting card rule with specificity {spec} overrides the hover lift {best[0]}"


def test_script_fallback():
    """Review #2: if site.js fails or never arrives, html.js must come off so nothing stays hidden."""
    pages = published("*.html") + [ROOT / "tools/_template/index.html"]
    for p in pages:
        text = p.read_text(encoding="utf-8")
        tag = re.search(r'<script src="/assets/js/site.js"[^>]*>', text)
        assert tag and "onerror=" in tag.group(0) and "classList.remove('js')" in tag.group(0), \
            f"{p.relative_to(ROOT)}: site.js tag has no onerror fallback"
        assert "dataset.motion" in text, f"{p.relative_to(ROOT)}: no timeout fallback for a site.js that never runs"


# ---------------- screen readers ----------------

VOID = {"meta", "link", "input", "br", "img", "hr", "source", "area", "base", "col", "embed", "wbr"}


class A11y(HTMLParser):
    """Tracks, for every element, whether it sits inside aria-hidden="true", and collects .sr-only text per heading."""

    def __init__(self, text):
        super().__init__()
        self.stack = []          # (tag, attrs, hidden)
        self.elements = []       # (tag, attrs, hidden)
        self.headings = []       # dicts: tag, attrs, sr_text
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        hidden = (self.stack[-1][2] if self.stack else False) or a.get("aria-hidden") == "true"
        self.elements.append((tag, a, hidden))
        if tag in ("h1", "h2") and "prompt" in a.get("class", "").split():
            self.headings.append({"tag": tag, "attrs": a, "sr_text": ""})
        if tag not in VOID:
            self.stack.append((tag, a, hidden))

    def handle_startendtag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        hidden = (self.stack[-1][2] if self.stack else False) or a.get("aria-hidden") == "true"
        self.elements.append((tag, a, hidden))

    def handle_endtag(self, tag):
        while self.stack:
            if self.stack.pop()[0] == tag:
                break

    def handle_data(self, data):
        in_heading = any(t in ("h1", "h2") and "prompt" in at.get("class", "").split() for t, at, _ in self.stack)
        in_sr = any("sr-only" in at.get("class", "").split() for _, at, _ in self.stack)
        if in_heading and in_sr and self.headings:
            self.headings[-1]["sr_text"] += data


def a11y_pages():
    return published("*.html") + [ROOT / "tools/_template/index.html"]


def test_home_link_named():
    for p in a11y_pages():
        for tag, a, _ in A11y(p.read_text(encoding="utf-8")).elements:
            if tag == "a" and "home" in a.get("class", "").split():
                assert "home" in a.get("aria-label", "").lower(), f"{p.relative_to(ROOT)}: home link has no aria-label (reads as '~/')"


def test_terminal_text_hidden_from_screen_readers():
    """Prompts, typed text and the cursor are decoration: screen readers get plain text instead."""
    for p in a11y_pages():
        for tag, a, hidden in A11y(p.read_text(encoding="utf-8")).elements:
            cls = a.get("class", "").split()
            if {"ps", "cmd", "cursor"} & set(cls) or "data-type" in a:
                assert hidden, f"{p.relative_to(ROOT)}: <{tag} class={a.get('class')!r}> is read aloud; wrap it in aria-hidden"


def test_prompt_headings_have_names():
    for p in a11y_pages():
        heads = A11y(p.read_text(encoding="utf-8")).headings
        assert heads, f"{p.relative_to(ROOT)}: no prompt heading"
        for h in heads:
            assert h["sr_text"].strip(), f"{p.relative_to(ROOT)}: a prompt heading has no .sr-only name"


def test_sr_only_defined():
    rule = [d for s, d, ctx in css_rules() if s == ".sr-only"]
    assert rule and "position:absolute" in rule[0] and "clip" in rule[0], ".sr-only must visually hide but keep text readable"


def test_nav_hint_silent():
    rule = [d for s, d, ctx in css_rules() if s == "nav.site .links a::before"]
    assert rule and 'content:"./"/""' in rule[0], 'the ./ hover hint needs empty alt text: content:"./" / ""'


# ---------------- molecule chemistry ----------------

def molecule_bonds(path):
    """Read the CoPc bond path: returns (atoms, sigma bonds, double bonds) in the path's own coordinates.
    Sigma bonds join two atoms (points shared by 2+ segments). Any other segment is a double bond's second
    line, matched to the sigma bond it runs parallel to (nearest midpoint)."""
    text = path.read_text(encoding="utf-8")
    d = re.search(r'<path class="bonds" d="([^"]+)"', text).group(1)
    segs = [tuple(round(v, 1) for v in map(float, re.findall(r"-?[\d.]+", m))) for m in re.findall(r"M[^M]+", d)]
    pts = {}
    for x1, y1, x2, y2 in segs:
        for pt in ((x1, y1), (x2, y2)):
            pts[pt] = pts.get(pt, 0) + 1
    atoms = {pt for pt, n in pts.items() if n >= 2}
    sigma, extra = [], []
    for x1, y1, x2, y2 in segs:
        (sigma if (x1, y1) in atoms and (x2, y2) in atoms else extra).append(((x1, y1), (x2, y2)))
    mid = lambda b: ((b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2)
    doubles = []
    for line in extra:
        m = mid(line)
        doubles.append(min(sigma, key=lambda b: (mid(b)[0] - m[0]) ** 2 + (mid(b)[1] - m[1]) ** 2))
    return atoms, sigma, doubles


def test_molecule_is_valid_kekule():
    """Cobalt phthalocyanine: each C and each meso N has exactly one double bond; exactly two of the
    four inner (pyrrole) N carry one (the other two are the anionic N bound to Co)."""
    atoms, sigma, doubles = molecule_bonds(ROOT / "index.html")
    assert len(atoms) == 40 and len(sigma) == 48, f"expected the 40-atom, 48-bond Pc ligand, got {len(atoms)}/{len(sigma)}"
    pyrrole_n = {(65.3, 0.0), (-65.3, 0.0), (0.0, 65.3), (0.0, -65.3)}
    count = {a: 0 for a in atoms}
    for a, b in doubles:
        count[a] += 1
        count[b] += 1
    for a, n in count.items():
        if a in pyrrole_n:
            assert n <= 1, f"pyrrole N {a} has {n} double bonds"
        else:
            assert n == 1, f"atom {a} has {n} double bonds, needs exactly 1"
    assert sum(count[a] for a in pyrrole_n) == 2, "exactly two pyrrole N should carry a C=N double bond"


# ---------------- search engines ----------------

def test_sitemap():
    import xml.etree.ElementTree as ET
    root = ET.parse(ROOT / "sitemap.xml").getroot()
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in root.findall("s:url/s:loc", ns)]
    assert locs == list(PAGES), f"sitemap should list {list(PAGES)}, got {locs}"
    for url in root.findall("s:url", ns):
        lastmod = url.find("s:lastmod", ns)
        assert lastmod is not None and re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod.text), "each url needs a YYYY-MM-DD lastmod"


def test_robots():
    text = (ROOT / "robots.txt").read_text()
    assert "Sitemap: https://valtas.dev/sitemap.xml" in text, "robots.txt must point at the sitemap"
    assert re.search(r"^User-agent: \*$", text, re.M) and not re.search(r"^Disallow: /\s*$", text, re.M), \
        "robots.txt must not block the site"


def nav_links(path):
    """The nav's section links, with any leading '/' dropped (other pages link to /#projects)."""
    links = re.search(r'<nav class="site">.*?<div class="links">(.*?)</div>', path.read_text(encoding="utf-8"), re.S).group(1)
    return [h.lstrip("/") for h in re.findall(r'href="([^"]+)"', links)]


def test_nav_same_everywhere():
    """Every page, including the tool template, shows the home page's nav links."""
    home = nav_links(ROOT / "index.html")
    for rel in ("404.html", "tools/_template/index.html", "cv/index.html", "results/support-not-curvature/index.html"):
        assert nav_links(ROOT / rel) == home, f"{rel} nav {nav_links(ROOT / rel)} differs from home {home}"


# ---------------- privacy ----------------

# US phone formats: area code in parentheses, dashes or dots throughout, or a +1 prefix. Three numbers separated only
# by spaces (screen widths in tests/screenshots.sh) are not treated as a phone.
PHONE = re.compile(r"(?<![\w.])(?:\(\d{3}\)\s?\d{3}[ .-]\d{4}|\d{3}([.-])\d{3}\1\d{4}|\+1[ .-]?\d{3}[ .-]\d{3}[ .-]\d{4})(?![\w.])")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
ALLOWED_EMAIL_DOMAINS = {"valtas.dev", "users.noreply.github.com"}


def tracked_text_files():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    for name in out.decode().split("\0"):
        p = ROOT / name
        if name and p.suffix not in {".woff2", ".png"} and p.is_file():
            yield p


def test_no_private_contact_info():
    """The repo is public: no phone numbers, and no email address except @valtas.dev, in any tracked file."""
    for p in tracked_text_files():
        text = p.read_text(encoding="utf-8", errors="replace")
        m = PHONE.search(text)
        assert not m, f"{p.relative_to(ROOT)}: looks like a phone number: {m.group()!r}"
        for m in EMAIL.finditer(text):
            assert m.group(1).lower() in ALLOWED_EMAIL_DOMAINS, \
                f"{p.relative_to(ROOT)}: email address outside valtas.dev: {m.group()!r}"


SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"            # SSH / TLS private keys
    r"|AKIA[0-9A-Z]{16}"                              # AWS access key id
    r"|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{22,}"  # GitHub tokens
    r"|sk-ant-[\w-]{20,}|sk-[\w-]{32,}"               # Anthropic / OpenAI keys
    r"|AIza[\w-]{35}"                                 # Google API key
    r"|xox[baprs]-[A-Za-z0-9-]{10,}"                  # Slack token
    r"""|(?:api[_-]?key|secret|token|passw(?:or)?d)["']?\s*[:=]\s*["'][^"'\s]{12,}""",  # key = "long literal"
    re.I)
SECRET_FILE = re.compile(r"(^|/)(\.env(\..*)?|.*\.pem|.*\.key|id_rsa.*|id_ed25519.*|credentials\.json|\.npmrc|\.netrc)$")


def test_no_secrets():
    """No API keys, tokens, private keys or .env-style files in the public repo."""
    for p in tracked_text_files():
        rel = str(p.relative_to(ROOT))
        assert not SECRET_FILE.search(rel), f"{rel}: secrets-type file is tracked; untrack it and add it to .gitignore"
        m = SECRET.search(p.read_text(encoding="utf-8", errors="replace"))
        assert not m, f"{rel}: looks like a secret: {m.group()[:12]}…"


def test_gitignore_blocks_secret_files():
    ignore = (ROOT / ".gitignore").read_text()
    for pattern in (".env", ".env.*", "*.pem", "*.key"):
        assert re.search(rf"^{re.escape(pattern)}$", ignore, re.M), f".gitignore should list {pattern}"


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
