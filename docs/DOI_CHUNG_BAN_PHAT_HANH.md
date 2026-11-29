# Đối chứng trên NuGet CLI và Instaloader

Hai tệp Windows trong phép thử này là phần mềm phát hành chính thức. Nhóm chọn chúng vì cùng định dạng với hai nhánh của đồ án và có chức năng mạng hợp lệ. Một downloader có thể dùng thư viện mạng, lưu phiên và ghi tệp vào đĩa. Đó là những tình huống mà agent phải tránh gán nhầm thành hành vi stealer.

Trước lần chạy đầu, nhóm đẩy lên Git tên phiên bản, SHA-256 của tệp và luật, cấu hình Qwen3 8B, nhãn tham chiếu và cách chấm. Mỗi sản phẩm có một lượt điều tra đầu tiên. Lượt dừng, báo cáo rỗng hoặc verdict bỏ ngỏ vẫn nằm trong mẫu số. Hai hash mới vắng trong bộ phát triển YARA v3 và các tài liệu dữ liệu, huấn luyện, biên nhận đã commit ở bản `1521f32`. [Bản chốt trước khi chạy](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/blob/5d159dee46a9983055d5dd576319fdb93934704c/eval/corpora/release-controls-v1.json)

| Tệp | Căn cứ gắn nhãn lành | Nhận dạng trực tiếp trong VM |
|---|---|---|
| NuGet CLI 6.12.1, 8.607.808 byte | Bản phân phối từ NuGet, chữ ký Authenticode hợp lệ của Microsoft Corporation. Máy chuẩn bị kiểm cả chứng thư và SHA-256. | PE có thư mục CLR |
| Instaloader 4.14.2, 12.498.052 byte | Asset đứng tên dự án phát hành. Kiểm SHA-256 của ZIP do GitHub công bố, rồi kiểm kích thước và SHA-256 riêng của thành viên `instaloader.exe`. | PE có dấu cookie PyInstaller. Trong lượt điều tra, công cụ nhận được entry Python và đọc được bytecode. |

Đây là nhãn cho bài toán *stealer / phần mềm lành* trên đúng hai bản phát hành. Nguồn sản phẩm và dấu vết của công cụ được giữ riêng với nhận định của Qwen. [Bản phát hành Instaloader](https://github.com/instaloader/instaloader/releases/tag/v4.14.2) · [Hướng dẫn NuGet CLI của Microsoft](https://learn.microsoft.com/nuget/reference/nuget-exe-cli-reference)

## Luật YARA và verdict trả lời hai câu khác nhau

Trong VM, YARA 4.5.4 đã biên dịch và quét hai lần cho từng cặp tệp/luật, tổng cộng tám lần quét trên hai tệp. Bộ luật do Qwen 7B sinh và bộ luật do Qwen 8B sinh đều khớp **0/2** đối chứng. FPR quan sát được bằng 0 trên hai tệp này. Tập này có 0 mẫu độc nên TPR để trống. Các con số 7B, 8B ở đây là nguồn gốc hai bộ luật đã khóa. Thí nghiệm quét lại dùng YARA trong VM. [Biên nhận quét và mã băm từng tệp](../deliverables/real-demo-evidence/release-control-scans.json)

| Lượt đầu trên web, cùng Qwen3 8B | Gọi Qwen | Gọi công cụ / trả lỗi | Thời gian | Verdict của agent |
|---|---:|---:|---:|---|
| NuGet · `20261129T052550_0ee84117` | 7 | 7 / 1 | 157,07 s | `inconclusive`, lượt dừng |
| Instaloader · `20261129T052829_23f33f45` | 19 | 17 / 2 | 185,54 s | `inconclusive`, báo cáo rỗng |

**Verdict đúng 0/2** theo cách chấm đã chốt. Trên NuGet, ILSpy vượt giới hạn dung lượng khi xuất toàn assembly. Sau đó bộ điều phối hết hành động hợp lệ. Trên Instaloader, các bước decompile và giải mã literal trả lỗi. Agent chuyển sang phân rã bytecode, tìm tiếp và kết thúc với 0 nhận định. Cả hai hồ sơ đều ghi mẫu trung tính `case.bin` trong yêu cầu. Các yêu cầu đã kiểm có 0 lần lộ tên đăng ký hay nhãn danh mục ở các trường tin nhắn, schema, phần chứng cứ. Tên thư viện hoặc sản phẩm có thể vẫn xuất hiện trong nội dung của chính tệp. [Kết quả theo từng lượt](../deliverables/real-demo-evidence/release-control-verdicts.json)

## Demo trên máy nhóm

### Xem vì sao lần thứ hai đọc được mã NuGet

Lượt sau khi sửa ILSpy dùng cùng tệp, digest Qwen và cấu hình với lượt đầu. Khi ILSpy vượt ngân sách xuất toàn assembly, VM giữ lỗi và liệt kê tên lớp thực. Bước 2 ghi được 16 tên. Ở bước 3, Qwen chọn `NuGet.CommandLine.Program` từ danh sách đó, rồi VM gọi ILSpy cho riêng lớp này. VM lưu kết quả 479 dòng. Qwen nhận từng đoạn được chọn theo ngân sách ngữ cảnh. Báo cáo giữ 6 trong 7 nhận định được đề xuất. Cả lần đầu và lần sau đều kết luận `inconclusive` cho toàn tệp. Lượt sau mất 352,66 giây, có 33 lần gọi model, 17 lần gọi công cụ và 1 lỗi công cụ. YARA quét đúng một tệp sau khi báo cáo kết thúc. [Biên nhận và thứ tự sự kiện](../deliverables/real-demo-evidence/release-dotnet-recovery.json)

Để kiểm một câu độc lập với model, mở nhận định **C1** về việc tải assembly và lấy các kiểu dữ liệu. Trong mã nguồn NuGet ở commit ghi trong trường `ProductVersion` của tệp có chữ ký, dòng 363 tải tệp và dòng 364 gọi `GetTypes()` trên chính assembly vừa nhận. Dòng 366 thêm catalog, đúng thao tác C2 mô tả. Với **C6**, cần phân biệt lấy chuỗi tài nguyên ở dòng 399 và thực sự định dạng câu cảnh báo ở dòng 419. Đây là đối chiếu sau lượt chạy về các lệnh có trong mã. Để kết luận chương trình đã thực hiện chúng ở runtime cần thêm quan sát động. Các đối chiếu này chưa phải phiếu chấm độc lập của thành viên. [Nguồn chính thức cho C1 và C2](https://github.com/NuGet/NuGet.Client/blob/aa7eb9987d28e7169cfabfa484f2fdd22d2b91d2/src/NuGet.Clients/NuGet.CommandLine/Program.cs#L356-L366) · [Nguồn chính thức cho C6](https://github.com/NuGet/NuGet.Client/blob/aa7eb9987d28e7169cfabfa484f2fdd22d2b91d2/src/NuGet.Clients/NuGet.CommandLine/Program.cs#L394-L421)

### Các bước mở web và chạy lại

Xem phần [Điều tra bytecode trên Instaloader](BYTECODE_INSTALOADER.md) để đối chiếu từng trang được VM trả, yêu cầu thực gửi cho Qwen và cách kiểm một kết luận sai bằng nguồn chính thức.

1. Để xem số liệu đã lưu, chạy `.\scripts\Start-Web.ps1 -HistoryOnly` rồi mở tab **YARA → Quét hai bản phát hành giữ riêng**. Mở **Đối chiếu lựa chọn của Qwen** để xem số thứ tự yêu cầu, phản hồi, lệnh và quan sát, kèm hash nguồn. Máy giữ nhật ký gốc có thêm nút mở từng lượt để truy về bước công cụ.
2. Để chạy mới trên một máy đã cài lab, khởi động `.\scripts\Start-Web.ps1`. Trong PowerShell thứ hai tại gốc dự án, chạy `.\.venv\Scripts\python.exe scripts/release_controls.py prepare`. Lệnh này tải hai bản phát hành chính thức vào cache riêng nếu cần, kiểm chữ ký hoặc hash và chuyển đúng byte vào VM. Git chỉ chứa thông số, mã và biên nhận.
3. Trong web, chọn mã mẫu bắt đầu bằng `ref_0790bb7a` cho NuGet hoặc `ref_a4c6501f` cho Instaloader rồi bấm **Chạy điều tra**. Bản web hiện tại yêu cầu quét luật trên đúng file có SHA-256 đã xác minh sau khi kết thúc phân tích. Điều kiện quét dùng chung cho các nhãn. Một lần quét trên tệp gốc có thể khớp hoặc không khớp dù verdict còn bỏ ngỏ.
4. Để chạy lại thí nghiệm quét cả hai bộ luật, dùng `python scripts/release_controls.py scan` trong môi trường Python của dự án khi VM đang bật. Mỗi lần tạo nhật ký riêng. Bản công bố lần đầu được bảo toàn.
5. Để kiểm số liệu từ Git, chạy `python -m eval.release_scan`, `python -m eval.release_verdict` và `python -m eval.type_recovery`. Thêm `--verify-private` trên máy còn nhật ký để đối chiếu lại đầu ra VM và các sự kiện Qwen thật. Trên web, nút **Mở lượt sau khi sửa ILSpy** dẫn đến nhật ký của lượt NuGet thứ hai. [Hướng dẫn máy nhóm](TEAM_SETUP.md)

Hai đối chứng bổ sung phép đo báo nhầm trên ứng dụng mới. Việc đo độ nhạy trên mã độc giữ riêng, chất lượng từng mệnh đề và độ ổn định ba lần cần bộ thử cùng đáp án riêng. Sau lần mở kết quả đầu tiên, mọi thay đổi dựa trên hai tệp này đều là công việc phát triển.
