# Kiểm độ ổn định từ một lượt trong lịch sử

Để trả lời câu hỏi “chạy ba lần có ra cùng nhận định không?”, chọn một lượt trong **Lịch sử → Chấm báo cáo → Độ ổn định từ lượt đang xem → Kiểm ba lượt liên tiếp**. Web đọc lượt đang xem và hai lần thử kế tiếp trên cùng tệp trong nhật ký của máy. Nếu có tên khác cùng SHA-256 đã đăng ký trong cấu hình của lượt, phép so cũng tính lần thử đó. Mỗi hàng cho biết mã lượt, trạng thái, verdict và các mã băm để đối chiếu.

Trên bản Git, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`, mở [StealerLab](http://127.0.0.1:4180), vào **Đánh giá → Độ ổn định qua ba lần thử liên tiếp**. Chọn một trong bốn bộ nhật ký. Mở **Tra mã câu qua ba lượt** để xem câu nào xuất hiện một, hai hoặc cả ba lần. Trên máy có báo cáo tương ứng, bấm mã câu để mở nhận định và xem đoạn công cụ đã trả về cho lượt đó.

## Kết quả kiểm trên máy lab

| Tệp và điểm bắt đầu | Ba lần thử liên tiếp | Kết quả |
|---|---|---|
| PythonStealer · `20261128T073934_730537f9` | 32, 35 và 31 câu được giữ | 28/40 nhận định trùng (70%). Có 10 nhận định xuất hiện đúng một lần, 2 nhận định xuất hiện đúng hai lần. Verdict `suspicious` cả ba, đúng 0/3 so với nhãn độc của bộ phát triển. |
| PythonStealer · `20261128T085636_4eaac445` | Hai báo cáo hoàn tất, lượt thứ ba dừng sớm | Chưa có điểm ổn định cho cả bộ ba. |
| AgentTesla · `20261128T001144_4a8326ca` | Lượt ở giữa đổi cấu hình để đối chứng bộ xếp hạng | Chưa có điểm cho ba lần thử liên tiếp này. Đợt nghiên cứu bộ xếp hạng có bảng riêng đối chiếu các lượt cùng cấu hình. |
| Instaloader · `20261129T061320_259e32c5` | Mỗi lượt giữ 4 câu | 3/5 nhận định trùng (60%). Cả ba để verdict bỏ ngỏ, đúng 0/3 trên tệp đối chứng lành. |

Trên PythonStealer, cả 28 nhận định lặp lại đều dẫn ít nhất một đoạn có cùng nội dung gốc và cùng số dòng trong cả ba lượt. Xét toàn bộ các đoạn mà báo cáo dẫn, có 52/57 đoạn gốc trùng (91,23%). Nếu còn đòi hỏi mã băm của **toàn bộ đầu ra công cụ** giống nhau, kết quả là 0/161. Đầu ra bộ giải mã trong mỗi lượt chứa mã chứng cứ cha riêng; ở ba lượt này, ba mã cha khác nhau cùng trỏ đến một mã băm đầu ra cha. Mã băm đoạn gốc cho phép người chấm đối chiếu đúng phạm vi của đoạn đang xem.

Trong 307 lần dẫn trên ba báo cáo PythonStealer, 291 lần khớp nguyên văn dòng gốc từ VM. 16 lần chỉ khớp bản đã xử lý cho model. Các số này tính cả khi nhiều câu dẫn cùng đoạn. Với Instaloader, cả 12 lần dẫn đều khớp dòng gốc, và cả 4/4 đoạn xuất hiện trong ba báo cáo. Người chấm vẫn cần kiểm xem đoạn có thực sự hỗ trợ ý nghĩa của câu. [Ví dụ một câu có ba trích dẫn](CHAM_NHAN_DINH_ASPNET.md)

## Cách tính và tái lập

- Kiểm chuỗi băm của từng nhật ký, so bản ghi kết thúc với báo cáo riêng, rồi đối chiếu SHA-256 tệp, model, phiên bản mã, cấu hình, danh tính VM và danh mục công cụ mà VM khai báo. Khi thiếu lượt hoàn tất, thiếu xác nhận cô lập hoặc phát hiện điều kiện khác nhau, web hiện lý do. Danh mục công cụ phản ánh dữ liệu dịch vụ VM trả về trong lần chạy.
- Tử số là số khóa nhận định có trong cả ba báo cáo, mẫu số là số khóa từng xuất hiện ít nhất một lần. Mỗi khóa chỉ được đếm một lần trong mỗi báo cáo. Hành vi và quan sát dùng loại cùng nguyên văn câu đã bỏ khoảng trắng hai đầu. IOC dùng giá trị, ATT&CK dùng mã kỹ thuật. Ba lượt cùng có tập rỗng cho kết quả chưa xác định. Mục tiêu trên slide là 80%.
- Một đoạn gốc được so bằng tên công cụ, số dòng đầu/cuối và nội dung của mọi dòng trong khoảng, dưới cùng SHA-256 tệp. Nếu thiếu dòng để kiểm, web để trống tỷ lệ tương ứng. Việc kết luận hai câu diễn đạt khác nhau có cùng ý cần một phép chấm ngữ nghĩa riêng.
- Bản trong Git công bố mã băm, mã câu, kết quả so và vị trí theo lượt. Bản ghi đầy đủ ở máy giữ nhật ký. Nhãn lành/độc chỉ được ghép theo SHA-256 từ danh mục có sẵn khi hiển thị kết quả. Với tệp mới chưa có nhãn, vẫn có thể đo tính lặp lại sau ba lượt hợp lệ.

```powershell
.\.venv\Scripts\python.exe -m eval.consecutive_runs
.\.venv\Scripts\python.exe -m eval.consecutive_runs --verify-private
.\.venv\Scripts\python.exe -m eval.consecutive_runs 20261128T073934_730537f9
```

Lệnh đầu tính lại bốn bảng trên bản Git. Hai lệnh sau dùng nhật ký thật trên máy lab. Các số liệu trên mô tả những phiên bản và tệp đã nêu; việc nghiệm thu phiên bản trình diễn cuối vẫn cần các lượt mới trên cả .NET và PyInstaller. [Hồ sơ để tính lại](../deliverables/real-demo-evidence/consecutive-runs.json)
