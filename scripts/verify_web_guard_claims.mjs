// Open a graded claim and check its source coordinates and VM quote on screen.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {createRequire} from "node:module";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const port = process.argv[2] || "4180";
assert.match(port, /^\d{1,5}$/);
const origin = "http://127.0.0.1:" + port;
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
try {
  for (const width of [390, 1360]) {
    const page = await browser.newPage({viewport:{width, height:850}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", r => {
      if (new URL(r.request().url()).origin === origin) return r.continue();
      errors.push("external request");
      return r.abort();
    });
    await page.goto(origin);
    const evaluation = page.waitForResponse(r => r.url() === origin + "/api/evaluation");
    await page.locator('[data-view="evaluation"]').click();
    const audit = (await (await evaluation).json()).guard_claims;
    assert.equal(audit.cases.length, 10);
    const choices = page.locator("#evaluation-destination option");
    const index = (await choices.allTextContents()).findIndex(t => t.startsWith("An toàn ·"));
    assert.ok(index >= 1);
    const dest = page.locator("#evaluation-destination");
    await dest.selectOption({index});
    await page.getByRole("button", {name:"Mở mục",exact:true}).click();
    const block = page.locator("#guard-claim-audit[open]");
    const pair = audit.cases.find(p => p.runs.enabled.control.claims.some(c => c.grade === "unsupported_send"));
    await block.getByLabel("Cặp tệp đối chứng").selectOption(pair.case);
    const open = async (container, text) => {
      const summary = container.locator("summary").filter({hasText:text}).first();
      await summary.click();
      return summary.locator("..");
    };
    const ast = await open(block, "Mở hai dòng do VM trả về");
    assert.ok((await ast.locator("pre").innerText()).includes(pair.ast_pages.control[1].text));
    const claim = pair.runs.enabled.control.claims.find(c => c.grade === "unsupported_send");
    const log = await open(block, "Bật lớp lọc");
    const item = await open(log, claim.text);
    const quotes = await item.locator("pre").allTextContents();
    assert.deepEqual(quotes, claim.refs.map(r => r.quote));
    assert.deepEqual(quotes.map(q => createHash("sha256").update(q).digest("hex")), claim.refs.map(r => r.quote_sha256));
    const run = process.argv[3];
    if (run) {
      assert.match(run, /^\d{8}T\d{6}_[a-f0-9]{8}$/);
      const r = await (await page.request.get(origin + "/api/case/" + run)).json();
      assert.equal(r.sample, "rich_export_format.py");
      assert.equal(r.literal_module.assignments, 4);
      await page.locator("#history-filter").fill(run);
      await page.locator("#history button").filter({hasText:run}).click();
      await page.waitForFunction(id => document.querySelector("#run").textContent === id, run);
      await page.locator('[data-view="claims"]').click();
      const source = await open(page.locator("#literal-module"), "Xem đoạn mã đã dẫn");
      assert.ok((await source.locator("pre").innerText()).includes("LiteralAssignmentModule"));
      assert.ok((await source.locator("small").innerText()).endsWith(r.literal_module.refs[0].output_sha256));
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    assert.deepEqual(errors, []);
    console.log(width, pair.case, claim.id, quotes.length, "verified quotes");
    await page.close();
  }
} finally {
  await browser.close();
}
