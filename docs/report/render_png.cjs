// Screenshots the first <svg> of an HTML file to a PNG (used for the tree in the Word report).
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const [src, out] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 2 });
  await page.goto("file://" + path.resolve(src), { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await page.locator("svg").first().screenshot({ path: out });
  await browser.close();
})();
