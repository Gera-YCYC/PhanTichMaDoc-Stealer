import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const port = process.argv[2];
assert.match(port, /^\d{1,5}$/);
const origin = "http://127.0.0.1:" + port;
const result = JSON.parse(await readFile(new URL("../deliverables/real-demo-evidence/source-program-verdicts.json",import.meta.url)));
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/*", route => {
    const request = route.request();
    if (new URL(request.url()).origin === origin && request.method() === "GET") return route.continue();
    errors.push(request.method() + " " + new URL(request.url()).pathname);
    return route.abort();
  });
  await page.goto(origin);
  const portable = process.argv.includes("--portable");
  for (const width of [390,1360]) {
    await page.setViewportSize({width,height:844});
    for (const r of result.runs.filter(r => r.program)) {
      await page.locator('[data-view=evaluation]').click();
      const section = page.locator("#source-program-study");
      await section.locator(":scope > summary").click();
      assert.equal(await section.locator("tbody tr").count(),result.runs.length);
      const verdicts = await section.locator("tbody tr td:nth-child(3)").allTextContents();
      assert.deepEqual(verdicts, result.runs.map(row => row.verdict));
      const exchange = section.locator("details").filter({hasText:r.run});
      await exchange.locator("summary").click();
      assert.deepEqual(await exchange.locator("pre").allTextContents(),[...r.exchange.messages.map(m=>m.content),r.exchange.raw_response]);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      if (portable) {
        assert.equal(await section.getByRole("button").count(),0);
        break;
      }
      await section.getByRole("button",{name:"Mở C1 · " + r.run}).click();
      const panel = page.locator("#literal-module");
      await page.locator("#report-C1[open]").waitFor();
      assert.ok((await panel.innerText()).includes(r.program.decision.scope));
      for (const [i, ref] of r.program.refs.entries()) {
        const source = panel.locator(".ref").nth(i);
        await source.getByText("Xem đoạn mã đã dẫn").click();
        const marked = (await source.locator("details pre").innerText()).split("\n").filter(l => l.startsWith("→ "));
        assert.equal(marked.length,1);
        assert.ok(marked[0].startsWith("→ " + ref.line + " │ "));
        assert.ok((await source.locator("details small").innerText()).endsWith(ref.output_sha256));
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
    }
    console.log(width, portable ? "portable comparison verified" : "both live reports and cited VM rows verified");
  }
  assert.deepEqual(errors,[]);
} finally {
  await browser.close();
}
