// valtas.dev motion. Every page is complete without this file; it only animates.
// Timings: docs/style-guide.md, "Motion".
(() => {
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) { root.classList.remove('js'); return; }
  root.classList.add('js');

  const wait = ms => new Promise(r => setTimeout(r, ms));
  const NS = 'http://www.w3.org/2000/svg';

  // Graph-paper glow follows a mouse only; touch screens keep the plain grid.
  addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    document.body.style.setProperty('--mx', e.clientX + 'px');
    document.body.style.setProperty('--my', e.clientY + 'px');
  }, { passive: true });

  async function type(el) {
    const speed = Number(el.dataset.speed) || 40;
    for (const ch of el.dataset.text) {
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
    svg.querySelector('.coord')?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: 1600, fill: 'forwards' });
    svg.querySelector('.halo')?.animate([{ opacity: .12 }, { opacity: .35 }],
      { duration: 6000, delay: 1700, iterations: Infinity, direction: 'alternate', fill: 'both' });
  }

  async function play() {
    const mol = document.querySelector('svg.mol');
    if (mol) molecule(mol);
    const typed = [...document.querySelectorAll('[data-type]')];
    // Empty every typed element up front, so a cursor sits right after its prompt instead of after blank space.
    for (const el of typed) {
      el.dataset.text = el.textContent;
      el.textContent = '';
      el.classList.add('on');
    }
    for (const [i, el] of typed.entries()) {
      if (i) await wait(500);
      await type(el);
    }
    const grid = document.querySelector('.grid[data-stagger]');
    if (!grid) return;
    await wait(250);
    for (const card of grid.querySelectorAll('.card')) {
      card.classList.add('in');
      await wait(110);
    }
  }

  const start = () => play().catch(err => {
    // Never leave content hidden: fall back to the finished page.
    root.classList.remove('js');
    console.error(err);
  });
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', start) : start();
})();
