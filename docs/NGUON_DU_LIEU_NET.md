# Đối chiếu nguồn của bảng và cột trong báo cáo .NET

Trên Gomorrah, hai đoạn mã dùng cùng tên bảng và cùng tên trường. Để phân biệt hai vị trí, người chấm cần biết từng đối tượng đọc được khởi tạo với đối số đường dẫn nào. Báo cáo gốc dẫn được dòng tạo đối tượng nhưng câu do agent giữ chỉ mô tả bảng và cột. Nhóm bổ sung tên nguồn khi đối số tại chính lần khởi tạo chứa các thành phần thư mục và tên tệp nhận diện được.

## Demo bằng web

1. Từ PowerShell ở gốc dự án, chạy `.\scripts\Start-Web.ps1` và mở `http://127.0.0.1:4180`. Máy đã có các nhật ký bên dưới cũng có thể dùng `-HistoryOnly` để xem lại sau khi tắt VM.
2. Mở **Đánh giá → Gomorrah → Nguồn dữ liệu của đối tượng đọc .NET**. Chọn **R3 · Opera · username_value** và bấm **Mở câu gốc C34 và trích dẫn**. Mở lần lượt ba trích dẫn ở dòng 1055, 1056, 1068. Chúng cho thấy đối số lúc tạo đối tượng, lời gọi chọn bảng và lời gọi đọc trường trên cùng đối tượng.
3. Quay lại bảng và chọn **R4 · Chrome · username_value**. So với R3, tên trường vẫn như cũ nhưng dòng tạo đối tượng đổi thành 1103. Mục **Mercurial** cho thấy bảy lần đọc mà đối số đường dẫn chỉ là biến. Cả bảy đều để mở nguồn.
4. Khi nhóm chạy một lượt .NET mới, mở **Bản đồ chứng cứ → Đọc kết quả truy vấn → Đối số đọc cột trong mã .NET**. Các vị trí có chứng cứ phù hợp sẽ hiển thị tên nguồn ngay tại lần khởi tạo. Trên máy chỉ có bản Git, tab Đánh giá có sẵn bảng số liệu và bốn câu phụ lục. Nút mở trích dẫn gốc cần nhật ký riêng trên máy đã chạy.

## Agent quyết định thế nào

VM dùng cây cú pháp C# từ ILSpy để nối khai báo biến cục bộ với hai điểm gọi trên chính biến đó. Bộ phân tích đọc đối số của constructor nếu nó là một chuỗi cố định hoặc phép cộng một biến với chuỗi cuối. Với đường dẫn viết qua biến riêng, tên gần giống, thành phần `..` hoặc hai tên sản phẩm khác nhau trong cùng đối số, agent giữ nguyên câu mô tả bảng và cột. Với một chỉ số cột, tên trường vẫn để ngỏ.

Khi đủ chứng cứ, VM trả hai nhãn cùng mã băm và các vị trí nguồn. Bước lập báo cáo đề xuất một câu giới hạn ở cách viết đối số trong mã. Qwen xét lại câu đó với ba trích dẫn trước khi giữ. Câu này cung cấp căn cứ tĩnh để người xem phân biệt hai nguồn. Để kết luận tệp thật đã được mở thành công hay dữ liệu đã đến nơi nhận, cần thêm chứng cứ về những thao tác đó.

## Phép thử trên hai hồ sơ phát triển

Trong lượt `pair_1998af2e4a18`, VM đã phân tích lại các khai báo từ nhật ký thật của Gomorrah và Mercurial. Qwen3 8B duyệt cả cách viết cũ và cách viết có thêm nguồn, trên đúng các trích dẫn đã lưu. Thứ tự hai phương án được đảo giữa hai mẫu. Các mốc nguồn và điều kiện chấm được ghi trước khi thử. Thí nghiệm có 8 lần gọi model và 30 quyết định cho 15 vị trí. [Thiết kế phép thử](../eval/adjudications/reader-origin-protocol.json) · [Biên bản](../deliverables/real-demo-evidence/reader-origin-review.json)

| Phần chấm | Chỉ nêu bảng và cột | Kèm nguồn từ đối số |
|---|---:|---:|
| Vị trí xác định đúng nguồn trên Gomorrah | 0/4 | 4/4 |
| Vị trí để mở đúng trên Gomorrah | 4/4 | 4/4 |
| Vị trí để mở đúng trên Mercurial | 7/7 | 7/7 |
| Vị trí gán nhầm nguồn | 0 | 0 |

Bốn vị trí dương dùng chung hai constructor. 11 vị trí âm đến từ bốn constructor dùng đối số gián tiếp. Các vị trí thuộc hai mẫu phát triển nên chưa đủ căn cứ để ước lượng độ chính xác trên họ mã độc mới.

## Phụ lục đóng góp gì vào báo cáo?

Nhóm giữ toàn bộ câu, lỗi và verdict của báo cáo Gomorrah `20261128T102315_837894d1`, sau đó chấm thêm bốn câu Qwen đã duyệt. Hai mục về trường mật khẩu đã được tính trong báo cáo gốc. Phụ lục bổ sung bốn mục riêng biệt, gồm thao tác chọn bảng và thao tác đọc trường tên người dùng ở mỗi nguồn. Việc dựng đối tượng với một đường dẫn chưa đủ để cộng điểm cho khẳng định tệp đã được mở thành công. [Phụ lục có liên kết từng câu](../deliverables/real-demo-evidence/reader-origin-appendix.json) · [Quyết định chấm](../eval/adjudications/reader-origin-appendix.json)

| Chỉ số trên 40 mục | Báo cáo gốc | Báo cáo gốc kèm phụ lục |
|---|---:|---:|
| Đúng / sai / thiếu căn cứ / bỏ sót | 15 / 2 / 2 / 25 | 19 / 2 / 2 / 21 |
| Precision | 78,95% | 82,61% |
| Recall | 37,50% | 47,50% |
| F1 | 50,85% | 60,32% |

Verdict gốc được giữ nguyên khi chấm phụ lục. Việc tìm chứng cứ từ đầu và tổng hợp lại toàn bộ báo cáo Gomorrah bằng phiên bản mới chưa có lượt kiểm chứng trong đợt này.

## Đối chứng trực tiếp trên tệp sạch

Nhóm bấm **Chạy điều tra** trên tệp .NET sạch AddInProcess có chữ ký catalog hợp lệ của Microsoft. Lượt `20261128T160111_504d3d84` đi qua web, Qwen và VM với bộ phân tích phiên bản 7. Agent gọi công cụ 17 lần, có 0 lỗi, gọi model 29 lần và hoàn tất sau 268,29 giây. Trong kết quả công cụ, số lần gán nhãn nguồn trình duyệt là 0. Model chỉ đúng hai vị trí API ở dòng 251–252 nhưng hiểu nhầm mục đích của đoạn mã là đăng ký nhật ký sự kiện. Verdict cuối là `inconclusive`. Khi chấm lành/độc, lượt này chưa khớp nhãn sạch. [Mã mẫu, bản đối chiếu và số đo](../deliverables/real-demo-evidence/web-20261128T160111_504d3d84.json)

## Tái lập

Sau hai chỉnh sửa về ranh giới thư mục và phạm vi biến cục bộ, nhóm đồng bộ mã vào VM rồi đọc lại 8 trích dẫn constructor của Gomorrah và 7 của Mercurial. Cả 15 cho đúng nhãn như trong thí nghiệm ban đầu. VM và máy thật khớp 79 tệp nguồn, VM có 0 tuyến mạng mặc định. Lượt này kiểm riêng phần nhận diện đối số. Phép kiểm khai báo lồng trong lambda dùng đoạn C# kiểm thử riêng. Kết quả của Qwen ở bảng trên lấy từ 8 yêu cầu đã ghi trong thí nghiệm ban đầu. [Biên bản VM và hash mã](../deliverables/real-demo-evidence/reader-origin-recheck.json)

```powershell
.\.venv\Scripts\python.exe -m eval.reader_origin_study
.\.venv\Scripts\python.exe -m eval.reader_origin_appendix
```

Hai lệnh tính lại số liệu từ biên bản trong Git. Trên máy giữ nhật ký, thêm `--verify-private` để đối chiếu với câu thực sự gửi Qwen, lựa chọn trả về và điểm gốc. Sau khi khởi động lab, dùng `python -m eval.reader_origin_study --live` trong môi trường Python của dự án để chạy lại phép so sánh trên chính các trích dẫn đã lưu. Mỗi lượt mới ghi nhật ký riêng trong `private/reader-origin`. Các bước CI còn tái lập riêng 300 bước train bộ xếp hạng.

Trên máy giữ nhật ký của phép thử gốc, dùng `python -m eval.reader_origin_study --recheck-vm` khi lab đang bật để đối chiếu lại các đối số bằng bộ phân tích hiện tại. Công cụ so hash đầu vào, thứ tự và từng nhãn, rồi ghi biên bản cho lần đối chiếu đó.
