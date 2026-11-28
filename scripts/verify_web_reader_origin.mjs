import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {mkdir, writeFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const origin = process.argv[2] || "http://127.0.0.1:4180";
assert.equal(new URL(origin).hostname, "127.0.0.1");
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM || undefined});
try {
  const page = await browser.newPage();
  const errors = [], external = [], screens = [];
  page.on("pageerror", e => errors.push(e.name));
  await page.route("**/*", route => {
    if (new URL(route.request().url()).origin === origin) return route.continue();
    external.push(route.request().resourceType());
    return route.abort();
  });
  await page.goto(origin);
  const result = (await (await page.request.get(origin + "/api/evaluation")).json()).reader_origin;
  const parent = await (await page.request.get(origin + "/api/case/" + result.run)).json();
  assert.equal(parent.run, result.run);
  async function study(branch) {
    await page.locator('[data-view="evaluation"]').click();
    await page.locator(".evaluation-sample").selectOption(branch);
    const panel = page.locator("#reader-origin");
    const heading = panel.locator(":scope > summary");
    const destination = page.getByLabel("Đi tới kết quả");
    await destination.selectOption({label:await heading.innerText()});
    await page.getByRole("button", {name:"Mở mục", exact:true}).click();
    assert.ok(await panel.evaluate(e => e.open && document.activeElement === e.firstElementChild));
    return panel;
  }
  for (const width of [390,1360]) {
    await page.setViewportSize({width,height:844});
    const opened = [];
    for (const claim of result.claims) {
      const section = await study("gomorrah");
      const card = section.locator('[data-origin-claim="' + claim.id + '"]');
      await card.locator("summary").click();
      assert.equal(await card.locator("p").innerText(), claim.statement);
      await card.getByRole("button").click();
      const old = page.locator("#report-" + claim.parent_claim + "[open]");
      await old.waitFor();
      const refs = old.locator(":scope > .ref");
      const original = parent.claims.find(c => c.id === claim.parent_claim);
      assert.deepEqual(original.refs.map(r => r.line), claim.lines);
      assert.equal(await refs.count(), claim.lines.length);
      const digests = [];
      for (const [i, ref] of original.refs.entries()) {
        const source = refs.nth(i);
        await source.getByText("Xem đoạn mã đã dẫn", {exact:true}).click();
        const text = await source.locator("details[open] pre").innerText();
        assert.match(text, new RegExp("^→ " + ref.line + " │", "m"));
        const sha = parent.cited_windows[[ref.eid,ref.line,ref.end].join(":")].output_sha256;
        assert.ok((await source.locator("details small").innerText()).endsWith(sha));
        digests.push(sha);
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      opened.push({id:claim.id,parent_claim:claim.parent_claim,lines:claim.lines,output_sha256:digests});
    }
    const negative = await study("mercurial");
    assert.equal(await negative.locator("[data-origin-claim]").count(), 0);
    const neg = result.review.mercurial.context;
    const cells = await negative.locator("tbody tr").last().locator("td").allTextContents();
    assert.deepEqual(cells.slice(1), [neg.TP,neg.FP,neg.FN,neg.TN].map(String));
    const heading = page.getByRole("heading", {name:"Tìm liên kết trên 10 vị trí phát triển"});
    await page.getByLabel("Đi tới kết quả").selectOption({label:await heading.innerText()});
    await page.getByRole("button", {name:"Mở mục", exact:true}).click();
    assert.ok(await heading.evaluate(e => document.activeElement === e && e.getBoundingClientRect().top < innerHeight));
    screens.push({width,opened});
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
  await mkdir("evidence/local", {recursive:true});
  await writeFile("evidence/local/reader-origin-screens.json", JSON.stringify({run:result.run,screens,errors,external}));
  console.log("Verified", result.claims.length, "appendix entries and their three original source locations at both widths.");
} finally {
  await browser.close();
}
