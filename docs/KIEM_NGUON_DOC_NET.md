# Dòng mã nào chứng minh chương trình đọc một trường?

Trong lượt Gomorrah `20261129T121456_172265da`, Qwen chọn dòng 1117 làm chỗ đọc trường và dòng 810 làm chỗ xác định nguồn. Dòng 810 chỉ mở một vòng lặp. Dù cả hai vị trí có thật trong đầu ra ILSpy, bộ kiểm cũ vẫn chấp nhận cặp này cho nhận định C3. Ở lượt `20261129T200236_c9bfc5c6`, Qwen để trống cả hai vị trí. Trên máy giữ nhật ký, có thể kiểm chuỗi sự kiện 338–340 ở mỗi lượt.

## Từ mẫu đến kết luận

1. Người dùng chọn tệp trong VM. Công cụ nhận dạng đọc tệp và tính SHA-256. Web và Ollama chạy trên Windows. Công cụ dịch ngược chạy trong VM Ubuntu cô lập.
2. Bộ điều phối xác định công cụ nào dùng được và mắt xích nào đang thiếu. Qwen chọn trong các phương án của bước đó. Kết quả mới của VM đi vào bước chọn tiếp theo. Mỗi lần gọi lưu riêng yêu cầu, phản hồi và quan sát. Có bước chỉ có một phương án. [Ví dụ theo từng sự kiện](TU_QWEN_DEN_CHUNG_CU.md)
3. Khi Qwen đề xuất dùng một câu về trường dữ liệu nhạy cảm trong mã .NET để làm căn cứ cho verdict, bộ kiểm tra lại trích dẫn của chính câu ấy. Một ứng viên phải có ba vị trí trong cùng đầu ra ILSpy, theo thứ tự tạo đối tượng đọc, chọn bảng và đọc trường. Tên kho, bảng, trường và tên trình duyệt được nêu phải phù hợp với dữ kiện đã phân tích. Hai đối tượng khác nhau có thể dùng tên trường giống nhau.
4. Nếu có ứng viên, Qwen nhận các bộ ba và có thể chọn một bộ hoặc để trống. Nếu thiếu trích dẫn hoặc chỉ có chỉ số cột, bộ kiểm giữ tình trạng thiếu căn cứ. Phiên bản này nhận một trường định danh và ba thao tác đơn dòng, trong phạm vi các kho trình duyệt mà bộ phân tích nhận diện được.
5. Kết quả của bước này chỉ đóng góp vào vai trò **đọc dữ liệu**. Để xác nhận chuỗi truyền, báo cáo còn cần chỗ gửi và chứng cứ nối dữ liệu nguồn với đối số gửi. Việc mã có thể đọc một trường chưa cho biết lần chạy đã đọc được giá trị nào. Agent thực hiện phân tích tĩnh.

## Kiểm lại hai nhật ký cũ

Nhóm đưa hai cách diễn đạt C3 và hai bộ mã chứng cứ của cùng 54 dòng vào Qwen3 8B. Dòng và nội dung nguồn giữ nguyên. Mỗi tổ hợp chạy một lần. Với câu có tên Chrome, Qwen hai lần chấp nhận, chọn dòng 806 hoặc 810 làm nguồn. Dòng 806 khởi tạo một biến con trỏ. Với câu chỉ nêu SQLite, cả hai lần Qwen để trống. Ngay cả khi lặp lại đầu vào cũ của lượt đầu, vị trí nguồn cũng đổi từ 810 sang 806. Bốn phản hồi này cho thấy lỗi trên một nhận định cụ thể.

Khi đưa bộ kiểm mới vào bước duyệt, Qwen đã chọn được các vị trí dưới đây. Dòng tham chiếu về nơi tạo đối tượng và về bảng, trường đã có trong dữ liệu kỹ thuật của nhóm trước phép thử. Chưa có người chấm độc lập xác nhận bộ nhãn này. [Vị trí tạo đối tượng](../eval/adjudications/reader-origin-protocol.json) · [Đơn vị tham chiếu](../eval/reference_units/gomorrah.atomic-v1.json)

| Câu được xét | Trích dẫn nguồn → bảng → trường | Kết quả |
|---|---|---|
| C1 ở hai lượt | 1055 → 1056 → 1069 | Đối tượng có đường dẫn chứa Opera và Login Data, chọn `logins`, đọc `password_value` |
| C3 ở hai lượt | 1103 → 1104 → 1117 | Đối tượng có đường dẫn chứa Chrome và Login Data, chọn `logins`, đọc `password_value` |
| C26 ở lượt sau | Đối số đường dẫn gián tiếp | Bộ kiểm để mở nguồn. Số lần hỏi Qwen ở bước này bằng 0 |

Kết quả **4/4** tính trên hai vị trí của cùng một mẫu được diễn đạt trong hai báo cáo. Hai verdict lịch sử giữ nguyên. Nhóm dùng mẫu Gomorrah công khai thay mẫu I trong đề. Tệp này có 85.041 byte. Mẫu I mô tả trong slide có 5.632 byte.

## Một trích dẫn đúng vị trí vẫn có thể bị hiểu sai

Tệp đối chứng là `aspnet_compiler.exe` của Microsoft .NET Framework 64-bit, 49.200 byte. Bản trên Windows có chữ ký Authenticode hợp lệ và cùng SHA-256 với tệp được công cụ nhận dạng trong VM. Nhóm chọn nó cho lượt ReAct đầu tiên trước khi xem kết quả. Tệp này đã thuộc tập kiểm YARA từ trước. Web đăng ký tên và mã băm. Nhãn lành dùng ở bước chấm. [Thông tin chốt trước](../eval/adjudications/named-reader-control.json)

Lượt `20261130T123558_7c0c36d7` giữ 8 nhận định. C5 mô tả `1012` là thông điệp và `_keyFile` là đối số của `DumpError`. Dòng 630 thực sự gọi hàm này. Chữ ký ở dòng 832 cho thấy đối số đầu là **mã lỗi**. Đối số thứ hai là **chuỗi đã định dạng**, trong đó có sử dụng biến `_keyFile`. Dòng 832 nằm ngoài khoảng 629–660 mà C5 dẫn. Đây là lỗi diễn giải còn tồn tại sau bước Qwen tự duyệt. Việc kiểm riêng C5 sau khi chạy chưa chấm bảy câu còn lại.

## Hai lượt web ngày 30/11/2026

| Tệp và mã lượt | Phản hồi Qwen / quan sát VM | Câu giữ / loại | Lần Qwen duyệt bộ ba | Kết quả quét YARA | Verdict / nhãn đối chiếu |
|---|---:|---:|---:|---|---|
| ASP.NET Compiler · `20261130T123558_7c0c36d7` | 37 / 17 | 8 / 0 | 0 | Không khớp | `inconclusive` / lành |
| Gomorrah · `20261130T124251_6ba6036e` | 65 / 17 | 37 / 2 | 2 | Khớp | `suspicious` / độc |

Hai lần phân tích mất lần lượt 406,94 và 624,42 giây. Gomorrah có một lần nhận dạng, một lần chạy ILSpy và 15 lần tìm trong đầu ra. Qwen chọn C1, C3 cho vai trò đọc và báo cáo có bảy câu làm căn cứ cho lời gọi gửi. Danh sách câu chứng minh dữ liệu đã đọc đi vào lần gửi vẫn trống. Cả hai lượt đạt **0/2 verdict đúng** khi yêu cầu kết luận đúng lành hoặc độc. Hai kết quả YARA chỉ áp dụng cho hai lần quét này.

Hai lượt dùng cùng trọng số Qwen3 8B. Dấu vân tay mã nguồn lúc khởi động khác nhau. Trong khi lượt ASP.NET đang chạy, bộ kiểm được siết thêm điều kiện thiếu dòng đọc hoặc có nhiều trường trong cùng câu. Lượt ASP.NET không đi qua nhánh này. Lượt Gomorrah dùng phiên bản sau. Đây là kiểm tra vận hành và đối chứng, chưa phải phép so sánh hiệu quả giữa hai phiên bản.

Chrome trên máy lab đã mở sáu chứng cứ của C1 và C3 và đối chiếu số dòng cùng mã băm đầu ra ở hai chiều rộng 1280 và 390 pixel. Có thể lặp bằng `python scripts/verify_named_reader_web.py --port 4180` khi web lịch sử đang mở và Python có Playwright cùng Chrome. [Biên nhận kiểm giao diện](../deliverables/real-demo-evidence/named-reader-browser.json)

## Mở lại hoặc chạy trước lớp

Từ PowerShell ở gốc dự án, chạy `.\scripts\Start-Web.ps1` rồi mở [StealerLab trên máy này](http://127.0.0.1:4180). Chọn mẫu Gomorrah và bắt đầu phân tích. Trong **Nhật ký**, chọn một bước tìm kiếm để xem các lựa chọn và quan sát. Khi có báo cáo, mở **Nhận định → Vì sao báo cáo đưa ra verdict này?**. Mở các mục thu thập, gửi và liên kết. Trong một mục đã có dẫn chứng, bấm **Xem đoạn mã đã dẫn** để mở dòng và SHA-256 đầu ra. Mã lượt, câu do model tạo và verdict có thể thay đổi khi chạy mới.

Để trình bày số liệu đã đo, chọn **Đánh giá → Gomorrah → Nguồn, bảng và trường nào được đọc trong mã .NET?**. Trên máy này có thể chạy `.\scripts\Start-Web.ps1 -HistoryOnly` để xem các lượt lưu sau khi tắt VM. Bản Git chứa biên nhận tóm tắt. Liên kết đến đoạn mã chi tiết mở được trên máy có nhật ký của đúng lượt.

```powershell
.\.venv\Scripts\python.exe -m eval.named_reader_study
.\.venv\Scripts\python.exe -m eval.named_reader_study --verify-private
```

Lệnh đầu tính kết quả từ hồ sơ chia sẻ. Lệnh thứ hai dùng nhật ký trên máy lab để kiểm chuỗi băm, nội dung các yêu cầu và phản hồi Ollama, dòng VM, việc lọc vai trò và các lần quét YARA. Hai lệnh kiểm chứng không khởi động model. [Biên nhận đã lược phần mã và dữ liệu riêng](../deliverables/real-demo-evidence/named-reader-study.json)
