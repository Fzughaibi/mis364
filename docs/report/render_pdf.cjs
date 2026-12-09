// Prints report.html to report.pdf with Chromium (A4, page numbers in the footer).
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const [src, out] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("file://" + path.resolve(src), { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({
    path: out, format: "A4", printBackground: true, displayHeaderFooter: true,
    headerTemplate: "<span></span>",
    footerTemplate: '<div style="width:100%;text-align:center;font-size:9px;color:#8A8680;"><span class="pageNumber"></span></div>',
    margin: { top: "16mm", bottom: "16mm", left: "17mm", right: "17mm" },
  });
  await browser.close();
})();
