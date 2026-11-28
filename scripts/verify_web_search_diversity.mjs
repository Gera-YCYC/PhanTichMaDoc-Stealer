import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {writeFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const [origin] = process.argv.slice(2);
assert.equal(new URL(origin).hostname, "127.0.0.1");
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [], external = [], screens = [];
  page.on("pageerror", error => errors.push(error.name));
  await page.route("**/*", route => {
    if (new URL(route.request().url()).origin === origin) return route.continue();
    external.push(route.request().resourceType());
    return route.abort();
  });
  await page.goto(origin);
  const response = page.waitForResponse(r => r.url() === origin + "/api/evaluation", {timeout:120000});
  await page.locator('[data-view="evaluation"]').click();
  const evaluation = await (await response).json();
  const data = evaluation.search_diversity;
  assert.equal(evaluation.search_reports.length, 2);
  for (const width of [390,1360]) {
    await page.setViewportSize({width,height:844});
    const samples = [];
    for (const branch of ["python","gomorrah","mercurial"]) {
      await page.locator(".evaluation-sample").selectOption(branch);
      const section = page.locator("#search-diversity");
      if (!(await section.evaluate(e => e.open))) await section.locator(":scope > summary").click();
      const seen = data[branch];
      assert.deepEqual(await section.locator(":scope > .table-wrap tbody tr").allTextContents(), [
        "Xếp hạng ban đầu" + seen.rows.ranked + seen.complete.ranked,
        "Ưu tiên vị trí mới" + seen.rows.fresh + seen.complete.fresh,
      ]);
      assert.ok((await section.innerText()).includes("đổi kết quả thứ hai ở " + seen.swapped + " bước"));
      const citations = section.locator("#omission-citations");
      await citations.locator("summary").click();
      assert.equal(await citations.locator("tbody tr").count(), seen.omissions.one_prompt);
      if (branch === "python") {
        const unit = citations.locator("tbody tr").filter({hasText:"PY24-A16"});
        const match = width === 390 ? "C37" : "C8";
        const traceRun = evaluation.omission_citations.python.run;
        await unit.getByRole("button", {name:new RegExp("^" + match + " ·")}).click();
        await page.waitForFunction(({id,run}) => document.querySelector("#run")?.textContent === run
          && document.getElementById("report-" + id)?.open, {id:match,run:traceRun});
        const card = page.locator("#report-" + match);
        await card.getByText("Xem đoạn mã đã dẫn", {exact:true}).first().click();
        assert.match(await card.locator(".ref details[open] pre").first().innerText(), /→ \d+ │/);
        const back = page.waitForResponse(r => r.url() === origin + "/api/evaluation");
        await page.locator('[data-view="evaluation"]').click();
        await back;
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      samples.push({branch, complete:seen.complete, rows:seen.rows});
    }
    const reports = page.locator("#search-reports");
    await reports.locator("summary").click();
    const published = evaluation.search_reports;
    const rows = await reports.locator("tbody tr").all();
    assert.equal(rows.length, published.length);
    for (const [i, row] of rows.entries()) {
      const expected = published[i];
      const cells = await row.locator("td").allTextContents();
      assert.deepEqual(cells.slice(1,6), [expected.run, ...["correct","incorrect","unsupported","missed"]
        .map(key => String(expected.score[key]))]);
      assert.equal(cells.at(-1), expected.verdict);
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    const target = published[width === 390 ? 0 : 1].run;
    await reports.getByRole("button", {name:target, exact:true}).click();
    await page.waitForFunction(run => document.querySelector("#run")?.textContent === run, target);
    await page.locator("#panel details").first().waitFor();
    const reload = page.waitForResponse(r => r.url() === origin + "/api/evaluation");
    await page.locator('[data-view="evaluation"]').click();
    await reload;
    screens.push({width,samples,opened_report:target});
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
  await writeFile("evidence/local/search-diversity-screens.json", JSON.stringify({screens,errors,external}));
  console.log("3 paired searches at both widths and both live reports opened");
} finally {
  await browser.close();
}
