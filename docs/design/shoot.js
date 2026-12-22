const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  for (const f of fs.readdirSync(__dirname).filter(f => f.endsWith('.html'))) {
    await p.goto(`file://${__dirname}/${f}`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
    await p.screenshot({ path: `${__dirname}/${f.replace('.html', '.png')}` });
  }
  await b.close();
})();
