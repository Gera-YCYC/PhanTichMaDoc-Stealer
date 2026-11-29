export const kinds = {behavior:"Hành vi", ioc:"IOC", attack:"ATT&CK", observation:"Quan sát"};

// Reference documents contain strings, arrays and objects with fixed ASCII keys.
export function canonical(doc) {
  return JSON.stringify(doc, (_,value) => value && typeof value === "object" && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k,value[k]])) : value);
}
export async function digest(doc) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(canonical(doc)));
  return Array.from(new Uint8Array(bytes), n => n.toString(16).padStart(2,"0")).join("");
}

export function referencePanel(panel, form, edits, {el, changed, usingReference}) {
  const box = el("details",undefined,"card");
  const state = el("div");
  box.append(el("summary","Đối chiếu với đáp án đã chốt"), state);
  panel.append(box);
  function draw() {
    state.replaceChildren();
    if (!edits.reference_set) {
      const file = el("input"), hash = el("input"), attach = el("button","Gắn đáp án vào phiếu");
      file.type = "file"; file.accept = ".json,application/json"; hash.maxLength = 64; hash.spellcheck = false;
      const f = el("label","Tệp đáp án của người lập"), h = el("label","SHA-256 đã ghi riêng trước khi đối chiếu");
      const message = el("p"); message.setAttribute("role","status"); attach.type = "button";
      f.append(file); h.append(hash); state.append(f,h,attach,message);
      attach.onclick = async () => {
        attach.disabled = true;
        try {
          const selected = file.files[0], expected = hash.value.trim().toLowerCase();
          if (!selected || selected.size > 900000 || !/^[0-9a-f]{64}$/.test(expected))
            throw Error("Chọn một tệp JSON và nhập đủ mã băm.");
          const doc = JSON.parse(await selected.text());
          if (await digest(doc) !== expected || doc.sample_sha256 !== form.sample_sha256)
            throw Error("Mã băm hoặc SHA-256 của mẫu không khớp.");
          if (doc.format !== "stealerlab-reference/1" || !Array.isArray(doc.units) || doc.units.length > 200 ||
              !["benign","malicious"].includes(doc.expected_verdict) ||
              doc.units.some((u,i) => !u || u.id !== "U"+(i+1) || !Object.hasOwn(kinds,u.kind) || !u.proposition || !u.source))
            throw Error("Tệp đáp án sai định dạng.");
          if ((edits.missed.length || edits.reference.complete || edits.verdict.expected) &&
              !window.confirm("Dùng nhãn và danh sách mục trong tệp để thay phần đối chiếu thủ công của phiếu này?")) return;
          edits.reference_set={sha256:expected,document:doc,mapping:{}};
          edits.missed=[]; edits.reference.complete=false;
          edits.reference.truth_reference="sha256:"+expected;
          edits.verdict={expected:doc.expected_verdict,truth_reference:doc.verdict_source};
          changed(); draw();
        } catch (e) { message.textContent=e.message; }
        finally { attach.disabled=false; }
      };
      usingReference(false);
      return;
    }
    const link = edits.reference_set, doc = link.document;
    state.append(el("p","Người lập · "+doc.reviewer),el("p","Phạm vi · "+doc.scope),
      el("p","Nhãn đã chốt · "+doc.expected_verdict+" · "+doc.verdict_source),el("code",link.sha256));
    const predicted = form.verdicts[0].predicted;
    state.append(el("p","Verdict trong báo cáo · " + predicted + " · " +
      (predicted === doc.expected_verdict ? "khớp nhãn đã chốt." : "khác nhãn đã chốt.")));
    const progress = el("p");
    const showProgress = () => {progress.textContent="Đã đối chiếu " + Object.keys(link.mapping).length + "/" + doc.units.length + " mục.";};
    state.append(progress); showProgress();
    for (const u of doc.units) {
      const label = el("label",u.id+" · "+kinds[u.kind]+" · "+u.proposition);
      const select = el("select");
      select.add(new Option("Chưa đối chiếu","")); select.add(new Option("Bỏ sót","missed"));
      for (const c of form.claims) select.add(new Option(c.claim_key+" · "+c.agent_claim,c.claim_key));
      select.value=link.mapping[u.id] || "";
      select.onchange=() => {
        if (select.value) link.mapping[u.id]=select.value; else delete link.mapping[u.id];
        changed(); showProgress();
      };
      label.append(el("small",u.source),select); state.append(label);
    }
    if (!doc.units.length) state.append(el("p","Danh sách mục trống. Tỷ lệ phủ mục đáp án chưa xác định."));
    usingReference(true);
  }
  draw();
}
