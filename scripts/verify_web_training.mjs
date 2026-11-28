// Exercise the local training button and the cited search anchor in a real browser.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {createRequire} from "node:module";
import {readFile, writeFile, mkdir} from "node:fs/promises";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const [port, run] = process.argv.slice(2);
assert.match(port, /^\d{1,5}$/);
assert.match(run, /^\d{8}T\d{6}_[a-f0-9]{8}$/);
const origin = "http://127.0.0.1:" + port;
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const modelFile = "vm_tools/code_ranker.json";
const before = hash(await readFile(modelFile));
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [], widths = [], attempted = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/*", r => {
    const url = new URL(r.request().url());
    if (url.origin !== origin) { errors.push(url.origin); return r.abort(); }
    if (r.request().method() === "POST") attempted.push(url.pathname);
    return r.continue();
  });
  await page.goto(origin);
  await page.locator("#history-filter").fill(run);
  await page.locator("#history button").filter({hasText:run}).click();
  await page.waitForFunction(id => document.querySelector("#run").textContent === id, run);
  const source = await (await page.request.get(origin+"/api/case/"+run)).json();
  const study = (await (await page.request.get(origin+"/api/training")).json()).call_study;
  await page.locator('[data-view="labels"]').click();
  const box = page.locator("#call-ranking");
  const feedback = await (await page.request.get(origin+"/api/ranker-feedback")).json();
  const feedbackBox = page.locator("#train-feedback");
  await feedbackBox.getByText("Phân tập của mẫu đang mở", {exact:false}).waitFor();
  assert.ok((await feedbackBox.innerText()).includes(feedback.sample_splits[source.sha] || "chưa phân tập"));
  assert.equal(await feedbackBox.getByRole("button").isEnabled(),feedback.can_train);
  for (const key of ["source_order","deployed","candidate"]) {
    const score = study.windows[key];
    assert.ok((await box.innerText()).includes(score.visible_hits + "/" + score.queries));
  }
  const sourceWindows = source.anchors.filter(a => source.cited_windows[[a.eid,a.line,a.end].join(":")]?.rows.some(row=>row[0]===a.line && row[2]));
  assert.ok(source.anchors.length > 0);
  assert.equal(sourceWindows.length,source.anchors.length);
  const waiting = page.waitForResponse(r => r.url() === origin + "/api/train-ranker");
  await box.getByRole("button", {name:"Train lại 300 bước trên CPU"}).click();
  const response = await waiting;
  assert.equal(response.status(), 200);
  const receipt = await response.json();
  assert.match(receipt.run, /^[a-f0-9]{32}$/);
  await box.getByText("Đã train 300 bước.", {exact:true}).waitFor();
  const path = "private/web-ranker-demo/" + receipt.run + "/";
  assert.deepEqual(JSON.parse(await readFile(path + "receipt.json","utf8")), receipt);
  assert.equal(hash(await readFile(path + "candidate.json")),receipt.model_sha256);
  assert.equal(hash(await readFile(path + "loss.json")),receipt.loss_sha256);
  assert.equal(JSON.parse(await readFile(path+"loss.json","utf8")).length,301);
  assert.equal(hash(await readFile(modelFile)),before);
  assert.deepEqual(receipt.test,study.test);
  await box.locator("summary").click();
  await box.getByLabel("Tệp nguồn giữ riêng").selectOption("system-version");
  await box.getByLabel("Tên hàm đang tìm").selectOption("TryParse");
  const selected = study.sources.find(s=>s.id==="system-version");
  const truth = selected.trials.find(t=>t.query==="TryParse");
  const firstRef = page.locator("#panel .ref").first();
  await firstRef.locator("summary").click();
  for (const width of [1360,390]) {
    await page.setViewportSize({width,height:850});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    for (const line of truth.called_at)
      assert.ok((await box.locator("a").evaluateAll(a=>a.map(x=>x.href))).includes(selected.url+"#L"+line));
    const a = source.anchors[0];
    assert.ok((await firstRef.innerText()).includes("Từ khóa đang chấm · "+a.query));
    assert.ok((await firstRef.locator("details pre").innerText()).includes("→ "+a.line+" │"));
    assert.equal(await firstRef.locator("select").inputValue(),"");
    widths.push({width,review_query:a.query,review_line:a.line,review_output_sha256:a.output_sha256});
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(attempted,["/api/train-ranker"]);
  await mkdir("evidence/local",{recursive:true});
  await writeFile("evidence/local/web-training-"+receipt.run+".json",
    JSON.stringify({training:receipt.run,source_run:run,widths,posts:attempted,errors,checkpoint:before,
      feedback_counts:feedback.counts,reviewable_anchors:sourceWindows.length,anchors:source.anchors.length}));
  console.log(receipt.run,receipt.epochs,receipt.seconds,widths.map(s=>s.width));
} finally {await browser.close();}
