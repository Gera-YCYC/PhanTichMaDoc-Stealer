# Một câu có ba đoạn trích thì đoạn nào chứng minh nó?

Trong lượt `20261129T110710_03ee2386`, Qwen đưa ra 8 nhận định tĩnh về tiện ích Microsoft và để verdict toàn tệp ở mức `inconclusive`. Cả 12 khoảng trích trong các câu đều khớp nguyên văn các dòng ILSpy đã trả từ VM. Khi đọc từng khoảng theo nội dung câu, 8 khoảng chỉ trực tiếp tới thao tác, 1 khoảng cho biết nơi gọi hàm, 3 khoảng nói về thao tác khác. Mỗi câu có ít nhất một khoảng dẫn trực tiếp. Hai câu C1 và C3 cùng mô tả một lần in.

## Cách xem trên web

1. Tại thư mục dự án, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`, mở [StealerLab](http://127.0.0.1:4180), chọn **Đánh giá → Tệp do người dùng chọn trong VM**.
2. Trong **Tám nhận định .NET đối chiếu với IL**, chọn **C1**. Mở ba khoảng nguồn. Dòng 226 định dạng và in tên sản phẩm kèm phiên bản. Hai khoảng còn lại hiển thị hướng dẫn sử dụng và tùy chọn dòng lệnh.
3. Mở **IL · Main**. Ở offset `0x26`, lệnh nạp chuỗi phiên bản. Chuỗi được đặt vào phần tử số 0 của mảng, sau đó truyền cho `String.Format` và `Console.WriteLine`. Tài nguyên `Brand_text` nhúng trong assembly có ô định dạng `{0}`. Điều này hỗ trợ khả năng in phiên bản khi dùng tài nguyên ấy.
4. Chọn **C2** để xem hai vị trí gán UI culture. Chọn **C7** để xem mã ký tự và chữ ký overload. Các lệnh có offset tính từ đầu luồng IL của từng phương thức. Số đích nhánh trong cột toán hạng dùng hệ thập phân.
5. Trên máy giữ nhật ký, mở **Chấm báo cáo**, chọn C1 rồi mở **Nhận định khác dẫn cùng dòng**. Bấm C3 để so cách hai câu mô tả cùng lần in. Chức năng này cũng dùng được với báo cáo stealer ở cả giai đoạn thô và sau duyệt. Một vùng dòng giao nhau là lý do để đọc hai câu cạnh nhau. Hai câu có thể dùng chung đoạn mã để chứng minh hai việc khác nhau.

## Đối chiếu từng câu

| Câu | Dòng ILSpy trực tiếp | Quan sát trong mã IL của đúng tệp |
|---|---|---|
| C1 | 226 | Chuỗi phiên bản đi vào phần tử 0 của mảng đối số. Có lời gọi định dạng và in. Giá trị tài nguyên nhúng chứa ô số 0. |
| C2 | 364 | Luồng hiện tại nhận culture từ `GetConsoleFallbackUICulture`. Ở dòng 367 còn một nhánh gán lại `en-US`, vì vậy câu chỉ chứng minh phép gán ban đầu. |
| C3 | 226 | Cùng lời gọi ở C1. IL xác nhận 3 thành phần gồm culture hiện tại, tài nguyên tên sản phẩm và mảng đối số phiên bản. |
| C4 | 264 | `DirectoryInfo.GetFiles` nhận bộ lọc `*.browser`. |
| C5 | 341 | Hai hằng số 1 đi vào `Substring` rồi kết quả ghi lại vào cùng biến cục bộ. Tên `text` thuộc bản dịch ngược. |
| C6 | 469, 479 | Hai getter dùng các khóa `Brand_text` và `Header_text`, cùng trường culture để gọi `ResourceManager.GetString`. |
| C7 | 413, 419 | IL nạp 32 rồi gọi `Console.Write(Char)`. Chữ ký của overload giúp xác định đây là ký tự dấu cách. |
| C8 | 305, 307, 308 | Nhánh khi tên tệp bằng null bỏ qua phần in tên và dòng. Trong nhánh còn lại, số dòng đi qua `Int32.ToString` trước khi được in. |

Các câu trên mô tả thao tác có trong mã tĩnh. Phép kiểm dùng bản Windows đối chứng SHA-256 `a40dbc0d0d134a0095142008ad8d28d77b6491a14a737ed4d1baa856db4fdae8`. Bản Windows trên máy lab có chữ ký catalog hợp lệ. Lần đọc thứ hai dùng dnfile 0.17.0, dncil 1.0.2 và pefile 2024.8.26 trong VM không có default route. Bộ đọc chỉ nhận đúng tệp và SHA-256 này. Hai lần đọc có tài nguyên nhúng cho cùng kết quả. [Dữ liệu IL và các dòng đã đối chiếu](../deliverables/real-demo-evidence/aspnet-claim-review.json)

Vai trò của từng trích dẫn được gán sau khi đọc báo cáo. Đây là phép kiểm có thể lặp cho một tệp lành, dùng công cụ độc lập với ILSpy và Qwen. Đáp án nghiệm thu lập trước, độ bao phủ hành vi, IOC và F1 trên stealer vẫn cần chấm riêng.

## Chạy lại phép kiểm

Trên bản Git, chạy `python -m eval.aspnet_claims`. Trên máy lab giữ nhật ký và lần đọc IL riêng, chạy `python -m eval.aspnet_claims --verify-private` để đối chiếu lại cả 12 khoảng trích và 9 cửa sổ IL.

Để thu lại IL trên máy nhóm đã cài VM và có đúng tệp đối chứng, chạy các lệnh sau từ PowerShell. Có thể bật riêng VM **StealerLab** trong VMware Workstation cho bước này. Công cụ đọc chỉ dùng SSH đã ghim khóa của lab và tệp công cụ tạm trong guest. Hai wheel chỉ được dùng khi khớp SHA-256 của bản phát hành. [dnfile](https://pypi.org/project/dnfile/0.17.0/) · [dncil](https://pypi.org/project/dncil/1.0.2/)

```powershell
.\.venv\Scripts\python.exe -m pip download --only-binary=:all: --no-deps dnfile==0.17.0 dncil==1.0.2 --dest private/aspnet-il-wheels
.\.venv\Scripts\python.exe scripts/read_aspnet_il_vm.py
.\.venv\Scripts\python.exe -m eval.aspnet_claims --verify-private
```

Phiếu chấm chính thức và verdict của lượt gốc được lưu riêng. Mở bảng đối chiếu để xem kết quả mà không cần chạy lại Qwen.
