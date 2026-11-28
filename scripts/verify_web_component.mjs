// Read the catalog comparison and open its original ILSpy rows in the lab UI.
import assert from "node:assert/strict";
import {mkdir, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const [run, port, ask] = process.argv.slice(2);
assert.match(run, /^\d{8}T\d{6}_[a-f0-9]{8}$/);
assert.match(port, /^\d{1,5}$/);
const origin = "http://127.0.0.1:" + port;
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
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
  await page.locator("#history-filter").fill(run);
  await page.locator("#history button").filter({hasText:run}).click();
  await page.waitForFunction(id => document.querySelector("#run").textContent === id, run);
  const response = await page.request.get(origin + "/api/case/" + run);
  assert.equal(response.status(), 200);
  const data = await response.json(), proof = data.component_assessment;
  const opened = async (container, ref) => {
    await container.getByText("Xem đoạn mã đã dẫn", {exact:true}).click();
    const lines = [...(await container.locator("details pre").innerText()).matchAll(/^→ (\d+) │ /gm)].map(m => +m[1]);
    assert.deepEqual(lines, Array.from({length:ref.end-ref.line+1}, (_,i) => ref.line+i));
    assert.ok((await container.locator("details small").innerText()).endsWith(ref.output_sha256));
    return {eid:ref.eid, lines, output_sha256:ref.output_sha256};
  };
  for (const width of [390, 1360]) {
    await page.setViewportSize({width, height:844});
    if (ask === "--choices") {
      await page.locator('[data-view="evaluation"]').click();
      const block = page.locator("#component-purpose");
      const title = await block.locator(":scope > summary").innerText();
      await page.getByLabel("Đi tới kết quả").selectOption({label:title});
      await page.getByRole("button", {name:"Mở mục", exact:true}).click();
      const checks = block.locator("table").nth(1).locator("tbody tr");
      const score = (await (await page.request.get(origin + "/api/evaluation")).json()).component_study.choices;
      assert.equal(await checks.count(), 4);
      for (const [i,c] of score.cases.entries()) {
        const cells = await checks.nth(i).locator("td").allTextContents();
        assert.deepEqual([cells[0], ...cells.slice(3,6)],
          [c.lines.join(", "), c.observed.purpose, c.expected.purpose, c.exact ? "Đúng" : "Sai"]);
        assert.ok(cells[6].includes(c.gate.replayed_calls ? String(c.gate.replayed_calls) : "dừng trước Qwen"));
      }
      await block.getByRole("button", {name:run, exact:true}).click();
      await page.locator("#windows-component[open]").waitFor();
    } else if (ask === "--study") {
      await page.locator('[data-view="evaluation"]').click();
      const study = page.locator("#component-study");
      await study.locator(":scope > summary").click();
      assert.equal(await study.locator("tbody tr").count(), 4);
      await study.getByRole("button", {name:run, exact:true}).click();
      await page.locator("#windows-component[open]").waitFor();
    } else {
      await page.locator('[data-view="claims"]').click();
    }
    const box = page.locator("#windows-component");
    if (!(await box.evaluate(e => e.open))) await box.locator(":scope > summary").click();
    const text = await box.innerText();
    assert.ok(text.includes(proof.behavior_verdict) && text.includes(data.verdict));
    if (proof.reference) assert.ok(text.includes(data.sha) && text.includes(proof.reference.filename));
    assert.equal(await box.locator(".ref").count(), proof.refs.length);
    const refs = [];
    for (const [i,ref] of proof.refs.entries()) refs.push(await opened(box.locator(".ref").nth(i), ref));
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    screens.push({width, refs});
  }
  let question = null;
  if ((ask === "--ask" && proof.status === "verified_component") || ask === "--ask-component") {
    await page.locator('[data-view="qa"]').click();
    await page.locator("textarea").fill("Vì sao hệ thống đưa ra verdict của lượt này?");
    const waiting = page.waitForResponse(r => r.url() === origin + "/api/question", {timeout:180000});
    await page.getByRole("button", {name:"Tra cứu chứng cứ", exact:true}).click();
    const reply = await waiting;
    assert.equal(reply.status(), 200);
    const answer = await reply.json();
    assert.equal(answer.topic, "verdict");
    assert.deepEqual(answer.refs, proof.refs);
    if (ask === "--ask-component") {
      assert.ok(answer.text.includes(data.verdict) && answer.text.includes(proof.reference.filename));
      if (proof.status === "function_unverified" && proof.api_review)
        assert.ok(answer.text.includes(proof.api_review.purpose));
    }
    const ref = await opened(page.locator("#panel .box").last().locator(".ref").first(), proof.refs[0]);
    question = {journal:answer.journal, ref};
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(external, []);
  const receipt = {run, status:proof.status, screens, question, errors, external};
  await mkdir("evidence/local", {recursive:true});
  const prefix = ask === "--ask-component" ? "component-question-web-" :
    ask === "--choices" ? "component-choices-web-" :
    ask === "--study" ? "component-study-web-" : "component-web-";
  await writeFile("evidence/local/" + prefix + run + ".json", JSON.stringify(receipt));
  console.log(run, proof.status, data.verdict, screens.map(s => s.width), question?.journal);
} finally {
  await browser.close();
}
