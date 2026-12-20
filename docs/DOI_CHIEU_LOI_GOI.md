# Đối số tại lời gọi .NET trong vòng ReAct ngày 20/12/2026

**Qwen đã tìm thấy và chọn hai câu đúng về lời gọi. Bộ kiểm tra trích dẫn đã loại cả hai.** Lượt chạy qua web dùng mã `9bcaf1e`. Khi kiểm lại bằng bản sửa trên cùng nhật ký, cả hai câu được giữ để người xem kiểm tra đối số. Điểm dưới đây tính theo báo cáo mà người dùng thực sự nhận ở lượt web. [Biên nhận ba lượt](../deliverables/real-demo-evidence/web-field-20261220.json) · [Phiếu kỹ thuật 101 câu](../deliverables/real-demo-evidence/web-field-review.json)

## Mở đúng minh chứng khi trình bày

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
