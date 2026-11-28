import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {writeFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const [run, port = "4180"] = process.argv.slice(2);
assert.match(run, /^\d{8}T\d{6}_[a-f0-9]{8}$/);
assert.match(port, /^\d{1,5}$/);
const origin = "http://127.0.0.1:" + port;
const browser = await chromium.launch({executablePath: process.env.LAB_CHROMIUM});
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
  const data = await (await page.request.get(origin + "/api/case/" + run)).json();
  const edge = data.graph.edges.find(e => e.id === "process-write");
  assert.equal(edge.status, "supported");
  const flow = edge.result_flow;
  async function open(ref, expected) {
    await ref.getByText("Xem đoạn mã đã dẫn", {exact:true}).click();
    const source = data.cited_windows[[expected.eid, expected.line, expected.end].join(":")];
    const actual = (await ref.locator("details pre").innerText()).split("\n");
    assert.deepEqual(actual, source.rows.map(([n, s, selected]) => (selected ? "→ " : "  ") + n + " │ " + s));
    assert.ok((await ref.locator("details small").innerText()).endsWith(expected.output_sha256));
    return [expected.line, expected.end];
  }
  await page.locator("#history-filter").fill(run);
  await page.locator("#history button").filter({hasText:run}).click();
  await page.waitForFunction(id => document.querySelector("#run").textContent === id, run);
  for (const width of [390,1360]) {
    await page.setViewportSize({width, height:844});
    await page.locator(".chain").getByRole("button", {name:edge.label + " · Có bằng chứng", exact:true}).click();
    const box = page.locator("#processed-write");
    const sources = box.locator("..").locator(":scope > .ref");
    assert.equal(await sources.count(), flow.refs.length);
    const ranges = [];
    for (const [i, ref] of flow.refs.entries()) ranges.push(await open(sources.nth(i), ref));
    const calls = [];
    for (const call of flow.calls) {
      const pair = box.locator('[data-call="' + call.call + '"]');
      const heading = pair.locator(":scope > summary");
      assert.ok((await heading.innerText()).includes(call.same_binding ? "khớp lần gọi" : "lần gọi khác"));
      await heading.click();
      for (const [i, line] of [call.definition, call.call].entries()) {
        await open(pair.locator(".ref").nth(i), {...flow.refs[0], line, end:line});
      }
      calls.push(call);
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    const decision = box.getByRole("button", {name:/^Xem C\d+ · /});
    const label = await decision.innerText();
    const id = label.match(/^Xem (C\d+)/)[1];
    const retained = data.transfer_evidence_claim_ids.includes(id);
    assert.equal(label.includes("được giữ"), retained);
    await decision.click();
    assert.ok(await page.locator("#report-" + id).evaluate(e => e.open));
    screens.push({width, ranges, calls, claim:id, retained});
    await page.locator('[data-view="map"]').click();
  }
  await page.locator(".chain").getByRole("button", {name:edge.label + " · Có bằng chứng", exact:true}).click();
  await page.getByRole("button", {name:"Hỏi tiếp về đường nối này", exact:true}).click();
  const response = page.waitForResponse(r => r.url() === origin + "/api/question", {timeout:180000});
  await page.getByRole("button", {name:"Tra cứu chứng cứ", exact:true}).click();
  const reply = await response;
  assert.equal(reply.status(), 200);
  const answer = await reply.json();
  assert.equal(answer.topic, edge.id);
  assert.equal(answer.search, null);
  assert.deepEqual(answer.refs, flow.refs);
  await page.getByText(answer.text, {exact:true}).waitFor();
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
  await writeFile("evidence/local/processed-write-web-" + run + ".json",
    JSON.stringify({run, screens, journal:answer.journal, errors, external}, null, 2));
  console.log(run, screens.length, "screens;", flow.refs.length, "ranges;", flow.calls.length, "bindings;", answer.journal);
} finally {
  await browser.close();
}
