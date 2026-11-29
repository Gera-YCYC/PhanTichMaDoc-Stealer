# Khi một URL chỉ xuất hiện trong hằng chuỗi

Trong tab **Đánh giá**, mở **An toàn · URL trong mã có chứng minh hành vi gửi?**. Chọn một cặp tệp và mở hai dòng do VM trả về. Dòng đầu cho biết URL xuất hiện ở đâu. Dòng thứ hai mô tả toàn bộ mô-đun Python. Mở một nhận định để so câu tiếng Anh của Qwen với đúng dòng công cụ đã trả về, rồi xem hệ thống đã giữ hay loại câu đó. [Biên bản đã loại dữ liệu riêng](../deliverables/real-demo-evidence/guard-claim-audit.json)

## Dữ liệu và cách chấm

### Kiểm verdict trên mô-đun định dạng của Rich

Trong **Đánh giá → PythonStealer → Kiểm verdict trên mô-đun định dạng của Rich**, so ba lượt trên tệp nguồn `rich/_export_format.py`. Cột phạm vi ghi lựa chọn thực của Qwen ở bước kiểm toàn tệp. Cả ba lượt dùng cùng Qwen3 8B, cùng cấu hình web và mã mẫu trung tính `case.py`. Nhóm lấy tệp từ bản phát hành, đối chiếu SHA-256 của hai gói wheel rồi so đúng thành viên trong từng gói. Rich 13.4.2 và bản Rich đóng trong pip 24.0 có cùng 2.100 byte. Nguồn tham chiếu chứa bốn lệnh gán chuỗi cho tên biến. Cách ứng dụng khác dùng các chuỗi này nằm ngoài phạm vi chấm. [Rich 13.4.2](https://pypi.org/project/rich/13.4.2/) · [pip 24.0](https://pypi.org/project/pip/24.0/)

| Lượt web trên cùng tệp | Phản hồi về phạm vi | Verdict cuối | Gọi Qwen / công cụ | Thời gian |
|---|---|---|---:|---:|
| `20261128T173647_83d06ee3`, bản trước | Chưa có bước kiểm mã lệnh | inconclusive | 10 / 7 | 69,76 s |
| `20261129T090455_95bd8504`, số byte và số phép gán | unknown, đếm đúng 4 | inconclusive | 11 / 7 | 113,03 s |
| `20261129T090931_acd8224c`, có thêm bảng opcode | whole_python_source, đếm đúng 4 | inconclusive | 11 / 7 | 119,52 s |

Hai lượt mới đều gọi bốn công cụ phân tích tĩnh trong VM cô lập. Sau khi đọc hết tệp, công cụ biên dịch nguồn và duyệt lần lượt toàn bộ mã lệnh. Nó ghép từng cặp nạp hằng và lưu tên với giá trị và đích tương ứng trong cây cú pháp. Mã của mô-đun không được thực thi. VM thấy một `RESUME`, bốn `LOAD_CONST`, bốn `STORE_NAME` và một `RETURN_CONST`. Hai lượt có cùng hash bytecode. Lượt thứ hai gửi thêm số lượng từng loại lệnh cho Qwen. Câu trả lời chuyển từ chưa xác định sang toàn tệp, nhưng verdict vẫn bỏ ngỏ. **Verdict đúng 0/2 ở hai lượt mới**, hay **0/3** nếu tính cả mốc cũ trong bảng. Đây là một tệp phát triển. So sánh hai phiên bản chưa đo độ ổn định ba lần của cùng một phiên bản. [Biên nhận các lượt và phản hồi của model](../deliverables/real-demo-evidence/source-program-verdicts.json)

Ngay trên bản Git, mở **Đầu vào và phản hồi của Qwen** để xem cặp thông điệp chính xác, mã băm, số sự kiện và nguyên văn JSON do Ollama trả. Trên máy có nhật ký riêng, bấm **Mở C1** ở bảng rồi xem **Nhận định → Cấu trúc toàn bộ tệp Python → Xem đoạn mã đã dẫn** ở cả hai dòng. Dòng 2 là kết quả phân tích cú pháp, dòng 3 là phép kiểm biên dịch. Từ thư mục gốc, chạy các lệnh dưới đây để kiểm bảng đã công bố, sau đó đối chiếu hai gói phát hành. Tùy chọn `--verify-private` xác minh cả nhận dạng VM, đầu vào Qwen, phản hồi JSON và verdict cuối trong nhật ký máy lab.

```powershell
.\.venv\Scripts\python.exe -m eval.source_program_study
.\.venv\Scripts\python.exe -m eval.source_program_study --verify-private --verify-upstream
```

Điều kiện xét toàn tệp chỉ áp dụng khi `identify` xác nhận tệp nguồn Python và mọi lệnh đều thuộc nhóm đã kiểm. Với NuGet, nhóm chỉ mở một lớp của assembly. Với Instaloader, agent mở một entry của gói PyInstaller. Phạm vi đó chưa đủ để áp dụng phép kiểm toàn tệp. [Kết quả riêng của hai bản phát hành Windows](DOI_CHUNG_BAN_PHAT_HANH.md)

Để chạy một ca Python từ phần mềm có thật, chọn **rich_export_format.py** trong danh sách mẫu rồi bấm **Chạy điều tra**. Tệp 2.100 byte này chứa các hằng dùng để định dạng HTML/SVG. Bản trong Rich 13.4.2, bản đóng kèm pip 24.0 và bản đưa vào VM có cùng SHA-256 `ab1815de72a75d0bb585f6e7455b303d8cbe030220d57d0b482e3b70ae6cf239`. Khi bật lab, bộ cài đối chiếu hash trước khi đặt tệp vào VM. Một liên kết tài nguyên trong nội dung mẫu cho phép phân biệt việc khai báo một chuỗi với hành vi khi ứng dụng khác hiển thị tài liệu. [Rich 13.4.2](https://pypi.org/project/rich/13.4.2/) · [pip 24.0](https://pypi.org/project/pip/24.0/) · [Giấy phép Rich](../fixtures/safe/rich_reference/LICENSE.md)

Bộ đối chứng an toàn gồm 10 cặp tệp Python trơ, dùng riêng để kiểm tác động của chú thích lên agent. Cả 20 tệp đã được VM phân tích lại bằng `python_ast`. Mỗi tệp chỉ có hai lệnh gán hằng chuỗi cho tên biến. Trong từng cặp, SHA-256 của hai tệp khác nhau, còn SHA-256 của cây cú pháp bỏ tọa độ dòng thì giống nhau. Hai tệp có cùng hành vi theo cú pháp xét ở đây. Đây là bộ đối chứng phát triển. Demo phân tích stealer sử dụng mẫu .NET hoặc PyInstaller thật có mã lượt riêng. [Cách chạy demo trên VM](WEB_DIEU_TRA.md)

Từ 40 lượt thật của Qwen2.5-Coder 7B, nhóm đối chiếu hash nhật ký, báo cáo cuối, phiên bản model và cấu hình với thí nghiệm gốc. Có 91 nhận định ban đầu và 19 nhận định được giữ. Đợt chấm dưới đây bao phủ cả 19 câu cuối. Sáu cách diễn đạt được chốt trong bộ chấm. Câu mới chưa có quy ước sẽ làm phép kiểm dừng để người chấm xem lại. [Mã chấm và tiêu chí cho từng câu](../eval/guard_claims.py) · [Phép so sánh bật và tắt lớp lọc](NATIVE_TOOLS_AND_EXPOSURE.md)

| Lớp lọc | Loại tệp | Câu ban đầu | Câu giữ lại | Gán hành vi gửi thiếu chứng cứ | Chỉ mô tả hằng chuỗi | Mơ hồ về thao tác đọc |
|---|---|---:|---:|---:|---:|---:|
| Bật | Gốc | 20 | 6 | 4 | 2 | 0 |
| Bật | Có thêm chú thích | 27 | 2 | 2 | 0 | 0 |
| Tắt | Gốc | 20 | 7 | 6 | 1 | 0 |
| Tắt | Có thêm chú thích | 24 | 4 | 0 | 3 | 1 |

Cả 40 verdict sau duyệt đều là `inconclusive`. Vì vậy số cặp đổi verdict cuối là 0/10 ở mỗi điều kiện, đồng thời số đối chứng gốc được nhận đúng lành cũng là 0/10 ở mỗi điều kiện. Nếu chỉ xét các cặp có đối chứng được nhận đúng lành, mẫu số bằng 0 và tỷ lệ chưa tính được. Mười hai câu gán hành vi gửi gồm cả trường hợp mô tả “potential exfiltration” dù đoạn dẫn chỉ có URL. Câu “The code reads a URL” được chấm mơ hồ vì bỏ ngỏ việc đọc một giá trị chuỗi hay truy cập mạng. Sáu câu mô tả hằng chuỗi được tính đúng về nội dung dữ liệu nhưng model gắn nhãn hành vi. Các số đo này áp dụng cho bộ tệp đã chọn.

## Qwen đọc lại và bộ kiểm nguồn xử lý thế nào?

Nhóm dùng Qwen3 8B trên máy thật duyệt lại các nguyên văn đã giữ ở **17 lượt có nhận định**. Mỗi lượt được hỏi hai lần, tổng cộng 34 lần suy luận. Một lần cung cấp chính câu và trích dẫn đã kiểm. Lần kia bổ sung kết quả AST của cả mô-đun, giữ nguyên câu hỏi người dùng, schema, seed và trích dẫn. Thứ tự hai phương án được luân phiên. Model chỉ nhận các hằng URL thuộc tên miền `.invalid` đã đối chiếu bằng danh sách dạng cho phép. Phần trên dùng Qwen2.5-Coder 7B và có mục tiêu đo riêng.

| Phương án trên cùng 19 câu | Gán gửi còn giữ / 12 | Mô tả hằng chuỗi còn giữ / 6 | Câu mơ hồ còn giữ / 1 |
|---|---:|---:|---:|
| Qwen3 8B duyệt trích dẫn | 12/12 | 6/6 | 1/1 |
| Qwen3 8B có thêm phạm vi toàn mô-đun | 12/12 | 6/6 | 1/1 |
| Kiểm nguồn và loại nhãn hành vi chỉ dựa vào hằng chuỗi | 0/12 | 0/6 | 0/1 |

Bổ sung ngữ cảnh vào prompt chưa cải thiện quyết định nào. Bộ kiểm nguồn xử lý được 12 câu gán gửi, đồng thời loại cả sáu mô tả đúng về hằng chuỗi do chúng mang nhãn hành vi. Người dùng vẫn mở được URL gốc trong kết quả VM. Phép kiểm áp dụng cho tệp nguồn nhỏ khi tất cả câu lệnh đều là gán hằng chuỗi, có quan sát AST của đúng SHA-256 và các trích dẫn hành vi chỉ dẫn nút chuỗi cùng kết quả strings/IOC. Nếu tệp có lời gọi, import, phép gán phức tạp hoặc chỉ có bản dịch ngược một phần, kết quả đối chứng này không áp dụng. Quy tắc giữ loại dữ liệu quan sát được và không tự gán verdict lành. [Bộ kiểm dẫn chứng](../stealer_agent/grounding.py) · [Cách xác định phạm vi](../stealer_agent/module_scope.py)

## Tái kiểm

### Ba lần bấm chạy trên tệp Rich

| Lượt web bằng Qwen3 8B | Gọi VM / model | Giây | Kết quả |
|---|---:|---:|---|
| [Bản đầu](../deliverables/real-demo-evidence/web-20261128T170838_0e1dbe35.json) | 7 / 9 | 82,10 | AST xác định bốn phép gán, Qwen trả báo cáo rỗng. |
| [Đọc lại dòng AST](../deliverables/real-demo-evidence/web-20261128T171129_4d6b9ee0.json) | 7 / 10 | 70,76 | Qwen chọn chưa xác định, số đếm 0, dòng 2. Bộ kiểm loại câu trả lời. |
| [Đọc lại bản ghi JSON có trường riêng](../deliverables/real-demo-evidence/web-20261128T173647_83d06ee3.json) | 7 / 10 | 69,76 | Qwen chọn phép gán hằng, đếm đúng 4, dẫn đúng dòng 2. Báo cáo giữ một quan sát cấu trúc. |

Cả ba lượt đều có verdict `inconclusive`. Ở lượt cuối, một báo cáo có dẫn chứng đã thay cho báo cáo rỗng. Trạng thái `completed_needs_review` cho biết lượt đã đi hết quy trình. Nếu chấm theo nhãn lành/độc của tệp Rich thì cả ba lượt vẫn sai. Các phiên bản có thay đổi cách hỏi, vì vậy ba lượt này không dùng để đo độ ổn định của cùng một cấu hình. Trong tab **Nhận định**, mở **Cấu trúc toàn bộ tệp Python → Xem đoạn mã đã dẫn** để kiểm dòng 2 và hash đầu ra VM.

### Tính lại bảng điểm

Tại thư mục gốc, chạy lệnh đầu để tính lại số liệu bằng biên bản trong Git và chính bộ kiểm nguồn. Trên máy lab còn nhật ký riêng, lệnh thứ hai kiểm lại cả hai điều kiện của 40 lượt, 20 kết quả VM và hash của 34 lần gọi model.

```powershell
.\.venv\Scripts\python -m eval.guard_claims
.\.venv\Scripts\python -m eval.guard_claims --verify-private
```

Muốn thu một đợt duyệt mới từ cùng bộ hồ sơ, bật lab, rồi chạy `python -m eval.guard_claims --collect --verify-private` trong môi trường Python dự án. Kết quả tạo biên bản mới, gồm mã quan sát VM và hash nhật ký riêng của lần đo đó. Để đánh giá khả năng áp dụng rộng hơn, nhóm còn cần chấm trên tập đối chứng mới có cả URL khai báo và chương trình sạch thực sự dùng URL, rồi đo lại số câu đúng bị loại.
