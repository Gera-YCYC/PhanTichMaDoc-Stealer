// Open real, retained case journals in the history-only interface.
import assert from "node:assert/strict";
import {readFile, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
const {chromium} = createRequire(import.meta.url)("playwright-core");
const port = process.argv[2];
assert.match(port, /^\d{1,5}$/);
const base = "http://127.0.0.1:" + port;
const read = async name => JSON.parse(await readFile("deliverables/real-demo-evidence/" + name, "utf8"));
const first = await read("release-control-verdicts.json");
const recovery = await read("release-dotnet-recovery.json");
const browser = await chromium.launch({executablePath:process.env.LAB_CHROMIUM});
const checked = [], errors = [];
try {
  const page = await browser.newPage();
  page.on("pageerror", err => errors.push(err.message));
  await page.route("**/*", route => {
    if (new URL(route.request().url()).origin === base) return route.continue();
    errors.push("external request");
    return route.abort();
  });
  await page.goto(base);
  await page.getByText("Chế độ xem lịch sử", {exact:true}).waitFor();
  for (const width of [390,1360]) {
    await page.setViewportSize({width,height:850});
    for (const row of [...first.rows,recovery]) {
      await page.locator("[data-view=yara]").click();
      const study = page.locator("#release-controls");
      if (!await study.evaluate(el => el.open)) await study.locator(":scope > summary").click();
      for (const model of ["qwen2.5-coder:7b","qwen3:8b"])
        await study.getByText(model + " · 0/2 tệp báo nhầm.", {exact:false}).waitFor();
      await study.getByText("Agent kết luận đúng 0/2", {exact:false}).waitFor();
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      const scoped = row.run === recovery.run;
      if (scoped) {
        const proof = study.locator("details.ref");
        await proof.locator("summary").click();
        await proof.getByText("SHA-256 đầu ra ILSpy " + row.typed_output,{exact:true}).waitFor();
        await proof.getByText("Phản hồi #" + row.response_sequence + " chọn " + row.type_name,{exact:false}).waitFor();
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      }
      const trigger = scoped ? "Mở lượt sau khi sửa ILSpy" : "Mở nhật ký " + row.run;
      const pending = page.waitForResponse(r => r.url() === base + "/api/case/" + row.run);
      await study.getByRole("button",{name:trigger,exact:true}).click();
      const response = await pending;
      assert.equal(response.status(),200);
      const record = await response.json();
      assert.equal(record.sha,row.sample_sha256);
      assert.equal(record.verdict,"inconclusive");
      await page.locator("#run").getByText(row.run,{exact:true}).waitFor();
      if (scoped) {
        await page.locator(".logrow").getByText("ILSpy đã đọc lớp Qwen chọn: " + row.type_name,{exact:false}).waitFor();
      }
      checked.push({width,run:record.run,verdict:record.verdict});
    }
  }
  assert.deepEqual(errors,[]);
  await writeFile("evidence/local/web-release-controls-check.json",JSON.stringify({mode:"history-only",checked,errors},null,2)+"\n");
  console.log(JSON.stringify(checked));
} finally { await browser.close(); }
