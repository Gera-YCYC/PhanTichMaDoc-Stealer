# Kiểm chứng chỉ dấu đường dẫn trên Gomorrah

Trong đề tài số 6, giảng viên yêu cầu tìm kênh gửi và IOC như token hoặc webhook. Một đường dẫn tương đối giúp trả lời một phần câu hỏi đó. Muốn kết luận đã truyền dữ liệu, nhóm còn cần chứng cứ về lưu lượng thực tế.

## Từ mẫu đến nhận định

VM từng đọc tĩnh Gomorrah, mẫu .NET công khai thay cho mẫu I. Bản nhập dài 85.041 byte, có SHA-256 `93d03c6d0c24ce480a06e77c84b33e0bbc0d606fd055ef7cedf772db05c7891d`. Slide nêu mẫu I là .NET 5.632 byte và mẫu J là PyInstaller khoảng 8 MB. Danh tính và kích thước các mẫu thay thế được ghi trong [danh mục của nhóm](../config/public-samples.json).

Trong lượt `20261128T030521_c76fc69a`, ILSpy đã trả các đoạn mã có số dòng. Bộ kiểm đối chiếu hash mẫu và hash bản dịch ngược, tìm dòng khai báo chuỗi rồi kiểm dòng dùng biến ở đối số địa chỉ. Nếu thiếu dòng ở giữa, có phép gán lại biến hoặc chuỗi chỉ nằm ở đối số tên tệp, bộ kiểm bỏ qua vị trí. Bốn cặp khai báo → sử dụng thu được là **3599 → 3603, 3625 → 3629, 3651 → 3655, 3677 → 3681**. Chúng chứa hai chuỗi khác nhau. Từ các dòng đó, nhóm chưa xác định được tên máy chủ hay giá trị thực của tham số truy vấn.

Khi bật duyệt thao tác tĩnh, agent có thể gửi tối đa hai chỉ dấu còn thiếu tới Ollama cùng các dòng VM đã đọc. Qwen phải nêu đúng chuỗi, vai trò đối số, dạng đường dẫn, tình trạng của host và cả hai tọa độ. Khi mở lượt cũ, web dựng lại bảng vị trí từ nhật ký. Nút duyệt thêm ghi lần gọi Qwen vào phụ lục để người đọc có thể đối chiếu với báo cáo gốc.

## Sáu phản hồi của Qwen3 8B

| Đầu vào cho mỗi vị trí | Phản hồi thực tế | Nhận định giữ lại |
|---|---|---:|
| Tóm tắt chuỗi và vai trò do công cụ đề xuất | Cả hai lần Qwen trả URL tuyệt đối và cho rằng đã xác định được host | 0/2 |
| Năm dòng ILSpy có số dòng | Cả hai lần Qwen để trống chuỗi và trả hai tọa độ bằng 0 | 0/2 |
| Cùng các dòng trên và chữ ký công khai của API .NET | Qwen nhận ra đối số địa chỉ và host chưa rõ, nhưng chọn URL tuyệt đối, đọc sai chuỗi và dùng dòng gọi hàm làm cả hai tọa độ | 0/2 |

Chữ ký của Microsoft xác định ý nghĩa hai đối số. Người đọc có thể kiểm tra ngay trên phiên bản nguồn đã dùng. [WebClient.cs, dòng 547](https://github.com/dotnet/runtime/blob/5535e31a712343a63f5d7d796cd874e563e5ac14/src/libraries/System.Net.WebClient/src/System/Net/WebClient.cs#L547)

Báo cáo gốc giữ 24 nhận định và verdict `suspicious`. Trong 49 yêu cầu ban đầu, 18 yêu cầu hiển thị tên đăng ký của mẫu và 17 yêu cầu hiển thị SHA-256. Vì tên gợi ý họ mã độc, kết quả cũ chưa đủ để công bố độ chính xác trên mẫu ẩn danh. Sáu yêu cầu Qwen trong ba phụ lục có 0 lần hiển thị hai định danh đó trong nội dung gửi model. Web hiện dùng tên trung tính cho lượt điều tra mới.

Ở lượt `20261128T102315_837894d1`, báo cáo gốc đã ghi cả hai chuỗi ở C38 và C39. Lượt này có thêm cặp 3573 → 3577. Phiếu phát triển quy định hai cặp nguồn cho hai chỉ dấu. Lượt đầu trùng chính xác **1/2 cặp** trên cùng hash bản ILSpy. Ba lượt đối chiếu trên Mercurial, PythonStealer và AddInProcess32 có 0 vị trí thỏa mẫu cú pháp hẹp này. Phép đo chưa ước lượng được tỉ lệ báo nhầm hay mức tăng F1 của toàn agent.

## Đối chiếu với lưu lượng của bên thứ ba

Báo cáo của nhà nghiên cứu ghi mẫu Gomorrah MD5 `2fd45662e3d0ec0077ea2fa66b6378f0`, khớp bản nhập của nhóm. Ảnh HTTP cho thấy một yêu cầu POST dạng multipart tới đường dẫn có phần cuối `/photos.php?hwid=`. Đây là quan sát trong lần chạy Cuckoo của tác giả. Ảnh đó chưa xác nhận có lưu lượng đến hai đường dẫn mà bộ kiểm tĩnh tìm thấy. [Báo cáo của nhà nghiên cứu và hình HTTP](https://github.com/jstrosch/malware-samples/blob/1b3add9538fc40c0e59bd7488d267b1ec796a43d/binaries/gomorrah/2020/April/README.md)

Trong 16 lượt đã lưu cùng SHA-256 đến hết lượt đối chiếu ngày 28/11, **0/16** có chuỗi này trong các dòng ILSpy trả thành công thuộc trường `model_visible`. Rà cùng chuỗi trong các dòng trả thành công của công cụ khác cũng được 0/16. Phép đếm chỉ mô tả phần văn bản agent đã thu được. Nếu một truy vấn mới lấy gợi ý từ ảnh, nhóm cần ghi rõ đó là phép kiểm hồi cứu. Để chấm khả năng tự tìm của agent, cần tách riêng nguồn dùng làm đáp án.

## Mở lại trên máy nhóm

1. Trong PowerShell tại thư mục dự án, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`. Mở `http://127.0.0.1:4180` → **Đánh giá** → **Gomorrah** → **Qwen đã đọc đúng đường dẫn chưa?** Bảng tổng hợp có sẵn trong Git.
2. Trên máy giữ nhật ký riêng, bấm **Mở các dòng ILSpy trong lượt gốc** → **Nhận định** → **Chỉ dấu đường dẫn tương đối**. Mở một cặp và đối chiếu văn bản, số dòng, hash. Biên bản Edge ghi nhận mở lại phụ lục cuối ở 390 và 1360 px. Lần kiểm giao diện đầu tiên của phụ lục cuối bị lỗi thời điểm đọc, lần mở lại đã đọc đúng bốn tọa độ.
3. Để gọi model mới, chạy `.\scripts\Start-Web.ps1`, mở lượt có chỉ dấu còn thiếu và bấm **Duyệt chỉ dấu bằng Qwen**. Muốn bắt đầu một lượt mới qua cả agent và VM, chọn mẫu và bấm **Chạy điều tra** ở màn hình chính.
4. Chạy `python -m eval.uri_review_study` để tính lại số liệu từ Git. Máy giữ nhật ký có thể chạy thêm `python -m eval.uri_review_study --verify-private` để đối chiếu yêu cầu và phản hồi với chuỗi hash, dòng nguồn và báo cáo. [Biên bản đã loại nội dung nhạy cảm](../deliverables/real-demo-evidence/uri-review-study.json)

Phần này đã kiểm trên nhật ký của mẫu thật và các lần suy luận thật. Lượt VM từ đầu với bản vừa tích hợp vẫn cần được đánh giá riêng. Việc chấm recall, verdict và độ ổn định cuối môn cần tập giữ riêng cùng người đối chiếu độc lập.
