# Điều tra tệp do người trình bày chọn

Giảng viên hoặc thành viên nhóm có thể chọn một tệp .NET hoặc PE đóng gói bằng PyInstaller đã có trong VM. Đầu vào của web gồm tên tệp và SHA-256. Nhãn mong đợi chỉ dùng khi chấm sau lượt chạy.

## Chạy trên máy đã cài lab

1. Mở PowerShell tại thư mục dự án trên Windows. Chạy `.\scripts\Start-Web.ps1` rồi mở [phòng phân tích](http://127.0.0.1:4180). Lệnh khởi động Ollama, VM, đồng bộ công cụ và kiểm tra kết nối host-only. [Cài đặt trên máy thành viên](TEAM_SETUP.md)
2. Với tệp đã có trong `/opt/stealer-lab/samples` của VM, mở **Thêm tệp đang ở trong VM**. Nhập tên tệp và SHA-256 từ nguồn cấp. Bấm **Kiểm tệp trong VM**. Nếu tệp đã thuộc danh mục tích hợp thì chọn trực tiếp ở **Mẫu trong VM**.
3. Khi web xác nhận SHA-256, bấm **Chạy điều tra**. Ở **Nhật ký**, theo dõi mã lượt mới, công cụ đã gọi và trạng thái. Mở **Nhận định** để đọc từng câu kèm dẫn chứng. Khi một lượt dừng sớm, nhật ký giữ lại các hành động đã thực hiện.
4. Khi trình bày một ca stealer, trong **Bản đồ chứng cứ** hãy mở cả một cạnh có bằng chứng và một cạnh còn thiếu bằng chứng. Trên máy lab, hồ sơ PythonStealer `20261128T144150_b8974286` có hai lời gọi ghi liền kề nhưng nhận giá trị từ hai nguồn khác nhau. [Hướng dẫn mở đúng các dòng và xem phần còn thiếu](TU_XU_LY_DEN_GHI_TEP.md)
5. Sau buổi demo, bấm **Tắt lab** và chờ PowerShell xác nhận. Để xem lại, dùng `.\scripts\Start-Web.ps1 -HistoryOnly`. Phiên này dùng dữ liệu đã lưu và đóng bằng Ctrl+C trong PowerShell.

## Hai tệp đối chứng

| Tệp trong VM | Nguồn và căn cứ đối chiếu | Số byte | SHA-256 |
|---|---|---:|---|
| `clean_ytdlp_20240806.bin` | yt-dlp.exe 2024.08.06, mã băm khớp danh sách nhà phát hành | 19.170.563 | `468a6f8bf1d156ad173e000a40f696d4fbd69c5aa7360229329b9063a388e7d0` |
| `clean_ms_aspnet_regbrowsers.bin` | Tiện ích .NET Framework64 của Windows, khớp bản trên máy lab có chữ ký catalog Microsoft Windows hợp lệ | 38.968 | `a40dbc0d0d134a0095142008ad8d28d77b6491a14a737ed4d1baa856db4fdae8` |

Hai tệp trên đã tham gia tập YARA của nhóm. Chúng dùng để kiểm đường đi của tệp đầu vào và đo verdict trên phần mềm lành. Bộ I/J trên slide là mẫu stealer .NET 5.632 byte và mẫu PyInstaller khoảng 8 MB. [Bản phát hành yt-dlp](https://github.com/yt-dlp/yt-dlp/releases/tag/2024.08.06) · [Bảng SHA-256 chính thức](https://github.com/yt-dlp/yt-dlp/releases/download/2024.08.06/SHA2-256SUMS) · [Danh mục nguồn của tập đối chứng](../eval/corpora/real-yara-development-v3.json)

Trên VM mới, nếu muốn dùng lại **một trong hai tệp lành**, lấy đúng bản phát hành hoặc bản Windows tương ứng, kiểm SHA-256 rồi chép tệp đó vào thư mục mẫu trong VM với tên ở bảng. Máy Windows khác phiên bản có thể có SHA khác. Khi đó dùng tên riêng và mã băm của bản đã xác minh. Nếu phục dựng nguyên bộ sạch đã khóa của nhóm, quy trình gốc dùng [thu các tệp Windows có chữ ký](../scripts/prepare_clean_challenge.ps1), [khóa danh mục](../scripts/lock_clean_challenge.py) và [nhập bộ đã khớp vào VM](../scripts/import_clean_challenge.py).

## Điều gì quyết định bước tiếp theo?

Khi tiếp nhận, bộ điều phối đọc đủ các trang kết quả pefile từ VM, kiểm thứ tự dòng, SHA-256 đầu ra và danh tính tệp. Nó đăng ký tên và mã băm trong SQLite riêng của máy. Khi bắt đầu điều tra, agent yêu cầu VM kiểm lại tệp. Trong các lượt dưới đây, model nhận bí danh `case.bin`. Ở yt-dlp, trường báo dấu PyInstaller nằm ở trang thứ hai. VM trích trường định dạng từ bản kết quả đầy đủ trước khi phân trang. Nhờ vậy agent đi tiếp được tới công cụ mở gói và đọc bytecode. Với tiện ích Microsoft, VM xác định PE .NET và ILSpy đọc assembly.

Mở **Đánh giá → Tệp do người dùng chọn trong VM**, chọn một mã lượt để xem các lựa chọn mà bộ điều phối cho phép, hành động khớp JSON Qwen và số thứ tự sự kiện VM trả về. Trong 35 lần gọi VM, có 7 bước chỉ được phép chọn một hành động, cả 7 ở lượt .NET. 28 bước còn lại có từ hai hành động trở lên. Bảy bước bắt buộc vẫn được tính vào chi phí gọi công cụ.

| Tệp và lượt | RAM trống thấp nhất | Phản hồi Qwen / lần gọi VM | Thời gian | Kết quả |
|---|---:|---:|---:|---|
| yt-dlp, `20261129T110555_99fbbfa3` | 166 MiB | 6 / 6 | 70,2 giây | Dừng vì RAM, 0 nhận định, verdict bỏ ngỏ |
| aspnet_regbrowsers, `20261129T110710_03ee2386` | 383 MiB | 36 / 17 | 302,1 giây | Hoàn tất, 8 nhận định cần duyệt, verdict bỏ ngỏ |
| yt-dlp chạy lại, `20261129T111455_79244c59` | 213 MiB | 12 / 12 | 191,9 giây | Dừng vì RAM, 0 nhận định, verdict bỏ ngỏ |

Hai lượt đầu khởi chạy từ web, lượt lặp khởi chạy qua cùng API của web. Ngưỡng dừng ở cả ba là 256 MiB RAM trống trên máy thật. Theo quy ước bắt buộc kết luận lành hoặc độc, verdict đúng **0/2 tệp ở lần đầu**. Cả ba phép quét YARA sau phân tích đều không khớp. Tám nhận định .NET đã được đối chiếu với mã IL bằng một bộ đọc thứ hai trong VM. [Kết quả từng câu và vai trò của 12 khoảng trích](CHAM_NHAN_DINH_ASPNET.md)

Trên bản Git, chạy `python -m eval.vm_input_runs` để tính lại bảng từ bản trích đã công bố. Trên máy giữ nhật ký gốc và cơ sở dữ liệu đăng ký, thêm `--verify-private` để kiểm chuỗi băm, phản hồi Qwen, từng trang pefile và kết quả YARA. [Dữ liệu của ba lượt](../deliverables/real-demo-evidence/vm-input-runs.json)
