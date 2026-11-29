// Invoked by verify_reference_web.py with a fresh server and temporary SQLite database.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFile} from "node:fs/promises";
import {createRequire} from "node:module";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const {run,document:doc} = JSON.parse(process.env.REFERENCE_CHECK_INPUT);
assert.match(process.env.REFERENCE_CHECK_PORT,/^\d{1,5}$/);
const base = "http://127.0.0.1:"+process.env.REFERENCE_CHECK_PORT;
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage(), assets=new Set(), api=[], errors=[];
  let authoring=true, bytes, hash;
  page.on("pageerror",e=>errors.push(e.message));
  await page.route("**/*",route=>{
    const url=new URL(route.request().url());
    if (url.origin!==base) {errors.push("external request");return route.abort();}
    if (authoring) {
      assets.add(url.pathname);
      if (url.pathname.startsWith("/api/")) api.push(url.pathname);
    }
    return route.continue();
  });
  for (const width of [390,1360]) {
    await page.setViewportSize({width,height:850});
    await page.goto("about:blank");
    await page.goto(base+"/reference.html#"+doc.sample_sha256);
    assert.equal(await page.locator("#sample-hash").inputValue(),doc.sample_sha256);
    await page.locator("#author").fill(doc.reviewer);
    await page.locator("#scope").fill(doc.scope);
    await page.locator("#expected").selectOption(doc.expected_verdict);
    await page.locator("#verdict-source").fill(doc.verdict_source);
    await page.locator("#add-unit").click();
    await page.locator("#units select").selectOption(doc.units[0].kind);
    await page.getByLabel("Nội dung cần tìm").fill(doc.units[0].proposition);
    await page.getByLabel("Nguồn và vị trí đối chiếu").fill(doc.units[0].source);
    await page.getByRole("button",{name:"Tạo tệp đáp án và SHA-256"}).click();
    const download = page.waitForEvent("download");
    await page.getByRole("link",{name:"Tải tệp đáp án"}).click();
    bytes=await readFile(await (await download).path());
    hash=await page.locator("#reference-digest").innerText();
    assert.deepEqual(JSON.parse(bytes),doc);
    assert.equal(createHash("sha256").update(bytes).digest("hex"),hash);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  }
  assert.deepEqual(api,[]);
  authoring=false;
  await page.goto(base);
  await page.locator("#history-filter").fill(run);
  await page.locator("#history button").filter({hasText:run}).click();
  await page.locator('[data-view="grading"]').click();
  const panel=page.locator("#grading");
  await panel.getByText("Đối chiếu với đáp án đã chốt",{exact:true}).click();
  await panel.getByLabel("Tệp đáp án của người lập").setInputFiles({name:"dap-an.json",mimeType:"application/json",buffer:bytes});
  const input=panel.getByLabel("SHA-256 đã ghi riêng trước khi đối chiếu");
  await input.fill("0".repeat(64));
  await panel.getByRole("button",{name:"Gắn đáp án vào phiếu"}).click();
  await panel.getByText("Mã băm hoặc SHA-256 của mẫu không khớp.",{exact:true}).waitFor();
  await input.fill(hash);
  await panel.getByRole("button",{name:"Gắn đáp án vào phiếu"}).click();
  await panel.getByText("Đã đối chiếu 0/1 mục.",{exact:true}).waitFor();
  await panel.getByText("Verdict trong báo cáo · inconclusive · khác nhãn đã chốt.",{exact:true}).waitFor();
  const result=page.waitForResponse(r=>r.url()===base+"/api/grade-sheet" && r.request().method()==="POST");
  await panel.getByRole("button",{name:"Lưu phiếu và kiểm điểm"}).click();
  const saved=await (await result).json();
  assert.deepEqual(saved.form.reference_set,{sha256:hash,document:doc,mapping:{}});
  assert.equal(saved.score,null);
  await panel.getByRole("button",{name:"Đọc lại phiếu trên máy"}).click();
  await panel.getByText("Đối chiếu với đáp án đã chốt",{exact:true}).click();
  await panel.getByText("Đã đối chiếu 0/1 mục.",{exact:true}).waitFor();
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({sha256:hash,widths:[390,1360],author_assets:[...assets].sort(),
    author_api_requests:api,wrong_digest_rejected:true,draft_reloaded:true,errors}));
} finally { await browser.close(); }
