// Opens existing, sealed case journals in the local web UI. Never submits a human label.
import assert from "node:assert/strict";
import {readFile, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const [port, ...options] = process.argv.slice(2);
assert.match(port,/^\d{1,5}$/);
const base = "http://127.0.0.1:"+port;
const checklist = JSON.parse(await readFile("deliverables/real-demo-evidence/run-worksheets.json","utf8"));
const runs = ["20261128T021511_bec5b2e5","20261128T030521_c76fc69a","20261128T031606_ca91de35"];
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
const scanned = [], errors = [];
let persisted = null;
try {
  const page = await browser.newPage();
  page.on("pageerror",err=>errors.push(err.message));
  await page.route("**/*",route=>{
    if (new URL(route.request().url()).origin !== base) { errors.push("external"); return route.abort(); }
    return route.continue();
  });
  await page.goto(base);
  const panel = page.locator("#grading");
  for (const run of runs) {
    await page.locator("#history-filter").fill(run);
    await page.locator("#history button").filter({hasText:run}).click();
    await page.waitForFunction(r=>document.querySelector("#run").textContent===r,run);
    await page.locator('[data-view="grading"]').click();
    await panel.getByText("Mã lượt "+run,{exact:true}).waitFor();
    for (const stage of ["final","raw"]) {
      await panel.getByLabel("Giai đoạn cần chấm").selectOption(stage);
      const path = "/api/grade-sheet/"+run+"/"+stage;
      const saved = await (await page.request.get(base+path)).json();
      const cli = JSON.parse(await readFile("private/manual-review/"+run+"-"+stage+".json","utf8"));
      assert.equal(saved.form.journal_tip,cli.journal_tip);
      const picker = panel.getByRole("combobox",{name:"Chọn nhận định"});
      await picker.locator("option").last().waitFor({state:"attached"});
      assert.deepEqual(await picker.locator("option").evaluateAll(opts=>opts.map(o=>o.value)),cli.claims.map(c=>c.claim_key));
      const id = cli.claims[0].claim_key;
      await picker.selectOption(id);
      const ref = panel.locator(".ref details").first();
      await ref.locator("summary").click();
      const source = await ref.locator("pre").textContent();
      assert.ok(source.includes("→ "));
      const output = await ref.locator("small").textContent();
      assert.match(output,/[a-f0-9]{64}/);
      for (const width of [390,1360]) {
        await page.setViewportSize({width,height:850});
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      }
      scanned.push({run,stage,claims:cli.claims.length,journal_tip:cli.journal_tip,report_sha256:cli.report_sha256,
        opened_claim:id,output_sha256:output.match(/[a-f0-9]{64}/)[0],widths:[390,1360],has_grade:saved.score!==null});
      if (run === runs[0] && stage === "final" && options.includes("--save-blank")) {
        assert.ok(saved.form.claims.every(c=>!c.label && !c.actual && !c.reviewer && !c.truth_reference && c.grounded===null));
        assert.deepEqual(saved.form.missed_ground_truth_items,[]);
        assert.equal(saved.form.reference_review.complete,false);
        assert.equal(saved.form.reference_review.reviewer,"");
        assert.equal(saved.form.reference_review.truth_reference,"");
        assert.equal(saved.form.verdicts[0].truth_reference,"");
        assert.equal(saved.form.verdicts[0].expected,null);
        const wait = page.waitForResponse(r=>r.request().method()==="POST" && r.url()===base+"/api/grade-sheet");
        await panel.getByRole("button",{name:"Lưu phiếu và kiểm điểm"}).click();
        const ack = await wait;
        assert.equal(ack.status(),200);
        const result = await ack.json();
        assert.equal(result.score,null);
        await panel.getByRole("button",{name:"Đọc lại phiếu trên máy"}).click();
        await panel.getByText(new RegExp("Đã lưu bản "+result.revision)).waitFor();
        const download = page.waitForEvent("download");
        await panel.getByRole("button",{name:"Tải phiếu JSON đã lưu"}).click();
        const file = await download;
        const exported = JSON.parse(await readFile(await file.path(),"utf8"));
        assert.deepEqual(exported,result.form);
        persisted = {run,stage,revision:result.revision,exported_claims:exported.claims.length,has_grade:false};
      }
    }
  }
  const cohort = panel.locator("#grading-batch");
  await cohort.locator("summary").click();
  for (const r of runs) {
    const select = cohort.locator("select").filter({has:page.locator('option[value="'+r+'"]')});
    await select.selectOption(r);
  }
  const waited = page.waitForResponse(r=>r.url()===base+"/api/grade-batch");
  await cohort.getByRole("button",{name:"Đối chiếu các phiếu đã lưu"}).click();
  const batchResponse = await waited;
  assert.equal(batchResponse.status(),200);
  const batch = await batchResponse.json();
  await cohort.getByText("Đã chấm đủ "+batch.reviewed+"/3 mẫu").waitFor();
  assert.equal(batch.same_model_source_config,true);
  assert.deepEqual(errors,[]);
  for (const c of scanned) {
    const source = checklist.forms.find(f=>f.run_id===c.run && f.stage===c.stage);
    for (const key of ["claims","journal_tip","report_sha256"]) assert.equal(c[key],source[key]);
  }
  const receipt = {checks:scanned,persisted,batch,errors};
  await writeFile("evidence/local/web-worksheet-check.json",JSON.stringify(receipt,null,2)+"\n");
  console.log(JSON.stringify({forms:scanned.length,persisted,errors}));
} finally {await browser.close();}
