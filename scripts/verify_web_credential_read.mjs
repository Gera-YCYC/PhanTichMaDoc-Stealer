// Check the published results and open the original citations on the local history server.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const origin = "http://127.0.0.1:" + Number(process.argv[2] || 4180);
const data = JSON.parse(await readFile(new URL("../deliverables/real-demo-evidence/credential-read-explicit-operations.json", import.meta.url)));
const browser = await chromium.launch({executablePath: process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/*", route => {
    const req = route.request();
    if (new URL(req.url()).origin === origin && req.method() === "GET") return route.continue();
    errors.push("Unexpected request " + req.method());
    return route.abort();
  });
  await page.goto(origin);
  for (const width of [390, 1360]) {
    await page.setViewportSize({width, height:844});
    for (const arm of data.arms.slice(0,2)) {
      await page.locator('[data-view="evaluation"]').click();
      const block = page.locator("#credential-read-study");
      await block.locator("summary").click();
      assert.equal(await block.locator("table").first().locator("tbody tr").count(), 4);
      const last = block.locator("table").first().locator("tbody tr").last();
      assert.ok((await last.innerText()).includes(data.arms.at(-1).choice + " · Loại"));
      assert.ok((await block.innerText()).includes(data.journals[data.synthesis.run]));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      await block.getByRole("button", {name:new RegExp("^Mở " + arm.expected + " trong lượt ")}).click();
      const claim = page.locator("#report-" + arm.expected + "[open]");
      await claim.waitFor();
      const item = arm.options.find(o => o.claim === arm.expected);
      for (const n of [item.query, item.call]) {
        const ref = claim.locator(".ref").filter({has:page.getByText(new RegExp("· dòng " + n + "$"))});
        await ref.getByText("Xem đoạn mã đã dẫn", {exact:true}).click();
        const details = ref.locator("details[open]");
        const marked = await details.locator("pre").innerText();
        assert.ok(marked.split("\n").some(line => line.startsWith("→ " + n + " │ ")));
        assert.ok((await details.locator("small").innerText()).endsWith(item.output_sha256));
      }
    }
    console.log(width, "verified both journals, four conditions and source rows");
  }
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
