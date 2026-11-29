# Qwen có đọc đúng khai báo lớp trong bytecode?

Một lệnh `CALL` trong bytecode Python có thể tham gia tạo lớp ngay lúc khai báo. Nếu đọc nhầm một lớp cha thành hàm được chương trình gọi, báo cáo dễ gán thêm hành vi. Phép kiểm dưới đây dùng thư viện chuẩn CPython có mã nguồn của chính nhà phát hành để xác định lớp nào thực sự được khai báo ở mỗi vị trí.

## Dữ liệu và cách lấy đáp án

Nhóm đã khóa danh sách năm mô-đun, bộ đọc ban đầu, công cụ pycdas và cách đếm trước phép đo ở commit `c1507aa`. Hai gói tải từ PSF có SHA-256 khớp digest ghi trong tài liệu Sigstore của từng gói. Việc xác minh chữ ký và chuỗi chứng thư nằm ngoài phép đối chiếu digest này. [Kế hoạch đã khóa](../eval/corpora/cpython-class-sites-v1.json) · [Trang phát hành của Python](https://www.python.org/downloads/release/python-31210/)

| Gói CPython 3.12.10 | Byte | SHA-256 |
|---|---:|---|
| Windows embeddable amd64 | 11.133.606 | `4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3` |
| Mã nguồn tar.xz | 20.520.960 | `07ab697474595e06f06647417d3c7fa97ded07afc1a7e4454c5639919b46eaea` |

VM đọc năm tệp .pyc có sẵn trong gói Windows. pycdas phân rã tệp. Một tiến trình khác dùng trình biên dịch CPython để kiểm mã nguồn tái tạo được code object, bảng vị trí và bảng ngoại lệ của bytecode đã phát hành. VM chỉ biên dịch và đọc cấu trúc. Các mô-đun đích không được thực thi. Với Python 3.12.3 mặc định trong Ubuntu, cả 5 mô-đun đều không đủ điều kiện chấm. Sau khi dựng trình biên dịch 3.12.10 trong thư mục tạm của VM, cả 5 khớp ở mức tối ưu 2. [Biên bản lần đầu](../deliverables/real-demo-evidence/cpython-class-compiler-mismatch.json)

Với mỗi `CALL`, phép đối chiếu giữ số thứ tự code object, tên định tính, offset và bốn tọa độ dòng/cột trong nguồn. Nếu tọa độ khớp duy nhất với một khai báo lớp hoặc một lời gọi trong cây cú pháp, phép đo mới tính vị trí vào mẫu số tương ứng. Có 33/876 vị trí chưa xác định được nhãn theo quy tắc này. Không có vị trí nào trong số 33 được bộ đọc khẳng định là khai báo lớp. [Biên nhận từng vị trí](../deliverables/real-demo-evidence/cpython-class-sites.json)

## Bộ kiểm lệnh trong VM

| Mô-đun | Số CALL | Nhận đúng khai báo trước sửa | Sau sửa |
|---|---:|---:|---:|
| collections/__init__ | 404 | 10/10 | 10/10 |
| contextlib | 119 | 11/18 | 18/18 |
| fractions | 196 | 1/1 | 1/1 |
| queue | 73 | 4/6 | 6/6 |
| textwrap | 84 | 0/1 | 1/1 |

Bản cũ bỏ sót năm lớp không ghi lớp cha tường minh và năm lớp có nhiều lớp cha. Bản sửa kiểm toán hạng nạp tên, thứ tự lớp cha, số đối số của CALL và tên được lưu. Cả hai bản đều nhận đúng 26/26 khai báo có một lớp cha tường minh và không nhận nhầm trong 807 lời gọi thông thường. Trong 807 lời gọi có 22 vị trí gọi trực tiếp một tên trùng tên lớp đã khai báo trong mô-đun. So lại bản cũ trên cùng 876 vị trí cho kết quả giống lần đo trước khi sửa. Lần chạy lại trong VM với compiler cùng bản cũng tái tạo toàn bộ biên nhận ghép cặp.

## Hai mươi phản hồi của model cục bộ

Chọn cả 10 vị trí bộ đọc mới nhận thêm. Ở mỗi phương án, Qwen3 8B nhận đúng một yêu cầu cho mỗi vị trí, cùng thứ tự, schema, seed 42, temperature 0, ngữ cảnh 4.096. Nội dung gửi là chỉ dẫn chung, số dòng cần đọc và các dòng pycdas. Bộ điều phối chọn nhánh câu hỏi chuyên về khai báo lớp. Đáp án AST và danh sách tên lớp cha đã phân tích nằm ngoài thông điệp gửi Qwen. Mỗi phản hồi phải khớp cả loại quan hệ, tên và danh sách lớp cha đúng thứ tự. Chỉ khi khớp bộ kiểm mới cho đề xuất câu mô tả. Khi chạy agent đầy đủ, câu còn qua bước duyệt báo cáo.

| Dòng gửi Qwen | Khớp nguồn | Token vào / ra | Tổng thời gian chờ 10 câu |
|---|---:|---:|---:|
| Cửa sổ quanh CALL, tối đa 31 dòng | 3/10 | 7.984 / 308 | 46,32 giây |
| Từ lệnh tạo lớp đến lệnh lưu tên | 8/10 | 3.374 / 294 | 37,65 giây |

Cửa sổ rộng có lúc chứa ba khai báo liên tiếp. Ở dòng 1688 trong bản phân rã queue, Qwen trả lời Full khi câu hỏi trỏ tới Queue. Khi thu hẹp đoạn, model nhận đúng Queue. Hai câu vẫn sai là _GeneratorContextManagerBase và _BaseExitStack. Cả hai nguồn đều không ghi lớp cha, nhưng Qwen trả lại chính tên lớp làm cha. Bộ kiểm loại hai câu. Một lần hỏi trên mỗi đoạn chưa đo được độ ổn định. Thứ tự chạy hai phương án cố định cũng ảnh hưởng việc so thời gian. [Câu trả lời cửa sổ rộng](../deliverables/real-demo-evidence/cpython-class-model.json) · [Câu trả lời với đoạn thu hẹp](../deliverables/real-demo-evidence/cpython-class-model-focused.json)

Cả năm mô-đun đều thuộc cùng bản phát hành sạch. Mười đoạn đã được dùng để phát triển cách chiếu dòng. Phép đo kiểm riêng bộ đọc và phản hồi cho câu hỏi có tiêu điểm xác định sẵn. Khả năng agent tự tìm đến vị trí đó, chứng minh dữ liệu đi đến kênh gửi, và kết luận lành/độc cần đo trong lượt điều tra đầu–cuối. [Điểm hiện có trên mẫu stealer](CHAM_BA_MAU_WEB.md)

## Mở bằng chứng và tái lập

1. Tại thư mục dự án, chạy `.\scripts\Start-Web.ps1 -HistoryOnly`. Mở **YARA → Quét hai bản phát hành giữ riêng → Kiểm khai báo lớp bằng nguồn CPython 3.12.10**. Chọn phương án, bấm **Xem các dòng gửi Qwen** rồi mở nguồn của mô-đun ở đường dẫn cùng hàng. Bảng này dùng được trên bản Git chỉ có biên nhận.
2. Để tính lại từ Git, chạy ba lệnh bên dưới bằng Python của dự án. Bộ kiểm dựng lại thông điệp, so hash của schema và thông điệp, rồi chấm lại JSON gốc của Ollama.

```powershell
.\.venv\Scripts\python.exe -m eval.cpython_class_study
.\.venv\Scripts\python.exe -m eval.cpython_model_cards
.\.venv\Scripts\python.exe -m eval.cpython_model_cards --arm builder
```

3. Để đọc lại hai gói PSF trong VM, chuẩn bị lab theo hướng dẫn nhóm, có GCC, make, header libc trong VM. Bật lab, đồng bộ nguồn bằng `.\.venv\Scripts\python.exe scripts/sync_vm.py` rồi chạy `.\.venv\Scripts\python.exe -m eval.cpython_class_study --verify-vm`. Máy thật tải hoặc dùng lại hai gói đã ghim. VM dựng compiler trong thư mục tạm (khoảng 400 MB cho cây build), tự dọn khi xong. Có thể đưa đường dẫn compiler khớp bản trong VM bằng `--guest-python`. Lệnh so lại toàn bộ biên nhận và giữ nguyên tệp kết quả trong Git. [Chuẩn bị máy thành viên](TEAM_SETUP.md)
4. Để có phản hồi **mới** từ cùng Ollama đang bật, chạy `.\.venv\Scripts\python.exe -m eval.cpython_model_cards --arm builder --collect evidence/local/cpython-model-new.json`. Dùng tên tệp mới cho mỗi lần. Thay `builder` bằng `window` để thử cửa sổ rộng. Khi xong chạy `.\scripts\Stop-Lab.ps1` nếu lab được bật bằng PowerShell, hoặc bấm **Tắt lab** trong phiên web quản lý lab.
