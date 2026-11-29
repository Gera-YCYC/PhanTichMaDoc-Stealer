// Exercise the read-only UI against an existing, locally verified case journal.
import assert from "node:assert/strict";
import {readFile, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const port = process.argv[2];
assert.match(port, /^\d{1,5}$/);
const base = "http://127.0.0.1:" + port;
const receipt = JSON.parse(await readFile("deliverables/real-demo-evidence/source-section-coverage.json","utf8")).gomorrah;
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
const checks = [], errors = [];
try {
  const page = await browser.newPage();
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/*", route => {
    if (new URL(route.request().url()).origin !== base) {
      errors.push("external request");
      return route.abort();
    }
    return route.continue();
  });
  await page.goto(base);
  await page.locator('[data-view=evaluation]').click();
  await page.getByLabel("Mẫu dùng để đối chiếu").selectOption("gomorrah");
  const study = page.locator("#source-section-study");
  await study.locator("summary").click();
  const picker = study.getByLabel("Dòng đối chiếu sau khi chấm");
  await picker.selectOption("1119");
  const box = page.locator("#source-window");
  const wait = () => page.waitForResponse(r => r.url() === base + "/api/source-window" && r.request().method() === "POST");
  for (const [line, observed, authoring] of [[1119,true,false],[3516,true,true],[37,false,false]]) {
    const pending = wait();
    if (!checks.length) {
      await study.getByRole("button",{name:"Mở dòng trong lượt gốc"}).click();
    } else {
      await box.getByLabel("Từ dòng").fill(String(line));
      await box.getByRole("button",{name:"Tra dòng trong nhật ký"}).click();
    }
    const resp = await pending;
    assert.equal(resp.status(),200);
    const result = await resp.json();
    assert.equal(result.run,receipt.run);
    assert.equal(result.eid,receipt.evidence_id);
    assert.equal(result.journal_sha256,receipt.journal_sha256);
    assert.equal(result.output_sha256,receipt.source_sha256);
    assert.deepEqual(result.unsupported,[]);
    assert.equal(result.inspected,13);
    const [row] = result.rows;
    assert.deepEqual([row.line,row.observed,row.in_authoring],[line,observed,authoring]);
    assert.equal(row.vm_sequences.length>0,observed);
    assert.equal(result.requests.length>0,authoring);
    const rowUI = box.locator('[data-line="' + line + '"]');
    await rowUI.waitFor();
    await rowUI.getByText(new RegExp(authoring ? "Có trong yêu cầu" : "Chưa thấy trong các yêu cầu đã kiểm")).waitFor();
    const proof = box.locator("details.ref");
    await proof.locator("summary").click();
    await proof.getByText("SHA-256 nhật ký "+receipt.journal_sha256).waitFor();
    for (const r of result.requests) {
      assert.equal(r.response_sequence, r.sequence+1);
      await proof.getByText("SHA-256 thông điệp "+r.messages_sha256).first().waitFor();
    }
    for (const width of [390,1360]) {
      await page.setViewportSize({width,height:850});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    }
    checks.push({line,observed,projected:row.projected,in_authoring:authoring,vm_sequences:row.vm_sequences,requests:result.requests});
  }
  await box.getByLabel("Từ dòng").fill("1");
  await box.getByLabel("Đến dòng").fill("13");
  await box.getByRole("button",{name:"Tra dòng trong nhật ký"}).click();
  await box.getByText("Chọn từ 1 đến 12 dòng liên tiếp.").waitFor();
  await page.locator('[data-view=log]').click();
  const identity = page.locator("#model-identity");
  const waitAudit = page.waitForResponse(r => r.url() === base + "/api/model-identity/"+receipt.run);
  await identity.locator("summary").first().click();
  const audit = await (await waitAudit).json();
  const steps = audit.react_choices.filter(r => r.dispatch !== null);
  const choices = {dispatches:steps.length, constrained:steps.filter(r => r.allowed_actions===1).length,
    matched_queries:steps.filter(r => r.query_matched).length, partial:steps.filter(r => r.gap_result==="partial").length};
  assert.deepEqual(choices,{dispatches:17,constrained:4,matched_queries:15,partial:15});
  const decisionPanel = identity.locator("#react-choices");
  await decisionPanel.getByText("Ai chọn hành động ở từng bước?",{exact:true}).click();
  assert.equal(await decisionPanel.locator(".logrow").count(),17);
  const firstChoice = decisionPanel.locator(".logrow").first();
  await firstChoice.locator("summary").click();
  await firstChoice.getByText(steps[0].allowed_names.join(", "), {exact:true}).waitFor();
  assert.equal(audit.journal_sha256, receipt.journal_sha256);
  assert.deepEqual(errors,[]);
  const output = {run:receipt.run, journal_sha256:receipt.journal_sha256, source_sha256:receipt.source_sha256,
    evidence_id:receipt.evidence_id, checks, choices, widths:[390,1360], external_requests:0, page_errors:0, mode:"history-only"};
  await writeFile("evidence/local/web-source-window-check.json",JSON.stringify(output,null,2)+"\n");
  console.log(JSON.stringify({checked:checks.map(c=>c.line),mode:output.mode}));
} finally { await browser.close(); }
