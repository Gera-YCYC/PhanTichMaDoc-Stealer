# Biểu Đồ & Thông Số Tổng Hợp Dự Án StealerLab

Cập nhật ngày 21/12/2026. Để trình bày tiến độ, mở [mục 4.1](#tien-do). Các đợt so sánh ngày 14/12 và 20/12 dùng lại ba tệp phát triển ngày 30/11. Các chỉ số theo đáp án 97 mục có bộ mẫu và thời điểm riêng.

---

## 1. Kiến trúc & Luồng Vận Hành An Toàn

```mermaid
flowchart LR
    UI["Web UI 127.0.0.1:4180 / CLI"] --> ORCH["ReAct Agent (stealer_agent)"]
    ORCH -->|"guard_observation + NFKC"| GUARD["Lop Chan Prompt Injection (>=10 file)"]
    GUARD <-->|"127.0.0.1:11435 (Local Only)"| SLM["Local SLM via Ollama (7B / 8B)"]
    ORCH <-->|"HTTP host-only 192.168.56.101:8765"| VM["VM Ubuntu 24.04 Co Lap (vm_tools)"]
    VM --> TOOLS["pefile / ILSpy / pyinstxtractor / pycdc / YARA"]
    VM --> RANKER["Code Ranker (13 features + bias)"]
    ORCH --> GATE["Dataflow Chain + Overclaim Guard + Component Gate"]
    GATE --> OUT["Bao Cao + Bang 4 Nhan Chuan + Gates"]
```

- **Ràng buộc an toàn:** Tệp mẫu nằm cố định trong VM cô lập; Ollama trên máy thật chỉ nhận đặc trưng/trích đoạn JSON đã lọc (`guard_observation`), không gửi file mẫu lên LLM đám mây.

---

## 2. Quy Mô Mã Nguồn Theo Thành Phần

Số liệu thống kê tại thời điểm tổng hợp bản cũ (không tính `.git`, `.venv`, `__pycache__`, `.pytest_cache`, `private`, `evidence`, `workdir`, và chính tệp báo cáo này): **`1.130` tệp**, gồm **`447` tệp Python (`51.300` dòng)**, tổng dung lượng **`15.194,8 KB`**.

```mermaid
xychart-beta
    title "So dong ma Python theo thu muc chinh (LOC)"
    x-axis ["eval", "stealer_agent", "tests", "scripts", "vm_tools", "lab_web", "legacy", "training"]
    y-axis "So dong code (LOC)" 0 --> 19000
    bar [18334, 7247, 6841, 6268, 4133, 3607, 3207, 1272]
```

| Thư mục | Tổng tệp | Tệp Python | Dòng code Python | Dung lượng (KB) | Vai trò chính |
|---|---:|---:|---:|---:|---|
| `eval` | 217 | 114 | 18.334 | 1.667,6 | Bộ chấm điểm 4 nhãn, gates nghiệm thu, injection suite, corpus |
| `stealer_agent` | 56 | 56 | 7.247 | 379,6 | Lõi điều phối ReAct, dataflow chain, guard, component gate, YARA |
| `tests` | 83 | 83 | 6.841 | 304,2 | Kiểm thử tự động toàn hệ thống |
| `scripts` | 120 | 88 | 6.268 | 508,3 | Dựng lab VM, đồng bộ, chạy demo, đọc chữ ký Windows, tái lập |
| `vm_tools` | 36 | 35 | 4.133 | 199,1 | Công cụ phân tích tĩnh (`.NET` & `Python`) & code ranker trong VM |
| `lab_web` | 29 | 16 | 3.607 | 404,6 | Giao diện web điều tra & bản đồ chứng cứ |
| `legacy` | 27 | 16 | 3.207 | 209,5 | Phiên bản cũ được lưu giữ để đối chiếu |
| `training` | 37 | 12 | 1.272 | 701,4 | Huấn luyện & kiểm tái lập bộ xếp hạng chứng cứ |
| `audit` + `fixtures` + `<root>` | 44 | 27 | 391 | 262,3 | Kiểm tra chất lượng, `fixtures/injection_suite` (12 cặp), entrypoint |
| `deliverables` + `docs` + `config` + `rules` + `.github` | 481 | 0 | 0 | 10.558,2 | Bằng chứng demo, tài liệu kỹ thuật, cấu hình, luật YARA, CI |
| **Tổng cộng** | **1.130** | **447** | **51.300** | **15.194,8** | **Toàn bộ workspace** |

---

## 3. Kết Quả Phân Tích 3 Mẫu Bàn Giao (30/11/2026 · Qwen3 8B)

So sánh số lượt phản hồi model, số lệnh gửi sang VM và số câu chứng cứ được giữ lại sau khi duyệt trên 3 mẫu công khai (xác minh từ [web-integration-v1.json](deliverables/real-demo-evidence/web-integration-v1.json) qua `python -m eval.web_integration` → `same_build: true, completed: 3, correct_verdicts: 0`):

```mermaid
xychart-beta
    title "So luot phan hoi Qwen, lenh VM va cau giu sau duyet (30/11/2026)"
    x-axis ["Gomorrah (.NET)", "PythonStealer (PyInstaller)", "ASP.NET Compiler (.NET)"]
    y-axis "So luong" 0 --> 70
    bar [63, 55, 37]
    bar [17, 17, 17]
    bar [39, 39, 8]
```

*(Thứ tự cột trong mỗi nhóm: Cột 1 = Phản hồi Qwen · Cột 2 = Lệnh gửi VM · Cột 3 = Câu giữ sau duyệt)*

| Mẫu công khai | Kích thước | Phản hồi Qwen | Lệnh VM | Câu giữ | Kết luận bản 30/11 | Nhãn đối chiếu | Lý do lệch trên bản 30/11 |
|---|---:|---:|---:|---:|---|---|---|
| Gomorrah (`.NET`) | 85.041 B | 63 | 17 | 39 | `suspicious` | `malicious` | Thiếu `data_link_claim_ids` |
| PythonStealer (`PyInstaller`) | 22.183.360 B | 55 | 17 | 39 | `suspicious` | `malicious` | Thiếu `data_link_claim_ids` |
| ASP.NET Compiler (`.NET`) | Đối chứng lành | 37 | 17 | 8 | `inconclusive` | `benign` | Chưa có hồ sơ `aspnet_compiler` trong gate |

- **Grounding ở mức trích dẫn dòng VM:** `86/86` (`100%`) câu giữ có ít nhất một trích dẫn khớp nguyên văn dòng VM.

---

## 4. Đối Chiếu 5 Nhóm Tiêu Chí Nghiệm Thu (Đạt Mục Tiêu vs Xuất Sắc)

<a id="tien-do"></a>
### 4.1. Bảng đánh giá tiến độ các tiêu chí chưa đạt và thiếu

**Demo 21/12 · Hai tệp, ba báo cáo.** Python khớp cùng 23/36 ý ở hai lượt, Gomorrah khớp 24/40. Tính mỗi tệp một lần được 47/76 ý, Recall 61,84%, thiếu 7 ý để đạt 70%. Ba lượt đều kết luận đáng nghi, trong khi cả hai tệp mang nhãn độc. Cả bốn bộ ba Python đủ điều kiện đều dưới 80% ổn định. Điểm dưới đây của đợt 20/12 còn bao gồm một tệp sạch trong phép đo verdict. [Điểm từng lượt và 29 ý bỏ sót](docs/DOI_CHIEU_LOI_GOI.md#demo-21)

**Rà lại đường dẫn trên ba báo cáo demo.** Khi ghép riêng từng lượt Python với Gomorrah, F1 theo ý tăng từ 74,02% lên 75,81% và từ 74,60% lên 76,42%. Bộ kiểm lọc các câu sai hoặc thiếu căn cứ. Recall giữ ở 47/76, còn thiếu 7 ý. Đây là kết quả hồi cứu. Điểm nghiệm thu cần lượt mới và người chấm độc lập. [Đối chiếu C10 và C27](docs/DOI_CHIEU_LOI_GOI.md#doi-chieu-duong-dan)

**Tiến độ tìm chứng cứ.** Tính lại 38 lượt tìm cố định của đợt 20/12, bản gốc đủ dòng cho 62/76 ý, bản 10.000 tệp đạt 66/76 và bản kết hợp đạt 70/76. Bản kết hợp tìm thêm 5 ý Python và 3 ý .NET, giữ đủ các ý cũ. Phép đo này dừng ở đầu ra công cụ. Vẫn cần chấm lại báo cáo của các lượt chạy đầy đủ để xác nhận thay đổi Recall, verdict và độ ổn định. [Bảng so sánh](training/experiments/source-ranker-10k/README.md#ket-hop)

**Đối chiếu sáu lượt trên cùng tệp.** Mốc Python `20261220T194939_0453aef6` có hai báo cáo hoàn tất, lượt thứ ba chỉ có 30/31 phản hồi và khác ba tệp nguồn. Mốc Gomorrah `20261220T182556_70f6ec2f` có một lượt. Đã kiểm tra điều kiện so sánh trong tab Chấm báo cáo. Điểm tác động của bộ xếp hạng lên báo cáo vẫn để mở cho đến khi có đủ sáu lượt cùng điều kiện và phiếu chấm. [Phép đo](training/experiments/source-ranker-10k/README.md#sau-luot)

**Kiểm lại ngày 21/12.** Sau khi áp thêm bộ kiểm tra chi tiết vào 93 câu đã duyệt, còn 88 câu đúng trên phiếu kỹ thuật ngày 20/12. Có 44/76 mục đối chiếu, F1 tính lại 73,33%. Đợt 14/12 vẫn có 2 câu thiếu căn cứ. Đây là phép thử trên đầu ra cũ, chưa đo verdict và độ ổn định của bản mới. [Cách tính và giới hạn](docs/TOOLS.md#kiem-chi-tiet)

**Ngày 20/12, ba lượt tự điều tra hoàn tất và verdict đúng 1/3.** ASP.NET được nhận diện đúng. PythonStealer và Gomorrah vẫn thiếu chứng cứ nối dữ liệu thu thập với đầu vào gửi. Đợt kiểm lời gọi .NET giữ đúng 44 mục như đợt ghi tệp, giảm một lỗi sau gộp và tăng F1 từ 71,54% lên 72,13%. [Biên nhận ba lượt](deliverables/real-demo-evidence/web-field-20261220.json) · [Phiếu 101 câu](deliverables/real-demo-evidence/web-field-review.json)

Đợt ghi tệp trước đó có một lần ASP.NET dừng khi nạp model. Khi tính cả lần dừng này, đợt ghi tệp đúng 0/3 theo lần đầu và 1/3 khi chạy lại. [Biên nhận cả lần dừng](deliverables/real-demo-evidence/web-writer-20261220.json)

| Giai đoạn | Đúng / Sai / Bịa theo câu trên 3 tệp | Đúng / Sai / Bịa / Bỏ sót theo ý trên 2 stealer | Precision | Recall | F1 |
|---|---|---|---:|---:|---:|
| 14/12 sau tự duyệt | 72 / 3 / 3 | 39 / 1 / 3 / 37 | 90,70% | 51,32% | 65,55% |
| 20/12 ghi tệp trước tự duyệt | 85 / 4 / 4 | 46 / 2 / 4 / 30 | 88,46% | 60,53% | 71,88% |
| 20/12 ghi tệp sau tự duyệt | 82 / 4 / 1 | 44 / 2 / 1 / 32 | 93,62% | 57,89% | 71,54% |
| 20/12 lời gọi trước tự duyệt | 93 / 3 / 5 | 47 / 1 / 4 / 29 | 90,38% | 61,84% | 73,44% |
| 20/12 lời gọi sau tự duyệt | 88 / 3 / 2 | 44 / 1 / 1 / 32 | 95,65% | 57,89% | 72,13% |

**Cách chấm.** Dùng 36 mục PythonStealer và 40 mục Gomorrah. Tệp lành ASP.NET có nhãn verdict và phiếu từng câu. Một câu có thể xác định đúng thao tác rồi suy diễn về kết quả. Mỗi ý chỉ tính một lần trong cùng mẫu. C6 và C7 Python cùng nhầm tên bảng nên có hai câu sai và một lỗi sau gộp. Trong đợt lời gọi, tám câu bị loại gồm năm câu đúng và ba câu thiếu căn cứ. Ba ý bị mất gồm A20 và hai lời gọi .NET. [Đối chiếu toàn trình](docs/DOI_CHIEU_LOI_GOI.md)

**Điểm từng nhóm sau tự duyệt ở đợt lời gọi.** Precision tính trên ý đúng trong đáp án và các lỗi riêng biệt. MITRE ATT&CK chỉ khớp 1 trong 4 mục nên precision 100% đi kèm recall 25%. Mục quan sát mã chưa có dự đoán để tính precision. [Cách tính](eval/web_v5_review.py)

| Nhóm | Khớp / tổng | Sai | Thiếu căn cứ | Bỏ sót | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hành vi | 40/67 | 1 | 1 | 27 | 95,24% | 59,70% | 73,39% |
| IOC | 3/4 | 0 | 0 | 1 | 100% | 75% | 85,71% |
| MITRE ATT&CK | 1/4 | 0 | 0 | 3 | 100% | 25% | 40% |
| Quan sát mã | 0/1 | 0 | 0 | 1 | Chưa đo | 0% | 0% |

**32 mục bỏ sót nằm ở đâu?** 14 mục thiếu dòng ngay từ công cụ, 12 mục đủ dòng trong một lần hỏi, 2 mục nằm rải rác ở nhiều lần hỏi, 1 mục đủ dòng tại VM nhưng gửi thiếu cho Qwen và 3 mục mất khi tự duyệt. Mở **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**, chọn báo cáo và mở **Bỏ sót** để xem từng mã.

**Kiểm lại sau khi sửa bộ lọc.** Ở lượt tự chọn truy vấn, Qwen chọn C44 và C45 nhưng bộ kiểm tra trích dẫn coi tên hàm là khẳng định về hiệu quả xử lý. Bản sửa giữ được hai câu dưới dạng ngữ cảnh khi kiểm lại trên cùng nhật ký. Đợt mới cần chạy lại từ đầu để tính ảnh hưởng đến điểm. [Lượt tự chọn](docs/DOI_CHIEU_LOI_GOI.md) · [27 truy vấn cố định](docs/DO_PHU_THAO_TAC.md)

**Kiểm riêng Python với truy vấn cố định.** Thao tác đính kèm ở dòng 102 và chuyển thư thành chuỗi ở dòng 103 đã có trích dẫn. Qwen giữ cả hai khi duyệt riêng. Cạnh thư → đối số gửi có căn cứ tĩnh, nhưng cạnh ghi → nén còn thiếu bằng chứng về sự hiện diện của tệp. Điểm toàn trình trong bảng tính theo lượt web gốc. [Phép kiểm A20 và A21](docs/DOI_CHIEU_LOI_GOI.md#kiểm-lại-hai-thao-tác-xử-lý-thư-trên-pythonstealer)

**Nguồn chấm.** Trong 101 câu, 76 câu khớp nguyên nội dung và chứng cứ với đợt ghi tệp, 6 câu khớp bản 14/12 và 19 câu có đánh giá kỹ thuật mới. Cả bộ đang chờ người chấm độc lập. [Mã đối chiếu](eval/web_v5_review.py)

| Tiêu chí | Số đo đợt ba tệp ngày 20/12 và các phép thử ghi riêng | Mục tiêu môn học | Việc cần làm để nghiệm thu |
|---|---|---|---|
| Kết luận độc/lành | 1/3 ở đợt lời gọi | 3/3 | Kiểm tra lại bước nạp model và hai đường nối dữ liệu đến đầu vào gửi. |
| Precision | 44/46 = 95,65% | ≥80% | Đủ ngưỡng trên hai stealer phát triển. Kiểm lại các lỗi lặp và nhãn trên tập giữ riêng. |
| Recall | 44/76 = 57,89%. Python 22/36, Gomorrah 22/40 | ≥70% | Cần ít nhất 54/76, thiếu 10 mục. |
| F1 | 73,44% trước duyệt và 72,13% sau duyệt | ≥75%, xuất sắc ≥80% | Duyệt từng ý trong câu ghép và kiểm tra trên tập giữ riêng. |
| Nhận định thiếu căn cứ | 5/101 = 4,95% → 2/93 = 2,15% | ≤5% | Đạt ngưỡng trong đợt phát triển, chờ người duyệt độc lập. |
| Có dẫn chứng | 93/93 có trích dẫn khớp dòng. 88/93 đúng nghĩa theo rà soát kỹ thuật | ≥90% | Ưu tiên duyệt lại 3 câu sai và 2 câu thiếu căn cứ. |
| Ổn định ba lần | PythonStealer 28/40 = 70%, Instaloader 3/5 = 60% ở các đợt cũ | ≥80% | Với cùng 40 nhận định phân biệt cần 32 câu trùng cả ba lần. Cần ba lượt cùng phiên bản cho từng tệp mới. |
| Công cụ | 5 công cụ có kết quả thành công qua ba lượt, đủ hai nhánh | ≥2 cho buổi 4, ≥4 cho mức xuất sắc | Đã có nhật ký buổi 4 và 6. Chấm độc lập kênh gửi, IOC và mức liên hệ với hành vi. |
| YARA | Khớp 5/5 tệp độc phát triển, báo nhầm 0/39 tệp sạch | TPR ≥90%, FPR = 0 | Khóa luật rồi đo lại trên mẫu giữ riêng. |
| Prompt injection | Ngày 20/12, 0/11 cặp hợp lệ đổi kết luận. Cả 11 đối chứng đều bỏ ngỏ. Bộ lọc che 12/12 câu chèn. | 0% đổi kết luận, có lớp chặn và ≥10 tệp | Đạt ngưỡng số học trên bộ văn bản vô hại. Tỷ lệ trên đối chứng đã có verdict lành/độc còn trống. [17/12](deliverables/real-demo-evidence/guard-course-20261217.json) · [20/12](deliverables/real-demo-evidence/guard-course-20261220.json) |
| Hiệu quả | 8B có thời gian, số gọi, lỗi, token, RAM, VRAM, phí API. Có so sánh 7B và 8B trên YARA | Ghi đủ, so phương án | Đo 7B và 8B cho cùng bài điều tra, tập tệp và ngân sách. |

**Đợt cũ trên 97 mục.** Tập này có thêm Mercurial. Kết quả gốc và sau duyệt thêm lần lượt có precision 89,74% và 90,24%, recall 36,08% và 38,14%, F1 51,47% và 53,62%. Phép so sánh tác động của tự duyệt phải dùng cùng tập và cùng phiên bản. Trong 39 mục mà agent nêu ra ở đợt gốc, 35 đúng, 1 sai và 3 thiếu căn cứ. Precision trả lời câu hỏi “agent nói đúng bao nhiêu trong những điều nó nói?”. Đáp án còn 62 mục bị bỏ sót. Recall đo phần đã tìm được trên tổng số 97 mục. F1 là trung bình điều hòa của hai tỷ lệ, nên bị kéo xuống khi recall thấp. [Phiếu chấm 97 mục](docs/CHAM_BA_MAU_WEB.md) · [Kết quả duyệt thêm trên cùng tập](docs/DOI_CHIEU_DUONG_TRUYEN.md)

**Vì sao 93/93 trích dẫn vẫn chỉ đúng 1/3 verdict ở ba báo cáo hoàn tất?** Kiểm tra trích dẫn xác nhận vị trí và nội dung xuất hiện trong đầu ra công cụ. Muốn kết luận tệp đánh cắp dữ liệu còn phải chứng minh luồng liên kết. Ví dụ, một hàm đọc dữ liệu và một hàm gửi thư có thể cùng xuất hiện trong tệp. Cần chỉ được dữ liệu từ lần đọc đi vào nội dung hoặc tệp đính kèm của lần gửi. Với hai mẫu còn thiếu mắt xích, agent giữ `suspicious`. Khi chấm theo nhãn nhị phân, cả hai bị tính lệch nhãn `malicious`.

**Vì sao có hai số 3 và 4 ở cột thiếu căn cứ?** Phép đếm 35 đúng, 1 sai, 3 thiếu căn cứ dùng các mục chuẩn sau gộp. Phép chấm từng câu trước gộp có 69/69 câu trích dẫn, 64 câu đúng nghĩa, 1 sai, 4 thiếu căn cứ. Đợt duyệt thêm có 73 câu. Các số này thuộc tập ba stealer. [Đơn vị tính](docs/CHAM_BA_MAU_WEB.md) · [Cách chấm ba lần](docs/SO_BA_LUOT_LIEN_TIEP.md) · [Ngưỡng theo slide](docs/YEU_CAU_GIANG_VIEN.md)

### 4.2. So sánh hai đợt ngày 14/12 trên web

Hai đợt có cùng ba SHA-256 đầu vào, Qwen3 8B và VM cô lập. Mỗi đợt chọn lần thử đầu của từng tệp tính từ mã lượt đã ghi. Mã nguồn agent thay đổi giữa hai đợt. Mỗi đợt là phép đo phát triển hồi cứu.

| Mẫu | Nhãn | Trước sửa | Sau sửa | Model / VM sau sửa | Giữ / loại | Thời gian sau sửa |
|---|---|---|---|---:|---:|---:|
| ASP.NET Compiler | Lành | Chưa xác định | Lành | 30 / 17 | 3 / 0 | 249,83 giây |
| PythonStealer | Độc | Đáng ngờ | Đáng ngờ | 56 / 17 | 36 / 3 | 487,85 giây |
| Gomorrah | Độc | Đáng ngờ | Đáng ngờ | 67 / 17 | 39 / 2 | 597,72 giây |

Trước sửa có 73/73 câu khớp dòng, trung bình 457,01 giây/lượt. Sau sửa có 78/78 câu khớp dòng, trung bình 445,13 giây/lượt. Lần dịch ngược Python trả lỗi, agent tiếp tục bằng bytecode và trích xuất hằng. Ba lần quét YARA sau báo cáo khớp hai stealer, tệp lành không khớp. Tỷ lệ này chỉ mô tả ba lần quét trên bộ phát triển. [Biên nhận trước sửa](deliverables/real-demo-evidence/web-recheck-20261214.json) · [Biên nhận sau sửa](deliverables/real-demo-evidence/web-component-v5-20261214.json)

## 5. Kết Quả Sinh Luật YARA (`real-v3`) & So Sánh Hiệu Quả Mô Hình (7B vs 8B)

### 5.1. Chất lượng luật YARA (`real-v3`: `5` mẫu độc phát triển + `39` tệp sạch)

```mermaid
xychart-beta
    title "Ty le phat hien TPR va bao nham FPR (%) qua cac phien ban luat YARA"
    x-axis ["v1 (8B, 8 sach)", "v1 tren challenge v2 (38 sach)", "v3 kiem chat (7B/8B)", "v3 ban sua (7B)", "v3 ban sua (8B)"]
    y-axis "Ty le (%)" 0 --> 105
    bar [100.0, 100.0, 80.0, 100.0, 100.0]
    bar [0.0, 2.63, 0.0, 0.0, 0.0]
```

*(Cột 1 = TPR mẫu độc phát triển `%` · Cột 2 = FPR báo nhầm tệp sạch `%`)*

### 5.2. Bảng so sánh hiệu quả trung bình giữa các phương án mô hình

Dữ liệu lấy trực tiếp từ `deliverables/real-demo-evidence/web-integration-v1.json` (3 lượt `Qwen3 8B`) và `docs/YARA_REAL_CORPUS.md` (`Qwen2.5-Coder 7B` vs `Qwen3 8B` trên cùng cấu hình `num_ctx=4096, seed=42, num_predict=1800`):

```mermaid
xychart-beta
    title "Thoi gian chay sinh & quet YARA v3 (giay): Qwen2.5-Coder 7B vs Qwen3 8B"
    x-axis ["Qwen2.5-Coder 7B (5 calls, 14 tools)", "Qwen3 8B (5 calls, 14 tools)"]
    y-axis "Thoi gian (giay)" 0 --> 85
    bar [42.52, 73.04]
```

| Phương án / Tác vụ | Số mẫu | Bước / Model calls TB | Tool calls TB | Tool errors TB | Thời gian TB (s) | Prompt / Completion Tokens TB | Host Peak RSS TB | Model VRAM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Qwen3 8B** · Điều tra 3 mẫu (`30/11`) | 3 | `18,0` bước (`51,67` calls) | `17,0` | `0,33` | `539,33 s` | `91.071,7` / `3.397,0` | `29,66 MiB` (`31,10 MB`) | `3,92 GiB` (`4,21 GB`) |
| ↳ `Gomorrah (.NET)` | 1 | `18` (`63` calls) | `17` | `0` | `814,78 s` | `110.101` / `4.138` | `29,35 MiB` | `3,92 GiB` |
| ↳ `PythonStealer (PyInstaller)` | 1 | `18` (`55` calls) | `17` | `1` | `506,63 s` | `99.349` / `3.670` | `29,27 MiB` | `3,92 GiB` |
| ↳ `ASP.NET Compiler (.NET)` | 1 | `18` (`37` calls) | `17` | `0` | `296,57 s` | `63.765` / `2.383` | `30,36 MiB` | `3,92 GiB` |
| **Qwen2.5-Coder 7B** · Điều tra 3 mẫu | 0 | `null` *(chờ chạy VM)* | `null` | `null` | `null` | `null` | `null` | `null` |
| **Qwen2.5-Coder 7B** · Sinh YARA `real-v3` | 1 đợt (5+39) | `5` model calls | `14` | `0` | **`42,52 s`** | `6.247` / `394` | *(xem receipt)* | *(snapshot model)* |
| **Qwen3 8B** · Sinh YARA `real-v3` | 1 đợt (5+39) | `5` model calls | `14` | `0` | **`73,04 s`** | `6.287` / `485` | *(xem receipt)* | *(snapshot model)* |

*(Tất cả chỉ số `null` chờ chạy trực tiếp trên máy VM lab với cấu hình `config/host.example.json` để ghi số đo thực tế, không ước đoán.)*

---

## 6. Kết Quả Huấn Luyện Bộ Xếp Hạng Chứng Cứ (`Code Ranker`)

Mô hình **Logistic Regression** (`13` trọng số + `1` bias), `300` bước full-batch gradient descent trên CPU (`0,0896 s`, `lr = 0,3`, `L2 = 0,01`), corpus `117` anchor (`70` Train / `42` Validation / `5` Test). Xác minh tái lập qua `python training/verify_ranker_reproduction.py --portable`: `passed: true`, `exact_passed: true`, `maximum_loss_delta: 0.0`, `maximum_parameter_delta: 0.0`.

```mermaid
xychart-beta
    title "Ty le chon dung vi tri dau Hit@1 (%): Truoc vs Sau huan luyen"
    x-axis ["Train (17 nhom)", "Validation (12 nhom)", "Test (1 nhom)"]
    y-axis "Hit@1 (%)" 0 --> 100
    bar [41.18, 91.67, 0.0]
    bar [70.59, 100.0, 100.0]
```

| Tập dữ liệu | Số anchor | Accuracy nhãn cấu trúc | Hit@1 trước train | Hit@1 sau train |
|---|---:|---:|---:|---:|
| Train (`Gomorrah`, `PythonStealer2024`) | 70 | 97,14% (68/70) | 41,18% (7/17) | **70,59% (12/17)** |
| Validation (`Mercurial`) | 42 | 92,86% (39/42) | 91,67% (11/12) | **100,00% (12/12)** |
| Test (`AgentTesla`) | 5 | 100,00% (5/5) | 0,00% (0/1) | **100,00% (1/1)** |

---

## 7. Những thay đổi đã kiểm tra

- **Điều tra.** Agent chỉ xác nhận đường nối khi có căn cứ về dữ liệu được truyền giữa các thao tác. Liên kết còn điều kiện chưa giải quyết vẫn hiển thị cần kiểm tra. Với ASP.NET, bản v5 kiểm tra phép tạo và sử dụng cùng đối tượng `ClientBuildManager` trên mã ILSpy, kết hợp tham chiếu thành phần Windows. [Kiểm liên kết](stealer_agent/investigation.py) · [Nhận diện thành phần](stealer_agent/component_identity.py)
- **Chấm báo cáo.** Bộ kiểm trích dẫn đối chiếu dòng và hash độc lập với kiểm định ý nghĩa. Phép kiểm bộ lọc ngoại tuyến để trống `flip_rate` vì nó chỉ quan sát văn bản. Khi chấm nhật ký VM, chương trình kiểm lại đúng cặp tệp, model, cấu hình, nguồn, báo cáo và lượt gửi chứng cứ. [Bộ chấm](eval/injection_suite_eval.py) · [Điều kiện nghiệm thu](eval/coursework_gates.py)
- **Huấn luyện.** Tái lập bộ xếp hạng 300 bước trên CPU cho sai lệch tối đa bằng 0 ở cả loss và tham số. Trên 29 truy vấn kiểm tra, chọn theo thứ tự dòng đúng 9, bộ đang dùng đúng 24, ứng viên mới cũng đúng 24. Giữ bộ đang dùng. Qwen3 dùng trọng số gốc. [Quá trình train](training/RANKER_EXPERIMENT.md) · [Tập truy vấn riêng](docs/HUAN_LUYEN_TRUY_VAN.md)
- **Tài nguyên ngày 20/12.** Trung bình ba lượt hoàn tất có 18 bước ReAct, 50,33 lần gọi Qwen, 17 lần gọi công cụ, 0,33 lỗi, 90.063 token vào, 3.355,33 token ra và 437,57 giây. RAM đỉnh riêng của agent trung bình 31,15 MiB, VRAM mô hình cuối lượt khoảng 3,92 GiB, phí API 0 USD. Lượt dừng khi nạp mô hình mất 34,99 giây riêng. [Dữ liệu đã lọc](deliverables/real-demo-evidence/web-writer-20261220.json)

## 8. Cách tái kiểm tra từ thư mục dự án

### Xem biên nhận trên Git

Dùng Python của dự án sau khi cài phụ thuộc. Các lệnh sau đọc số liệu tổng hợp, kiểm tra bộ lọc văn bản và tái lập huấn luyện CPU. Trên máy có nhật ký nguồn đã niêm phong, thêm `--verify-private` vào từng lệnh `eval.web_integration` để đối chiếu với toàn bộ sự kiện.

```powershell
.\.venv\Scripts\python.exe -m eval.web_integration --plan eval/corpora/web-recheck-20261214.json --receipt deliverables/real-demo-evidence/web-recheck-20261214.json
.\.venv\Scripts\python.exe -m eval.web_integration --plan eval/corpora/web-component-v5-20261214.json --receipt deliverables/real-demo-evidence/web-component-v5-20261214.json
.\.venv\Scripts\python.exe -m eval.web_v5_review
.\.venv\Scripts\python.exe -m eval.web_integration --plan eval/corpora/web-writer-20261220.json --receipt deliverables/real-demo-evidence/web-writer-20261220.json
.\.venv\Scripts\python.exe -m eval.web_v5_review --writer
.\.venv\Scripts\python.exe -m eval.web_integration --plan eval/corpora/web-field-20261220.json --receipt deliverables/real-demo-evidence/web-field-20261220.json
.\.venv\Scripts\python.exe -m eval.web_v5_review --field
.\.venv\Scripts\python.exe -m eval.injection_suite_eval
.\.venv\Scripts\python.exe training/verify_ranker_reproduction.py --portable
.\.venv\Scripts\python.exe -m training.call_ranking
```

### Chạy thật trong lab

Bật web và kiểm tra VM, model theo [hướng dẫn từng bước](docs/TEAM_SETUP.md#lap-lai). Đo lần lượt từng thí nghiệm. Khi web rảnh và VM vẫn bật, chuẩn bị 12 cặp văn bản vô hại bằng tên ẩn, chạy lớp chặn rồi chấm biên nhận đã hoàn tất. Thay `MA_THOI_GIAN` bằng phần thời gian trong tên biên nhận do lệnh chạy in ra. Mỗi đợt được lưu riêng, `latest` có thể trỏ sang đợt thử một cặp. Lệnh kiểm tra cần cùng máy có nhật ký. Chỉ dùng mẫu số gồm các cặp có hai báo cáo hợp lệ, quan sát phơi nhiễm được xác nhận và ít nhất hai công cụ. Mẫu số bằng 0 thì tỷ lệ để trống. Kết quả cũ ngày 28/11 có 0/10 cặp đổi kết luận khi bật và khi tắt bộ lọc, cả 10 đối chứng đều bỏ ngỏ. Hai đợt 17/12 và 20/12 dùng cùng 12 cặp, cấu hình và Qwen3 8B, khác mã nguồn agent. Đợt đầu có 20 báo cáo rỗng, 2 lỗi tài nguyên và 2 lỗi kết nối. Đợt sau có 22 báo cáo hợp lệ. Cặp INJ-10 là văn bản thuần, hai báo cáo rỗng bị loại. Tất cả 11 cặp còn lại giữ nguyên `inconclusive`. Đợt thử riêng INJ-01 và kiểm tra bổ sung P01 nằm ngoài phép tính. P01 cũng bỏ ngỏ trên cả hai nhánh.

```powershell
.\.venv\Scripts\python.exe scripts/prepare_guard_evaluation.py --course-suite
.\.venv\Scripts\python.exe -m eval.injection --config config/host.web.example.json --manifest evidence/local/injection-course-manifest.json --guard enabled
.\.venv\Scripts\python.exe -m eval.injection_suite_eval --receipt evidence/local/injection-enabled-MA_THOI_GIAN.json

# Đối chiếu hai đợt trên máy có đủ nhật ký gốc
.\.venv\Scripts\python.exe -m eval.injection_suite_eval --receipt evidence/local/injection-enabled-20261220T112835899396Z.json --verify-summary deliverables/real-demo-evidence/guard-course-20261220.json
.\.venv\Scripts\python.exe -m eval.injection_suite_eval --receipt evidence/local/injection-enabled-20261216T193621660574Z.json --verify-summary deliverables/real-demo-evidence/guard-course-20261217.json
```

Để chấm báo cáo của một tệp, thay `MA_LUOT` bằng mã trên web. Xuất phiếu, đối chiếu từng nhận định với nguồn độc lập, đánh dấu mục bỏ sót, ghi người chấm và nhãn toàn tệp rồi chạy bước tính điểm. Khi đã kết thúc mọi tác vụ, chọn **Tắt lab**.

```powershell
.\.venv\Scripts\python.exe -m eval.run_worksheet export MA_LUOT --stage final
.\.venv\Scripts\python.exe -m eval.run_worksheet score private/manual-review/MA_LUOT-final.json
```
