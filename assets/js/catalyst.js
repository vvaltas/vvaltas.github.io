// valtas.dev 3D catalyst: cobalt phthalocyanine over a carbon sheet that a slider rolls into narrower nanotubes.
// Fills every [data-catalyst] element. Without this file the home page keeps its SVG molecule and the results page its
// chart. Geometry is idealized and generated here; the energies are the ones in the results page's table
// (tests/check_site.py, test_catalyst_values_match_results). See docs/style-guide.md, "3D catalyst".
(() => {
  const CC = 1.42;           // C–C bond in graphene, Å
  const CELLS = 6;           // unit cells around the sheet: 3 × 6 × 1.42 Å, so it closes exactly at (6,6)
  const ROWS = 8;            // unit cells along the tube axis
  const GAP = 3.35;          // height of the molecule above the carbon, Å
  const EXAGGERATE = 4;      // the molecule's bend is drawn this many times larger than in the simulations
  const SVG_UNITS = 34;      // units per Å in the home page's SVG drawing
  const WIDTH = 3 * CC * CELLS;
  const radius = n => 3 * n * CC / (2 * Math.PI);  // armchair (n,n) tube

  // dome: the molecule's mean bend toward the carbon in molecular dynamics, degrees. (8,8) had no such run, so its
  // picture uses drawnDome, halfway between its neighbors, and the readout says so.
  // sheet: how visible the carbon is. bend: 1/radius. span: Å across the stage. mid: height of the view's center.
  const STOPS = [
    { name: 'no support', tick: 'none', dg: 0.29, dome: 0, bendText: 'about 0°', sheet: 0, bend: 0, span: 19, mid: 0,
      note: 'With no carbon, nitrate attaches least easily.' },
    { name: 'graphene', tick: 'flat', dg: 0.12, dome: 0.8, sheet: 1, bend: 0, span: 30, mid: -1.7,
      note: 'Flat carbon (graphene) makes attaching easier.' },
    { name: '(12,12) nanotube', tick: 'wide tube', dg: 0.12, dome: 3.7, sheet: 1, bend: 1 / radius(12), span: 31, mid: -4,
      note: 'Rolled into a (12,12) nanotube: almost no change.' },
    { name: '(8,8) nanotube', tick: 'medium', dg: 0.12, drawnDome: 4.9, bendText: 'not run', sheet: 1, bend: 1 / radius(8), span: 31, mid: -5.5,
      note: '(8,8) nanotube: still no real change. The bend drawn is a guess.' },
    { name: '(6,6) nanotube', tick: 'narrow', dg: 0.08, dome: 6.1, sheet: 1, bend: 1 / radius(6), span: 29, mid: -5.5,
      note: '(6,6) nanotube: slightly easier, but too little to be sure of.' },
  ];

  // One quarter of the ligand in the SVG's units (one ring arm and one bridging N), turned four times.
  // Atom 0 is Co. Bonds are [atom, atom] pairs; the four Co–N ones come first.
  function molecule() {
    const quarter = [[65.3, 0, 'N'], [93.5, -37.7], [93.5, 37.7], [141.1, -23.8], [141.1, 23.8],
      [182.2, -47.9], [182.2, 47.9], [223.4, -23.8], [223.4, 23.8], [81.3, -81.3, 'N']];
    const inner = [[0, 1], [0, 2], [1, 3], [2, 4], [3, 4], [3, 5], [4, 6], [5, 7], [6, 8], [7, 8], [1, 9]];
    const atoms = [{ x: 0, y: 0, z: 0, el: 'Co' }], coord = [], bonds = [];
    for (let q = 0; q < 4; q++) {
      const a = Math.PI / 4 + q * Math.PI / 2, c = Math.cos(a), s = Math.sin(a), at = i => 1 + q * 10 + i;
      for (const [x, y, el = 'C'] of quarter)
        // out: distance along this quarter's arm beyond its inner N, the hinge the arm bends at. ax, ay: the arm's direction.
        atoms.push({ x: (x * c - y * s) / SVG_UNITS, y: (x * s + y * c) / SVG_UNITS, z: 0, el,
          out: (x - 65.3) / SVG_UNITS, ax: c, ay: s, arm: x !== 81.3 });
      coord.push([0, at(0)]);
      for (const [i, j] of inner) bonds.push([at(i), at(j)]);
      bonds.push([at(2), 1 + ((q + 1) % 4) * 10 + 9]);  // to the next quarter's bridging N
    }
    return { atoms, coord, bonds };
  }

  // Tilt the four arms down toward the carbon by `angle` (radians) without stretching them. The bridging N follow.
  function dome(p, angle) {
    if (!p.out || !angle) return p;  // Co and the inner N stay put
    const slide = p.arm ? p.out * (Math.cos(angle) - 1) : 0;
    return { x: p.x + p.ax * slide, y: p.y + p.ay * slide, z: -p.out * Math.sin(angle), el: p.el };
  }

  // Flat graphene, armchair direction along x (around the tube) and zigzag along y (the tube axis).
  // seam: bonds drawn only once the sheet has closed into the (6,6) tube, joining its two edges.
  function sheet() {
    const w = 3 * CC, h = Math.sqrt(3) * CC, atoms = [], bonds = [], seam = [];
    const id = (i, j, k) => (i * ROWS + j) * 4 + k;
    for (let i = 0; i < CELLS; i++) for (let j = 0; j < ROWS; j++) {
      const x = i * w - WIDTH / 2 + CC / 2, y = (j - ROWS / 2 + .25) * h, last = i === CELLS - 1;
      atoms.push({ x, y }, { x: x + CC / 2, y: y + h / 2 }, { x: x + 1.5 * CC, y: y + h / 2 }, { x: x + 2 * CC, y });
      // The two corner atoms would hang by one bond on the open sheet, so theirs wait for the seam.
      (i || j ? bonds : seam).push([id(i, j, 0), id(i, j, 1)]);
      (!last || j ? bonds : seam).push([id(i, j, 2), id(i, j, 3)]);
      bonds.push([id(i, j, 1), id(i, j, 2)]);
      if (j + 1 < ROWS) bonds.push([id(i, j, 1), id(i, j + 1, 0)], [id(i, j, 2), id(i, j + 1, 3)]);
      (last ? seam : bonds).push([id(i, j, 3), id((i + 1) % CELLS, j, 0)]);
    }
    return { atoms, bonds, seam };
  }

  // Wrap a flat point onto a tube of curvature `bend`, with the tube's top staying GAP below the molecule.
  const roll = (p, bend) => bend < 1e-4 ? { x: p.x, y: p.y, z: -GAP }
    : { x: Math.sin(p.x * bend) / bend, y: p.y, z: (Math.cos(p.x * bend) - 1) / bend - GAP };

  if (typeof document === 'undefined') {  // node, for the checks
    module.exports = { STOPS, EXAGGERATE, molecule, dome, sheet, roll, radius };
    return;
  }

  const TOP = { yaw: 0, pitch: 0 }, SIDE = { yaw: 0, pitch: Math.PI / 2 }, HOME = { yaw: .5, pitch: .95 };
  const FIT = 1.375;  // the picture's width is at most this many times the stage's height
  const START = 1;  // graphene
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.documentElement;
  const mol = molecule(), carbon = sheet();
  const bent = s => s.bendText || `${s.dome.toFixed(1)}°`;
  const energy = s => `+${s.dg.toFixed(2)} eV`;
  const make = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  };

  function mount(box, index) {
    const svg = box.querySelector('svg.mol');
    const stage = make('div', 'stage'), canvas = make('canvas'), panel = make('div', 'panel');
    canvas.setAttribute('role', 'img');
    if (svg) stage.append(svg);
    stage.append(canvas);

    const id = `support-${index}`;
    const label = make('label', '', 'carbon underneath');
    label.htmlFor = id;
    const intro = make('p', 'intro', 'The green molecule is the catalyst. Before it can turn nitrate into ammonia, nitrate has to attach to it (not drawn). Slide to change the carbon underneath.');
    const hint = make('span', 'hint', 'drag to turn');
    hint.setAttribute('aria-hidden', 'true');
    stage.append(hint);
    const views = make('div', 'views');
    const slider = make('input');
    Object.assign(slider, { id, type: 'range', min: 0, max: STOPS.length - 1, step: 1 });
    slider.value = START;
    // The five energies as dots above their stops. Never joined up: there is nothing in between.
    const levels = make('div', 'levels'), ticks = make('div', 'ticks');
    levels.append(make('span', 'way', 'lower = easier'));
    for (const e of [levels, ticks]) e.setAttribute('aria-hidden', 'true');
    STOPS.forEach((s, i) => {
      const t = make('span', '', s.tick), dot = make('span', 'level');
      dot.style.setProperty('--v', s.dg);
      for (const [e, parent] of [[t, ticks], [dot, levels]]) {
        e.style.setProperty('--at', i / (STOPS.length - 1));
        e.addEventListener('click', () => { slider.value = i; choose(i); });
        parent.append(e);
      }
    });
    const readouts = make('div', 'readouts'), value = make('strong'), bendValue = make('strong');
    for (const [text, v] of [['cost to attach nitrate ', value], ['molecule’s bend ', bendValue]]) {
      const p = make('p', 'readout', text);
      p.append(v);
      readouts.append(p);
    }
    const note = make('p', 'note');
    const foot = make('p', 'fine', `The bend comes from molecular dynamics, except the medium tube’s, and is drawn ${EXAGGERATE}× larger. Idealized geometry; wider tubes are cut open.`);
    if (box.dataset.more) {
      const a = make('a', '', 'How I got these numbers');
      a.href = box.dataset.more;
      foot.append(' ', a);
    }
    const bar = make('div', 'bar-top');
    bar.append(label, views);
    panel.append(intro, bar, levels, slider, ticks, readouts, note, foot);
    box.append(stage, panel);

    const ctx = canvas.getContext('2d');
    const rows = [...document.querySelectorAll('.chart [data-stop]')];
    let colors, size = { w: 0, h: 0 }, frame = 0, live = false, tween = null;
    // Everything the picture depends on. Before the handover: the SVG's own view, from straight above, no carbon.
    let view = { ...TOP, sheet: 0, bend: 0, dome: 0, span: 480 / SVG_UNITS, mid: 0 };

    const shape = i => { const { sheet, bend, span, mid, dome, drawnDome = dome } = STOPS[i]; return { sheet, bend, span, mid, dome: drawnDome }; };

    function readColors() {
      const cs = getComputedStyle(root), get = n => cs.getPropertyValue(n).trim();
      colors = { bg: get('--bg'), ink: get('--ink'), mute: get('--mute'), mint: get('--mint'), sans: get('--sans') };
    }

    function animate(to, ms) {
      if (calm.matches || document.hidden) { tween = null; Object.assign(view, to); return draw(); }
      const from = {};
      for (const k in to) from[k] = view[k];
      tween = { from, to, ms, t0: performance.now() };
      redraw();
    }

    function redraw() { frame ||= requestAnimationFrame(tick); }

    function tick(now) {
      frame = 0;
      if (tween) {
        const { from, to, ms, t0 } = tween;
        const t = Math.min(1, Math.max(0, (now - t0) / ms)), e = t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2;
        for (const k in to) view[k] = from[k] + (to[k] - from[k]) * e;
        if (t === 1) tween = null; else redraw();
      }
      draw();
    }

    function draw() {
      const { w, h } = size;
      if (!w || !live) return;
      const cy = Math.cos(view.yaw), sy = Math.sin(view.yaw), cp = Math.cos(view.pitch), sp = Math.sin(view.pitch);
      const px = Math.min(w, h * FIT) / view.span, far = 75;
      // Turn about the vertical axis, tilt toward the viewer, then mild perspective. d is depth, larger is nearer.
      const project = p => {
        const x = p.x * cy - p.y * sy, y = p.x * sy + p.y * cy, z = p.z - view.mid;
        const d = z * cp - y * sp, f = far / (far - d);
        return { x: w / 2 + x * f * px, y: h / 2 - (y * cp + z * sp) * f * px, d, f, el: p.el };
      };
      const items = [];
      const link = (a, b, kind, alpha = 1) => items.push({ a, b, kind, alpha, d: (a.d + b.d) / 2 });
      if (view.sheet > .01) {
        const c = carbon.atoms.map(p => project(roll(p, view.bend)));
        for (const [i, j] of carbon.bonds) link(c[i], c[j], 'carbon', view.sheet);
        const closed = (view.bend * radius(6) - .97) / .03;  // edges join only once they meet
        if (closed > 0) for (const [i, j] of carbon.seam) link(c[i], c[j], 'carbon', view.sheet * closed);
      }
      const m = mol.atoms.map(p => project(dome(p, view.dome * EXAGGERATE * Math.PI / 180)));
      for (const [i, j] of mol.coord) link(m[i], m[j], 'coord');
      for (const [i, j] of mol.bonds) link(m[i], m[j], 'bond');
      for (const a of m) if (a.el !== 'C') items.push({ a, kind: a.el, d: a.d + .9 });
      items.sort((p, q) => p.d - q.d);

      ctx.clearRect(0, 0, w, h);
      ctx.lineCap = 'round';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const line = (a, b, width, color) => {
        ctx.lineWidth = width; ctx.strokeStyle = color;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      };
      const between = (a, b, t) => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
      const ball = (a, r, color) => { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(a.x, a.y, r, 0, 7); ctx.fill(); };
      const unit = Math.max(px, 9);
      for (const { a, b, kind, alpha, d } of items) {
        if (b) {
          const main = kind === 'bond', width = main ? unit * .19 : unit * .095;
          // A page-colored edge under each line makes nearer bonds pass in front of farther ones.
          ctx.globalAlpha = kind === 'carbon' ? alpha * .9 : 1;
          if (kind !== 'coord') line(between(a, b, .22), between(a, b, .78), width + unit * .16, colors.bg);
          ctx.globalAlpha = kind === 'carbon' ? alpha * Math.min(1, Math.max(.22, .72 + d * .045)) : 1;
          ctx.setLineDash(kind === 'coord' ? [unit * .12, unit * .24] : []);
          line(a, b, Math.max(1, width), kind === 'carbon' ? colors.mute : colors.mint);
          ctx.setLineDash([]);
        } else {
          ctx.globalAlpha = 1;
          const co = kind === 'Co', r = unit * (co ? .66 : .4) * a.f;
          ball(a, r, co ? colors.mint : colors.bg);
          ctx.fillStyle = co ? colors.bg : colors.ink;
          ctx.font = `600 ${(r * (co ? 1 : 1.45)).toFixed(1)}px ${colors.sans}`;
          ctx.fillText(kind, a.x, a.y + r * .06);
        }
      }
      ctx.globalAlpha = 1;
    }

    function resize() {
      const w = stage.clientWidth, h = stage.clientHeight, dpr = Math.min(devicePixelRatio || 1, 2);
      size = { w, h };
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();  // at once: setting the size cleared the canvas
    }

    function describe(i) {
      const s = STOPS[i];
      slider.setAttribute('aria-valuetext', `${s.name}, cost to attach nitrate ${energy(s)}, molecule’s bend ${bent(s)}. ${s.note}`);
      value.textContent = energy(s);
      bendValue.textContent = bent(s);
      note.textContent = s.note;
      for (const set of [ticks.children, levels.querySelectorAll('.level')]) [...set].forEach((e, j) => e.classList.toggle('on', i === j));
      for (const r of rows) r.classList.toggle('on', Number(r.dataset.stop) === i);
      canvas.setAttribute('aria-label', i
        ? `3D model: cobalt phthalocyanine on ${s.name === 'graphene' ? 'a flat graphene sheet' : 'a ' + s.name}`
        : '3D model: cobalt phthalocyanine on its own');
    }

    // Swap the SVG for the canvas. `to` is where the first move ends up.
    function handOver(to = { ...HOME, ...shape(Number(slider.value)) }, ms = 1400) {
      if (live) return;
      live = true;
      if (svg) {
        // Match the drawing's size on screen, so the canvas starts exactly where the SVG was.
        const drawn = svg.getBoundingClientRect().width;
        if (drawn) view.span = Math.min(size.w, size.h * FIT) / (drawn / 480 * SVG_UNITS);
        svg.setAttribute('aria-hidden', 'true');
      } else Object.assign(view, to);
      box.classList.add('live');
      animate(to, ms);
    }

    // Controls work before the handover too: they trigger it.
    function go(to, ms) { live ? animate({ ...(tween && tween.to), ...to }, ms) : handOver({ ...HOME, ...shape(Number(slider.value)), ...to }, ms); }
    function choose(i) { describe(i); go(shape(i), 550); }

    const pressed = b => { for (const v of views.children) v.setAttribute('aria-pressed', v === b); };
    slider.addEventListener('input', () => choose(Number(slider.value)));
    for (const [name, to] of [['top', TOP], ['side', SIDE], ['angled', HOME]]) {
      const b = make('button', '', name);
      b.type = 'button';
      b.setAttribute('aria-label', `${name} view`);
      b.setAttribute('aria-pressed', to === HOME);
      b.addEventListener('click', () => {
        const turn = 2 * Math.PI * Math.round((view.yaw - to.yaw) / (2 * Math.PI));  // the short way round
        pressed(b);
        go({ yaw: to.yaw + turn, pitch: to.pitch }, 550);
      });
      views.append(b);
    }

    let last = null;
    canvas.addEventListener('pointerdown', e => {
      if (e.button || e.isPrimary === false) return;  // a second finger is a pinch, not a turn
      handOver();
      // The hand takes over the view; a roll already under way still finishes.
      if (tween) for (const k of ['yaw', 'pitch']) delete tween.to[k];
      last = { x: e.clientX, y: e.clientY };
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', e => {
      if (!last || e.isPrimary === false) return;
      hint.remove();
      pressed(null);
      view.yaw += (e.clientX - last.x) * .01;
      view.pitch = Math.min(1.75, Math.max(0, view.pitch - (e.clientY - last.y) * .01));
      last = { x: e.clientX, y: e.clientY };
      redraw();
    });
    for (const end of ['pointerup', 'pointercancel']) canvas.addEventListener(end, () => { last = null; });

    const recolor = () => { readColors(); redraw(); };
    new MutationObserver(recolor).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
    matchMedia('(prefers-color-scheme: light)').addEventListener('change', recolor);
    new ResizeObserver(resize).observe(stage);

    readColors();
    resize();
    describe(START);
    document.fonts?.ready.then(redraw);

    // Wait for the SVG to finish drawing itself (site.js says when); otherwise start now.
    if (!svg || !root.classList.contains('js') || root.dataset.drawn !== undefined) handOver();
    else {
      document.addEventListener('mol-drawn', () => handOver(), { once: true });
      setTimeout(() => handOver(), 5000);
    }
  }

  document.querySelectorAll('[data-catalyst]').forEach(mount);
})();
