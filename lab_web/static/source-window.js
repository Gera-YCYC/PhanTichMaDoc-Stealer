// Browse the selected case's sealed journal. Only the local API reads source.
export function sourceWindow(record, {el, api, button}) {
  const box = el("details", undefined, "card");
  box.id = "source-window";
  box.append(el("summary", "Tra dòng VM và yêu cầu gửi Qwen"));
  box.append(el("p", "Nhập số dòng trong đầu ra công cụ. Bảng đối chiếu bốn bước tạo câu, duyệt thao tác, duyệt kỹ thuật và duyệt luồng."));

  const controls = el("div", undefined, "actions");
  const select = el("select");
  for (const source of record.code_sources)
    select.add(new Option(source.tool + " · " + source.eid, source.eid));
  function field(name, control) {
    const label = el("label", name);
    label.append(control);
    controls.append(label);
    return control;
  }
  field("Nguồn trong lượt", select);
  const start = field("Từ dòng", el("input"));
  const end = field("Đến dòng", el("input"));
  for (const input of [start, end]) {
    input.type = "number";
    input.min = 1;
    input.max = 100000000;
  }
  const out = el("div");
  out.setAttribute("aria-live", "polite");
  const range = el("small");
  let revision = 0;
  function clear() {
    revision++;
    out.replaceChildren();
  }
  function changeSource() {
    clear();
    const source = record.code_sources.find(s => s.eid === select.value);
    start.value = end.value = source.first;
    range.textContent = source.rows + " dòng có trong quan sát, từ dòng " + source.first + " đến " + source.last +
      ". Một số khoảng ở giữa có thể chưa được đọc. Tra tối đa 12 dòng mỗi lần.";
  }
  select.onchange = changeSource;
  start.oninput = () => { end.value = start.value; clear(); };
  end.oninput = clear;
  async function lookup(journalHash) {
    const ticket = ++revision, a = start.valueAsNumber, b = end.valueAsNumber;
    if (!(Number.isInteger(a) && Number.isInteger(b) && 1 <= a && a <= b && b-a < 12 && b <= 100000000)) {
      out.textContent = "Chọn từ 1 đến 12 dòng liên tiếp.";
      return;
    }
    out.textContent = "Đang kiểm nhật ký…";
    let result;
    try {
      result = await api("source-window", {run:record.run, eid:select.value, start:a, end:b});
    } catch (error) {
      if (ticket === revision) out.textContent = error.message;
      return;
    }
    if (ticket !== revision) return;
    if (journalHash && result.journal_sha256 !== journalHash) {
      out.textContent = "Nhật ký tại máy khác với bản dùng để đối chiếu.";
      return;
    }
    out.replaceChildren(el("p", "Đã kiểm " + result.inspected + " yêu cầu ở bốn bước. Các bước khác có " +
      Object.values(result.other_phases).reduce((a,b) => a+b, 0) + " yêu cầu ngoài phạm vi đối chiếu."));
    if (result.unsupported.length)
      out.append(el("p", "Chưa kiểm được yêu cầu số " + result.unsupported.join(", ") + "."));
    for (const row of result.rows) {
      const card = el("div", undefined, "box");
      const exposure = row.in_authoring === true ? "Có trong yêu cầu" :
        row.in_authoring === false ? "Chưa thấy trong các yêu cầu đã kiểm" : "Chưa xác định";
      card.dataset.line = String(row.line);
      card.append(el("strong", "Dòng " + row.line), el("p", (row.observed ? "Có trong quan sát VM" :
        "Vắng trong quan sát VM của nguồn này") + " · " + exposure));
      if (row.observed) card.append(el("small", "Sự kiện công cụ #" + row.vm_sequences.join(", #")));
      if (row.projected) card.append(el("pre", row.text || "⟦dòng trống hoặc chú thích⟧"));
      else if (row.observed) card.append(el("p", "Dòng nằm ngoài phần trích cho agent."));
      out.append(card);
    }
    const proof = el("details", undefined, "ref");
    proof.append(el("summary", "Biên nhận yêu cầu và phản hồi"),
      el("p", "SHA-256 đầu ra VM " + result.output_sha256),
      el("p", "SHA-256 nhật ký " + result.journal_sha256));
    for (const r of result.requests) {
      proof.append(el("p", "Yêu cầu #" + r.sequence + " · " + r.phase + " · dòng " + r.lines.join(", ") +
        (r.response_sequence === null ? " · chưa ghép được phản hồi liền sau" : " · phản hồi #" + r.response_sequence)),
        el("small", "SHA-256 thông điệp " + r.messages_sha256));
    }
    out.append(proof);
  }
  controls.append(button("Tra dòng trong nhật ký", lookup));
  box.append(controls, range, out);
  changeSource();
  box.showLine = async (eid, n, last = n, journalHash) => {
    select.value = eid;
    if (!select.value) throw Error("Nguồn không có trong lượt này.");
    changeSource();
    start.value = n;
    end.value = last;
    box.open = true;
    box.scrollIntoView({block:"start"});
    await lookup(journalHash);
  };
  return box;
}

export function sectionStudy(panel, study, {el, button, table, openLine}) {
  const box = el("details", undefined, "card");
  box.id = "source-section-study";
  box.append(el("summary", "So sánh đoạn thực gửi và hai cách chọn thêm dòng"),
    el("p", "Mỗi cách chọn dùng lại kết quả VM đã lưu, giữ nguyên đoạn cũ và giới hạn byte của từng yêu cầu. Chỉ hàng đầu tiên đã được gửi tới Qwen."));
  const labels = {original:"Yêu cầu gốc", observed_anchors:"Thêm quanh vị trí tìm hoặc thao tác", lexical:"Thêm quanh tên giống lời gọi"};
  table(["Cách chọn", "Vị trí viết câu", "Dòng thêm", "Mục đủ dòng cùng lúc", "Mục bỏ sót được bổ sung đủ"],
    Object.entries(study.arms).map(([key,r])=>[labels[key],r.authoring_slots,r.additional_rows,r.covered,r.target_gained.length]), box);
  if (openLine) {
    const select = el("select");
    select.setAttribute("aria-label","Dòng đối chiếu sau khi chấm");
    for (const [id, lines] of Object.entries(study.gaps))
      for (const n of lines) select.add(new Option(id + " · dòng " + n, n));
    box.append(el("p", "Các vị trí dưới đây lấy từ đối chiếu sau khi chấm. Nhóm có thể mở nhật ký gốc để kiểm."),
      select, button("Mở dòng trong lượt gốc", () => openLine(Number(select.value))));
  }
  panel.append(box);
}
