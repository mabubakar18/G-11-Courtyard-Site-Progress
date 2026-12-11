const { chromium } = require('playwright');
const SCR='/tmp/claude-0/-home-claude/eb435305-cb69-58cd-bc88-67a49e32569e/scratchpad/site3/';
async function run(b, file, opener, label, tab='today') {
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + file, { waitUntil: 'load' });
  await p.waitForTimeout(5800);
  // go to tab with photos
  await p.evaluate((tb) => { const t = document.querySelector('[data-tab="'+tb+'"]') || document.querySelector('[data-go="'+tb+'"]'); if (t) t.click(); }, tab);
  await p.waitForTimeout(400);
  const n = await p.locator(opener).count();
  console.log(label, 'images found', n);
  if (!n) { await p.close(); return; }
  await p.locator(opener).nth(0).scrollIntoViewIfNeeded(); await p.locator(opener).nth(0).click({ position: { x: 60, y: 40 } });
  await p.waitForTimeout(300);
  const st = () => p.evaluate(() => ({ on: document.getElementById('lb').classList.contains('on'), count: document.getElementById('lb-count').textContent, tr: document.getElementById('lb-img').style.transform, cap: document.getElementById('lb-cap').textContent.slice(0,50) }));
  console.log(' open:', JSON.stringify(await st()));
  await p.click('#lb-next'); await p.waitForTimeout(150);
  console.log(' next:', (await st()).count);
  await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(150);
  console.log(' key left:', (await st()).count);
  await p.click('#lb-in'); await p.click('#lb-in'); await p.waitForTimeout(250);
  console.log(' zoom in x2:', (await st()).tr);
  await p.click('#lb-out'); await p.click('#lb-out'); await p.click('#lb-out'); await p.waitForTimeout(250);
  console.log(' zoom out:', (await st()).tr);
  // swipe: drag from right to left at scale 1
  const box = await p.locator('#lb-stage').boundingBox();
  const y = box.y + box.height / 2;
  await p.mouse.move(box.x + box.width * 0.8, y); await p.mouse.down();
  await p.mouse.move(box.x + box.width * 0.2, y, { steps: 8 }); await p.mouse.up();
  await p.waitForTimeout(250);
  console.log(' swipe left:', (await st()).count);
  await p.keyboard.press('Escape'); await p.waitForTimeout(150);
  console.log(' closed:', !(await st()).on);
  console.log(' errors', errs.length, errs.slice(0,3));
  await p.close();
}
(async () => {
  const b = await chromium.launch();
  await run(b, '/home/claude/g-11-courtyard-site-progress/index.html', '#photos img', 'PUBLIC today');
  await run(b, SCR + 'site_private.html', '.shot img', 'PRIVATE renders', 'design');
  await b.close();
})();
