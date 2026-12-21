# Công cụ StealerLab và cách kiểm tra một lượt ReAct

**Đọc kết quả mới.** Mở **Đánh giá → Demo · Python 2024 và Gomorrah .NET**. Lệnh `python -m eval.demo_review` tính lại điểm từ từng nhãn và so với số liệu lưu. Thêm `--verify-private` trên máy lab để đối chiếu nhật ký gốc. Hệ thống kiểm điều kiện chạy, nhận định, dòng trích, tập ý bỏ sót và bảy bộ ba thử liên tiếp trên Python. [Cách đọc bảng](DOI_CHIEU_LOI_GOI.md#demo-21)

**Kiểm tên tệp sao chép.** Trước bước tổng hợp kết luận, `validate_report` đọc trích dẫn khi một câu nêu rõ tên tệp nguồn. Bộ kiểm tra phân tích cú pháp Python, tìm phép gán và lời gọi sao chép trong cùng đoạn. Khi tên nêu trong câu trùng biến nguồn và tên đích nhưng đường dẫn gán cho biến chỉ ra một tên khác, hệ thống loại câu, lưu lý do `copy_source_name_mismatch` và ghi sự kiện `claim_detail_rejected` trong luồng duyệt. Nếu tên phụ thuộc giá trị lúc chạy hoặc đoạn trích mơ hồ, phép kiểm này bỏ qua. [Bộ kiểm tra](../stealer_agent/copy_source.py) · [Điểm tích hợp](../stealer_agent/grounding.py)

**Agent gọi công cụ ở đâu?** Mở [Agent.run](../stealer_agent/engine.py) để xem cách chọn hành động, [contracts.py](../stealer_agent/contracts.py) để xem tên và đối số hợp lệ, [ToolService.call](../vm_tools/service.py) để xem tác vụ thật trong máy ảo. Trên web, vào **Nhật ký → Model thấy tên mẫu nào? → Ai chọn hành động ở từng bước?** rồi mở **Các hành động được phép**.

Ví dụ dễ trình bày nhất là bước 3 và 4 của PythonStealer 2024. Công cụ phục hồi mã nguồn báo lỗi, bộ điều phối yêu cầu kiểm tra bytecode và Qwen chọn công cụ đọc bytecode ở lượt tiếp theo. Có thể đối chiếu quyết định đó với sự kiện trong VM.

[Máy nào làm gì](#kien-truc) · [Tra 15 công cụ](#danh-muc) · [Đọc nhật ký Python và .NET](#nhat-ky) · [Học máy và YARA](#thuc-nghiem) · [Kiểm tra khi demo](#demo)

<a id="kien-truc"></a>
## 1. Từ nút Chạy điều tra đến máy ảo

| Nơi chạy | Thành phần | Nhiệm vụ và chỗ kiểm tra |
|---|---|---|
| Windows | [Demo-Buoi-8.cmd](../Demo-Buoi-8.cmd) và [Start-Web.ps1](../scripts/Start-Web.ps1) | Chờ Enter, mở lab với `-ShowVM`, đồng bộ mã, kiểm tra môi trường và mở trình duyệt. |
| Windows | [Start-Lab.ps1](../scripts/Start-Lab.ps1), [sync_vm.py](../scripts/sync_vm.py), [verify_lab.py](../scripts/verify_lab.py), [show_vm.py](../scripts/show_vm.py) | Khởi động VMware và Ollama của dự án, đối chiếu mã VM, kiểm tra mạng cô lập và mở màn hình theo dõi công cụ. |
| Windows | [Web cục bộ](../lab_web/server.py) và [giao diện](../lab_web/static/app.js) | Tại `127.0.0.1:4180`, chọn tệp đã có trong VM. Yêu cầu `/api/analyze` khởi chạy agent với `--public-demo --live --with-yara`. |
| Windows | [agent_react.py](../agent_react.py) → [cli.py](../stealer_agent/cli.py) → [engine.py](../stealer_agent/engine.py) | Python 3.11 giữ trạng thái, giới hạn hành động, hỏi mô hình, kiểm phản hồi và quyết định lúc nào được lập báo cáo. |
| Windows | [OllamaClient](../stealer_agent/transport.py) | Hỏi Qwen qua `127.0.0.1:11435/api/chat`. Mô hình nhận đặc trưng và các đoạn chứng cứ giới hạn, trả về lựa chọn có cấu trúc. |
| Mạng host-only | [ToolClient](../stealer_agent/transport.py) → [máy chủ công cụ](../vm_tools/server.py) | Cấu hình web dùng `192.168.56.101:8765`. `/health` kiểm tra môi trường và khả năng từng công cụ. `/call` chuyển tên tác vụ và đối số đã kiểm tra. |
| Ubuntu 24.04 trong VMware | [ToolService](../vm_tools/service.py), [runner](../vm_tools/runner.py) và [EvidenceStore](../vm_tools/evidence.py) | Đọc tĩnh tệp trong thư mục được phép, gọi trình phân tích, lưu đầu ra gốc trong VM rồi trả trang hoặc trích đoạn có vị trí nguồn. |
| Windows | [Nhật ký](../stealer_agent/journal.py), [kiểm trích dẫn](../stealer_agent/grounding.py) và [trang kết quả](../lab_web/cases.py) | Lưu yêu cầu, phản hồi, quan sát, câu được giữ hoặc loại và căn cứ cho verdict. Web đọc lại hồ sơ theo mã lượt. |

**Hai nút dễ nhầm.** [Kiểm tra nhanh trong VM](../lab_web/vm_check.py) chạy theo trình tự định sẵn, nhận dạng rồi dùng DIE và đi theo nhánh phù hợp. Để trình bày Qwen điều phối công cụ, bấm **Chạy điều tra**. Màn hình VM đếm sự kiện theo phiên dịch vụ. Web đếm theo từng mã lượt nên cần đối chiếu thời điểm và tiền tố SHA-256 trước khi so hai bộ đếm.

### Cấu hình nào chạy trong buổi demo?

- **Bản web** dùng `qwen3:8b`. Nhật ký đầu hai lượt ở mục 3 ghi Ollama 0.40.17, mô hình 8,2 tỉ tham số, GGUF Q4_K_M, dung lượng 5.225.388.164 byte, digest bắt đầu bằng `500a1f067a9f`. [Cấu hình web](../config/host.web.example.json)
- **Bản dòng lệnh tham chiếu** khai báo `qwen2.5-coder:7b`. Khi giải thích một lượt đã lưu, đọc `preflight.model.tag` và `digest` của lượt đó. [Cấu hình tham chiếu](../config/host.example.json)
- **Ngân sách web** gồm tối đa 18 bước ReAct, ngữ cảnh 4.096 token, tối đa 1.800 token sinh cho mỗi phản hồi, seed 42, `think=false`, nhiệt độ 0, `top_k=1` và thời gian chờ cấu hình 180 giây. Giới hạn chứng cứ là 6.000 ký tự và 4.000 ký tự cho mã. Tổng token của nhiều lần hỏi có thể lớn hơn cửa sổ ngữ cảnh của một lần.
- **Điều kiện kết thúc** gồm ít nhất hai loại phân tích thành công và các tác vụ bắt buộc của nhánh. Với đầu ra mã dài hơn 100 dòng thuộc các nhánh dịch ngược, disassembly hoặc phục hồi literal, cấu hình yêu cầu ít nhất bốn lượt tìm mã. `finalize` chuyển sang khâu lập báo cáo theo thẻ chứng cứ. `finish` dùng cho chế độ gửi báo cáo trực tiếp. Cả hai là quyết định của bộ điều phối.

### Ai quyết định điều gì?

1. Bộ điều phối kiểm tra mẫu, công cụ sẵn sàng, đầu ra đã có, lỗi trước đó và số bước còn lại. Nó lập danh sách hành động hợp lệ qua `decision_schema`.
2. Qwen chọn một hành động trong danh sách. Có bước chỉ có một loại hành động nhưng vẫn có nhiều truy vấn hoặc vị trí hợp lệ.
3. `validate_action` kiểm tra JSON và đối số. VM kiểm tra lại yêu cầu, tệp và ràng buộc nguồn. Các chương trình ngoài chạy với giới hạn thời gian và đầu ra. [Hợp đồng JSON](../stealer_agent/contracts.py) · [Kiểm tra cô lập](../vm_tools/isolation.py)
4. Agent nhận quan sát, cập nhật giả thuyết cần kiểm tra rồi chọn bước kế tiếp. Một lỗi có thể làm thay đổi danh sách công cụ bắt buộc.
5. Sau `finalize`, mô hình và bộ kiểm duyệt từng nhận định, trích dẫn, quan hệ giữa các thao tác và kết luận. Bản web dùng `evidence-cards-v1` với tối đa 10 thẻ. Mỗi thẻ có thể tạo nhiều nhận định. [Thẻ chứng cứ](../stealer_agent/evidence_cards.py) · [Kiểm căn cứ kết luận](../stealer_agent/verdict_support.py)

Trong hai lượt minh họa, mô hình thấy tên trung tính `case.bin`. Phần kiểm tra tên tệp ghi 0 lần lộ tên thật trong các trường đã kiểm. Tệp nhị phân nằm trong VM, còn đoạn văn bản và nhật ký điều tra có thể ở máy Windows. Khi trình bày, chọn bản đã che dữ liệu nhạy cảm. [Chiếu dữ liệu cho mô hình](../stealer_agent/model_projection.py) · [Kiểm tên mẫu](../eval/model_identity.py) · [Lớp bảo vệ](../stealer_agent/security.py)

<a id="danh-muc"></a>
## 2. Danh mục 15 tác vụ của VM

`ToolService.capabilities()` công bố **11 công cụ phân tích, 2 công cụ đọc hoặc tìm chứng cứ và 2 công cụ YARA**. Hai lượt minh họa đều ghi đủ 15 tên sẵn sàng ở `preflight`. Cột “Python” và “.NET” chỉ đếm hành động đã gửi trong vòng ReAct của hai lượt ở mục 3. Dấu gạch ngang nghĩa là lượt đó có 0 lần gọi tác vụ này trong vòng lặp.

| Tên gọi trong nhật ký | Bộ xử lý | Python | .NET | Dùng để trả lời |
|---|---|---:|---:|---|
| `identify` | pefile hoặc thư viện chuẩn | 1 | 1 | Tệp gì, mã băm nào, đi nhánh nào? |
| `detect_it_easy` | DIE CLI | — | — | Định dạng, trình biên dịch hoặc trình đóng gói có dấu hiệu gì? |
| `floss` | FLOSS | — | — | Công cụ nhận diện được những nhóm chuỗi nào trong PE? |
| `strings` | Bộ trích chuỗi của nhóm | — | — | Chuỗi nằm ở byte nào trong tệp? |
| `python_ast` | Python AST | — | — | Tệp nguồn Python có những cấu trúc cú pháp nào? |
| `extract_ioc` | Bộ nhận dạng mẫu chuỗi | — | — | Dòng nào chứa chỉ dấu cần đối chiếu? |
| `decompile_dotnet` | ILSpy CLI | — | 1 | Mã .NET phục hồi thành C# thể hiện thao tác gì? |
| `unpack_pyinstaller` | pyinstxtractor và bộ đọc mục đóng gói | 1 | — | Trong gói có những điểm vào ứng dụng nào? |
| `decompile_python` | pycdc | 1 lỗi | — | Có phục hồi được mã nguồn Python hoàn chỉnh theo kiểm tra của công cụ? |
| `disassemble_python` | pycdas | 1 | — | Đọc được lệnh bytecode và hằng số nào? |
| `decode_python_literals` | Bộ xử lý hằng của nhóm | 1 | — | Có đoạn văn bản nào có thể phục hồi tĩnh từ hằng số? |
| `read_evidence` | Kho chứng cứ | — | — | Trang hoặc dòng liên quan nào cần mở thêm? |
| `search_evidence` | Kho chứng cứ, bộ xếp hạng và phân tích cú pháp | 12 | 15 | Vị trí nào giúp kiểm tra giả thuyết hiện tại? |
| `yara_candidates` | Bộ trích chuỗi cho luật | — | — | Có thể chọn dấu hiệu nào từ byte gốc để xây luật? |
| `test_yara` | yara-python | — | — | Luật có hợp lệ và khớp tệp nào? |

**Cách đọc tham số.** Mọi tác vụ trong bảng đều nhận `sample`, là định danh tệp đã được phép. Các mục dưới chỉ ghi đối số bổ sung. Khung JSON tổng quát rộng hơn danh sách mà Qwen thấy ở từng bước. Ví dụ, bộ điều phối giới hạn lựa chọn `entry_index` theo kết quả tháo gói và giới hạn `query` theo từng nguồn. [Danh sách và điều kiện đối số](../stealer_agent/contracts.py)

### 2.1. Nhận dạng, chuỗi và chỉ dấu

- **`identify`** dùng riêng `sample`. Với PE, pefile 2024.8.26 đọc tiêu đề, các section và thư mục CLR của .NET. Kết quả còn có SHA-256, số byte, entropy và dấu hiệu PyInstaller nếu gặp. Với `.py`, bộ nhận dạng kiểm tra cú pháp. Một tệp Windows PE có thể chứa ứng dụng Python đóng gói. Cả hai ví dụ đều qua pefile. [Mã nhận dạng](../vm_tools/analyzers.py)
- **`detect_it_easy`** dùng riêng `sample`. DIE 4.0.0 đối chiếu chữ ký cục bộ để báo định dạng, trình biên dịch hoặc trình đóng gói có khả năng phù hợp. Chữ ký giúp chọn hướng đọc tệp. Cần chứng cứ khác để kết luận về hành vi. [Bộ gọi DIE và FLOSS](../vm_tools/native_tools.py)
- **`floss`** dùng riêng `sample` và yêu cầu PE. FLOSS 3.2.0 trả chuỗi theo loại và vị trí. Với .NET, bộ gọi chỉ lấy chuỗi tĩnh. Với PE mã máy, FLOSS có thể dùng mô phỏng giới hạn. Riêng bộ lọc đầu ra FLOSS giữ tối đa 150 chuỗi mỗi nhóm và 1.500 ký tự mỗi giá trị. [Phiên bản và nhật ký thử](NATIVE_TOOLS_AND_EXPOSURE.md)
- **`strings`** dùng riêng `sample`. `native-utf8-utf16le/2` đọc chuỗi UTF-8 kể cả tiếng Việt và phần ký tự ASCII của UTF-16LE, kèm độ lệch byte. Độ lệch cho biết nơi xuất hiện trong tệp. Muốn biết chương trình dùng chuỗi ở đâu, cần mở mã có tham chiếu. [Bộ trích chuỗi](../vm_tools/string_extractor.py)
- **`python_ast`** dùng riêng `sample` cho tệp nguồn `.py`. `python-ast/4` dùng `ast.parse` để xem import, lời gọi và cấu trúc lân cận. Tệp PyInstaller trong ví dụ phải đi qua nhánh đọc gói. Một lời gọi nằm trong nhánh điều kiện có thể chưa bao giờ được thực thi. [Bộ phân tích cú pháp](../vm_tools/analyzers.py)
- **`extract_ioc`** cần `evidence_id` của đầu ra thành công. `ioc-regex/1` tìm ứng viên URL, IPv4 và chuỗi có dạng token, loại trùng, giữ dòng nguồn và dừng ở 300 ứng viên. Khi thuyết trình chỉ hiện giá trị đã che. Kiểm thêm chỗ sử dụng để phân biệt chuỗi có sẵn với đích thực sự được tham chiếu. Báo cáo cũng có thể ghi IOC từ trích dẫn mã trực tiếp. [Trích ứng viên IOC](../vm_tools/analyzers.py)

### 2.2. Nhánh .NET

**`decompile_dotnet`** yêu cầu PE có CLR. ILSpy chạy qua `ilspycmd` trên Linux x64, phiên bản khóa trong bộ cài là 11.2.0.10050. Lần đầu đọc assembly. Nếu đầu ra quá lớn và VM trả được danh mục kiểu, tác vụ có thể nhận thêm `type_name` hợp lệ để thu hẹp phạm vi. Đầu ra là các dòng C# phục hồi. Khi đọc một dòng, phân biệt khai báo kiểu, định nghĩa hàm và vị trí gọi hàm. [Bộ điều phối VM](../vm_tools/service.py) · [Danh mục kiểu](../vm_tools/type_catalog.py) · [Phiên bản bộ cài](../config/setup-assets.lock.json)

### 2.3. Nhánh Python đóng gói

1. **`unpack_pyinstaller`** dùng riêng `sample`. Bộ đọc dựa trên pyinstxtractor `815d31cf` lấy danh mục và điểm vào ứng dụng trong giới hạn. Mỗi mục hợp lệ có `entry_index` để bước sau tham chiếu. Phạm vi phục hồi phụ thuộc cấu trúc gói. [Bộ đọc gói](../vm_tools/unpack_worker.py) · [Chỉ mục CArchive](../vm_tools/carchive_index.py)
2. **`decompile_python`** cần `entry_index` đã có, trong khoảng 0–31. pycdc `b4289760` cố phục hồi mã nguồn từ bytecode. Bộ gọi trả lỗi nếu kết quả dở dang hoặc có chẩn đoán bị từ chối. [PythonTools.decompile](../vm_tools/python_tools.py)
3. **`disassemble_python`** cần `entry_index`. pycdas cùng bản mã nguồn liệt kê opcode, tên và hằng số. Đây là biểu diễn mức lệnh của Python. Cần đọc các lệnh lân cận để diễn giải thao tác. [PythonTools.disassemble](../vm_tools/python_tools.py)
4. **`decode_python_literals`** cần `evidence_id` từ `decompile_python` hoặc `disassemble_python` thành công. `bounded-literal-decoder/1` chỉ xử lý hằng trong phạm vi cho phép. Đầu ra là văn bản ứng viên để tìm tiếp. Khả năng thực thi của đoạn phục hồi vẫn cần được đánh giá riêng. [Tiến trình xử lý](../vm_tools/decode_worker.py) · [Bộ đọc hằng](../vm_tools/literal_decoder.py)

### 2.4. Tìm chứng cứ và kiểm tra đường nối

**Chế độ chọn đoạn mã.** Bản gốc xếp các vị trí khớp từ khóa theo mô hình đang dùng trong VM. Chế độ ưu tiên vị trí mới tìm thêm khi vị trí thứ hai lặp lại. Chế độ kết hợp chấm cùng truy vấn bằng hai bộ trọng số đã kiểm SHA-256. Nếu hai danh sách khác nhau, cùng chọn ít nhất một dòng và bản 10.000 tệp có số vị trí bằng hoặc lớn hơn bản gốc, VM dùng trọn kết quả mới. Các tìm kiếm trên bytecode giữ cách chọn cũ. Người chạy chọn chế độ trên web hoặc qua tham số CLI. Qwen chọn truy vấn từ các lựa chọn của lần điều tra.

Mở **Nhật ký** tại bước `search_evidence` để xem hai danh sách dòng và bản được chọn. Bộ điều khiển kiểm mã chứng cứ, mã băm đầu ra, truy vấn, các vị trí đã trả, lựa chọn và trọng số. Nhật ký gốc giữ bảng so sánh, mô hình nhận ngữ cảnh đã chọn. Khi kiểm thử trên dữ liệu lưu, dùng `python -m eval.ranker_consensus`. [Giao thức và số liệu](../training/experiments/source-ranker-10k/README.md#ket-hop)

**`read_evidence`** nhận `evidence_id` và tùy chọn `page` tính từ 0. Với nguồn ILSpy thành công, có thể chọn `field_call_line` để tra dòng liên quan thay cho trang. Mỗi yêu cầu chỉ chọn một cách đọc. Ví dụ thật ở bước 5 của ASP.NET Compiler `20261220T142117_3c458052` mở trang 21. [Kho chứng cứ](../vm_tools/evidence.py) · [Đọc dòng .NET](../vm_tools/field_call.py)

**`search_evidence`** nhận `evidence_id` và `query` dài 3–80 ký tự. Kho tìm chuỗi trên toàn bộ bản ghi, trả `hit_count`, tối đa hai cụm vị trí ban đầu và các dòng có số thứ tự. Bộ phân tích cú pháp có thể bổ sung dòng liên quan. Trường `raw.tool` và `raw.backend` chỉ nguồn tạo chứng cứ. Muốn đếm lần tìm kiếm, đọc `observation.action`. [Tìm kiếm và xếp hạng](../vm_tools/code_search.py)

| Tùy chọn do chương trình điều phối | Ý nghĩa |
|---|---|
| `occurrence_order` | Duyệt theo thứ tự xuất hiện để đối chiếu với cách xếp hạng đã học. |
| `previous_anchors` | Cung cấp tối đa 64 vị trí đã thấy để ưu tiên chứng cứ mới. |
| `verify_staging` | Kiểm tra thêm quan hệ giữa tệp trung gian và bước đóng gói. |
| `verify_row_use` | Tìm chỗ sử dụng kết quả truy vấn. |
| `verify_result_at` | Yêu cầu kiểm tra nơi sử dụng kết quả tại dòng cụ thể. |

Khi có nguồn mã phù hợp và vị trí khớp, `tree-sitter-context/3` đọc cấu trúc Python hoặc C#. `static-operation-facts/7` trích các thao tác có căn cứ. Kết quả tìm thấy từ khóa, xác minh lời gọi, xác minh quan hệ dữ liệu và quan sát khi chạy là bốn cấp bằng chứng khác nhau. Lab này thực hiện phân tích tĩnh. [Ngữ cảnh cú pháp](../vm_tools/syntax_context.py) · [Thao tác](../vm_tools/operation_facts.py) · [Tệp trung gian](../vm_tools/staging_link.py) · [Bản nén](../vm_tools/archive_link.py) · [Dữ liệu truy vấn](../vm_tools/row_use.py) · [Kết quả trả về](../vm_tools/result_flow.py)

### 2.5. Phát hiện bằng YARA

- **`yara_candidates`** dùng riêng `sample`. `raw-yara-candidates/2` lấy chuỗi ứng viên xuất hiện trong byte gốc. Một đoạn chỉ thấy sau khi dịch ngược có thể không tồn tại nguyên dạng trong tệp cần quét. [Chọn ứng viên](../vm_tools/yara_candidates.py)
- **`test_yara`** nhận `rule` dài 10–6.000 ký tự và `corpus`. Với `sample`, VM quét đúng một tệp và loại đối số `profile`. Với `training` hoặc `holdout`, có thể chọn `fixture`, `real-v1` hoặc `real-v3` theo bộ đã cấu hình. yara-python 4.5.4 biên dịch và quét, trả kết quả khớp hoặc lỗi. [Bộ kiểm luật](../vm_tools/yara_tools.py) · [Tiến trình quét](../vm_tools/yara_worker.py)

Các thư viện và phiên bản được khai báo trong [phụ thuộc Windows](../requirements-host.txt), [phụ thuộc VM](../requirements-vm.txt), [bộ cài](../config/setup-assets.lock.json) và [DIE, FLOSS](../config/analysis-tools.lock.json). Ví dụ, VM dùng tree-sitter 0.25.2 cùng bộ ngữ pháp Python 0.25.0 và C# 0.23.5. Thư viện hỗ trợ được gọi bên trong một tác vụ nên không cộng thêm số công cụ.

<a id="nhat-ky"></a>
## 3. Đọc hai lượt điều tra thật

Các liên kết bên dưới mở lịch sử khi máy lab đang phục vụ web ở cổng 4180 và có hồ sơ tương ứng. Mỗi lượt có mã riêng. Khi chạy lại, lấy số trên màn hình của lượt mới.

| Dữ kiện | [PythonStealer 2024](http://127.0.0.1:4180/#run=20261221T003700_fa49d93a) | [Gomorrah .NET](http://127.0.0.1:4180/#run=20261220T182556_70f6ec2f) |
|---|---|---|
| Mã lượt | `20261221T003700_fa49d93a` | `20261220T182556_70f6ec2f` |
| Kích thước và đầu SHA-256 | 22.183.360 byte, `7430d4ff9188` | 85.041 byte, `93d03c6d0c24` |
| Sự kiện đã kiểm chuỗi băm | 373 | 397 |
| Bước ReAct | 18, trong đó bước cuối là `finalize` | 18, trong đó bước cuối là `finalize` |
| Lần gọi công cụ trong vòng lặp | 17, gồm 16 thành công và 1 lỗi | 17, cả 17 thành công |
| Loại công cụ phân tích thành công | 4 | 2 |
| Lần tìm chứng cứ | 12 | 15 |
| Phản hồi Qwen | 62, gồm 18 cho ReAct và 44 cho các khâu khác | 65, gồm 18 cho ReAct và 47 cho các khâu khác |
| Thời gian | 517,921 giây, khoảng 8 phút 38 giây | 505,7655 giây, khoảng 8 phút 26 giây |
| Nhận định giữ / loại | 41 / 4 | 48 / 1 |
| Hành vi / IOC / ATT&CK trong số câu giữ | 39 / 1 / 1 | 45 / 2 / 1 |
| Kết luận | `suspicious` | `suspicious` |
| Quét YARA sau báo cáo | `LabCorpus_03` khớp | `LabCorpus_01` khớp |

Slide giảng viên mô tả I là .NET 5.632 byte, J là PyInstaller khoảng 8 MB. Nhóm dùng Gomorrah và PythonStealer làm mẫu công khai thay thế theo định dạng. ASP.NET Compiler 49.200 byte là đối chứng lành. [Yêu cầu môn học](YEU_CAU_GIANG_VIEN.md) · [Hồ sơ đợt ba mẫu](DOI_CHIEU_LOI_GOI.md)

### PythonStealer 2024 qua từng bước

| Bước | Quan sát từ công cụ | Diễn giải khi trình bày |
|---|---|---|
| 1 | `identify` trả PE, `is_dotnet=false` và dấu hiệu PyInstaller | Đuôi `.bin` chỉ là tên tệp trong lab. Agent chọn nhánh theo dữ liệu thực. |
| 2 | `unpack_pyinstaller` trả danh sách điểm vào | Bước sau lấy mã mục đã xác minh trong gói. |
| 3 | `decompile_python` lỗi, cảnh báo `block stack is not empty!` | VM có pycdc. Bộ gọi từ chối dùng bản dịch dở dang. `backend=unavailable` trên dòng lỗi này chưa đủ để kết luận máy thiếu công cụ. |
| 4 | `disassemble_python` thành công, 5.593 dòng, 294 trang | pycdas cung cấp lệnh và hằng số để tiếp tục. |
| 5 | `decode_python_literals` thành công, 338 dòng, 11 trang | Agent có thêm văn bản để truy vấn theo vị trí. |
| 6, 9, 10 | `search_evidence` xác minh lần lượt ba liên kết | Đọc kết quả → xử lý, xử lý → ghi tệp, thông điệp → gọi API gửi. |
| 7, 8, 13, 15, 16 | Tìm lại quan hệ ghi tệp → tạo bản nén | Đã thấy cả hai thao tác. Còn thiếu bằng chứng cho thấy đúng dữ liệu đã ghi có mặt trong bản nén. |
| 11, 12, 14, 17 | Tìm quan hệ gọi gửi → đọc phản hồi | Trong phạm vi đã đọc, chưa xác minh được bước đọc phản hồi. |
| 18 | `finalize` | Chuyển sang lập và duyệt báo cáo. Bộ đếm công cụ dừng ở 17. |

**Chứng minh ai chọn bước 4.** Sự kiện 19 ghi `python_fallback_required`. Sự kiện 20 ghi quan sát lỗi. Tại bước 4, sự kiện 22 gửi ba lựa chọn `detect_it_easy`, `disassemble_python`, `strings`. Sự kiện 23 ghi lựa chọn của Qwen, 24 ghi lệnh gửi sang VM và 25 ghi kết quả. Bộ điều phối yêu cầu nhánh dự phòng phải được kiểm tra trước khi kết thúc. Qwen chọn thực hiện ngay ở bước này. Trong 17 lần gọi VM, 12 lần có nhiều loại hành động hợp lệ, 5 lần chỉ có một loại.

**Chỉ vào bản đồ.** Có 7/8 thao tác và 5/7 liên kết được hỗ trợ. Mở liên kết **Ghi ra tệp → Tạo bản nén** rồi mở **Nhận định → Vì sao báo cáo đưa ra verdict này?**. Phần thu thập dẫn C17, phần gửi dẫn C1, C2, C28. Quan hệ từ dữ liệu thu thập đến đầu vào gửi còn thiếu. C16 dẫn kỹ thuật T1555.003 ở dòng 131 của nguồn tương ứng. Một kỹ thuật có căn cứ vẫn chỉ giải thích một phần của chuỗi.

### Gomorrah .NET qua từng bước

- Bước 1 xác nhận PE .NET. Bước 2, `decompile_dotnet` tạo đầu ra ILSpy gồm 5.008 dòng chia thành 145 trang. Trang đầu hiện 36 dòng.
- Bước 3–17 có 15 lần tìm trên cùng nguồn C#. Các quan sát tìm kiếm giữ tên backend `ilspycmd` để truy nguồn. ILSpy chạy một lần ở bước 2.
- Bước 18 chuyển sang lập báo cáo. Hai thao tác có căn cứ trên bản đồ là gọi API gửi và đọc phản hồi. Mối liên hệ từ khâu thu thập tới đầu vào gửi vẫn cần xác minh. Muốn so với Python, mở C21 của chính lượt .NET này.

### Các tác vụ còn lại đã được dùng ở đâu?

| Mã lượt hoặc thí nghiệm | Dấu vết cần xem |
|---|---|
| `20261127T145127_bb612475` | Sáu công cụ thành công gồm nhận dạng, ILSpy, DIE, FLOSS, trích chuỗi và trích IOC. [Đợt dùng 7B](NATIVE_TOOLS_AND_EXPOSURE.md) |
| `20261220T114914_1c32dafe` | `successful_tools` gồm `identify`, `python_ast`, `strings`, `extract_ioc`. |
| `20261129T111455_79244c59` | `decompile_python` thành công trên tệp khác. Toàn lượt dừng vì bộ nhớ. [Nhật ký kiểm tra nhập tệp](NHAP_TEP_VM.md) |
| `20261220T142117_3c458052` | `read_evidence` ở bước 5 trong đợt đánh giá ba mẫu. |
| `yara_real_4054c42e1321` | Giai đoạn sinh và thử luật 8B dùng hai tác vụ YARA. [Biên nhận thực nghiệm](../deliverables/real-demo-evidence/yara-runs/yara_real_4054c42e1321/receipt.json) |

<a id="thuc-nghiem"></a>
## 4. Công cụ hỗ trợ, phần nhóm đã train và cách chấm

### Bộ xếp hạng giúp tìm đúng dòng nào?

**Thí nghiệm 10.000 tệp** dùng 5.000 tệp C# và 5.000 tệp Python từ 11 dự án mã nguồn mở. Giữ riêng 200 tệp xác thực và 1.000 tệp kiểm thử từ bốn dự án khác. Trên 1.000 truy vấn, bản VM xếp đúng 905 dòng đầu và ứng viên mới đúng 917. Trên web chọn **Gán nhãn → Train lại và kiểm tra 10.000 tệp**. Lệnh tương ứng là `python -m training.source_ranker`. [Dữ liệu, cách huấn luyện và lệnh kiểm tra](../training/experiments/source-ranker-10k/README.md)

Một từ khóa có thể nằm trong câu lệnh gọi hàm, khai báo hoặc tên biến. Bộ xếp hạng hồi quy logistic dùng 13 đặc trưng cấu trúc và một hệ số chặn để ưu tiên vị trí đáng đọc. Cả 12 lần tìm Python và 15 lần tìm .NET ở mục 3 đều lưu `retrieval_model_sha256` khớp [trọng số trong VM](../vm_tools/code_ranker.json). Cách đối chiếu này cho biết bản nào được dùng, còn hiệu quả phải đo bằng tập truy vấn có đáp án.

| Thí nghiệm | Dữ liệu và ý nghĩa |
|---|---|
| Mô hình trong VM | 117 vị trí ban đầu chia thành 70 huấn luyện, 42 xác thực, 5 kiểm thử. Nhãn cấu trúc ban đầu được sinh từ đầu ra công cụ. [Mã train](../training/train_ranker.py) · [Thực nghiệm](../training/RANKER_EXPERIMENT.md) |
| Mô hình ứng viên | 70 vị trí train cũ cộng 271 vị trí bổ sung thành 341 vị trí train. Sau 300 bước CPU, loss từ 0,693147 xuống 0,303485. [Biên nhận huấn luyện](../training/experiments/call-ranking/receipt.json) |
| Kiểm 29 truy vấn giữ riêng | Theo thứ tự xuất hiện đúng ngay dòng đầu 9/29. Bản VM và ứng viên cùng đạt 24/29. Chỉ số này đo vị trí của lời gọi. Chất lượng verdict phải chấm riêng. [Kết quả theo từng ngôn ngữ](HUAN_LUYEN_TRUY_VAN.md) |

Trên web mở **Gán nhãn → Xem cách train và kết quả trước/sau**. Qwen3 8B dùng trọng số có sẵn. Nhóm huấn luyện mô hình phụ trợ xếp hạng chứng cứ. [Màn hình thực nghiệm](../lab_web/ranker_study.py)

Kiểm tra riêng công cụ tìm chứng cứ bằng `python -m eval.ranker_vm_study`. Trong 38 lần tìm, 10 lần trả về tập dòng khác khi đổi bộ xếp hạng. Bản thử có đủ dòng cho thêm 5 mục Python, tăng 3 và mất 4 mục .NET. Xem trường `first_complete` để biết bước đầu tiên thu đủ dòng của từng mục. [Giải thích và lệnh kiểm tra trong VM](../training/experiments/source-ranker-10k/README.md#vm)

**Duyệt bằng chứng cho Qwen3 8B.** Trong tab **Gán nhãn**, mở mục đầu tiên để đọc câu, các dòng công cụ và dữ liệu cú pháp đã gửi cho Qwen. Phiếu chứa đáp án của người đọc và phiên bản được duyệt. Dùng `python -m training.review_inventory --published` để kiểm lại các quyết định giữ sai hoặc loại đúng trong nhóm 42 câu ngày 20/12. [Cách duyệt và xuất dữ liệu cục bộ](../training/DATASET_PROTOCOL.md#qwen3)

<a id="kiem-chi-tiet"></a>
### Vì sao trích đúng dòng vẫn có thể bịa?

Ví dụ C13 của Gomorrah nhắc tới thư mục làm việc hiện tại. Đoạn trích xác nhận có đường dẫn, nhưng thiếu căn cứ về thư mục gốc. Với Python, tên tệp cơ sở dữ liệu và tên bảng trong câu truy vấn có thể khác nhau. Bộ kiểm tra đọc nội dung nhận định cùng các dòng trích của chính câu đó trước khi tổng hợp verdict. Câu bị loại vẫn có trong bản nháp và nhật ký, kèm mã lý do. Mở **Nhận định → Nhận định bị loại** trên lượt mới. [Bộ kiểm tra](../stealer_agent/claim_qualifiers.py) · [Bước kiểm trích dẫn](../stealer_agent/grounding.py)

Trên web mở **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET → Thử bộ lọc mới trên các nhận định đã chấm**. Các nút mở câu gốc trên máy có nhật ký. Git chứa chữ ký nhận định, mã lý do và điểm đối chiếu.

| Chi tiết cần kiểm | Điều kiện khiến bộ lọc giữ lại để người đọc xem xét | Ví dụ ngày 20/12 |
|---|---|---|
| Tên bảng | Tên nêu trong câu khác bảng tìm được trong truy vấn hoặc lời gọi đọc bảng | Python C6, C7 |
| Thư mục làm việc | Câu gán đường dẫn cho thư mục hiện tại, đoạn trích thiếu thao tác xác định thư mục | Gomorrah C13 |
| Vai trò đối số | Câu diễn giải hằng số là thông báo, trong lời gọi còn có chuỗi định dạng khác | ASP.NET C5 |
| Nguồn văn bản | Câu nêu đích danh tài nguyên xuất ra console, đoạn trích chỉ chuyển nó cho hàm khác | ASP.NET C3 |

Các kiểm tra này dựa trên mẫu câu tiếng Anh và cú pháp hẹp. Câu viết khác hoặc lời gọi trải nhiều dòng có thể bị bỏ qua hoặc bị loại nhầm. Nhóm chọn các dạng lỗi sau khi xem phiếu chấm. Ba đợt dưới đây dùng lại các tệp phát triển và nhiều câu trùng nhau. Cần người đọc độc lập và tệp mới để đánh giá mức khái quát.

| Đợt | Đúng / sai / thiếu căn cứ trước | Sau lọc thêm | Số ý đúng bị mất | F1 trước → sau |
|---|---|---|---:|---|
| 14/12 | 72 / 3 / 3 | 72 / 0 / 2 | 0 | 65,55% → 66,67% |
| 20/12, ghi tệp | 82 / 4 / 1 | 82 / 1 / 0 | 0 | 71,54% → 72,73% |
| 20/12, đối số lời gọi | 88 / 3 / 2 | 88 / 0 / 0 | 0 | 72,13% → 73,33% |

Phép thử chỉ chấm lại các câu cũ. Ở đợt cuối, C36 vẫn hỗ trợ A09 khi loại C6. Recall giữ ở 44/76. Qwen đã dùng C6 và C7 trong lượt cũ nên phải chạy lại từ đầu để biết verdict mới. Số liệu nghiệm thu toàn trình vẫn lấy từ báo cáo gốc.

- Chạy `python -m eval.qualifier_audit` từ repo để kiểm chữ ký và tính lại điểm từ các quyết định đã lưu.
- Trên máy có nhật ký gốc, chạy `python -m eval.qualifier_audit --verify-private` để kiểm chuỗi nhật ký và áp lại bộ lọc lên trích dẫn thực. [Mã chấm](../eval/qualifier_audit.py) · [Biên nhận đã lọc dữ liệu](../deliverables/real-demo-evidence/claim-qualifiers.json)

### Vì sao YARA khớp mà verdict vẫn là suspicious?

Trong tab **YARA**, mở **Xem luật đã cố định** để đối chiếu văn bản luật. Bộ 8B có 5 luật từ `LabCorpus_01` đến `LabCorpus_05`. Trong 39 tệp sạch có 1 tệp dùng phát triển và 38 tệp giữ riêng. Cả 5 tệp độc đều thuộc tập phát triển. [Biên nhận chia tập và thử luật](../deliverables/real-demo-evidence/yara-runs/yara_real_4054c42e1321/receipt.json)

[Luồng sinh luật](../stealer_agent/yara_corpus.py) lấy ứng viên, hỏi Qwen chọn dấu hiệu và điều kiện, dựng luật, biên dịch và kiểm trong VM, nhận phản hồi rồi sửa trong giới hạn. Luật cũ báo nhầm 1/38 tệp sạch. Bộ luật v3 khớp 5/5 mẫu độc phát triển, báo nhầm 0/39 tệp sạch. Cần thêm mẫu độc giữ riêng trước khi kết luận về biến thể mới. [Các đợt kiểm](YARA_REAL_CORPUS.md) · [Luật 8B](../rules/yara-v3-qwen8b.yar)

[Luồng quét từng tệp](../stealer_agent/yara_case.py) chạy sau khi ghi verdict. Hai lượt mục 3 dùng cùng bộ luật có SHA-256 bắt đầu bằng `c6233bca3df6`. Mỗi lượt quét một tệp và gọi thêm 0 lần mô hình. Luật khớp mẫu byte đã biết. Verdict hành vi còn phụ thuộc chứng cứ nối dữ liệu nên có thể vẫn là `suspicious`.

### Đối chiếu chỉ tiêu môn học

Trên web chọn **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**. Đợt này có ba mã lượt riêng. Các số sau dùng để báo cáo tiến độ theo cùng phiên bản. [Biên nhận ba lượt](../deliverables/real-demo-evidence/web-field-20261220.json) · [Phiếu rà soát](../deliverables/real-demo-evidence/web-field-review.json)

| Mẫu | Mã lượt | Qwen / VM | Câu giữ / loại | Kết luận / nhãn |
|---|---|---:|---:|---|
| Gomorrah | `20261220T143647_99332a09` | 65 / 17 | 44 / 5 | Đáng ngờ / độc |
| PythonStealer | `20261220T142726_7fb6bbe1` | 59 / 17 | 40 / 3 | Đáng ngờ / độc |
| ASP.NET Compiler | `20261220T142117_3c458052` | 39 / 17 | 9 / 0 | Lành / lành |

- **Theo mục của đáp án hai stealer**, có 44 đúng, 1 sai, 1 thiếu căn cứ và 32 bỏ sót sau khi gộp ý trùng. Precision 44/46 = 95,65%, recall 44/76 = 57,89%, F1 = 72,13%. Để đạt recall 70% cần thêm ít nhất 10 mục đúng trên bộ này.
- **Theo câu của cả ba báo cáo**, 93/93 có trích dẫn khớp dòng, 88 câu đúng nghĩa, 3 sai và 2 thiếu căn cứ theo rà soát kỹ thuật. Một câu có thể chứa nhiều ý và nhiều câu có thể lặp cùng ý. Phiếu hiện chưa có người chấm độc lập.
- **Theo tệp**, 1/3 verdict trùng nhãn. Hai mẫu độc đều được xếp đáng ngờ. [Bảng tiêu chí và giới hạn](../BIEU_DO_THONG_SO_DU_AN.md#tien-do)

**Các công cụ ngoài vòng lặp.** Hỏi đáp có thể gọi tìm thêm chứng cứ và lưu lịch sử riêng. Thực nghiệm capa đọc đặc trưng có sẵn từ EMBER. Ghidra, dnSpyEx, Procmon và Sysmon có trong tài liệu môn học hoặc phương án tham khảo, còn danh sách 15 tác vụ trên là danh sách VM của sản phẩm. [Hỏi đáp và gán nhãn](WEB_DIEU_TRA.md) · [Thực nghiệm capa](DOC_CAPA_EMBER.md)

<a id="demo"></a>
## 5. Khi thầy yêu cầu kiểm chứng trực tiếp

1. Mở [Demo-Buoi-8.cmd](../Demo-Buoi-8.cmd), nhấn Enter và chờ web báo sẵn sàng. Chọn PythonStealer 2024 trong VM rồi bấm **Chạy điều tra**. Nếu đang xem lịch sử, đọc rõ mã lượt đã lưu.
2. Mở **Nhật ký** và đối chiếu bước 3–4 của lượt minh họa. Chỉ vào phản hồi Qwen, lệnh chuyển tới VM và quan sát. Với lượt khác, bám các số bước thực tế của lượt đó.
3. Mở **Bản đồ chứng cứ**. Chọn một nút đã xác minh rồi chọn đường nối còn thiếu. Mở **Nhận định** để chỉ dòng nguồn và lý do verdict.
4. Mở **YARA** để xem luật khớp. Nếu thầy hỏi về huấn luyện thì mở **Gán nhãn**. Nếu hỏi điểm toàn bộ thì mở **Đánh giá** và chọn đợt ba mẫu ở mục 4.
5. Khi các tác vụ đã xong, chọn **Tắt lab**. [Quy trình dừng](../scripts/Stop-Lab.ps1) · [Hướng dẫn cài đặt của nhóm](TEAM_SETUP.md)

### Kiểm lại số lần gọi bằng hồ sơ đã lưu

Chạy trong PowerShell ở thư mục gốc của máy có nhật ký. Thay mã lượt ở dòng `run` để kiểm tra lần khác. Đoạn này xác minh chuỗi băm và chỉ in số đếm cùng tên công cụ.

```powershell
@'
from collections import Counter
from pathlib import Path
from stealer_agent.contracts import ANALYSIS_TOOLS
from stealer_agent.journal import verified_entries

run = "20261221T003700_fa49d93a"
with (Path("runs") / run / "events.jsonl").open("rb") as stream:
    events = list(verified_entries(stream))

observations = [e for e in events if e["event"] == "observation"]
success = {e["action"] for e in observations
           if e["raw"]["status"] == "ok" and e["action"] in ANALYSIS_TOOLS}
print("Events:", len(events))
print("VM calls:", sum(e["event"] == "action_dispatched" for e in events))
print("Model replies:", sum(e["event"] == "model_response" for e in events))
print("Results:", Counter((e["action"], e["raw"]["status"]) for e in observations))
print("Successful analysis tools:", sorted(success))
'@ | .\.venv\Scripts\python.exe -
```

| Tình huống | Kiểm tra ở đâu |
|---|---|
| Web có lịch sử nhưng VM chưa sẵn sàng | Kiểm tra trạng thái lab, chế độ xem lịch sử và phần kiểm tra ban đầu của lượt mới. |
| Cổng 4180 đang được dùng | Xem phiên StealerLab đang mở và tác vụ hiện tại. Muốn khởi động lại từ đầu thì đợi tác vụ kết thúc rồi dùng **Tắt lab**. |
| Hành động báo `ok` mà thiếu bằng chứng | Đọc `hit_count`, `limitations` và trạng thái đường nối. Tìm kiếm có thể chạy thành công với 0 kết quả. |
| Tên backend lặp nhiều lần | Đếm `action_dispatched.action`. Khi đọc lại, `raw.backend` chỉ công cụ đã tạo bản ghi gốc. |
| Muốn tìm tệp báo cáo | Trong `runs/<mã_lượt>/`, mở `report.redacted.json` để đối chiếu `successful_tools` và `metrics`. `events.jsonl` giữ diễn biến. Kết quả quét nằm ở `yara/<mã_quét>/result.json`. |
| Nhật ký và màn hình khác số | Kiểm tra cùng mã lượt, SHA-256, thời điểm và phạm vi. Tổng phiên VM có thể bao gồm kiểm tra nhanh, hỏi đáp hoặc quét YARA. |
