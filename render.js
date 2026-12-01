// Renders X's OFFICIAL embed of each post (dark theme) to posts/<id>.png: same picture as a screen snip of the post.
// usage: node render.js <outdir> <id> [<id> ...]   (prints "OK <id>" / "FAIL <id> <why>" per post)
const fs = require('fs'), path = require('path');
let puppeteer; try { puppeteer = require('puppeteer-core'); } catch (e) { puppeteer = require('/workspace/ffp-v65-work/node_modules/puppeteer-core'); }
const CHROME = ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'].find((p) => fs.existsSync(p));
const [outdir, ...ids] = process.argv.slice(2);
const HANDLE = process.env.XHANDLE || 'NWSAtlanta';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  fs.mkdirSync(outdir, { recursive: true });
  const b = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--disable-gpu', '--hide-scrollbars'] });
  for (const id of ids) {
    let page;
    try {
      page = await b.newPage(); await page.emulateTimezone('America/New_York');
      await page.setViewport({ width: 570, height: 1600, deviceScaleFactor: 2 });
      await page.setContent(`<!doctype html><html><body style="margin:0;background:#000"><div id="w" style="width:550px;padding:10px 10px 10px 10px;background:#000"><blockquote class="twitter-tweet" data-theme="dark" data-dnt="true" data-width="550" data-conversation="none"><a href="https://twitter.com/${HANDLE}/status/${id}"></a></blockquote></div><script async src="https://platform.twitter.com/widgets.js"></script></body></html>`, { waitUntil: 'domcontentloaded' });
      let fr = null;
      for (let i = 0; i < 60 && !fr; i++) { await sleep(500); fr = page.frames().find((f) => /platform\.twitter\.com\/embed/.test(f.url())); }
      if (!fr) throw new Error('embed iframe never appeared');
      await fr.waitForSelector('article [data-testid="tweetText"], article time', { timeout: 30000 });
      // make it match the pure-black X look and drop the follow / reply / copy-link / read-more chrome
      await fr.evaluate(() => {
        const art = document.querySelector('article');
        const kids = [...art.children];
        // footer rows: actions (Reply / Copy link) and "Read more on X"
        kids.filter((k) => /Read more on X/.test(k.textContent) || (/Copy link/.test(k.textContent) && !/tweetText/.test(k.innerHTML))).forEach((k) => { k.style.display = 'none'; });
        // header: hide "· Follow"
        art.querySelectorAll('a,span,div').forEach((e) => { if (e.children.length === 0 && /^(Follow|·)$/.test(e.textContent.trim())) { const row = e.closest('a') || e; row.style.display = 'none'; } });
        [...art.querySelectorAll('a')].filter((a) => /^Follow$/.test(a.textContent.trim())).forEach((a) => { a.style.display = 'none'; });
        const BG = 'rgb(21, 32, 43)';
        [art, ...art.querySelectorAll('*')].forEach((e) => { if (getComputedStyle(e).backgroundColor === BG) e.style.setProperty('background-color', '#000', 'important'); });
      });
      // images and fonts loaded, height settled
      await fr.evaluate(async () => { await Promise.all([...document.images].map((i) => i.complete ? 1 : new Promise((r) => { i.onload = i.onerror = r; }))); if (document.fonts) await document.fonts.ready; });
      await sleep(1500);
      const h = await fr.evaluate(() => Math.ceil(document.querySelector('article').getBoundingClientRect().bottom) + 2);
      await page.evaluate((h) => { const f = document.querySelector('iframe'); f.style.height = h + 'px'; f.style.maxHeight = 'none'; }, h);
      await sleep(400);
      const el = await page.$('#w');
      await el.screenshot({ path: path.join(outdir, id + '.png') });
      console.log('OK', id);
    } catch (e) { console.log('FAIL', id, String(e.message || e).slice(0, 120)); }
    finally { if (page) await page.close().catch(() => {}); }
  }
  await b.close();
})();
