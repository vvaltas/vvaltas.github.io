// valtas.dev motion. Every page is complete without this file; it only animates.
// Timings: docs/style-guide.md, "Motion".
(() => {
  const root = document.documentElement;
  // The inline <head> script sets html.js only when motion is allowed, and removes it again if this file
  // fails to load or hasn't started within 4s. No html.js means the finished page: nothing to do.
  if (!root.classList.contains('js')) return;
  root.dataset.motion = 'on';

  const wait = ms => new Promise(r => setTimeout(r, ms));
  const NS = 'http://www.w3.org/2000/svg';

  // Graph-paper glow follows a mouse only; touch screens keep the plain grid.
  addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    document.body.style.setProperty('--mx', e.clientX + 'px');
    document.body.style.setProperty('--my', e.clientY + 'px');
  }, { passive: true });

  // Tell catalyst.js that the molecule has drawn itself, so the 3D model can take over.
  function drawn() {
    if (root.dataset.drawn !== undefined) return;
    root.dataset.drawn = '';
    document.dispatchEvent(new Event('mol-drawn'));
  }

  let done = false;
  let typed = [];

  // Jump to the finished page: for visitors who land below the top (#projects, a restored scroll
  // position) or scroll away early, so nobody waits on typing they can't see.
  function finish() {
    if (done) return;
    done = true;
    for (const el of typed) if (el.dataset.text !== undefined) el.textContent = el.dataset.text;
    for (const a of document.getAnimations()) if (!(a instanceof CSSAnimation)) a.cancel();
    root.classList.remove('js');
    drawn();
  }

  // Typing has a budget: at its nominal speed a label takes at most this long (about 1.4x with the jitter). Long text,
  // like a visited 404 path, types faster instead of for many seconds. Every prompt on the site fits it at its own speed.
  const TYPE_BUDGET = 1600;

  async function type(el) {
    const speed = Math.min(Number(el.dataset.speed) || 40, TYPE_BUDGET / el.dataset.text.length);
    for (const ch of el.dataset.text) {
      if (done) return;
      el.textContent += ch;
      await wait(speed + Math.random() * speed * .8);
    }
  }

  function molecule(svg) {
    const src = svg.querySelector('.bonds');
    if (!src) return;
    // Split the bond path into single bonds that grow outward from the cobalt.
    for (const seg of src.getAttribute('d').match(/M[^M]+/g)) {
      let [x1, y1, x2, y2] = seg.match(/-?[\d.]+/g).map(Number);
      if (Math.hypot(x2, y2) < Math.hypot(x1, y1)) [x1, y1, x2, y2] = [x2, y2, x1, y1];
      const line = document.createElementNS(NS, 'line');
      for (const [k, v] of Object.entries({ x1, y1, x2, y2, pathLength: 1, class: 'bond' })) line.setAttribute(k, v);
      src.before(line);
      line.animate([{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }],
        { duration: 420, delay: 200 + Math.hypot(x1, y1) * 7, easing: 'cubic-bezier(.4,0,.2,1)', fill: 'forwards' });
    }
    const pop = [{ opacity: 0, transform: 'scale(.4)' }, { opacity: 1, transform: 'scale(1)' }];
    const overshoot = 'cubic-bezier(.3,1.6,.5,1)';
    const co = svg.querySelector('.co');
    if (co) co.animate(pop, { duration: 350, delay: 100, easing: overshoot, fill: 'forwards' });
    svg.querySelectorAll('.atom:not(.co)').forEach((a, i) =>
      a.animate(pop, { duration: 350, delay: 500 + i * 60, easing: overshoot, fill: 'forwards' }));
    svg.querySelector('.coord')?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: 1600, fill: 'forwards' })
      .finished.then(drawn, () => {});
    svg.querySelector('.halo')?.animate([{ opacity: .12 }, { opacity: .35 }],
      { duration: 6000, delay: 1700, iterations: Infinity, direction: 'alternate', fill: 'both' });
  }

  async function play() {
    const mol = document.querySelector('svg.mol');
    if (mol) molecule(mol);
    typed = [...document.querySelectorAll('[data-type]')];
    // Empty every typed element up front, so a cursor sits right after its prompt instead of after blank space.
    for (const el of typed) {
      el.dataset.text = el.textContent;
      el.textContent = '';
      el.classList.add('on');
    }
    // A background tab throttles timers, so typing would sit half-done until the visitor switches to it.
    if (location.hash || scrollY > 80 || document.hidden) return finish();
    const hidden = () => { if (document.hidden) finish(); };
    const away = () => { if (scrollY > 80) finish(); };
    addEventListener('hashchange', finish);
    document.addEventListener('visibilitychange', hidden);
    addEventListener('scroll', away, { passive: true });
    // Typing and the card stagger run side by side, so the cards are in within about a second of load.
    await Promise.all([typeAll(), stagger()]);
    // Done: stop listening, so leaving the tab or scrolling later can't call finish(), which would cancel the halo's
    // breathing and drop html.js. finish() itself is a no-op from here on.
    removeEventListener('hashchange', finish);
    document.removeEventListener('visibilitychange', hidden);
    removeEventListener('scroll', away);
    done = true;
  }

  async function typeAll() {
    for (const [i, el] of typed.entries()) {
      if (i) await wait(500);
      if (done) return;
      await type(el);
    }
  }

  async function stagger() {
    const grid = document.querySelector('.grid[data-stagger]');
    if (!grid) return;
    for (const card of grid.querySelectorAll('.card')) {
      if (done) return;
      card.classList.add('in');
      await wait(110);
    }
  }

  const start = () => play().catch(err => {
    // Never leave content hidden: fall back to the finished page.
    root.classList.remove('js');
    drawn();
    console.error(err);
  });
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', start) : start();
})();
