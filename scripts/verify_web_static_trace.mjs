// Open only local history and the published comparison. No VM or inference calls.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFile} from "node:fs/promises";

const {chromium} = createRequire(import.meta.url)("playwright-core");
const rows = JSON.parse(await readFile(new URL("../deliverables/real-demo-evidence/static-trace-review.json", import.meta.url)));
const port = process.argv[2] || "4180";
assert.match(port, /^\d{1,5}$/);
const origin = "http://127.0.0.1:" + port;
const browser = await chromium.launch({executablePath: process.env.LAB_CHROMIUM});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/*", route => {
    const request = route.request();
    if (new URL(request.url()).origin === origin && request.method() === "GET") return route.continue();
    errors.push("Unexpected request: " + request.method());
    return route.abort();
  });
  await page.goto(origin);
  async function openLine(ref, expected) {
    await ref.getByText("Xem đoạn mã đã dẫn", {exact:true}).click();
    const marked = (await ref.locator("pre").last().innerText()).split("\n").filter(s => s.startsWith("→ "));
    assert.equal(marked.length, expected.end - expected.line + 1);
    assert.ok(marked[0].startsWith("→ " + expected.line + " │ "));
    assert.ok((await ref.locator("details small").innerText()).endsWith(expected.output_sha256));
  }
  for (const width of [390, 1360]) {
    await page.setViewportSize({width, height:844});
    for (const row of rows) {
      await page.locator('[data-view="map"]').click();
      await page.locator("#history-filter").fill(row.run);
      await page.locator("#history button").filter({hasText:row.run}).click();
      await page.waitForFunction(run => document.querySelector("#run").textContent === run, row.run);
      await page.locator(".chain button").filter({hasText:"Gọi API gửi"}).click();
      const section = page.locator("#channel-evidence");
      const {calls, configurations} = row.channel_evidence;
      assert.equal(await section.locator("details[data-site]").count(), calls.length);
      for (const call of calls) {
        const group = section.locator('[data-site="' + call.fact + '"]');
        await group.locator(":scope > summary").click();
        for (const [i, ref] of call.refs.entries()) await openLine(group.locator(".ref").nth(i), ref);
        if (call.report_claim) {
          await group.getByRole("button", {name:"Mở câu " + call.report_claim.id + " trong báo cáo"}).click();
          await page.locator('[data-view="claims"].selected').waitFor();
          await page.locator('[data-view="map"]').click();
        }
      }
      for (const s of configurations) assert.ok((await section.innerText()).includes("ở dòng " + s.line));
      const check = row.writer_check;
      if (check) {
        await page.getByRole("button", {name:"Ghi ra tệp → Tạo bản nén · Cần kiểm tra thêm", exact:true}).click();
        const box = page.locator("#writer-destinations");
        assert.ok((await box.innerText()).includes("sau khi lượt chạy kết thúc"));
        for (const [i, n] of [check.definition, check.open, check.archive_call].entries())
          await openLine(box.locator(":scope > .ref").nth(i), {line:n, end:n, output_sha256:check.output_sha256});
        for (const c of check.calls) {
          const pair = box.locator('[data-call="' + c.line + '"]');
          const title = pair.locator(":scope > summary");
          assert.ok((await title.innerText()).includes(c.same_basename ? "· trùng" : "· khác"));
          await title.click();
          for (const [i, n] of [check.first,c.line].entries())
            await openLine(pair.locator(".ref").nth(i), {line:n, end:n, output_sha256:check.output_sha256});
        }
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    }
    await page.locator('[data-view="evaluation"]').click();
    for (const [key, sample] of [["python","public_python2024.bin"],["gomorrah","public_gomorrah.bin"],["mercurial","public_mercurial.bin"]]) {
      await page.locator(".evaluation-sample").selectOption(key);
      const block = page.locator("#static-trace");
      await block.locator("summary").click();
      for (const row of rows.filter(r => r.sample === sample)) {
        const text = await block.innerText();
        assert.ok(text.includes(row.journal_sha256));
        for (const c of row.channel_evidence.calls) assert.ok(text.includes(c.api));
        if (row.writer_check) {
          await block.getByText("Đối chiếu độc lập với Joe Sandbox · 1415727").waitFor();
          assert.equal(await block.getByRole("cell", {name:"Có", exact:true}).count(), row.observed_names.length);
        }
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    }
    console.log("width", width, "verified", rows.length, "run views and all three evaluation panels");
  }
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
