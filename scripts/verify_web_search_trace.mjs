// Inspect recorded VM search responses on the map, including unsuccessful leads.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {mkdir, writeFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const [origin, run, edgeId] = process.argv.slice(2);
assert.equal(new URL(origin).hostname, "127.0.0.1");
assert.match(run, /^\d{8}T\d{6}_[a-f0-9]{8}$/);
const browser = await chromium.launch({executablePath: process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", err => errors.push(err.name));
  await page.route("**/*", route => new URL(route.request().url()).origin === origin
    ? route.continue() : route.abort());
  await page.goto(origin);
  await page.locator("#history-filter").fill(run);
  await page.locator("#history button").filter({hasText: run}).click();
  await page.waitForFunction(id => document.querySelector("#run").textContent === id, run);
  const response = await page.request.get(origin + "/api/case/" + run);
  assert.equal(response.status(), 200);
  const record = await response.json();
  const edge = record.graph.edges.find(e => e.id === edgeId);
  const attempts = record.search_attempts.filter(row => row.edge === edgeId);
  assert.ok(attempts.some(row => row.source_refs.length));
  const screens = [];
  for (const width of [390, 1360]) {
    await page.setViewportSize({width, height: 844});
    await page.locator(".chain").getByRole("button", {name: edge.label + " · " + ({
      missing: "Chưa tìm thấy", partial: "Cần kiểm tra thêm", supported: "Có bằng chứng",
    })[edge.status], exact: true}).click();
    const trace = page.locator("#edge-attempts");
    await trace.locator("summary").first().click();
    const steps = [];
    for (const attempt of attempts) {
      const row = trace.locator('li[data-step="' + attempt.step + '"]');
      assert.equal(await row.locator(".ref").count(), attempt.source_refs.length);
      const sources = [];
      for (const [i, ref] of attempt.source_refs.entries()) {
        const source = row.locator(".ref").nth(i);
        await source.getByText("Xem đoạn mã đã dẫn", {exact: true}).click();
        const saved = attempt.windows[[ref.eid, ref.line, ref.end].join(":")];
        const display = (await source.locator("details pre").innerText()).split("\n").filter(s => s !== "…");
        assert.deepEqual(display, saved.rows.map(([n, s, selected]) => (selected ? "→ " : "  ") + n + " │ " + s));
        assert.ok((await source.locator("details small").innerText()).endsWith(ref.output_sha256));
        sources.push({eid: ref.eid, line: ref.line, output_sha256: ref.output_sha256,
          visible_lines: saved.rows.map(([n]) => n)});
      }
      steps.push({step: attempt.step, hits: attempt.hits, status: attempt.status, sources});
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    screens.push({width, steps});
  }
  assert.deepEqual(errors, []);
  await mkdir("evidence/local", {recursive: true});
  await writeFile("evidence/local/trace-web-" + run + ".json", JSON.stringify({run, edge: edgeId, screens, errors}));
  console.log(run, edgeId, screens[0].steps.length, "steps", screens[0].steps.reduce((s, r) => s + r.sources.length, 0), "anchors per viewport");
} finally {
  await browser.close();
}
