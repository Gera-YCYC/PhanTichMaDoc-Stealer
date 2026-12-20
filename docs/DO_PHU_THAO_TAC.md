# Đối chiếu bằng chứng từ 27 truy vấn cố định ngày 20/12/2026

## Kiểm tra bổ sung hai lời gọi .NET ngày 20/12

Trong báo cáo Gomorrah `20261220T130226_4ac86491`, Qwen loại C6 và C8. Mỗi câu chứa một ý có chứng cứ về đối số của lời gọi và một ý vượt quá chứng cứ về kết quả xử lý. Nhóm đã cho agent đề xuất riêng ý thứ nhất dựa trên cây cú pháp. Mở **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Kiểm chứng đối số ghi tệp → Gomorrah · Kiểm lại lời gọi trong các câu đã loại**. Máy có nhật ký gốc mở được cả C6 và C8. [Biên nhận phép kiểm riêng](../deliverables/real-demo-evidence/field-argument-20261220.json)

| Câu gốc bị loại | Mục tham chiếu | Dòng xác định nguồn và bảng | Dòng đọc và sử dụng biến | Quyết định khi duyệt riêng |
|---|---|---|---|---|
| C6 | `opera-decrypt-call` | 1055, 1056 | 1069, 1070 | Giữ mô tả lời gọi |
| C8 | `chrome-decrypt-call` | 1103, 1104 | 1117, 1118 | Giữ mô tả lời gọi |

VM kiểm tra cùng đối tượng đọc, kết quả gán trực tiếp cho một biến cục bộ và đối số trong câu lệnh khai báo kế tiếp ở cùng khối. Bộ phân tích từ chối các trường hợp gán lại biến, dùng đối tượng khác, truyền tham chiếu hoặc đổi phạm vi. Qwen nhận đề xuất giới hạn ở quan hệ đối số và bốn trích dẫn cho mỗi vị trí. Cơ chế bên trong hàm và kết quả lúc chạy còn bỏ ngỏ. [Kiểm tra cú pháp](../vm_tools/table_access.py) · [Đưa thao tác vào vòng duyệt](../stealer_agent/operation_assertions.py)

**Kết quả trên cùng 27 truy vấn.** Hai đợt thu đều gọi VM 34 lần. Lần đầu chỉ có 25 thao tác Python và 24 thao tác .NET vì danh sách thao tác của tệp đã chạm giới hạn. Lần sau VM dành riêng tối đa 8 vị trí cho quan hệ bổ sung bên cạnh 60 thao tác chính trên mỗi nguồn .NET. Từng truy vấn vẫn bị giới hạn 8 thao tác. Các quan hệ bổ sung chỉ dùng dòng đã được chọn. Phép đối chiếu xác nhận nội dung và trích dẫn của 49 thao tác cũ trùng nhau giữa hai đợt. Có thêm 2 quan hệ .NET, nâng tổng lên **51**. [Giới hạn trích xuất](../vm_tools/operation_facts.py) · [Chọn theo truy vấn](../vm_tools/operation_selection.py)

**Điều kiện chạy.** Hai lần nạp mô hình đầu gặp lỗi cấp phát bộ nhớ CUDA_Host trước phản hồi đầu tiên. Sau khi VM lưu đủ kết quả, nhóm đóng lab và khởi động riêng Ollama của dự án. Qwen3 8B duyệt 25/25 thao tác Python và 26/26 thao tác .NET, cùng 8 nhận định liên kết. Đợt hoàn tất có 22 phản hồi, 16.722 token vào, 814 token ra và 107,726 giây suy luận. Biên nhận chứa mã băm cả hai lần thu và ba lần duyệt. Lần thử này dùng truy vấn ngày 14/12 để đối chiếu khả năng trích xuất. Điểm toàn trình trên ba báo cáo 20/12 vẫn là 44/76 mục đúng, F1 71,54%. Trong vòng tự chọn truy vấn tiếp theo, Qwen tìm được hai ý này nhưng bộ lọc trích dẫn loại cả hai. [Kết quả toàn trình và bản sửa](DOI_CHIEU_LOI_GOI.md) [Báo cáo toàn trình](DOI_CHIEU_GHI_TEP.md)

Chạy từ thư mục gốc sau khi kích hoạt môi trường Python. Lệnh đầu kiểm tra biên nhận công khai. Lệnh thứ hai dành cho máy có đủ nhật ký gốc, đối chiếu từng thông điệp, phản hồi và trích dẫn với đúng mẫu và hai câu đã loại.

```powershell
python -m eval.operation_window public --field-use
python -m eval.operation_window verify --field-use
```

## Kết quả nhóm có thể trình bày

Trên hai mẫu công khai, giới hạn cũ cho 39 thao tác đủ điều kiện duyệt. Bản mới giữ đủ 39 thao tác cũ và thêm 10 thao tác từ các dòng mà VM đã trả về. Có 11 trong 27 truy vấn nhận thêm thao tác. Qwen3 8B duyệt cả 49 thao tác và 8 nhận định liên kết. Các số này đo **khả năng lấy và trình bày chứng cứ**. Độ đúng của câu cần đối chiếu với đáp án độc lập.

Trong web, chọn **Đánh giá → Độ phủ bằng chứng · 4 và 8 thao tác**. Mở tên từng mẫu để xem vị trí gọi, các khoảng dòng Qwen đã duyệt và mã mục tham chiếu. [Biên nhận tổng hợp](../deliverables/real-demo-evidence/operation-window-20261220.json)

| Mẫu | Lượt VM | Tìm kiếm | Truy vấn có thêm thao tác | Trước | Sau | Nhận định liên kết được giữ |
|---|---:|---:|---:|---:|---:|---:|
| PythonStealer | 17 | 12 | 8 | 21 | 25 | 6 |
| Gomorrah | 17 | 15 | 3 | 18 | 24 | 2 |
| Tổng | 34 | 27 | 11 | 39 | 49 | 8 |

Mỗi dòng trong cột trước và sau đếm các thao tác phân biệt sau khi kiểm tra nguồn và loại phần trùng. Một thao tác có thể xuất hiện ở nhiều lượt tìm. Python có một lỗi ở bước dịch ngược, giống lượt gốc. VM dùng kết quả phân rã bytecode và đọc hằng tĩnh để tiếp tục. Nhánh .NET hoàn tất 17 lượt gọi.

## Vì sao cần kiểm tra từng liên kết

Một bằng chứng cho phép nói rằng mã dùng đường dẫn trả về từ hàm tạo bản nén làm đối số đính kèm. Muốn khẳng định dữ liệu đã ghi xuất hiện trong bản nén, nhóm còn phải chứng minh sự hiện diện của tệp ở thời điểm nén. Agent giữ cạnh ghi → nén ở mức chưa đủ chứng cứ. Phân tích này cũng chưa xác nhận thư được gửi thành công.

Phần kiểm tra đối số bám các vai trò trong chứng cứ VM đã xác thực. Hai vị trí gọi được trích riêng để tránh lấy phần xen giữa bị che. Khi xác minh đường từ xử lý sang ghi, agent lấy thêm phần khai báo hàm trong phạm vi đã truy xuất nếu liên kết lời gọi đầy đủ. Mỗi nhận định dùng tối đa 6 đoạn, tổng tối đa 4.600 ký tự cho các trích dẫn bổ sung. Trong báo cáo 50 câu, bộ duyệt chừa chỗ cho các đề xuất liên kết hành vi trước khi chia ngân sách cho thao tác riêng và URI.

## Sáu mục cần chấm lại

Dùng 37 mục bị bỏ sót của bản 14/12 làm danh sách kiểm tra. Một mục đủ dòng khi **một câu được giữ** chứa mọi vị trí mà hồ sơ tham chiếu yêu cầu. Phép so sánh chỉ xét hai bước duyệt thao tác và liên kết. Khi so với kết quả hai bước này đã qua lọc ở báo cáo cũ, số mục đủ dòng tăng từ 2 lên 8. Hai mục đã đủ dòng từ trước là `opera-open` và `chrome-open`. Cả hai vẫn bị chấm thiếu trên bản cũ, cho thấy cần đọc cả ý nghĩa câu.

| Mục có thêm trích dẫn | Dòng tham chiếu | Điều cần đối chiếu khi chấm |
|---|---|---|
| PY24-A16 | 116–124, 299, 308 | Tên kết quả trả về và đối số nội dung của hàm ghi |
| PY24-A20 | 90, 96–102 | Đối tượng thông điệp và phần đính kèm |
| PY24-A21 | 90, 102–103 | Có phải chính thông điệp đó được tuần tự hóa |
| PY24-A26 | 82, 96–103, 276–286, 315, 323 | Đường dẫn trả về và đối số đính kèm có cùng ràng buộc |
| opera-origin_url | 1056, 1067 | Tên trường và đối tượng đọc tương ứng |
| chrome-origin_url | 1104, 1115 | Cùng tên trường nhưng nguồn dữ liệu khác |

Trong lượt truy vấn cố định, rà kỹ thuật cho thấy 5/6 mục khớp nghĩa. A16 thiếu tên biến và đầu ra. Ở lượt ReAct tự chọn truy vấn sau đó, agent nêu rõ A16, A17 và A26 cùng hai trường địa chỉ gốc. Báo cáo vẫn thiếu A20 và A21. Kết quả sau duyệt là 44/76, recall 57,89% và F1 71,54%. Nhóm cần người chấm độc lập kiểm lại cả hai phép đo. [Đối chiếu hai phạm vi](DOI_CHIEU_GHI_TEP.md)

## Điều kiện đo và giới hạn

- **Đầu vào cố định.** Lấy chuỗi hành động của hai lượt `20261214T060220_7bc19f8f` và `20261214T061037_e2de6870`. Kiểm tra SHA-256 nhật ký và mẫu rồi gọi lại đúng các công cụ tĩnh được phép. Mỗi lần khởi động VM có bộ ID mới, do đó phải lấy lại kết quả ở những bước trước. Lần thử tra trực tiếp bằng ID cũ đã bị từ chối.
- **Đối chiếu hai phiên.** Đầu ra bộ đọc hằng Python có ID của lần phân rã trong dòng đầu. Kiểm tra riêng ID trên dòng đó, từng dòng của kết quả tìm, các nhóm dòng, mô hình truy vấn, liên kết hàm, bốn vị trí đầu và nội dung từng nhận định cũ. Khoanh vùng theo các dòng thực nhận trong 27 truy vấn.
- **Giới hạn.** Tối đa 4 thao tác đầu dùng ngân sách dòng như cũ. Từ vị trí 5 đến 8, mọi dòng của lời gọi và phụ thuộc phải có sẵn. Tổng chi phí dòng vẫn tối đa 4.000 đơn vị. Worker bỏ bớt phần bổ sung nếu sát trần truyền 100.000 byte. Agent kiểm tra riêng từng nhóm tối đa 4 thao tác với Qwen.
- **Máy thật và VM.** Phiên lab đã đối chiếu 93 tệp nguồn, 117 đầu vào đăng ký, 15 công cụ, VM cô lập. Đóng VM sau khi thu bằng chứng. Máy thật chỉ đưa đặc trưng qua bộ lọc tới Qwen3 8B cục bộ. Cấu hình nằm tại [host.web.example.json](../config/host.web.example.json).
- **Tài nguyên.** Lượt duyệt đầu dừng sau 4 phản hồi vì RAM khả dụng xuống dưới 256 MiB. Lượt thứ hai gặp lỗi khởi tạo CUDA. Lượt thứ ba dùng lại đầy đủ dữ liệu VM và chạy từ đầu, với 21 phản hồi, 15.865 token đầu vào, 794 token đầu ra, tổng độ trễ suy luận 99,939 giây, RAM trống trước mỗi lượt tối thiểu 924.049.408 byte, VRAM quan sát tối đa 4.206.582.824 byte. Các số này chỉ tính lượt duyệt hoàn tất.
- **Phạm vi.** 27 truy vấn lấy từ nhật ký cũ, không đo khả năng tự chọn truy vấn mới. Hai thay đổi về số thao tác và trích dẫn cùng áp dụng ở lượt duyệt. Đợt chạy đầy đủ đã đo kết luận sau lọc. Cần kiểm tiếp độ ổn định và chất lượng trên tập giữ riêng.

## Kiểm tra lại

Từ thư mục gốc với Python của dự án, máy nhóm kiểm tra cấu trúc và các mốc công khai bằng lệnh dưới đây.

```powershell
.\.venv\Scripts\python.exe -m eval.operation_window public
```

Máy có nhật ký gốc dùng lệnh sau để kiểm chuỗi băm, dựng lại từng yêu cầu đã lọc, so khớp nội dung phản hồi và tái tính các dòng tham chiếu. Lệnh này đọc dữ liệu cục bộ.

```powershell
.\.venv\Scripts\python.exe -m eval.operation_window verify
```

Để thực hiện phép đo mới trên máy lab đã có nhật ký gốc, dùng một tên mới cho mỗi đợt. Sau khi web báo VM sẵn sàng, chạy riêng hai dòng đầu để thu bằng chứng trong VM. Có thể đóng lab bằng nút dừng rồi bật riêng Ollama dự án trước `review` như dưới đây. Tệp đầu ra nằm tại `private/operation-window/<tên đợt>/review-1/summary.json`. Số lần thử giúp lưu đủ các lần lỗi.

```powershell
$dotDo = Get-Date -Format 'yyyyMMdd-HHmmss'
.\.venv\Scripts\python.exe -m eval.operation_window collect --study $dotDo
# Sau khi đóng lab và xác nhận đã dừng VM cùng Ollama của dự án
.\scripts\Start-LocalModel.ps1 -PromptCacheMiB 0
# Đợi Ollama hoàn tất nhận diện GPU rồi chạy khối bên dưới
try {
    .\.venv\Scripts\python.exe -m eval.operation_window review --study $dotDo --attempt 1
    if ($LASTEXITCODE) { throw 'Kiểm tra nhật ký lượt duyệt.' }
    .\.venv\Scripts\python.exe -m eval.operation_window report --study $dotDo --attempt 1
} finally {
    .\scripts\Stop-LocalModel.ps1
}
```
