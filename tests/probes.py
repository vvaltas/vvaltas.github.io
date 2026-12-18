"""Browser probes for valtas.dev: real headless-Firefox checks that report back by themselves.

Each probe loads a page in headless Firefox with a small script injected at the top of <head>.
The script checks the page when it finishes loading and reports pass/fail to this server.
Run: python3 -I tests/probes.py            (prints PASS/FAIL per probe; exit 1 on any failure)
"""
import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent

# Timer modes for the page's own scripts.
FROZEN = "window.setTimeout=()=>0;"  # animation never advances: the state right after site.js starts
# FAST runs animation timers instantly but leaves the head's 4s "site.js never started" fallback on real time.
FAST = ("const _st=window.setTimeout;window.setTimeout=(f,ms,...a)=>ms>=4000?_st(f,ms,...a):(Promise.resolve().then(()=>f(...a)),0);"
        "const _an=Element.prototype.animate;Element.prototype.animate=function(k,o){return _an.call(this,k,{...o,duration:1,delay:0,iterations:1})};")

CHECK_HELPERS = """
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const visible=el=>{const cs=getComputedStyle(el);return cs.opacity!=='0'&&cs.visibility!=='hidden'&&cs.display!=='none'};
"""

# name: (page path, url suffix, width, timer mode, page tweak, check expression returning '' on pass or a reason)
PROBES = {
    # Important 3: arriving at #projects must not show an empty box while the prompt types offscreen.
    "hash-arrival": ("/", "#projects", 1280, FROZEN, None,
        "$$('.grid .card').every(visible) && $('.cmd').textContent==='ls projects/' ? '' : 'cards hidden or prompt untyped on #projects arrival'"),
    # Important 2: if site.js fails to load, nothing may stay hidden.
    "blocked-js": ("/", "", 1280, "", "block-js",
        "!document.documentElement.classList.contains('js') && $$('.grid .card').every(visible) && visible($('.eyebrow')) ? '' : 'content left hidden when site.js fails'"),
    # Regression: finished animation shows everything.
    "motion-done-390": ("/", "", 390, FAST, None,
        "document.documentElement.classList.contains('js') && $$('.card.in').length===7 && $$('.mol .bond').length===$('.mol .bonds').getAttribute('d').match(/M/g).length && $('.cmd').textContent==='ls projects/' ? '' : 'animation did not finish cleanly'"),
    "motion-done-1280": ("/", "", 1280, FAST, None,
        "$$('.card.in').length===7 && $$('.mol .bond').length===$('.mol .bonds').getAttribute('d').match(/M/g).length ? '' : 'animation did not finish cleanly'"),
    # Regression: before typing, the cursor sits right after the prompt, not after a blank gap.
    "cursor-start": ("/", "", 1280, FROZEN, None,
        "($('#projects .cursor').getBoundingClientRect().left - $('#projects .ps').getBoundingClientRect().right) < 20 ? '' : 'gap between prompt and cursor'"),
    # Long chips, dated entries and the results chart must not widen a phone screen.
    "no-hscroll-360": ("/", "", 360, FAST, None,
        "document.documentElement.scrollWidth<=innerWidth ? '' : `page is ${document.documentElement.scrollWidth}px wide at ${innerWidth}px`"),
    "no-hscroll-cv-360": ("/cv/", "", 360, FAST, None,
        "document.documentElement.scrollWidth<=innerWidth ? '' : `page is ${document.documentElement.scrollWidth}px wide`"),
    "no-hscroll-results-360": ("/results/support-not-curvature/", "", 360, FAST, None,
        "document.documentElement.scrollWidth<=innerWidth ? '' : `page is ${document.documentElement.scrollWidth}px wide`"),
    "typed-cv": ("/cv/", "", 1280, FAST, None,
        "$('.cmd').textContent==='cat cv.txt' && $$('.cursor').length===1 ? '' : `prompt reads ${$('.cmd')&&$('.cmd').textContent}`"),
}
# Important 4: nav must fit inside the content column at common phone widths.
for w in (360, 375, 384, 390, 414, 768):
    PROBES[f"nav-fit-{w}"] = ("/", "", w, "", None,
        "(()=>{const n=$('nav.site').getBoundingClientRect(),l=$$('nav.site .links a').pop().getBoundingClientRect(),h=$('nav.site .home').getBoundingClientRect();"
        "return l.right<=n.right+0.5 && h.right<l.left ? '' : `links end at ${l.right.toFixed(1)} past nav edge ${n.right.toFixed(1)}`})()")
    PROBES[f"nav-fit-404-{w}"] = ("/404.html", "", w, "", None, PROBES[f"nav-fit-{w}"][5])
    PROBES[f"nav-fit-cv-{w}"] = ("/cv/", "", w, "", None, PROBES[f"nav-fit-{w}"][5])
    PROBES[f"nav-fit-results-{w}"] = ("/results/support-not-curvature/", "", w, "", None, PROBES[f"nav-fit-{w}"][5])

results = {}


def probe_page(name):
    path, _, _, timers, tweak, check = PROBES[name]
    html = (ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))).read_text(encoding="utf-8")
    script = (f"<script>{timers}{CHECK_HELPERS}"
              f"addEventListener('load',()=>{{let r;try{{r={check}}}catch(e){{r='probe error: '+e.message}}"
              f"const x=new XMLHttpRequest();x.open('GET','/__result?name={name}&r='+encodeURIComponent(r),false);x.send()}});</script>")
    html = html.replace("<head>", "<head>\n" + script, 1)
    if tweak == "block-js":
        html = html.replace('src="/assets/js/site.js"', 'src="/__blocked/site.js"')
    return html


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/__result":
            q = parse_qs(u.query, keep_blank_values=True)
            results[q["name"][0]] = q["r"][0]
            self.send_response(204)
            self.end_headers()
        elif u.path.startswith("/__probe/"):
            body = probe_page(u.path.split("/")[-1]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()


def main(only=None):
    if not shutil.which("firefox"):
        print("SKIP: firefox not found")
        return 0
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, (path, suffix, width, *_rest) in PROBES.items():
            if only and not any(o in name for o in only):
                continue
            prof = Path(tmp) / name
            prof.mkdir()
            url = f"http://127.0.0.1:{port}/__probe/{name}{suffix}"
            subprocess.run(["firefox", "--headless", "--profile", str(prof), f"--window-size={width},900",
                            "--screenshot", str(Path(tmp) / f"{name}.png"), url],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
            for _ in range(50):
                if name in results:
                    break
                time.sleep(0.1)
            r = results.get(name)
            if r == "":
                print(f"PASS {name}")
            else:
                failed += 1
                print(f"FAIL {name}: {r if r is not None else 'no result (page never reported)'}")
    srv.shutdown()
    print(f"{'OK' if not failed else str(failed) + ' failed of'} {len(results)} probes")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
