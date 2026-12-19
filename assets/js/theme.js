// valtas.dev theme toggle. CSS alone follows the OS (prefers-color-scheme); this button overrides it and remembers
// the choice. The inline <head> script applies a stored choice before first paint and adds html.theme-js, which shows
// the button. See docs/style-guide.md, "Theme".
(() => {
  const root = document.documentElement;
  const osLight = matchMedia('(prefers-color-scheme: light)');
  const current = () => root.dataset.theme || (osLight.matches ? 'light' : 'dark');
  const buttons = document.querySelectorAll('button.theme');

  // The button's name says what it will do. With an explicit choice, the browser's UI color follows it too
  // (without one, the two media-matched theme-color metas already do).
  function sync() {
    const label = `Switch to ${current() === 'light' ? 'dark' : 'light'} mode`;
    for (const b of buttons) {
      b.setAttribute('aria-label', label);
      b.title = label;
    }
    if (root.dataset.theme) {
      const bg = getComputedStyle(root).getPropertyValue('--bg').trim();
      for (const m of document.querySelectorAll('meta[name="theme-color"]')) m.content = bg;
    }
  }

  for (const b of buttons) b.addEventListener('click', () => {
    root.dataset.theme = current() === 'light' ? 'dark' : 'light';
    try { localStorage.setItem('theme', root.dataset.theme); } catch (e) { /* private mode: this page only */ }
    sync();
  });
  osLight.addEventListener('change', sync);
  sync();
})();
