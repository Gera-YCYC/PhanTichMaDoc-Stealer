// Verify actual loopback requests, the Qwen receipt and both source lines in Edge.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {mkdir, writeFile} from "node:fs/promises";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const [port, run, existing] = process.argv.slice(2);
assert.match(port, /^\d{1,5}$/);
assert.match(run, /^\d{8}T\d{6}_[a-f0-9]{8}$/);
const base = "http://127.0.0.1:" + port;
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [], widths = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/*", route => {
    if (new URL(route.request().url()).origin !== base) {
      errors.push("external request");
      return route.abort();
    }
    return route.continue();
  });
  await page.goto(base);
  await page.locator("#history-filter").fill(run);
  await page.locator("#history button").filter({hasText:run}).click();
  await page.waitForFunction(r=>document.querySelector("#run").textContent===r, run);
  await page.locator('[data-view="claims"]').click();
  const section = page.locator("#uri-review");
  let trial;
  if (existing) {
    assert.match(existing,/^[0-9a-f]{32}$/);
    const data = await (await page.request.get(base+"/api/case/"+run)).json();
    trial = data.uri_review;
    assert.equal(trial.id,existing);
  } else {
    const waiting = page.waitForResponse(r=>r.url()===base+"/api/uri-review", {timeout:180000});
    await section.getByRole("button",{name:"Duyệt chỉ dấu bằng Qwen"}).click();
    const response = await waiting;
    assert.equal(response.status(),200);
    trial = await response.json();
  }
  assert.match(trial.id,/^[0-9a-f]{32}$/);
  assert.ok(trial.model_calls > 0);
  await section.getByText(trial.id,{exact:false}).waitFor();
  const data = await (await page.request.get(base+"/api/case/"+run)).json();
  assert.equal(data.uri_review.journal_tip,trial.journal_tip);
  for (const width of [1360,390]) {
    await page.setViewportSize({width,height:850});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    const opened = [];
    for (const d of trial.decisions) {
      const s = d.site;
      const group = section.locator("details.card").filter({has:page.locator("summary").filter({hasText:s.literal_line+" → "+s.argument_line})});
      if (!(await group.evaluate(n=>n.open))) await group.locator(":scope > summary").click();
      for (const [i,n] of [s.literal_line,s.argument_line].entries()) {
        const source = group.locator(".ref details").nth(i);
        if (!(await source.evaluate(n=>n.open))) await source.locator("summary").click();
        await source.locator("pre").waitFor({state:"visible"});
        assert.ok((await source.locator("pre").textContent()).includes("→ "+n+" │"));
        assert.ok((await source.locator("small").textContent()).includes(s.output_sha256));
        opened.push(n);
      }
    }
    widths.push({width,opened});
  }
  if (existing && data.uri_review.review_input === "vm_lines_api") {
    await page.locator('[data-view="evaluation"]').click();
    await page.locator(".evaluation-sample").selectOption("gomorrah");
    const study = page.locator("#uri-study");
    await study.locator("summary").click();
    assert.equal(await study.locator("table").first().locator("tbody tr").count(),3);
    await study.getByRole("button",{name:"Mở các dòng ILSpy trong lượt gốc"}).click();
    await section.getByText(trial.id,{exact:false}).waitFor();
  }
  assert.deepEqual(errors,[]);
  const receipt = {run,trial:trial.id,journal_tip:trial.journal_tip,model_calls:trial.model_calls,
    operation:existing?"reopen_saved_review":"invoke_model",widths,errors};
  await mkdir("evidence/local",{recursive:true});
  await writeFile("evidence/local/uri-web-"+trial.id+".json",JSON.stringify(receipt));
  console.log(JSON.stringify(receipt));
} finally {await browser.close();}
