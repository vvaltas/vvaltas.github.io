"""Browser probes for valtas.dev: real headless-Firefox checks that report back by themselves.

Each probe loads a page in headless Firefox with a small script injected at the top of <head>.
The script checks the page when it finishes loading and reports pass/fail to this server.
Run: python3 -I tests/probes.py            (prints PASS/FAIL per probe; exit 1 on any failure)
     python3 -I tests/probes.py nav-fit    (only probes whose name contains one of the arguments)
"""
import http.server
import os
import re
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
# FAST, but adds up the delays the page asked for in window._waited: the time typing would take with real timers.
TIMED = ("window._waited=0;const _st=window.setTimeout;"
         "window.setTimeout=(f,ms,...a)=>ms>=4000?_st(f,ms,...a):(window._waited+=ms||0,Promise.resolve().then(()=>f(...a)),0);")
# A tab that is hidden from the start (opened in the background), with frozen timers.
HIDDEN = FROZEN + ("Object.defineProperty(document,'hidden',{get:()=>true});"
                   "Object.defineProperty(document,'visibilityState',{get:()=>'hidden'});")
# A tab that is hidden mid-sequence: frozen timers stall the typing, then the tab goes to the background.
HIDE_MID = FROZEN + ("let _hid=false;Object.defineProperty(document,'hidden',{get:()=>_hid});"
                     "Object.defineProperty(document,'visibilityState',{get:()=>_hid?'hidden':'visible'});"
                     "addEventListener('DOMContentLoaded',()=>{_hid=true;document.dispatchEvent(new Event('visibilitychange'))});")
# Fast timers, and a tab that can be sent to the background later: the check sets window._hid and fires visibilitychange.
HIDE_LATER = FAST + ("window._hid=false;Object.defineProperty(document,'hidden',{get:()=>window._hid});"
                     "Object.defineProperty(document,'visibilityState',{get:()=>window._hid?'hidden':'visible'});")
PATH_200 = "/" + "a-very-long-address/" * 10  # 201 characters
LONG_PATH = "/this-page-has-a-very-long-address-that-cannot-fit-on-a-phone/and-it-keeps-on-going-for-a-while"

CHECK_HELPERS = """
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const visible=el=>{const cs=getComputedStyle(el);return cs.opacity!=='0'&&cs.visibility!=='hidden'&&cs.display!=='none'};
"""

# name: (page path, url suffix, width, timer mode, page tweak, check expression returning '' on pass or a reason)
# Page tweaks (join several with "+"): "block-js" makes site.js fail to load; "stall-js" drops it, so the page stays as it
# is before site.js runs; "stall-theme-js" drops theme.js, leaving only the head's pre-paint script; "os-light" (OS_THEME);
# "block-catalyst" makes catalyst.js fail to load; "calm" turns on reduced motion; "big-text" doubles the browser's text size;
# "slow-load" holds back a tiny image for SLOW_MS, so the load event (and the check) comes that long after the page parses
# while timers run for real. It records window._dcl, the DOMContentLoaded time.
PROBES = {
    # Important 3: arriving at #projects must not show an empty box while the prompt types offscreen.
    "hash-arrival": ("/", "#projects", 1280, FROZEN, None,
        "$$('.grid .card').every(visible) && $('.cmd').textContent==='ls projects/' ? '' : 'cards hidden or prompt untyped on #projects arrival'"),
    # Important 2: if site.js fails to load, nothing may stay hidden.
    "blocked-js": ("/", "", 1280, "", "block-js",
        "!document.documentElement.classList.contains('js') && $$('.grid .card').every(visible) && visible($('.eyebrow')) ? '' : 'content left hidden when site.js fails'"),
    # Regression: finished animation shows everything.
    "motion-done-390": ("/", "", 390, FAST, None,
        "document.documentElement.classList.contains('js') && $$('.card.in').length===3 && $$('.mol .bond').length===$('.mol .bonds').getAttribute('d').match(/M/g).length && $('.cmd').textContent==='ls projects/' ? '' : 'animation did not finish cleanly'"),
    "motion-done-1280": ("/", "", 1280, FAST, None,
        "$$('.card.in').length===3 && $$('.mol .bond').length===$('.mol .bonds').getAttribute('d').match(/M/g).length ? '' : 'animation did not finish cleanly'"),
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
    "no-hscroll-review-360": ("/reviews/gallium-oxide/", "", 360, FAST, None,
        "document.documentElement.scrollWidth<=innerWidth ? '' : `page is ${document.documentElement.scrollWidth}px wide`"),
    # The plot's labels stay on the page and clear of each other.
    "review-plot-360": ("/reviews/gallium-oxide/", "", 360, FAST, None,
        "(()=>{const b=$$('.plot .end,.plot .x,.plot .y').map(e=>e.getBoundingClientRect());"
        "if(b.some(r=>r.left<0||r.right>innerWidth))return 'a label leaves the page';"
        "for(let i=0;i<b.length;i++)for(let j=0;j<i;j++)if(b[i].left<b[j].right&&b[j].left<b[i].right&&b[i].top<b[j].bottom&&b[j].top<b[i].bottom)return `labels ${j} and ${i} overlap`;return ''})()"),
    # The first frame, before site.js runs: the cursor already sits right after the prompt.
    "cursor-first-frame": ("/", "", 1280, FROZEN, "stall-js",
        "document.documentElement.classList.contains('js') && ($('#projects .cursor').getBoundingClientRect().left - $('#projects .ps').getBoundingClientRect().right) < 20 ? '' : 'gap between prompt and cursor before site.js runs'"),
    "cursor-first-frame-cv": ("/cv/", "", 1280, FROZEN, "stall-js",
        "document.documentElement.classList.contains('js') && ($('.cursor').getBoundingClientRect().left - $('.ps').getBoundingClientRect().right) < 20 ? '' : 'gap between prompt and cursor before site.js runs'"),
    # If site.js fails, the typed prompt shows in full.
    "blocked-js-prompt": ("/", "", 1280, "", "block-js",
        "visible($('#projects .cmd')) && $('#projects .cmd').textContent==='ls projects/' ? '' : 'prompt hidden when site.js fails'"),
    # The 404 page shows the visited path, even a malformed one decodeURIComponent rejects.
    "404-path": ("/404.html", "/caf%C3%A9", 1280, FAST, None,
        "$('.cmd').textContent==='cd /__probe/404-path/caf\u00e9' ? '' : `prompt reads ${$('.cmd').textContent}`"),
    "404-malformed": ("/404.html", "/%E0%A4%A", 1280, FAST, None,
        "$('.cmd').textContent==='cd '+location.pathname ? '' : `prompt reads ${$('.cmd').textContent}`"),
    # A long 404 path wraps, and the cursor stays on the last line, right after the text.
    "404-long-path-360": ("/404.html", LONG_PATH, 360, FAST, None,
        "(()=>{const rs=[...$('.cmd').getClientRects()],last=rs[rs.length-1],c=$('.cursor').getBoundingClientRect();"
        "return $('.cmd').textContent.endsWith('for-a-while') && c.top<last.bottom && c.left>=last.right-1 && c.left-last.right<20 ? '' : `cursor at ${c.left.toFixed(0)},${c.top.toFixed(0)}; text ends at ${last.right.toFixed(0)},${last.bottom.toFixed(0)}`})()"),
    # Typing has a time budget: a 200-character 404 path still settles in under 3s (it took ~16s at 55ms a character).
    "404-typing-cap": ("/404.html", PATH_200, 1280, TIMED, None,
        "$('.cmd').textContent.endsWith('a-very-long-address/') && window._waited<3000 ? '' : `typing took ${window._waited.toFixed(0)}ms`"),
    # ...without speeding up the short prompts: the longest one keeps its 55ms a character (28 characters, plus jitter).
    "typing-speed-kept": ("/results/support-not-curvature/", "", 1280, TIMED, None,
        "$('.cmd').textContent==='cat support-not-curvature.md' && window._waited>=28*55 && window._waited<=28*55*1.8 ? '' : `typing took ${window._waited.toFixed(0)}ms`"),
    # A page opened in a background tab, or sent there mid-sequence, jumps to the finished state.
    "hidden-start": ("/", "", 1280, HIDDEN, None,
        "!document.documentElement.classList.contains('js') && $('.cmd').textContent==='ls projects/' && $$('.grid .card').every(visible) ? '' : 'typing left partway in a hidden tab'"),
    "hidden-mid": ("/", "", 1280, HIDE_MID, None,
        "!document.documentElement.classList.contains('js') && $('.cmd').textContent==='ls projects/' && $$('.grid .card').every(visible) ? '' : 'typing left partway after the tab was hidden'"),
    # Leaving the tab after the load sequence is done must not stop the molecule's breathing glow or undo html.js.
    "hidden-after": ("/", "", 1280, HIDE_LATER, None,
        "(()=>{const r=document.documentElement;if($('.cmd').textContent!=='ls projects/')return 'sequence not done at load';"
        "window._hid=true;document.dispatchEvent(new Event('visibilitychange'));"
        "dispatchEvent(new HashChangeEvent('hashchange'));"
        "const a=$('.mol .halo').getAnimations();"
        "return a.length>0&&r.classList.contains('js') ? '' : `halo animations ${a.length}, html.js ${r.classList.contains('js')}`})()"),
    # Project cards fade in alongside the typing, not after it: all in within 1.5s of DOMContentLoaded, real timers.
    "cards-early": ("/", "", 1280, "", "slow-load",
        "(()=>{const t=performance.now()-window._dcl,cs=$$('.grid[data-stagger] .card');"
        "return cs.length && t<=1500 && cs.every(c=>c.classList.contains('in')&&getComputedStyle(c).opacity==='1') ? '' : "
        "`${cs.filter(c=>c.classList.contains('in')&&getComputedStyle(c).opacity==='1').length} of ${cs.length} cards in at ${t.toFixed(0)}ms`})()"),
    "typed-cv": ("/cv/", "", 1280, FAST, None,
        "$('.cmd').textContent==='cat cv.txt' && $$('.cursor').length===1 ? '' : `prompt reads ${$('.cmd')&&$('.cmd').textContent}`"),
}
# Light mode. Probes run with the OS set to dark unless their tweak is "os-light" (see OS_THEME).
LUMA = "(c=>{const [r,g,b]=c.match(/\\d+/g).map(Number);return (r+g+b)/3})"  # rough brightness of an rgb() string
PROBES.update({
    # Clicking the toggle switches to light, remembers it, relabels itself, and clicking again goes back.
    "theme-toggle": ("/", "", 1280, "", None,
        "(()=>{const r=document.documentElement,b=$('button.theme'),bg=()=>getComputedStyle(r).backgroundColor,dark=bg(),label=()=>b.getAttribute('aria-label');"
        "if(r.dataset.theme||!visible(b))return 'toggle hidden, or a theme was already set';"
        "if(label()!=='Switch to light mode')return `label reads ${label()} before the click`;"
        "b.click();const light=bg();"
        "if(r.dataset.theme!=='light'||light===dark||getComputedStyle(r).colorScheme!=='light')return `after click: data-theme=${r.dataset.theme}, bg ${dark} -> ${light}`;"
        "if(localStorage.getItem('theme')!=='light')return 'choice not stored';"
        "if(label()!=='Switch to dark mode')return `label reads ${label()} after the click`;"
        "if(" + LUMA + "(light)<200)return `light background is ${light}`;"
        "b.click();return r.dataset.theme==='dark'&&bg()===dark&&localStorage.getItem('theme')==='dark' ? '' : 'second click did not go back to dark'})()"),
    # The choice carries to the next page view: click on /cv/, then load the home page in a frame (the frame's load
    # holds up this page's load event, so the check runs after it). Firefox's --screenshot can't wait out a real reload.
    "theme-persist": ("/cv/", "", 1280,
        "addEventListener('DOMContentLoaded',()=>{$('button.theme').click();const f=document.createElement('iframe');f.id='next';f.src='/';document.body.append(f)});",
        None,
        "(()=>{const d=$('#next').contentDocument,r=d.documentElement,cs=d.defaultView.getComputedStyle(r);"
        "return r.dataset.theme==='light'&&cs.colorScheme==='light'&&" + LUMA + "(cs.backgroundColor)>200&&d.querySelector('button.theme').getAttribute('aria-label')==='Switch to dark mode'"
        " ? '' : `next page: data-theme=${r.dataset.theme}, bg ${cs.backgroundColor}`})()"),
    # An OS set to light, with no stored choice, gets the light page from CSS alone.
    "theme-os-light": ("/", "", 1280, "", "os-light",
        "(()=>{const r=document.documentElement,cs=getComputedStyle(r);"
        "return !r.dataset.theme&&cs.colorScheme==='light'&&" + LUMA + "(cs.backgroundColor)>200&&$('button.theme').getAttribute('aria-label')==='Switch to dark mode'"
        " ? '' : `data-theme=${r.dataset.theme}, scheme ${cs.colorScheme}, bg ${cs.backgroundColor}, label ${$('button.theme').getAttribute('aria-label')}`})()"),
    # The pre-paint script alone (no theme.js) gives the browser bar the stored theme's color, not the OS's.
    "theme-color-stored-dark": ("/cv/", "", 1280, "localStorage.setItem('theme','dark');", "os-light+stall-theme-js",
        "(()=>{const r=document.documentElement,bg=getComputedStyle(r).getPropertyValue('--bg').trim(),ms=$$('meta[name=\"theme-color\"]');"
        "return r.dataset.theme==='dark'&&bg==='#0a0f14'&&ms.length===2&&ms.every(m=>m.content===bg) ? '' : `bg ${bg}, metas ${ms.map(m=>m.content)}`})()"),
    "theme-color-stored-light": ("/", "", 1280, "localStorage.setItem('theme','light');", "stall-theme-js",
        "(()=>{const r=document.documentElement,bg=getComputedStyle(r).getPropertyValue('--bg').trim(),ms=$$('meta[name=\"theme-color\"]');"
        "return r.dataset.theme==='light'&&bg==='#f5f8fa'&&ms.length===2&&ms.every(m=>m.content===bg) ? '' : `bg ${bg}, metas ${ms.map(m=>m.content)}`})()"),
    # A stored choice beats the OS, from the first paint (the head script runs before the stylesheet).
    "theme-stored-dark-on-light-os": ("/results/support-not-curvature/", "", 1280, "localStorage.setItem('theme','dark');", "os-light",
        "(()=>{const r=document.documentElement,cs=getComputedStyle(r);"
        "return r.dataset.theme==='dark'&&cs.colorScheme==='dark'&&" + LUMA + "(cs.backgroundColor)<40&&$('button.theme').getAttribute('aria-label')==='Switch to light mode'"
        " ? '' : `data-theme=${r.dataset.theme}, bg ${cs.backgroundColor}`})()"),
})

# 3D catalyst. CALM_RAF runs animation frames at once, so (with the "calm" tweak) every change is drawn synchronously.
CALM_RAF = "window.requestAnimationFrame=f=>{f(performance.now());return 0};"
PIC = "const pic=()=>$('.stage canvas').toDataURL(),set=i=>{const r=$('.panel input');r.value=i;r.dispatchEvent(new Event('input'))};"
RESULTS = "/results/support-not-curvature/"
PROBES.update({
    # Every stop draws a different picture, shows its own energy and lights its own bar.
    "catalyst-stops": (RESULTS, "", 1280, CALM_RAF, "calm",
        "(()=>{" + PIC + "const seen=new Set(),want=['+0.29 eV','+0.12 eV','+0.12 eV','+0.12 eV','+0.08 eV'];"
        "for(let i=0;i<5;i++){set(i);seen.add(pic());const v=$('.readout strong').textContent,on=$$('.chart:not(.md) .row.on').map(r=>r.dataset.stop).join();"
        "if(v!==want[i]||on!==String(i)||!$('.panel input').getAttribute('aria-valuetext').includes(v))return `stop ${i}: ${v}, bars ${on}`}"
        "return seen.size===5 ? '' : `only ${seen.size} different pictures`})()"),
    # The molecular dynamics chart follows the slider too; there was no (8,8) run, so nothing lights up and no angle shows.
    "catalyst-md": (RESULTS, "", 1280, CALM_RAF, "calm",
        "(()=>{" + PIC + "const want=['about 0°','0.8°','3.7°','not run','6.1°'],rows=['','1','2','','4'];"
        "for(let i=0;i<5;i++){set(i);const v=$$('.readout strong')[1].textContent,on=$$('.md .row.on').map(r=>r.dataset.stop).join();"
        "if(v!==want[i]||on!==rows[i])return `stop ${i}: ${v}, rows ${on}`}return ''})()"),
    "catalyst-views": ("/", "", 1280, CALM_RAF, "calm",
        "(()=>{" + PIC + "set(1);const seen=new Set([pic()]);for(const b of $$('.views button').slice(0,2)){b.click();seen.add(pic())}"
        "const n=seen.size;$$('.views button')[2].click();return n===3&&seen.has(pic()) ? '' : `${n} views, or angled did not return`})()"),
    "catalyst-drag": ("/", "", 1280, CALM_RAF, "calm",
        "(()=>{" + PIC + "const c=$('.stage canvas'),a=pic(),ev=(t,x)=>c.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:300,button:0,isPrimary:true}));c.setPointerCapture=()=>{};"
        "ev('pointermove',900);if(pic()!==a)return 'moved without a press';ev('pointerdown',900);ev('pointermove',960);const b=pic();ev('pointerup',960);ev('pointermove',800);"
        "return b!==a&&pic()===b ? '' : 'drag did not turn the model, or kept turning after release'})()"),
    # A one-finger drag must not also scroll: the browser would cancel the turn part-way.
    "catalyst-touch": ("/", "", 390, CALM_RAF, "calm",
        "(()=>{const t=getComputedStyle($('.stage canvas')).touchAction;return t==='pinch-zoom' ? '' : `touch-action is ${t}`})()"),
    "catalyst-calm": ("/", "", 1280, CALM_RAF, "calm",
        "(()=>{const c=$('.stage canvas');return $('.catalyst').classList.contains('live')&&getComputedStyle($('svg.mol')).opacity==='0'&&c.width>0 ? '' : 'no finished 3D view with reduced motion'})()"),
    # The SVG draws itself, then the canvas takes over.
    "catalyst-handover": ("/", "", 1280, FAST, "slow-load",
        "$('.catalyst').classList.contains('live')&&$('svg.mol').getAttribute('aria-hidden')==='true' ? '' : 'canvas never took over'"),
    "catalyst-hash": ("/", "#projects", 1280, FROZEN, None,
        "$('.catalyst').classList.contains('live') ? '' : 'no handover when the draw-in is skipped'"),
    # Using the slider mid-draw hands over at once.
    "catalyst-early": ("/", "", 1280, FROZEN, None,
        "(()=>{" + PIC + "if($('.catalyst').classList.contains('live'))return 'handed over before the drawing finished';set(4);"
        "return $('.catalyst').classList.contains('live') ? '' : 'slider did not hand over'})()"),
    # If catalyst.js fails, the SVG stays, there are no controls and no space is held.
    "catalyst-blocked": ("/", "", 1280, FAST, "block-catalyst",
        "!$('.panel')&&visible($('svg.mol'))&&!(parseFloat(getComputedStyle($('.catalyst')).minHeight)>0) ? '' : 'broken without catalyst.js'"),
    "catalyst-blocked-results": (RESULTS, "", 1280, FAST, "block-catalyst",
        "$('.catalyst').getBoundingClientRect().height===0&&$$('.chart .row').every(visible) ? '' : 'empty space held without catalyst.js'"),
    "rows-open": ("/", "", 390, FAST, None,
        "(()=>{const ds=$$('.rows details');if(ds.length!==4||ds.some(d=>d.open))return 'rows missing or open';"
        "for(const d of ds){const s=d.querySelector('summary');s.focus();if(document.activeElement!==s)return 'row not focusable';s.click();"
        "if(!d.open||!d.querySelector('.more p').getBoundingClientRect().height)return 'row did not open'}"
        "return document.documentElement.scrollWidth<=innerWidth ? '' : 'open rows widen the page'})()"),
})
# The space held before catalyst.js runs fits everything it adds, at every stop, so the page below never jumps.
for page_, path_ in (("home", "/"), ("results", RESULTS)):
    for w in (360, 390, 768, 1280):
        PROBES[f"catalyst-no-jump-{page_}-{w}"] = (path_, "", w, CALM_RAF, "calm",
            "(()=>{" + PIC + "const b=$('.catalyst'),m=parseFloat(getComputedStyle(b).minHeight),hs=[0,1,2,3,4].map(i=>{set(i);return b.getBoundingClientRect().height});"
            "return m>0&&hs.every(h=>Math.abs(h-m)<1) ? '' : `held ${m}px, needs ${Math.max(...hs)}px`})()")

# The dots above the slider sit over their stops, light up with it and work as buttons; the view buttons show their state.
PROBES.update({
    "catalyst-levels": ("/", "", 390, CALM_RAF, "calm",
        "(()=>{" + PIC + "const ls=$$('.level'),on=()=>ls.map(l=>+l.classList.contains('on')).join(''),mid=e=>{const r=e.getBoundingClientRect();return r.left+r.width/2};"
        "if(ls.length!==5||on()!=='01000')return `start: ${on()}`;if(Math.abs(mid(ls[2])-mid($('.panel input')))>1)return 'dots off their stops';"
        "ls[4].click();if(on()!=='00001'||$('.panel input').value!=='4')return `after click: ${on()}`;"
        "if(!$('.panel input').getAttribute('aria-valuetext').includes($('.note').textContent))return 'note not announced';"
        "const vs=$$('.views button');vs[1].click();return vs.map(v=>v.getAttribute('aria-pressed')).join()==='false,true,false' ? '' : 'pressed view not marked'})()"),
    # Labels under the slider stay clear of each other.
    "catalyst-ticks-360": ("/", "", 360, FAST, "calm",
        "(()=>{const b=$$('.catalyst .ticks span').map(e=>e.getBoundingClientRect());return b.every((r,i)=>!i||r.left>=b[i-1].right+3) ? '' : 'tick labels touch'})()"),
    # A linked card says so without hover, and the cursor stops blinking within 5 seconds (WCAG 2.2.2).
    "card-link-shown": ("/", "", 390, FAST, None,
        "visible($('a.card .arrow'))&&$('a.card .go').getBoundingClientRect().height>0 ? '' : 'nothing shows the card is a link'"),
    "cursor-stops": ("/", "", 1280, "", None,
        "(()=>{const t=$('.cursor').getAnimations()[0].effect.getComputedTiming();return t.endTime<=5000 ? '' : `blinks for ${t.endTime}ms`})()"),
})
# With the browser's text size doubled, nothing in the nav or the 3D panel runs off a phone screen.
for page_, path_ in (("home", "/"), ("results", RESULTS), ("cv", "/cv/"), ("review", "/reviews/gallium-oxide/")):
    PROBES[f"big-text-{page_}"] = (path_, "", 390, FAST, "calm+big-text",
        "(()=>{if(getComputedStyle(document.documentElement).fontSize!=='32px')return 'text size not doubled';"
        "const bad=$$('nav.site a,nav.site button,.views button,.panel input,.panel p,h1,h2').filter(e=>visible(e)&&e.getBoundingClientRect().right>innerWidth+.5);"
        "return bad.length ? `off screen: ${bad.map(e=>e.textContent.slice(0,20)||e.tagName).join(' | ')}` : ''})()")

# Important 4: nav must fit on one line inside the content column at common phone widths, theme toggle included.
for w in (360, 375, 384, 390, 414, 768):
    PROBES[f"nav-fit-{w}"] = ("/", "", w, "", None,
        "(()=>{const n=$('nav.site').getBoundingClientRect(),h=$('nav.site .home').getBoundingClientRect(),"
        "items=[...$$('nav.site .links a'),$('nav.site .theme')].filter(e=>e&&visible(e)).map(e=>e.getBoundingClientRect()),"
        "l=items[items.length-1],mid=b=>b.top+b.height/2;"
        "if(!$('nav.site .theme')||!visible($('nav.site .theme')))return 'theme toggle not shown';"
        "if(items.some(b=>Math.abs(mid(b)-mid(h))>3))return 'nav wraps onto a second line';"
        "if(items[items.length-1].height>items[0].height+0.5)return 'theme toggle is taller than the links, so the nav grows';"
        "return l.right<=n.right+0.5 && h.right<items[0].left ? '' : `nav ends at ${l.right.toFixed(1)} past its edge ${n.right.toFixed(1)}`})()")
    PROBES[f"nav-fit-404-{w}"] = ("/404.html", "", w, "", None, PROBES[f"nav-fit-{w}"][5])
    PROBES[f"nav-fit-cv-{w}"] = ("/cv/", "", w, "", None, PROBES[f"nav-fit-{w}"][5])
    PROBES[f"nav-fit-review-{w}"] = ("/reviews/gallium-oxide/", "", w, "", None, PROBES[f"nav-fit-{w}"][5])
    PROBES[f"nav-fit-results-{w}"] = ("/results/support-not-curvature/", "", w, "", None, PROBES[f"nav-fit-{w}"][5])

SLOW_MS = 1400
GIF = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")
# Firefox's headless default is a light OS; ui.systemUsesDarkTheme is the pref it honors (the content-override pref isn't).
OS_THEME = {"os-light": 0}

results = {}


def probe_page(name):
    path, _, _, timers, tweak, check = PROBES[name]
    tweaks = set((tweak or "").split("+"))
    html = (ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))).read_text(encoding="utf-8")
    script = (f"<script>{timers}{CHECK_HELPERS}"
              f"addEventListener('load',()=>{{let r;try{{r={check}}}catch(e){{r='probe error: '+e.message}}"
              f"const x=new XMLHttpRequest();x.open('GET','/__result?name={name}&r='+encodeURIComponent(r),false);x.send()}});</script>")
    html = html.replace("<head>", "<head>\n" + script, 1)
    if "block-js" in tweaks:
        html = html.replace('src="/assets/js/site.js"', 'src="/__blocked/site.js"')
    if "block-catalyst" in tweaks:
        html = html.replace('src="/assets/js/catalyst.js"', 'src="/__blocked/catalyst.js"')
    if "slow-load" in tweaks:
        html = html.replace("<head>", "<head>\n<script>addEventListener('DOMContentLoaded',()=>{window._dcl=performance.now()})</script>", 1)
        html = html.replace("<body>", '<body>\n<img src="/__slow" alt="" style="position:absolute;width:1px;height:1px;opacity:0">', 1)
    if "stall-js" in tweaks:
        html = re.sub(r'<script src="/assets/js/site\.js"[^>]*></script>', "", html)
    if "stall-theme-js" in tweaks:
        html = re.sub(r'<script src="/assets/js/theme\.js"[^>]*></script>', "", html)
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
        elif u.path == "/__slow":
            time.sleep(SLOW_MS / 1000)
            body = GIF
            self.send_response(200)
            self.send_header("Content-Type", "image/gif")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif u.path.startswith("/__probe/"):
            body = probe_page(u.path.split("/")[2]).encode()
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
            dark = min([OS_THEME.get(t, 1) for t in (PROBES[name][4] or "").split("+")])
            (prof / "user.js").write_text(f'user_pref("ui.systemUsesDarkTheme", {dark});\n'
                                          + ('user_pref("ui.prefersReducedMotion", 1);\n' if "calm" in (PROBES[name][4] or "") else "")
                                          + ('user_pref("font.size.variable.x-western", 32);\n' if "big-text" in (PROBES[name][4] or "") else ""))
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
