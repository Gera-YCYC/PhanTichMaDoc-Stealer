# Đối số tại lời gọi .NET trong vòng ReAct ngày 20/12/2026

**Qwen đã tìm thấy và chọn hai câu đúng về lời gọi. Bộ kiểm tra trích dẫn đã loại cả hai.** Lượt chạy qua web dùng mã `9bcaf1e`. Khi kiểm lại bằng bản sửa trên cùng nhật ký, cả hai câu được giữ để người xem kiểm tra đối số. Điểm dưới đây tính theo báo cáo mà người dùng thực sự nhận ở lượt web. [Biên nhận ba lượt](../deliverables/real-demo-evidence/web-field-20261220.json) · [Phiếu kỹ thuật 101 câu](../deliverables/real-demo-evidence/web-field-review.json)

<a id="demo-21"></a>
## Ba lượt demo ngày 21/12 theo giờ Việt Nam

Từ thư mục dự án, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`. Vào **Đánh giá → Demo · Python 2024 và Gomorrah .NET**. Chọn mã lượt ở **Xem bằng chứng của lượt**. Trên máy lab, nhấn mã câu để đi đến trích dẫn, kể cả câu đã loại. Máy chỉ có Git hiển thị kết quả, khoảng dòng và căn cứ chấm từ biên nhận đã lọc. [Mở bảng trực tiếp](http://127.0.0.1:4180/#demo-review) · [Biên nhận](../deliverables/real-demo-evidence/demo-review.json)

| Lượt theo mã UTC | Giữ / nháp | Đúng / sai / thiếu căn cứ theo câu giữ | Khớp ý | Precision | Recall | F1 | Công cụ / Qwen | Giây |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Python `20261220T194939_0453aef6` | 42/45 | 39 / 2 / 1 | 23/36 | 88,46% | 63,89% | 74,19% | 17 / 59 | 465,43 |
| Python `20261221T003700_fa49d93a` | 41/45 | 39 / 2 / 0 | 23/36 | 92,00% | 63,89% | 75,41% | 17 / 62 | 517,92 |
| Gomorrah `20261220T182556_70f6ec2f` | 48/49 | 47 / 0 / 1 | 24/40 | 96,00% | 60,00% | 73,85% | 17 / 65 | 505,77 |

Cả ba báo cáo dùng cùng phiên bản mã, model và VM, cấu hình chỉ khác mã băm đầu vào. Mỗi câu có thể nói nhiều ý, nhiều câu có thể cùng nói một ý. Bảng đếm câu riêng, tính Precision, Recall và F1 trên các ý phân biệt. Hai lượt Python khớp cùng 23 ý. Ghép một trong hai lượt với Gomorrah được 47/76 ý, cần thêm 7 để đạt 54/76. Cả ba báo cáo đều là `suspicious`, lệch nhãn tham chiếu `malicious`. Tệp sạch thuộc đợt ba tệp ở mục dưới. Tổng cộng 139 câu nháp, 131 câu giữ lại, 0 người chấm độc lập tại thời điểm lập biên nhận.

- **Python.** C34 và C44 hỗ trợ A20 (đính kèm), C35 và C45 hỗ trợ A21 (chuyển thư thành chuỗi). A01 từng được ghi nhận trong đợt ba tệp bị bỏ sót. Tổng tăng một ý. Trong 13 mục còn thiếu, 9 mục thiếu dòng từ công cụ, 2 mục có dòng rải qua nhiều yêu cầu, 2 mục đã có đủ dòng trong một yêu cầu. Đường nối ghi tệp → nén vẫn thiếu căn cứ về sự hiện diện của tệp lúc nén. C13 diễn giải quá mức ở lượt đầu và bị loại ở lượt sau.
- **Gomorrah.** C44 và C45 trùng nội dung, vị trí và trích dẫn với hai câu bị loại trước đây. Lượt mới giữ cả hai ở vai trò chứng cứ về đối số. Hai câu này hỗ trợ xác định dữ liệu đi vào lời gọi. Vẫn thiếu chứng cứ về kết quả thực thi. Còn 16 mục, gồm 8 mục thiếu dòng và 8 mục đã có đủ dòng khi hỏi. C13 suy diễn thư mục làm việc.
- **Kiểm tra tên tệp nguồn.** C6 của cả hai lượt Python nhầm tên biến với tên tệp nguồn. Khi chỉ áp kiểm tra này lên các câu đã giữ, cả hai lượt bớt một câu sai, giữ đủ 23 ý. F1 tính lại là 75,41% và 76,67%. [Mã kiểm tra](../stealer_agent/copy_source.py)

<a id="doi-chieu-duong-dan"></a>
### C10 có đủ bằng chứng để gọi đối tượng là tệp?

Mở **Đánh giá → Demo · Python 2024 và Gomorrah .NET → Xem bằng chứng của lượt**. Chọn một lượt Python. Tại **Kiểm lại các câu đã giữ**, bấm C10 để kiểm dòng 326. Quay lại bảng và bấm **C27 · Dòng 279** để xem vai trò thứ hai của biểu thức đường dẫn.

Dòng 326 cho thấy một lời gọi thử xóa. C10 còn khẳng định đối tượng là tệp. Ở dòng 279, bộ phân tích Python xác định cùng biểu thức ở vị trí thư mục đầu vào của lệnh nén. Hai vị trí thuộc cùng đầu ra công cụ. Dữ liệu tĩnh chưa xác nhận loại đối tượng tại thời điểm xóa hay kết quả xóa. Bộ kiểm tra giữ C10 trong danh sách cần rà và loại khỏi các câu dùng để lập kết luận.

Hệ thống kiểm tra tên được khẳng định trong câu, trích dẫn, biểu thức đường dẫn đầy đủ, vị trí tham số thư mục và mã băm của nguồn. Khi chỉ trùng tên cuối, khác biến gốc hoặc thiếu dòng kiểm chứng, phép kiểm này bỏ qua. Bộ lọc hiện nhận các câu tiếng Anh mô tả trực tiếp thao tác xóa tệp có tên cụ thể và các biểu thức Python đơn giản. [Mã xử lý](../stealer_agent/path_roles.py) · [Kiểm thử đối chứng](../tests/test_path_roles.py)

### Kết quả trên báo cáo đã lưu

Lấy hai lượt Python, ghép riêng từng lượt với đúng một lượt Gomorrah .NET. Cộng số ý của hai tệp trước khi tính điểm. Mở **So sánh điểm gốc và điểm chấm lại trên hai tệp** để kiểm từng mẫu số.

| Cặp và cách tính | Đúng | Sai | Bịa | Bỏ sót | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Python 1 + .NET, gốc | 47 | 2 | 2 | 29 | 92,16% | 61,84% | 74,02% |
| Python 1 + .NET, chấm lại | 47 | 0 | 1 | 29 | 97,92% | 61,84% | 75,81% |
| Python 2 + .NET, gốc | 47 | 2 | 1 | 29 | 94,00% | 61,84% | 74,60% |
| Python 2 + .NET, chấm lại | 47 | 0 | 0 | 29 | 100,00% | 61,84% | 76,42% |

Trên 131 câu giữ trong ba báo cáo, bộ kiểm hiện tại loại hai lần C6, hai lần C10 của Python và C13 của .NET. C13 suy diễn về thư mục làm việc hiện tại. Bảng chấm kỹ thuật xếp bốn câu đầu vào nhóm sai và câu cuối vào nhóm thiếu căn cứ. Cả 125 câu đã chấm đúng đều còn. Lượt Python đầu còn một câu thiếu căn cứ. F1 tăng nhờ giảm lỗi, Recall còn thiếu 7 ý để đạt 70%.

Hai lượt Python ban đầu đều dùng C6 và C10 làm căn cứ cho verdict. Kết luận của phiên bản mới cần một lượt điều tra mới. Phép thử dùng lại dữ liệu tìm lỗi, cùng một mẫu Python và cùng một lượt .NET. Các điểm này chỉ phản ánh kết quả chấm kỹ thuật hồi cứu. Đợt nghiệm thu cần dữ liệu giữ riêng, chấm độc lập và nhật ký mới.

Trên máy chỉ có Git, chạy `python -m eval.demo_review` để tính lại từ biên nhận. Trên máy có nhật ký, chạy `python -m eval.demo_grounding` để đối chiếu với trích dẫn thật. Biên nhận lưu mã câu, số dòng, mã băm và lý do. [Biên nhận phép thử](../deliverables/real-demo-evidence/demo-grounding.json) · [Mã chấm lại](../eval/demo_grounding.py)

<a id="tu-duyet"></a>
### Xem lại những câu bị loại và thay đổi kết luận

Trên máy có nhật ký, mở **Lịch sử**, tìm mã lượt rồi chọn **Chấm báo cáo → Câu nào bị loại khi tự duyệt? → Đối chiếu hai báo cáo**. Bấm mã câu để đến bản nháp và mở trích dẫn. Phần này đọc lại hai báo cáo và kiểm tra chúng với nhật ký gốc. Có thể dùng khi mở web bằng `-HistoryOnly`.

| Lượt | Câu đúng bị loại | Câu thiếu căn cứ bị loại | Kết luận trước → sau |
|---|---|---|---|
| Python `20261220T194939_0453aef6` | C2 | C11, C38 | suspicious → suspicious |
| Python `20261221T003700_fa49d93a` | C7 | C11, C13, C38 | suspicious → suspicious |
| .NET `20261220T182556_70f6ec2f` | 0 | C4 | malicious → suspicious |

**Vì sao mất hai câu đúng mà số ý khớp vẫn bằng trước?** Bảng chấm kỹ thuật ghi nhận C2 của lượt Python đầu có bốn ý A20, A24, A25 và A26. Các câu giữ lại vẫn bao phủ cả bốn ý. C7 của lượt Python thứ hai đúng nhưng nằm ngoài danh mục 36 ý. Nhóm cần người chấm độc lập kiểm tra lại từng trường hợp. [Biên nhận đối chiếu](../deliverables/real-demo-evidence/demo-review.json)

**Cách trình bày lượt .NET.** Mở lượt cuối trong bảng, chỉ vào kết luận trước và sau. Báo cáo nháp đề xuất `malicious`. Bước kiểm tra căn cứ cho kết luận ghi thiếu `data_link_claim_ids` và hạ mức còn `suspicious`. Hệ thống cần bằng chứng nối dữ liệu đã thu thập với dữ liệu đưa đi. C4 bị loại ở bước rà nội dung từng câu. Nhật ký ghi hai quyết định riêng. [Điều kiện kiểm chứng](../stealer_agent/verdict_support.py)

**Khi chấm theo nhóm.** Lưu cả phiếu **Câu thô trước duyệt** và **Báo cáo cuối** với cùng một tệp đáp án rồi bấm đối chiếu lại. Bảng hiện điểm từng phiếu và các mục đáp án mất sau duyệt. Một mục còn được câu khác hỗ trợ vẫn được tính là đã phủ. Nếu hai phiếu chấm khác nhau trên câu giữ lại, hệ thống chỉ ra câu cần rà trước khi so điểm. Mục bị loại trên web lấy từ dữ liệu thật của lượt đang mở. Nhãn trong bảng ví dụ lấy từ đợt chấm kỹ thuật riêng.

Trên máy lab có thể kiểm lại từng lượt bằng lệnh `python -m eval.review_effect 20261220T182556_70f6ec2f`. Lúc kiểm kê có 112 lượt hoàn tất, 2.424 câu nháp và 2.184 câu giữ lại. Có 82 lượt loại ít nhất một câu. Các lượt này dùng nhiều phiên bản và mẫu khác nhau. Chưa có cặp phiếu trước và sau đủ điều kiện so điểm trong kho chấm trên web. [Mã đối chiếu](../eval/review_effect.py)

### Độ ổn định trên chín lần thử Python

Bắt đầu từ `20261220T173258_8e6805e6`, trượt từng lượt đến `20261221T032403_1f81d848`. Có bảy bộ ba, mỗi cặp bộ ba liền nhau dùng chung hai lượt. Hai bộ đầu gặp lượt dừng sớm. Bốn bộ tiếp theo có tỷ lệ giao/hợp lần lượt 33/56 (58,93%), 39/52 (75%), 33/58 (56,90%) và 31/57 (54,39%). Bộ cuối gặp lượt thiếu sự kiện kết thúc và đổi mã nguồn. Cả bốn bộ chấm được đều dưới 80%. Hành vi so theo nội dung câu, IOC theo giá trị và ATT&CK theo mã kỹ thuật. Cùng ý nhưng diễn đạt khác có thể làm giảm điểm ổn định. [Cách tính](../eval/stability.py)

### Kiểm lại kết quả demo

Trên bản Git, chạy `python -m eval.demo_review` để chấm lại biên nhận. Trên máy lab, thêm `--verify-private` để kiểm chuỗi băm, tệp đầu vào, báo cáo cuối, phiếu cũ, trích dẫn, quyết định giữ và loại, thứ tự lượt cùng kết quả bộ lọc. Sáu phiếu để nhóm tự chấm nằm trong `private/manual-review` với hậu tố `-raw.json` hoặc `-final.json`. Lệnh tạo phiếu khi chưa có là `python -m eval.run_worksheet export <mã_lượt> --stage final`, dùng `raw` cho bản nháp.

## Mở đúng minh chứng của đợt ba tệp ngày 20/12

1. Từ thư mục gốc, chạy `.\scripts\Start-Web.ps1 -HistoryOnly` rồi mở [StealerLab](http://127.0.0.1:4180). Mở **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**.
2. Trong phần **Gomorrah · Hai câu bị loại ở bước kiểm tra trích dẫn**, nhấn **C44** hoặc **C45** trên máy có nhật ký. Kiểm tra mã lượt `20261220T143647_99332a09`. Trên máy chỉ có bản Git, đối chiếu mã câu và số dòng trong bảng.
3. Đối chiếu bốn dòng nguồn của C44 (1055, 1056, 1069, 1070) và C45 (1103, 1104, 1117, 1118). Hai dòng đầu xác định trình đọc và bảng, hai dòng sau xác định phép gán và biến được dùng tại lời gọi kế tiếp.
4. Chọn lại báo cáo **Gomorrah**, mở **Bỏ sót 18 mục sau tự duyệt**. Hai mục còn mất là `opera-decrypt-call` và `chrome-decrypt-call` ở nhóm mất sau tự duyệt. Trên **PythonStealer**, mục A20 bị mất ở cùng giai đoạn nhưng do Qwen từ chối nhận định ghép ở C1. [Phép kiểm 27 truy vấn cố định](DO_PHU_THAO_TAC.md)

## Thực nghiệm ba tệp

Cả ba báo cáo dùng Qwen3 8B, cùng cấu hình điều tra và cùng danh mục công cụ. Agent tự chọn truy vấn. Máy thật chạy web và model, VM cô lập xử lý tĩnh. Đã đối chiếu 93 tệp mã nguồn giữa host và VM. Có hai lỗi nạp CUDA trước khi bắt đầu đo qua web. Lần nạp thành công đặt `CUDA_MODULE_LOADING=EAGER` riêng cho tiến trình Ollama của dự án, tắt bộ nhớ đệm prompt và nạp model với ngữ cảnh 4096 trước khi mở VM. Đây là quan sát trên một máy. Thời gian trong bảng bắt đầu từ lúc agent chạy. [Cài đặt và chạy thật](TEAM_SETUP.md)

| Mẫu và mã lượt | Kết luận / nhãn | Câu giữ / thô | Qwen / công cụ | Giây | YARA trên chính tệp |
|---|---|---:|---:|---:|---|
| ASP.NET Compiler · `20261220T142117_3c458052` | benign / benign | 9/9 | 39/17 | 360,99 | Không khớp |
| PythonStealer · `20261220T142726_7fb6bbe1` | suspicious / malicious | 40/43 | 59/17 | 558,94 | Khớp |
| Gomorrah · `20261220T143647_99332a09` | suspicious / malicious | 44/49 | 65/17 | 599,22 | Khớp |

Trong 51 lần gọi công cụ, bước 3 của Python báo lỗi `decompile_python`. Agent tiếp tục với kết quả từ các công cụ còn lại. Tổng cộng có 163 phản hồi, 283.484 token đầu vào, 10.735 token đầu ra và 0 USD phí API. Chưa có đánh giá YARA trên tập giữ riêng cho các luật này. Hai mẫu stealer thiếu `data_link_claim_ids`, tức thiếu trích dẫn chứng minh đường đi từ dữ liệu thu thập đến đầu vào gửi. Vì thế cả hai vẫn bị tính sai khi so với nhãn nhị phân.

| Giai đoạn | Câu đúng / sai / thiếu căn cứ | Ý đúng / sai / thiếu căn cứ / bỏ sót | Precision | Recall | F1 |
|---|---|---|---:|---:|---:|
| Đợt ghi tệp sau duyệt | 82 / 4 / 1 | 44 / 2 / 1 / 32 | 93,62% | 57,89% | 71,54% |
| Đợt lời gọi trước duyệt | 93 / 3 / 5 | 47 / 1 / 4 / 29 | 90,38% | 61,84% | 73,44% |
| Đợt lời gọi sau duyệt | 88 / 3 / 2 | 44 / 1 / 1 / 32 | 95,65% | 57,89% | 72,13% |

Hai đợt khớp cùng 22/36 mục Python và 22/40 mục .NET. F1 tăng 0,59 điểm phần trăm do giảm một lỗi riêng biệt. Mỗi câu chỉ có một nhãn nhưng có thể chứa nhiều ý. Hai câu Python C6 và C7 cùng nhầm tên bảng, tính một lỗi theo ý. ASP.NET có chấm câu và verdict. Mẫu này chưa có danh mục đáp án để tính recall. Trong 101 câu có 76 câu khớp hoàn toàn với đợt ghi tệp, 6 khớp bản 14/12 và 19 được đối chiếu kỹ thuật mới. Sáu phiếu trống trước và sau duyệt nằm tại `private/manual-review` cho người chấm độc lập. [Cách chấm](../eval/README.md) · [Đợt ghi tệp](DOI_CHIEU_GHI_TEP.md)

## Vì sao C44 và C45 bị loại

Nhật ký `operation_review_decision` xác nhận Qwen chọn cả hai. Bộ lọc nhận từ `Decrypt` trong tên hàm là lời khẳng định về cơ chế bên trong và trả `behavior_claims_crypto_without_api_in_quote`. Đây là lỗi kiểm tra văn bản sau khi mô hình đã duyệt. Hai câu rộng hơn C2 và C4 vẫn bị loại do suy diễn thêm về kết quả.

Bản sửa so toàn bộ câu và các dòng trích dẫn với mẫu phát biểu tạo từ thao tác `field_call_argument` của VM. Chỉ khi khớp đầy đủ, bộ kiểm tra mới bỏ qua tên hàm ở vị trí định danh khi xét từ khóa. Câu thêm kết quả, đổi tên trường, mất trích dẫn hoặc thiếu bằng chứng cú pháp đều phải qua kiểm tra thông thường. Các mã được giữ dưới `argument_context_claim_ids` bị loại khỏi danh sách căn cứ tổng hợp verdict. [Kiểm tra trích dẫn](../stealer_agent/grounding.py) · [Chọn căn cứ cho kết luận](../stealer_agent/evidence_cards.py) · [Kiểm thử hồi quy](../tests/test_table_access.py)

## Kiểm lại trên các phản hồi đã lưu

Trong 163 phản hồi, có 54 lượt ReAct chọn hành động và 109 phản hồi dùng cho các bước báo cáo, xét vai trò và kiểm tra thành phần Windows. Trong 109 phản hồi đó có 108 phản hồi tạo và kiểm báo cáo cùng một phản hồi kiểm tra thành phần của ASP.NET. Bộ tái kiểm dựng lại bằng chứng từ nhật ký và gọi mã lập báo cáo hiện hành. Ở từng bước, chương trình so thứ tự, giai đoạn, câu hỏi, cấu trúc đầu ra và dữ liệu trích dẫn trước khi dùng lại câu trả lời của Qwen. Sai bất cứ phần nào thì dừng. [Mã kiểm lại](../eval/web_report_replay.py)

| Mẫu | Số phản hồi khớp | Câu giữ trong báo cáo gốc | Câu giữ khi kiểm lại | Kết luận khi kiểm lại |
|---|---:|---:|---:|---|
| ASP.NET Compiler | 21 | 9 | 9 | benign |
| PythonStealer | 41 | 40 | 40 | suspicious |
| Gomorrah | 47 | 44 | 46 | suspicious |

Mở **Kiểm lại báo cáo với 109 phản hồi Qwen đã lưu** trên web để xem bảng này. Các kiểm tra xác nhận danh sách căn cứ verdict, vai trò và kết luận khớp lần chạy gốc. Phép đo chỉ kiểm tra tác động của thay đổi mã khi cố định phản hồi. Muốn đo độ ổn định, cần ba lần điều tra độc lập với model đang chạy.

## Tái kiểm số liệu

Từ thư mục gốc, sau khi kích hoạt môi trường Python, chạy hai lệnh dưới đây. Trên máy lab, thêm `--verify-private` vào từng lệnh để so với nhật ký, trích dẫn gốc và quyết định đã lưu. Lệnh thứ hai kèm `--verify-private` kiểm lại các bước báo cáo. Trong `report_replay`, trường `argument_context` của Gomorrah phải gồm C44 và C45. Phép kiểm này chạy ngoại tuyến, điểm và verdict vẫn thuộc ba lượt ban đầu.

```powershell
python -m eval.web_integration --plan eval/corpora/web-field-20261220.json --receipt deliverables/real-demo-evidence/web-field-20261220.json
python -m eval.web_v5_review --field
```

Để đo bản sửa từ đầu, chạy web với VM và model theo [hướng dẫn của nhóm](TEAM_SETUP.md), sau đó dùng `.\scripts\Measure-Web.ps1 -Rounds 1` ở cửa sổ PowerShell thứ hai. Giữ mã lượt đầu tiên, đối chiếu từng câu theo nội dung và dòng trích dẫn vì mã C có thể đổi. Mỗi lần thay mã nguồn cần đo lại chuỗi ổn định trên cùng phiên bản. [Việc còn lại](CONG_VIEC_CON_LAI.md)

## Kiểm lại hai thao tác xử lý thư trên PythonStealer

**Điểm khác biệt nằm ở lần đính kèm thứ hai.** Trong lượt `20261220T142726_7fb6bbe1`, C20 trích dòng 94 và được chấm cho A35. A20 cần dòng 102, nơi chương trình dùng chính phần MIME đã nhận dữ liệu từ tệp. C1 có cả ý đọc tệp và đính kèm nhưng bị loại khi duyệt chung. C43 còn giữ ý đọc tệp. A21 cần thấy lệnh chuyển thư thành chuỗi trên đúng đối tượng. [Phiếu trước và sau duyệt](../deliverables/real-demo-evidence/web-field-review.json)

Ở bước 7 của lượt gốc, VM chọn ba thao tác, rồi bộ kiểm tra đường đi của tệp nén mới trả thêm vị trí đính kèm và chuyển thư thành chuỗi. Bản sửa xét tiếp hai vị trí đúng với các vai trò trong đường đi đã kiểm chứng. Tất cả dòng dùng để xác định thư viện, đối tượng và lời gọi phải có sẵn. Mỗi tìm kiếm tối đa 8 thao tác, dùng chung ngân sách 4.000 ký tự tính cả chi phí từng dòng. [Bộ chọn trong VM](../vm_tools/operation_selection.py) · [Kiểm tra giới hạn](../tests/test_operation_selection.py)

| Mục kiểm tra | Dòng đối chiếu | Kết quả duyệt riêng |
|---|---|---|
| A20 · Đính kèm phần MIME | 16, 90, 102 | Qwen giữ lời gọi. Phần nối với nội dung tệp còn trích 82 và 90–103. |
| A21 · Chuyển thư thành chuỗi | 16, 90, 103 | Qwen giữ lời gọi trên cùng đối tượng thư. |
| Chuỗi thư → đối số gửi | 103–109 cùng bằng chứng đính kèm | Đủ căn cứ tĩnh cho đối số. Việc gửi thành công còn bỏ ngỏ. |
| Ghi tệp → nén | 123–124, 308–315, 276–286 | Đường dẫn nằm dưới thư mục nén. Chưa xác nhận tệp còn hiện diện lúc nén. |

### Phạm vi phép đo

Nhóm giữ thứ tự và tham số của 12 truy vấn Python và 15 truy vấn .NET ở đợt lời gọi. Mỗi truy vấn phải trả lại đúng các dòng, nhóm tìm kiếm và liên kết cú pháp cũ. Đã so khớp 93 tệp giữa máy thật với VM cô lập. Trong 34 lần gọi công cụ, bước 3 trên Python báo lỗi dịch ngược như lượt gốc. Agent vẫn có chứng cứ do công cụ khác cung cấp. Sau khi thu dữ liệu, VM được tắt để dành RAM cho Qwen3 8B cục bộ. [Biên nhận tổng hợp](../deliverables/real-demo-evidence/archive-operations-20261220.json)

| Mẫu | Truy vấn | Thao tác cũ → mới | Thao tác Qwen giữ | Nhận định liên kết được giữ |
|---|---:|---:|---:|---:|
| PythonStealer | 12 | 21 → 23 | 23 | 6 |
| Gomorrah | 15 | 26 → 26 | 26 | 2 |

Qwen trả 21 phản hồi trong 116,846 giây suy luận, dùng 16.123 token vào và 850 token ra. Trên 12 tìm kiếm Python, chỉ lượt tìm thứ hai tăng từ 3 lên 5 thao tác. Hai mục A20 và A21 đều có đủ dòng tham chiếu trong nhận định được duyệt. Bản đồ chuyển cạnh thư → đối số gửi từ `partial` sang `supported`. Cạnh ghi → nén vẫn `partial` nên số đường nối đầy đủ từ đầu đến cuối bằng 0. [Mã đối chiếu hai bản đồ](../eval/archive_operations.py)

Đây là kết quả kiểm tra từng thao tác và liên kết trên truy vấn cố định. Điểm 44/76 và F1 72,13% thuộc đợt ba tệp ngày 20/12. [Kết quả ReAct tự chọn truy vấn trong các lượt demo](#demo-21)

### Mở và kiểm tra lại

1. Chạy `.\scripts\Start-Web.ps1 -HistoryOnly` rồi vào **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**.
2. Mở **PythonStealer · Kiểm lại hai thao tác xử lý thư**. Trên máy có nhật ký gốc, nhấn C1, C20 hoặc C43 để đối chiếu với báo cáo cũ. Bản Git có các bảng và số dòng đã lọc.
3. Chạy lệnh đầu bên dưới trong môi trường Python của dự án để kiểm biên nhận công khai. Lệnh thứ hai cần cả nhật ký gốc lẫn nhật ký thu mới trong `private/operation-window`. Lệnh đó dựng lại câu hỏi và đối chiếu từng phản hồi đã lưu.

```powershell
python -m eval.operation_window public --archive
python -m eval.operation_window verify --archive
```

Để đo một đợt mới trên máy lab có hai nhật ký gốc, bật lab qua `.\scripts\Start-Web.ps1` và chờ xác minh VM xong. Mở PowerShell thứ hai tại thư mục dự án, kích hoạt môi trường và chạy ba lệnh dưới khi web rảnh. Thay `kiem-thu-moi` bằng tên mới cho từng đợt. Kết quả riêng nằm ở `private/operation-window/kiem-thu-moi/review-1/summary.json`. Đóng lab bằng nút trên web khi hoàn tất. [Hướng dẫn cài và chạy](TEAM_SETUP.md#lap-lai)

```powershell
python -m eval.operation_window collect --archive --study kiem-thu-moi
python -m eval.operation_window review --archive --study kiem-thu-moi
python -m eval.operation_window report --archive --study kiem-thu-moi
```

<a id="kiem-a29"></a>
## Mục A29 và kỹ thuật nén T1560.002

Trong **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Đối số tại lời gọi .NET**, mở phần PythonStealer về T1560.002. Trên máy có nhật ký tương ứng, bấm **Dòng 116–124**, **Dòng 276–286**, **Dòng 308–315** để xem các quan sát VM và những yêu cầu đã nhận từng đoạn. Các khoảng này thuộc bộ đáp án kỹ thuật PY24-A29.

| Lượt Python | Số yêu cầu tạo hoặc duyệt chứng cứ | Nhiều nhất trong một yêu cầu cũ | Bộ chọn sau sửa | Qwen duyệt lại riêng |
|---|---:|---:|---:|---|
| `20261214T060220_7bc19f8f` | 18 | 19/28 | 28/28 | Chưa đo |
| `20261220T125409_a835931a` | 22 | 15/28 | 28/28 | Chưa đo |
| `20261220T142726_7fb6bbe1` | 22 | 19/28 | 28/28 | Giữ T1560.002 |

Phép kiểm tính các dòng tham chiếu trong bốn bước tạo câu, duyệt thao tác, duyệt kỹ thuật và duyệt luồng. Cả ba lượt đều đã có đủ dòng khi gộp tất cả câu hỏi. Mỗi đợt còn kiểm thêm hai nhật ký .NET. Bộ chọn không đề xuất gói chứng cứ nén này ở cả sáu nhật ký đó. Đây là ba lần đo trên cùng ba tệp phát triển.

Qwen3 8B đã nhận hai yêu cầu riêng trên đặc trưng VM của lượt cuối, dùng 1.650 token vào, 130 token ra trong 42,9645 giây. Cả hai trích dẫn qua kiểm tra nguồn. T1555.003 vốn có ở C14, T1560.002 mô tả khả năng nén có điều kiện. Chưa xác nhận nội dung thực sự nằm trong bản nén hay được gửi. Kết quả này chưa chứng minh nguyên nhân duy nhất của việc bỏ sót. Điểm toàn trình lấy theo báo cáo gốc.

Từ thư mục dự án, lệnh đầu đối chiếu [biên nhận đã lọc](../deliverables/real-demo-evidence/archive-technique-20261220.json) với các đợt đo và đáp án. Lệnh sau cần mã nguồn phiên bản đo, các nhật ký riêng và thư mục phép kiểm `20261220T160958_bd62003a`. Nó kiểm chuỗi băm, dựng lại yêu cầu, đối chiếu phản hồi Ollama và kiểm các dòng dẫn chứng đã lưu.

```powershell
python -m eval.archive_technique
python -m eval.archive_technique --replay
```
