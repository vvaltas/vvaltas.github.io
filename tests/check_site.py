"""Static checks for valtas.dev. Stdlib only. Run: python3 -I tests/check_site.py"""
import html
import re
import subprocess
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"docs", "tests", ".superpowers", ".git", ".claude"}


REDIRECTS = {"valence/index.html"}  # bare forwarding pages, not site pages: see test_valence


def published(pattern):
    """Files GitHub Pages will publish: skips excluded dirs and any path part starting with '_'."""
    out = []
    for p in sorted(ROOT.rglob(pattern)):
        parts = p.relative_to(ROOT).parts
        if parts[0] in SKIP_DIRS or any(part.startswith("_") for part in parts) or "/".join(parts) in REDIRECTS:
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
    for f in ("schibsted-grotesk.woff2", "jetbrains-mono-400.woff2", "jetbrains-mono-600.woff2"):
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


# A citation link is the one allowed off-site URL: https://doi.org/... as the href of an <a>, which the browser
# never fetches on its own. Anywhere else (src, <link href>, CSS url(), ping, JS, comments) it still counts.
DOI_LINK = re.compile(r'<a\b[^>]*?\shref="(https://doi\.org/[^"\s<>]+)"', re.I)
INERT = re.compile(r"<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->", re.S | re.I)


def third_party_urls(text, kind):
    """Off-site URLs in one file's text. kind is 'html', 'css' or 'js'."""
    allowed = []
    if kind == "html":
        inert = [m.span() for m in INERT.finditer(text)]
        for m in DOI_LINK.finditer(text):
            if not any(a <= m.start() < b for a, b in inert):
                allowed.append(m.span(1))
    out = []
    for m in URL.finditer(text):
        url = m.group()
        if url.startswith("http://www.w3.org/"):
            continue  # XML namespace identifiers, never fetched
        if urlparse(url).hostname == "valtas.dev" or m.span() in allowed:
            continue
        out.append(url)
    return out


def test_third_party_rule_self_check():
    doi = "https://doi.org/10.1021/acscatal.3c05540"
    assert third_party_urls(f'<p><a href="{doi}">Harmon</a></p>', "html") == [], "a doi.org citation link should pass"
    for bad in (f'<script src="{doi}"></script>', f'<img src="{doi}" alt="">', f'<link rel="stylesheet" href="{doi}">',
                f'<a href="{doi}" ping="{doi}">x</a>', f'<a href="https://example.com/">x</a>',
                f'<div style="background:url({doi})"></div>', f'<script>document.write(\'<a href="{doi}">\')</script>',
                f'<!-- <a href="{doi}">x</a> -->', f'<iframe src="{doi}"></iframe>'):
        assert third_party_urls(bad, "html"), f"third-party check let through: {bad}"
    assert third_party_urls(f"a{{background:url({doi})}}", "css"), "doi.org in CSS must fail"
    assert third_party_urls(f'fetch("{doi}")', "js"), "doi.org in JS must fail"


def test_no_third_party():
    for p in published("*.html") + published("*.css") + published("*.js"):
        bad = third_party_urls(p.read_text(encoding="utf-8"), p.suffix.lstrip("."))
        assert not bad, f"{p.relative_to(ROOT)}: third-party URL {bad[0]}"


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


# The only rules allowed to hold literal colors: the dark tokens, and the light tokens in their three copies (one for the
# toggle's data-theme="light", one for an OS set to light with no stored choice, one for print, since paper is white whatever
# the screen theme). test_light_tokens_match keeps those in step.
LIGHT_TOGGLE = ':root[data-theme="light"]'
LIGHT_OS = (':root:not([data-theme="dark"])', "@media (prefers-color-scheme:light)")
LIGHT_PRINT = (":root", "@media print")


def is_token_block(sel, ctx):
    ctx = re.sub(r"\s", "", ctx)
    return (sel == ":root" and not ctx) or (sel == LIGHT_TOGGLE and not ctx) or \
        any(sel == s and ctx == re.sub(r"\s", "", c) for s, c in (LIGHT_OS, LIGHT_PRINT))


def test_hex_only_in_root():
    """Colors live in the token blocks only: no hex, rgb() or rgba() in any component rule."""
    for sel, decls, ctx in css_rules():
        if is_token_block(sel, ctx):
            continue
        colors = re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", decls)
        assert not colors, f"hard-coded color {colors} in {sel!r}"


def tokens(sel, ctx=""):
    """Custom properties (and color-scheme) declared by one token block, as {name: value}."""
    blocks = [d for s, d, c in css_rules() if s == sel and re.sub(r"\s", "", c) == re.sub(r"\s", "", ctx)]
    assert len(blocks) == 1, f"expected exactly one {sel!r} rule{' in ' + ctx if ctx else ''}, found {len(blocks)}"
    return dict(re.findall(r"(--[\w-]+|color-scheme):([^;]+)", blocks[0]))


THEME_NEUTRAL = {"--sans", "--mono", "--ease"}  # fonts and easing: the same in both themes


def dark_tokens():
    return tokens(":root")


def light_tokens():
    return tokens(LIGHT_TOGGLE)


def test_light_tokens_match():
    """The three light blocks (toggle, OS, print) are identical, and every dark color token has a light counterpart."""
    toggle = light_tokens()
    for where in (LIGHT_OS, LIGHT_PRINT):
        copy = tokens(*where)
        assert toggle == copy, f"light block in {where[1]} differs from {LIGHT_TOGGLE}: {set(toggle.items()) ^ set(copy.items())}"
    dark = {k for k in dark_tokens() if k not in THEME_NEUTRAL}
    assert set(toggle) == dark, f"light theme is missing {sorted(dark - set(toggle))} and has extra {sorted(set(toggle) - dark)}"
    assert dark_tokens()["color-scheme"] == "dark" and toggle["color-scheme"] == "light", "set color-scheme per theme"


def rgb(value, theme):
    """Resolve a token value (#hex, rgba(), or var(--x)) to (r, g, b, a) in 0..1."""
    value = value.strip()
    m = re.fullmatch(r"var\((--[\w-]+)\)", value)
    if m:
        return rgb(theme[m.group(1)], theme)
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", value)
    if m:
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)
    m = re.fullmatch(r"rgba\(([\d.]+),([\d.]+),([\d.]+),([\d.]+)\)", value)
    assert m, f"can't read color {value!r}"
    r, g, b, a = map(float, m.groups())
    return (r / 255, g / 255, b / 255, a)


def over(top, bottom):
    """Composite a translucent color over an opaque one."""
    a = top[3]
    return tuple(t * a + b * (1 - a) for t, b in zip(top[:3], bottom[:3])) + (1.0,)


def luminance(c):
    """WCAG 2.x relative luminance."""
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def contrast_table(theme):
    """Every text/background pair the site uses, as {(text, background): ratio}."""
    bg = rgb(theme["--bg"], theme)
    grounds = {"--bg": bg, "--surface": rgb(theme["--surface"], theme), "--card-bg": over(rgb(theme["--card-bg"], theme), bg)}
    out = {}
    for text in ("--name", "--ink", "--soft", "--mute", "--mint"):
        for ground, color in grounds.items():
            out[(text, ground)] = contrast(rgb(theme[text], theme), color)
    out[("--bg", "--mint")] = contrast(bg, rgb(theme["--mint"], theme))  # primary button and the Co label
    return out


def test_contrast():
    """WCAG AA (4.5:1) for all text, in both themes: on the page, on cards, and button text on the accent."""
    for label, theme in (("dark", dark_tokens()), ("light", light_tokens())):
        for (text, ground), ratio in contrast_table(theme).items():
            assert ratio >= 4.5, f"{label}: {text} on {ground} is {ratio:.2f}:1, needs 4.5:1"


def test_print():
    """Printing (the CV, mostly) uses the light tokens, since browsers drop backgrounds and dark-mode text would be pale
    ink on white paper. The print block also drops the toggle, the fixed grid and the halo glow, stops all motion, and
    keeps the chart's bars (backgrounds) on paper."""
    rules = [(s, d) for s, d, c in css_rules() if re.sub(r"\s", "", c) == "@mediaprint"]
    assert rules, "no @media print block"
    assert tokens(*LIGHT_PRINT) == light_tokens(), "print must use the light tokens"
    hidden = " ".join(s for s, d in rules if "display:none" in d)
    for sel in (".theme", "body::before", "body::after", ".halo"):
        assert sel in hidden, f"print must hide {sel}"
    joined = " ".join(d for _, d in rules)
    assert "animation:none" in joined and "transition:none" in joined, "print must stop animation and transition"
    assert any(".chart .bar" in s and "print-color-adjust:exact" in d for s, d in rules), "print must keep the chart bars"


def test_cv_pdf():
    """The CV page links its PDF, and the PDF says everything the page says (rebuild it with: node tests/cv_pdf.js)."""
    pdf = ROOT / "cv/vasili-valtas-cv.pdf"
    text = (ROOT / "cv/index.html").read_text(encoding="utf-8")
    assert 'href="/cv/vasili-valtas-cv.pdf"' in text, "the CV page must link the PDF"
    assert pdf.read_bytes().startswith(b"%PDF"), "the CV PDF is not a PDF"
    if not shutil.which("pdftotext"):
        print("  note: pdftotext not found, test_cv_pdf did not compare the PDF with the page")
        return
    squash = lambda s: re.sub(r"\s+", "", s)
    got = squash(subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, check=True).stdout.decode("utf-8"))
    main = re.search(r"<main>(.*)</main>", text, re.S).group(1)
    for tag, body in re.findall(r"<(h2|h3|p|span class=\"when\"|li)\b[^>]*>((?:(?!<(?:h3|p|div)\b).)*?)</(?:h2|h3|p|span|li)>", main, re.S):
        want = html.unescape(re.sub(r"<[^>]+>", "", body))
        if "vasili@valtas:" in want or want == "Download as PDF":
            continue
        assert squash(want) in got, f"the CV PDF is out of date, it lacks {want[:60]!r}. Run: node tests/cv_pdf.js"


HIDES = re.compile(r"(?:^|[;{])(display:none|visibility:hidden|opacity:0|stroke-dashoffset:1)(?=[;}!]|$)")
# Rules that may hide something without html.js, each for a stated reason. Keyed by (selector, enclosing at-rule).
HIDING_ALLOWED = {
    # The CV's name and email at the top of its printed copy; the page itself shows both elsewhere.
    (".print-only", ""): "only for paper",
    # The "./" hint before a nav link: CSS-generated decoration, shown on hover; the link text itself is never hidden.
    ("nav.site .links a::before", ""): "hover-only decoration",
    # The theme toggle does nothing without theme.js, so it is shown only under html.theme-js (test_toggle_hidden_without_js).
    ("nav.site .theme", ""): "no dead button without JS",
    # The cursor's blink keyframe: decoration, and reduced motion turns the animation off.
    ("@keyframes blink", ""): "cursor blink",
    # On the smallest phones the home link shortens to "~/"; its aria-label still names it (test_home_link_named).
    # Once the 3D model has taken over, the SVG it replaces fades out; without catalyst.js the class is never added.
    (".catalyst.live svg.mol", ""): "replaced by the canvas",
    # The browser's own disclosure triangle; a "+" replaces it.
    (".rows summary::-webkit-details-marker", ""): "replaced marker",
    # On phones the aria-hidden prompt drops "vasili@valtas:" so it fits on one line.
    (".prompt .who", "@media(max-width:48rem)"): "shorter decorative prompt",
    ("nav.site .home span", "@media(max-width:26rem)"): "short home link on small phones",
}


def test_hiding_only_under_js():
    """The page is complete without JS: anything that hides content (display:none, visibility:hidden, opacity:0, an
    undrawn bond) applies only under html.js, inside @media print, or is one of the listed exceptions."""
    for sel, decls, ctx in css_rules():
        flat_ctx = re.sub(r"\s", "", ctx)
        if "prefers-reduced-motion" in ctx or flat_ctx == "@mediaprint":
            continue
        m = HIDES.search(decls)
        if not m:
            continue
        for part in sel.split(","):
            part = part.strip()
            if part.startswith(".js ") or (part, flat_ctx) in HIDING_ALLOWED:
                continue
            assert False, f"{part!r}{' in ' + ctx if ctx else ''} hides content ({m.group(1)}) without html.js"
    for (part, ctx) in HIDING_ALLOWED:
        assert any(part in [x.strip() for x in s.split(",")] and re.sub(r"\s", "", c) == ctx for s, d, c in css_rules()), \
            f"stale exception: no rule {part!r} {ctx}"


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
    for name in ("site.js", "theme.js", "catalyst.js"):
        path = ROOT / "assets/js" / name
        assert path.read_text(encoding="utf-8").strip(), f"{name} is empty"
        node = shutil.which("node")
        if not node:
            print(f"  note: node not found, test_js_syntax only checked {name} exists")
            continue
        r = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr.strip()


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
        assert any(t == "script" and a.get("src") == "/assets/js/theme.js" and "defer" in a for t, a in tags), \
            f"{p.relative_to(ROOT)} does not load /assets/js/theme.js with defer"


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
         "https://valtas.dev/results/support-not-curvature/": "results/support-not-curvature/index.html",
         "https://valtas.dev/reviews/gallium-oxide/": "reviews/gallium-oxide/index.html",
         "https://valtas.dev/tools/": "tools/index.html"}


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
    assert "card empty" not in text, "the tools/ placeholder card is gone: add a tool's card when one exists"


def test_applying_stated():
    """Admissions readers should learn in the first line that he is applying."""
    for rel in ("index.html", "cv/index.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "applying to PhD programs for fall 2027" in text.replace("Applying", "applying"), f"{rel}: say he is applying"


def test_valence():
    """The game is a separate repository served at /Valence/. Home, the tools page and lowercase /valence all lead to it."""
    for rel in ("index.html", "tools/index.html", "404.html"):
        assert any(t == "a" and a.get("href") == "/Valence/" for t, a in page(ROOT / rel).tags), f"{rel} should link /Valence/"
    tags = page(ROOT / "valence/index.html").tags
    assert any(a.get("http-equiv") == "refresh" and a.get("content") == "0; url=/Valence/" for t, a in tags), "/valence must forward"
    assert not third_party_urls((ROOT / "valence/index.html").read_text(encoding="utf-8"), "html"), "/valence loads from elsewhere"


def test_cv_page():
    text = (ROOT / "cv/index.html").read_text(encoding="utf-8")
    for needle in ("Computational Chemistry concentration", "STEM Nova", "mailto:vasili@valtas.dev"):
        assert needle in text, f"cv page is missing {needle!r}"
    ids = ids_of("cv/index.html")
    for name in ("education", "experience", "selected-projects", "skills", "honors", "service", "contact"):
        assert name in ids, f"cv page section id {name} missing"
    hrefs = [a.get("href") for t, a in page(ROOT / "cv/index.html").tags if t == "a"]
    assert "/results/support-not-curvature/" in hrefs, "cv page should link to the results page"


def test_results_page():
    rel = "results/support-not-curvature/index.html"
    text = (ROOT / rel).read_text(encoding="utf-8")
    for needle in ("Every support I modeled helps", "mailto:vasili@valtas.dev", "about 0.2 eV", "def2-TZVP",
                   "doi.org/10.1021/acscatal.3c05540", "(6,6) CNT", "Limitations"):
        assert needle in text, f"results page is missing {needle!r}"
    # Thesis-overlapping details are blocked by the owner's local pre-push hook, not listed in this public file.
    for stale in ("0.13–0.17", "0.17–0.20", "240 jobs", "CNT("):
        assert stale not in text, f"results page still says {stale!r}"
    table = re.search(r'<div class="sr-only"><table>(.*?)</table></div>', text, re.S)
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
    links = {a.get("href") for t, a in Page(text).tags if t == "a"}
    for url in PAGES:
        assert urlparse(url).path in links, f"404 page should list {url}"


def test_og_png():
    import struct
    data = (ROOT / "assets/og.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "og.png is not a PNG"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (1200, 630), f"og.png is {w}x{h}, needs 1200x630"


def test_template_exists():
    text = (ROOT / "tools/_template/index.html").read_text(encoding="utf-8")
    assert re.search(r'vasili@valtas:</span>~\$</span>\s*<span class="cmd"[^>]*>\./', text), "template prompt ./<tool> missing"
    assert "<!-- TOOL:" in text, "template has no <!-- TOOL: --> edit markers"


def test_template_tool_js_opt_in():
    """A tool without its own script must not 404 on tool.js: the tag ships commented out under a TOOL: marker."""
    text = (ROOT / "tools/_template/index.html").read_text(encoding="utf-8")
    assert not any(t == "script" and a.get("src") == "tool.js" for t, a in Page(text).tags), \
        "template loads tool.js unconditionally"
    assert re.search(r"<!-- TOOL:[^>]*tool\.js[^>]*-->\s*<!-- <script src=\"tool\.js\" defer></script> -->", text), \
        "template needs a TOOL: marker followed by a commented-out tool.js script tag"


def test_static_card():
    """A card that holds a form (.card.static) gets no hover lift, glow or mint border, and the template uses it."""
    hover = {s: d for sel, d, ctx in css_rules() if re.sub(r"\s", "", ctx) == "@media(hover:hover)" for s in map(str.strip, sel.split(","))}
    d = hover.get(".card.static:hover", "")
    assert "transform:none" in d and "box-shadow:none" in d and "border-color:var(--line)" in d, \
        ".card.static:hover must cancel the lift, glow and mint border"
    tmpl = page(ROOT / "tools/_template/index.html")
    assert any(t == "div" and {"card", "static"} <= set(tmpl.classes(a)) for t, a in tmpl.tags), \
        "the template's form card must be .card.static"
    assert ".card.static" in (ROOT / "docs/style-guide.md").read_text(encoding="utf-8"), "style guide must document .card.static"


# ---------------- Task 6 (found in phone screenshots) ----------------

def test_prompt_command_kept_together():
    """A long command like `cat where-im-headed.txt` must move to its own line, not split at a hyphen."""
    assert any(sel == ".prompt .cmd" and "display:inline-block" in d for sel, d, ctx in css_rules()), \
        ".prompt .cmd must be inline-block"


def test_short_home_only_on_small_phones():
    """With four nav links ~/valtas.dev fits from 417px; only shorten it below that."""
    ctxs = [ctx for sel, d, ctx in css_rules() if sel == "nav.site .home span" and "display:none" in d]
    assert ctxs, "no rule shortens the home link"
    rem = float(re.search(r"max-width:\s*([\d.]+)rem", ctxs[0]).group(1))
    assert rem * 16 <= 416, f"home link shortens below {rem * 16:.0f}px, should be 416px at most"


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
    """Tracks, for every element, whether it sits inside aria-hidden="true"."""

    def __init__(self, text):
        super().__init__()
        self.stack = []          # (tag, attrs, hidden)
        self.elements = []       # (tag, attrs, hidden)
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        hidden = (self.stack[-1][2] if self.stack else False) or a.get("aria-hidden") == "true"
        self.elements.append((tag, a, hidden))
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
    """Nobody should have to decode a shell command: every prompt is decoration above a plain, visible heading."""
    for p in a11y_pages():
        text = p.read_text(encoding="utf-8")
        prompts = len(re.findall(r'class="prompt[ "]', text))
        named = re.findall(r'<p class="prompt[^"]*" aria-hidden="true">(?:(?!</p>).)*</p>\s*<h[12] class="title">([^<]+)</h[12]>', text)
        assert prompts and len(named) == prompts, f"{p.relative_to(ROOT)}: {prompts} prompts but {len(named)} visible headings"


def test_sr_only_defined():
    rule = [d for s, d, ctx in css_rules() if s == ".sr-only"]
    assert rule and "position:absolute" in rule[0] and "clip" in rule[0], ".sr-only must visually hide but keep text readable"
    # A table ignores width:1px and grows to fit its text, which made pages wider than a phone. Wrap it in a div instead.
    for p in a11y_pages():
        assert not re.search(r'<table[^>]*\bsr-only\b', p.read_text(encoding="utf-8")), f"{p.relative_to(ROOT)}: put .sr-only on a div around the table"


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
    for rel in ("404.html", "tools/index.html", "tools/_template/index.html", "cv/index.html", "results/support-not-curvature/index.html",
                "reviews/gallium-oxide/index.html"):
        assert nav_links(ROOT / rel) == home, f"{rel} nav {nav_links(ROOT / rel)} differs from home {home}"


# ---------------- 3D catalyst ----------------

def test_catalyst():
    """The slider shows exactly the results page's published energies, and the generated structures are chemically sane."""
    import json
    if not shutil.which("node"):
        print("  note: node not found, test_catalyst skipped")
        return
    code = """
const c = require(process.argv[1]), m = c.molecule(), s = c.sheet();
const D = m.atoms.map(p => c.dome(p, Math.PI / 9)), arm = B => B.filter(([i, j]) => m.atoms[i].arm && m.atoms[j].arm);
const len = (P, B) => B.map(([i, j]) => Math.hypot(P[i].x - P[j].x, P[i].y - P[j].y, (P[i].z || 0) - (P[j].z || 0)));
const tube = s.atoms.map(p => c.roll(p, 1 / c.radius(6))), els = {}, degree = s.atoms.map(() => 0);
for (const a of m.atoms) els[a.el] = (els[a.el] || 0) + 1;
for (const b of s.bonds) for (const i of b) degree[i]++;
const l0 = len(m.atoms, arm(m.bonds)), l1 = len(D, arm(m.bonds)), a = D[1], z = D[8];
console.log(JSON.stringify({ stops: c.STOPS, stretch: Math.max(...l0.map((v, i) => Math.abs(v - l1[i]))),
  tilt: Math.asin((a.z - z.z) / m.atoms[8].out) * 180 / Math.PI, els, bonds: m.bonds.length, coord: len(m.atoms, m.coord), mol: len(m.atoms, m.bonds),
  flat: len(s.atoms, s.bonds), seam: len(tube, s.seam), dangling: degree.filter(d => d === 1).length }));"""
    r = subprocess.run(["node", "-e", code, str(ROOT / "assets/js/catalyst.js")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr.strip()
    got = json.loads(r.stdout)
    text = (ROOT / "results/support-not-curvature/index.html").read_text(encoding="utf-8")
    table = [float(v) for v in re.findall(r"<td>\+([\d.]+)</td>", text)]
    assert [s["dg"] for s in got["stops"]] == table, f"slider energies differ from the results table {table}"
    assert re.findall(r'data-stop="(\d)"', text) == list("01234") + list("124"), "each chart row needs its slider stop"
    md = [float(v) for v in re.findall(r"<td>([\d.]+)</td><td>[\d.]+</td>", text)]
    assert [got["stops"][i]["dome"] for i in (1, 2, 4)] == md, f"the model's bends differ from the MD table {md}"
    assert re.findall(r'<span class="val">([\d.]+)°</span>', text) == [str(v) for v in md], "MD chart labels differ from its table"
    assert "dome" not in got["stops"][3], "(8,8) had no MD run: never give it a bend value"
    assert f"{got['tilt']:.3f}" == "20.000" and got["stretch"] < 1e-9, "the arms should tilt by the angle asked for, unstretched"
    assert got["els"] == {"Co": 1, "N": 8, "C": 32} and got["bonds"] == 48, f"not cobalt phthalocyanine: {got['els']}"
    assert all(1.85 < d < 2.0 for d in got["coord"]) and all(1.3 < d < 1.5 for d in got["mol"]), "molecule bond lengths off"
    assert all(abs(d - 1.42) < .001 for d in got["flat"]), "graphene bonds should be 1.42 Å"
    assert all(abs(d - 1.42) < .02 for d in got["seam"]), "the sheet should close exactly into the (6,6) tube"
    assert got["dangling"] == 0, "carbon atoms left hanging by one bond"


def test_catalyst_pages():
    """Only the pages with a [data-catalyst] element load catalyst.js, and a failed load is flagged so no space is held."""
    for p in published("*.html"):
        text = p.read_text(encoding="utf-8")
        tag = re.search(r'<script src="/assets/js/catalyst.js"[^>]*>', text)
        assert bool(tag) == ("data-catalyst" in text), f"{p.relative_to(ROOT)}: catalyst.js and [data-catalyst] go together"
        assert not tag or ("defer" in tag.group() and "no-catalyst" in tag.group()), f"{p.relative_to(ROOT)}: needs defer and onerror"


# ---------------- gallium oxide review ----------------

def test_review_estimate():
    """The dashed line on the review page follows the formula in its caption, and the labels, lines and table agree."""
    from math import exp, log10
    text = (ROOT / "reviews/gallium-oxide/index.html").read_text(encoding="utf-8")

    def line(cls):
        d = re.search(rf'<path class="{cls}" d="([^"]+)"', text).group(1)
        return [(850 - float(x) * 5.5, 18 - float(y) * .18) for x, y in re.findall(r"([\d.]+) ([\d.]+)", d)]

    def estimate(t):
        return log10(2e10 * (t / 520) ** 1.5 * exp(-1.24 / 8.617e-5 * (1 / t - 1 / 520)))

    est = line("grown est")
    assert len(est) > 8 and all(abs(p - estimate(t)) < .05 for t, p in est), "the dashed line doesn't follow the formula"
    assert 5 < 10 ** est[-1][1] < 20 and "roughly 10 holes per cm³" in text, "the room-temperature estimate is off"
    sup = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
    rows = re.findall(r"<tr><td>(\d+) K</td><td>([^<]+)</td><td>([^<]+)</td></tr>", text)
    assert [r[0] for r in rows] == ["850", "700", "600", "300"], "table rows missing"
    for col, cls in ((1, "grown"), (2, "annealed")):
        pts = {round(t): p for t, p in line(cls)}
        for row in rows:
            m = re.fullmatch(r"([\d.]+) × 10([⁰¹²³⁴⁵⁶⁷⁸⁹]+)", row[col])
            assert m or "extrapolated" in row[col], f"{row[0]} K: unreadable cell {row[col]}"
            if m:
                assert abs(log10(float(m[1])) + int(m[2].translate(sup)) - pts[int(row[0])]) < .1, f"{row[0]} K: table and {cls} line differ"
    assert 40 < 1e16 / 10 ** line("annealed")[-1][1] < 60 and "50 times below" in text, "the 50-times claim is off"


# ---------------- light and dark themes ----------------

def theme_pages():
    return published("*.html") + [ROOT / "tools/_template/index.html"]


TOGGLE = re.compile(r'<button class="theme"[^>]*>.*?</button>', re.S)


def test_theme_toggle_everywhere():
    """One theme toggle, inside the nav, with the same markup on every page and the tool template."""
    home = TOGGLE.findall((ROOT / "index.html").read_text(encoding="utf-8"))
    assert len(home) == 1, f"index.html has {len(home)} theme toggles, needs 1"
    tag = re.match(r"<button[^>]*>", home[0]).group(0)
    assert 'type="button"' in tag and re.search(r'aria-label="[^"]+"', tag), "the toggle needs type=button and an aria-label"
    for p in theme_pages():
        text = p.read_text(encoding="utf-8")
        nav = re.search(r'<nav class="site">.*?</nav>', text, re.S).group(0)
        assert TOGGLE.findall(nav) == home, f"{p.relative_to(ROOT)}: nav theme toggle missing or differs from the home page's"
        assert len(TOGGLE.findall(text)) == 1, f"{p.relative_to(ROOT)}: more than one theme toggle"


def test_toggle_hidden_without_js():
    """No dead button: the toggle shows only under html.theme-js, which the head script adds and theme.js's onerror removes."""
    rules = css_rules()
    assert any(s == "nav.site .theme" and "display:none" in d and not c for s, d, c in rules), "toggle must be display:none by default"
    assert any(s.startswith(".theme-js ") and ".theme" in s and "display:" in d and "display:none" not in d for s, d, c in rules), \
        "toggle must be shown under html.theme-js"


PREPAINT = re.compile(r"<script>try\{const t=localStorage\.getItem\('theme'\).*?</script>")


def test_theme_prepaint():
    """Every page applies a stored theme before the stylesheet, so there is no flash of the wrong theme, and gives the
    browser's UI the stored theme's color (it runs after the theme-color metas, so they exist). Same script everywhere."""
    home = PREPAINT.search((ROOT / "index.html").read_text(encoding="utf-8")).group(0)
    for part in ("document.documentElement.dataset.theme=t", 'meta[name="theme-color"]', "classList.add('theme-js')"):
        assert part in home, f"pre-paint script must contain {part}"
    for p in theme_pages():
        text = p.read_text(encoding="utf-8")
        head = text.split("</head>")[0]
        m = PREPAINT.search(head)
        assert m, f"{p.relative_to(ROOT)}: no theme pre-paint script in <head>"
        assert m.group(0) == home, f"{p.relative_to(ROOT)}: pre-paint script differs from index.html's"
        assert m.start() < head.index('<link rel="stylesheet"'), f"{p.relative_to(ROOT)}: pre-paint script must come before the stylesheet"
        assert m.start() > head.rindex('<meta name="theme-color"'), f"{p.relative_to(ROOT)}: pre-paint script must come after the theme-color metas"
        tag = re.search(r'<script src="/assets/js/theme.js"[^>]*>', head)
        assert tag and "defer" in tag.group(0) and "classList.remove('theme-js')" in tag.group(0), \
            f"{p.relative_to(ROOT)}: theme.js tag needs defer and an onerror that hides the toggle"


def test_theme_color_meta():
    """The browser's UI color follows the theme: one theme-color per scheme, each equal to that theme's --bg."""
    want = {"(prefers-color-scheme: dark)": dark_tokens()["--bg"], "(prefers-color-scheme: light)": light_tokens()["--bg"]}
    for p in theme_pages():
        got = {a.get("media"): a.get("content") for t, a in page(p).tags if t == "meta" and a.get("name") == "theme-color"}
        assert got == want, f"{p.relative_to(ROOT)}: theme-color metas {got}, want {want}"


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
