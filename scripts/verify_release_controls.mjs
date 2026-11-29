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
const bytecode = (await read("release-python-bytecode.json")).after;
const review = await read("release-python-bytecode-review.json");
const final = await read("release-python-class-check.json");
const repeat = await read("instaloader-repeat.json");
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
    for (const row of [...first.rows,recovery,bytecode,review.revised.trace,final.analysis.trace]) {
      await page.locator("[data-view=yara]").click();
      const study = page.locator("#release-controls");
      if (!await study.evaluate(el => el.open)) await study.locator(":scope > summary").click();
      for (const model of ["qwen2.5-coder:7b","qwen3:8b"])
        await study.getByText(model + " · 0/2 tệp báo nhầm.", {exact:false}).waitFor();
      await study.getByText("Agent kết luận đúng 0/2", {exact:false}).waitFor();
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      const scoped = row.run === recovery.run;
      if (scoped) {
        const proof = study.locator("details.ref").filter({has:page.getByText("Đối chiếu lựa chọn của Qwen",{exact:true})});
        await proof.locator("summary").click();
        await proof.getByText("SHA-256 đầu ra ILSpy " + row.typed_output,{exact:true}).waitFor();
        await proof.getByText("Phản hồi #" + row.response_sequence + " chọn " + row.type_name,{exact:false}).waitFor();
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      }
      let trigger = scoped ? "Mở lượt sau khi sửa ILSpy" : "Mở nhật ký " + row.run;
      if (row.run === bytecode.run) {
        const proof = study.locator("#bytecode-page-reads");
        await proof.locator("summary").click();
        for (const r of row.reads)
          await proof.getByText("Trang " + r.page + " · dòng " + r.anchor + " ·",{exact:false}).waitFor();
        trigger = "Mở lượt đọc bytecode Instaloader";
      }
      if (row.run === review.revised.trace.run || row.run === final.analysis.trace.run) {
        const proof = study.locator("#bytecode-claim-check");
        await proof.locator("summary").click();
        const earlier = review.original.cards.K4.claims[0];
        await proof.getByText(earlier.text,{exact:false}).first().waitFor();
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
        const last = row.run === final.analysis.trace.run;
        if (last) for (const c of final.checks)
          await proof.getByText("phản hồi Qwen #" + c.reply + (c.confirmed ? " khớp." : " chưa khớp."),{exact:false}).waitFor();
        trigger = last ? "Mở nhật ký kiểm lệnh tạo lớp" : "Mở nhật ký thử hướng dẫn bằng prompt";
      }
      const pending = page.waitForResponse(r => r.url() === base + "/api/case/" + row.run);
      await study.getByRole("button",{name:trigger,exact:true}).click();
      const response = await pending;
      assert.equal(response.status(),200);
      const record = await response.json();
      assert.equal(record.sha,row.sample_sha256 ?? row.sha256);
      assert.equal(record.verdict,row.verdict);
      await page.locator("#run").getByText(row.run,{exact:true}).waitFor();
      if (scoped) {
        await page.locator(".logrow").getByText("ILSpy đã đọc lớp Qwen chọn: " + row.type_name,{exact:false}).waitFor();
      }
      if (row.run === bytecode.run)
        await page.locator(".logrow").getByText("Đọc trang " + row.reads[0].page + " sau khi tìm chưa thấy",{exact:false}).waitFor();
      if (row.run === final.analysis.trace.run)
        for (const c of final.checks) await page.locator(".logrow").getByText("Kiểm lệnh tạo lớp ở dòng " +
          c.witness.call + " ·",{exact:false}).waitFor();
      checked.push({width,run:record.run,verdict:record.verdict});
    }
    for (const [index, attempt] of repeat.attempts.entries()) {
      await page.locator("[data-view=yara]").click();
      const section = page.locator("#release-controls");
      if (!await section.evaluate(el => el.open)) await section.locator(":scope > summary").click();
      const series = section.locator("#release-repeat");
      if (!await series.evaluate(el => el.open)) await series.locator(":scope > summary").click();
      await series.getByRole("button",{name:"Mở nhận định lượt " + (index+1),exact:true}).click();
      await page.locator("#run").getByText(attempt.run,{exact:true}).waitFor();
      for (const claim of attempt.claims) {
        const card = page.locator("#report-" + claim.id);
        await card.locator(":scope > summary").click();
        await card.getByText("Đề xuất được ghi ở sự kiện #",{exact:false}).waitFor();
        const citation = card.locator(".ref").first();
        await citation.getByText("Xem đoạn mã đã dẫn",{exact:true}).click();
        await citation.getByText("disassemble_python · SHA-256 " + attempt.bytecode,{exact:true}).waitFor();
        const source = citation.locator("details pre");
        for (const [start,end] of claim.bytecode_ranges)
          for (const line of [start,end]) assert.ok((await source.innerText()).includes("→ " + line + " │"));
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      checked.push({width,run:attempt.run,opened_claims:attempt.claims.length});
    }
  }
  assert.deepEqual(errors,[]);
  await writeFile("evidence/local/web-release-controls-check.json",JSON.stringify({mode:"history-only",checked,errors},null,2)+"\n");
  console.log(JSON.stringify(checked));
} finally { await browser.close(); }
