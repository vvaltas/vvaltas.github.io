// Rebuild cv/vasili-valtas-cv.pdf from cv/index.html's print layout. Run after every CV edit: node tests/cv_pdf.js
// Needs Playwright with Chromium. Pages are served from this folder as https://valtas.dev, so links in the PDF work.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const root = path.join(__dirname, '..'), types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.woff2': 'font/woff2' };

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ reducedMotion: 'reduce' });
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      const file = path.join(root, url.pathname.endsWith('/') ? url.pathname + 'index.html' : url.pathname);
      if (url.origin !== 'https://valtas.dev' || !fs.existsSync(file)) return route.abort();
      return route.fulfill({ body: fs.readFileSync(file), contentType: types[path.extname(file)] });
    });
    await page.goto('https://valtas.dev/cv/');
    await page.emulateMedia({ media: 'print' });
    await page.evaluate(() => document.fonts.ready);
    await page.pdf({ path: path.join(root, 'cv/vasili-valtas-cv.pdf'), preferCSSPageSize: true, tagged: true });
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
