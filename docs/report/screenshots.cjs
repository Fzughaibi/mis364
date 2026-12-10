// Screenshots of the running platform for the report.  Start the app first (npm run build && PORT=3100 npm start)
// on freshly seeded data, then: node docs/report/screenshots.cjs [base-url]
const { chromium } = require("playwright");
const path = require("path");
const B = process.argv[2] || "http://localhost:3100";
const OUT = path.join(__dirname, "assets");

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const shot = (name, opts = {}) => page.screenshot({ path: path.join(OUT, name), ...opts });
  const login = async (email) => {
    await page.goto(B + "/login");
    await page.fill("#email", email); await page.fill("#password", "Wafi@1234");
    await page.click('form button:has-text("دخول")'); await page.waitForLoadState("networkidle");
  };

  await page.goto(B + "/"); await shot("w-home.png");

  // applicant: rule 3 case (demo application 6)
  await page.goto(B + "/apply?income=9000&obligations=1800&serviceMonths=30&sector=gov&amount=120000&termMonths=60");
  await shot("w-apply.png");
  await page.click("text=لماذا هذا القرار؟");
  const sections = page.locator("#why section");
  await sections.nth(0).screenshot({ path: path.join(OUT, "w-why-checks.png") });
  await sections.nth(1).screenshot({ path: path.join(OUT, "w-why-rule.png") });
  await sections.nth(2).screenshot({ path: path.join(OUT, "w-why-tree.png") });
  await sections.nth(3).screenshot({ path: path.join(OUT, "w-why-whatif.png") });

  await login("applicant@wafi.demo");
  await page.goto(B + "/my-applications"); await shot("w-my.png");
  await page.click('button:has-text("خروج")'); await page.waitForURL(B + "/");

  await login("officer@wafi.demo");
  await page.goto(B + "/officer"); await shot("w-officer.png");
  await page.goto(B + "/officer/applications/7");
  await page.fill("#note", "النسبة قريبة من الحد؛ يُعتمد بعد التحقق من خطاب الراتب.");
  await page.click('button:has-text("اعتماد")'); await page.waitForSelector("text=حُفظ القرار");
  await page.goto(B + "/officer/applications/7"); await shot("w-detail.png");
  await page.goto(B + "/officer/rules"); await shot("w-rules.png");
  await page.goto(B + "/officer/audit"); await shot("w-audit.png");
  await page.goto(B + "/model");
  await page.locator("section").nth(1).screenshot({ path: path.join(OUT, "w-model-table.png") });
  await browser.close();
})();
