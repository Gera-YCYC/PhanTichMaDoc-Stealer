# StealerLab — Đồ án Phân tích mã độc

**Tiến độ ngày 30/11/2026.** Nhóm đã đạt mốc buổi 4 và buổi 6. Ba mẫu đều có nhật ký, kết luận độc/lành đúng 0/3. [Bảng đối chiếu với goal và phần trình bày cho giảng viên](docs/TIEN_DO_2026-11-30.md)

Muốn xem cùng một bản agent xử lý hai định dạng và một tệp lành, mở **Đánh giá → Ba mẫu chạy cùng bản agent**. Cả ba lượt có nhật ký thực. Bảng ghi số lần gọi Qwen, lỗi công cụ, tài nguyên và verdict so với nhãn của từng tệp. [Mã lượt và cách chạy lại](docs/BA_MAU_CUNG_PHIEN_BAN.md)

Để kiểm tiêu chí ổn định ≥ 80% của giảng viên, chọn một lượt trong **Lịch sử → Chấm báo cáo → Độ ổn định từ lượt đang xem**. Trên bản Git, xem bốn ví dụ ở **Đánh giá → Độ ổn định qua ba lần thử liên tiếp**. [Cách đọc nhận định, dẫn chứng và verdict qua ba lượt](docs/SO_BA_LUOT_LIEN_TIEP.md)

Để xem một ví dụ chấm từng câu, vào **Đánh giá → Tệp do người dùng chọn trong VM** và mở tám nhận định về tiện ích .NET. Với hồ sơ trên máy lab, mục **Chấm báo cáo** cho phép chuyển sang các câu dẫn cùng dòng. [Đối chiếu đoạn ILSpy, mã IL và phản hồi Qwen](docs/CHAM_NHAN_DINH_ASPNET.md)

Muốn demo bằng một tệp do người xem chọn, mở **Thêm tệp đang ở trong VM** để xác minh tên và SHA-256 trước khi chạy. Muốn kiểm nguồn gốc từng bước, mở **Đánh giá → Tệp do người dùng chọn trong VM**. [Hướng dẫn chạy và kết quả thật trên hai tệp đối chứng](docs/NHAP_TEP_VM.md)

StealerLab là đồ án phân tích tĩnh stealer .NET/Python bằng agent ReAct. Trên Windows, người dùng mở web cục bộ và Qwen3 8B chọn phép tìm tiếp theo. VM Ubuntu giữ mẫu, chạy các công cụ đọc tĩnh và trả đặc trưng có tọa độ nguồn. Khi thiếu bằng chứng cho một đường nối, bản đồ giữ trạng thái chờ kiểm tra.

## Demo trực tiếp

Ở **Đánh giá → EMBER2024 · .NET gộp theo SHA**, chọn một tệp để xem đặc trưng capa nào Qwen được đọc và ID nào nó dẫn. Thử nghiệm trên 20 tệp giữ riêng có nhãn từ nguồn công khai cho thấy xếp hạng tăng số câu trả lời có dẫn ID từ 9 lên 15, trong khi cả hai nhánh vẫn đạt 0/20 verdict lành/độc đúng. [Nguồn dữ liệu, cách train, lỗi đọc dữ liệu đã tìm ra và kết quả](docs/DOC_CAPA_EMBER.md)

Trong PowerShell ở thư mục dự án đã cài, chạy `.\scripts\Start-Web.ps1`, mở [web trên máy thật](http://127.0.0.1:4180) rồi chọn mẫu và bấm **Chạy điều tra**. VM đọc mẫu. Ollama trên máy thật chỉ nhận phần đặc trưng do bộ điều phối chuyển tới. Khi xem lịch sử, có thể đối chiếu một bước theo thứ tự **yêu cầu gửi Qwen → JSON Qwen trả → lệnh gửi VM → quan sát → câu trong báo cáo**. Mỗi lớp có vai trò riêng: các bước thu thập, ghi, nén và gửi là câu hỏi điều tra có sẵn; trạng thái của từng bước và đường nối phụ thuộc vào chứng cứ của chính mẫu đang mở. [Cài lần đầu](docs/TEAM_SETUP.md) · [Đối số nào do Qwen chọn](docs/TU_QWEN_DEN_CHUNG_CU.md)

Để xem một trường hợp Qwen còn bỏ sót, mở **Đánh giá → PythonStealer → Kiểm verdict trên mô-đun định dạng của Rich**. VM đọc hết tệp nguồn và kiểm đủ mười lệnh. Qwen nhận ra phạm vi toàn tệp khi có bảng opcode nhưng vẫn kết luận `inconclusive`. Bảng giữ nguyên kết quả đó và cho mở hai dòng chứng cứ trên máy lab. [Cách demo và kiểm lại từ bản phát hành](docs/DOI_CHIEU_URL_PYTHON.md#kiểm-verdict-trên-mô-đun-định-dạng-của-rich)

Để giải thích vì sao agent kết luận **đáng ngờ**, mở **Đánh giá → PythonStealer → Vì sao agent giữ bằng chứng đọc dữ liệu?**. Bảng cho thấy Qwen chọn gì khi còn hoặc thiếu một bằng chứng. Trên máy có nhật ký, bấm **Mở C14** rồi mở hai trích dẫn ở dòng 142 và 143. Bên dưới bảng là kết quả tính lại bước kết luận từ phản hồi thật, cùng báo cáo gốc để so sánh. [Cách đọc kết quả và tái lập](docs/KIEM_VAI_TRO_VERDICT.md#khi-qwen-bỏ-sót-câu-chứng-minh-việc-đọc)

Trên bản Git, mở **Đánh giá → Đối chiếu phản hồi Qwen với lệnh thật gửi VM** để kiểm 68 bước trên ba mẫu stealer. Trên máy giữ nhật ký, mở **Nhật ký → Model thấy tên mẫu nào? → Ai chọn hành động ở từng bước?** để tra sự kiện gốc. Để xem một lỗi mô hình cụ thể, mở **YARA → Quét hai bản phát hành giữ riêng → Kiểm khai báo lớp bằng nguồn CPython 3.12.10**. Bấm vào từng trường hợp để so câu trả lời với các dòng Qwen nhận và khai báo gốc. [Đối chiếu trên stealer](docs/TU_QWEN_DEN_CHUNG_CU.md#đối-số-nào-đến-từ-qwen) · [Thực nghiệm bytecode](docs/DOI_CHIEU_LOP_CPYTHON.md)

Người lập đáp án có thể mở riêng [trang lập đáp án ở máy local](http://127.0.0.1:4180/reference.html) khi web đang chạy. Người chấm nhận tệp JSON và mã băm, mở báo cáo thật để đối chiếu từng mục. [Hướng dẫn và ba phiếu đang chờ](eval/README.md#lập-đáp-án-trước-khi-mở-báo-cáo)

Để xem agent thực sự đã quyết định gì, mở **YARA → Quét hai bản phát hành giữ riêng → Ba lượt Instaloader cùng phiên bản**. Trên máy lab, từ mỗi lượt có thể mở nhận định, xem phản hồi Qwen nào tạo ra nó và bấm xem bytecode VM đã đọc. Ba lượt có 4/4 khoảng dẫn giống nhau, 3/5 câu trùng và 0/3 verdict đúng trên một tệp sạch. [Cách demo và đối chiếu từng dòng](docs/BYTECODE_INSTALOADER.md)

Mở **YARA → Quét hai bản phát hành giữ riêng** để xem vì sao kết quả luật và verdict có thể khác nhau. Hai bộ luật báo nhầm 0/2, còn agent bỏ ngỏ cả hai lượt đầu. Bảng có mã lượt Qwen, số lần gọi công cụ và nguồn đối chứng. [Demo NuGet CLI và Instaloader](docs/DOI_CHUNG_BAN_PHAT_HANH.md)

Trong cùng mục, mở **Xem trang bytecode Qwen đã chọn** để lần từ một quyết định đọc trang đến dòng thực gửi cho model. Mở **So các lần Qwen viết từ cùng đoạn bytecode** để xem trường hợp Qwen nhầm lớp cha với hàm được gọi. [Cách đối chiếu bằng mã nguồn của nhà phát hành](docs/BYTECODE_INSTALOADER.md)

Để trả lời “Qwen tự chọn gì và nhận được dòng nào?”, mở **Nhật ký → Model thấy tên mẫu nào?** để xem lựa chọn thực ở từng bước. Trong **Hỏi đáp → Tra dòng VM và yêu cầu gửi Qwen**, nhóm có thể đối chiếu cả vị trí được VM trả về nhưng chưa xuất hiện ở bước viết câu. [Demo ba dòng trên nhật ký thật và cách đọc số liệu](docs/TU_QWEN_DEN_CHUNG_CU.md)

Để thầy xem nhóm chấm từng câu, chọn một lượt đã chạy → **Chấm báo cáo**. Chọn mã câu để mở dòng nguồn, ghi kết quả đối chiếu và các mục bỏ sót. Mục **Gộp phiếu cuối theo mẫu** chỉ hiện điểm khi đã chấm đủ những lượt được chọn và các lượt dùng cùng model, mã, cấu hình. [Cách chấm, lưu và gộp phiếu](eval/README.md#chấm-trên-web-cùng-dòng-chứng-cứ)

Trong **Đánh giá → Gomorrah → Qwen đã đọc đúng đường dẫn chưa?**, nhóm có thể xem một tình huống agent phải bỏ ngỏ. ILSpy có bốn vị trí, nhưng sáu phản hồi Qwen đều thiếu căn cứ để thêm IOC. Máy giữ nhật ký mở được đúng dòng nguồn từ bảng này. [Cách demo và đối chiếu với ảnh lưu lượng](docs/DOI_CHIEU_URI.md)

Để trình diễn phần huấn luyện, vào **Gán nhãn → Train lại 300 bước trên CPU**. Web tạo một bộ trọng số mới ngay khi bấm. Nhóm có thể mở loss từng bước và so dòng được xếp đầu với lời gọi thật trong mã C# hoặc Python. [Kịch bản demo train và số liệu đối chiếu](docs/HUAN_LUYEN_TRUY_VAN.md)

Để minh họa cách phân biệt một URL viết trong mã và một lời gọi gửi dữ liệu, dùng mục **An toàn** ở tab **Đánh giá**. Có thể mở từng dòng từ VM và hai quyết định duyệt cùng câu. [Cách đọc phép thử và các trường hợp hệ thống loại nhầm](docs/DOI_CHIEU_URL_PYTHON.md)

Trên máy Windows đã dựng lab, mở PowerShell trong thư mục chứa `agent_react.py`. Lệnh dưới đây bật VMware và Ollama, kiểm kết nối rồi mở dịch vụ web trên máy. Thành viên dùng máy mới làm theo [hướng dẫn cài đặt](docs/TEAM_SETUP.md).

```powershell
.\scripts\Start-Web.ps1
```

1. Mở `http://127.0.0.1:4180`. Khi thấy **Ollama sẵn sàng** và **VM cô lập**, chọn mẫu rồi bấm **Chạy điều tra**. Trong **Nhật ký**, theo dõi công cụ agent vừa gọi và ghi mã lượt.
2. Với **Mercurial (.NET)**, mở **Nhận định → Vì sao báo cáo đưa ra verdict này? → Kiểm tra trên bản đồ**. Bấm một mắt xích, xem điểm tạo và nơi sử dụng dữ liệu. Trong **Nhánh xử lý lỗi**, đối chiếu đối số với khai báo ngoại lệ. Lượt tham chiếu gần nhất mất khoảng 11 phút 34 giây. [Kịch bản, số dòng và bảng chấm](docs/NHANH_XU_LY_LOI.md)
3. Với **PythonStealer (PyInstaller)**, mở **Bản đồ chứng cứ → Đọc kết quả truy vấn → Xử lý dữ liệu**. Chọn một đường nối rồi bấm **Hỏi tiếp về đường nối này → Tra cứu chứng cứ**. Câu trả lời có nguồn và dấu vết lần tìm mới khi agent cần gọi công cụ. [Kịch bản Python](docs/KIEM_TRA_DOI_SO.md)
4. Trong **YARA**, xem luật từng vòng, kết quả quét và trường hợp báo nhầm. Trong **Gán nhãn**, mở nguồn của một nhận định trước khi đánh dấu nó để train bộ xếp hạng. Khi mọi tác vụ hoàn tất, bấm **Tắt lab**. [Thực nghiệm YARA](docs/YARA_REAL_CORPUS.md) · [Dữ liệu, 300 bước train và kết quả trước/sau](training/RANKER_EXPERIMENT.md)

**Khi thầy hỏi về số liệu**, mở **Đánh giá**, chọn mẫu rồi dùng **Đi tới kết quả → Mở mục**. Các ví dụ sau dùng nhật ký đã thu trên máy lab.

| Câu hỏi | Cách đối chiếu |
|---|---|
| Agent có nhận đúng tệp sạch khi thấy lời gọi liên lạc giữa tiến trình? | Mở **Qwen giải thích chức năng thế nào khi thiếu một lời gọi?**. Bấm lượt 64 bit bản 3 để xem SHA-256, chữ ký, hai lời gọi ILSpy và verdict cuối. So với bản 2 rồi hỏi tại sao bản đó vẫn bỏ ngỏ. [Hai lượt trên cùng tệp](docs/DOI_CHIEU_THANH_PHAN_WINDOWS.md#đối-chiếu-trên-cùng-bản-addinprocess) |
| Vì sao cùng một tên trường lại được gán cho hai nguồn? | Chọn Gomorrah và mở **Nguồn dữ liệu của đối tượng đọc .NET**. Ở R3 và R4, bấm câu gốc rồi so ba dòng tạo đối tượng, chọn bảng và đọc trường. [Phụ lục và điểm số](docs/NGUON_DU_LIEU_NET.md) |
| Tìm thêm dòng có giúp báo cáo chính xác hơn? | Chọn Mercurial rồi mở **Ảnh hưởng tới báo cáo cuối trên Mercurial**. So hai lượt có cùng cấu hình và ngân sách tìm. [Hai báo cáo và cách chấm](docs/DO_PHU_CHUNG_CU.md) |
| Dữ liệu đã xử lý đi vào lệnh ghi nào? | Trở về **Bản đồ chứng cứ** của lượt Python và so hai lệnh ở dòng 308 và 309. Mở sáu vùng nguồn và câu C37 mà Qwen đã loại. [Mã lượt và bằng chứng](docs/TU_XU_LY_DEN_GHI_TEP.md) |
| Mẫu có cấu hình kênh gửi hay có lời gọi gửi? | Mở **Đánh giá → Kênh gửi và đích ghi trong các lượt đã lưu**. Trên máy có nhật ký, chọn **Gọi API gửi** để đối chiếu nguồn và câu trong báo cáo. [Số liệu ba mẫu và cách demo](docs/TU_XU_LY_DEN_GHI_TEP.md#kênh-gửi-trên-ba-mẫu-phát-triển) |

Để trả lời “agent đã thấy gì khi tìm bằng chứng?”, chọn đường nối trong **Bản đồ chứng cứ → Các lần agent kiểm tra liên kết**, rồi mở đoạn mã của từng bước. Để thấy trường hợp Qwen chỉ đúng dòng nhưng hiểu sai chức năng, chọn **Đánh giá → Verdict trên tệp Windows có chữ ký**. [Hai kịch bản demo và biên bản đối chiếu](docs/DOI_CHIEU_THANH_PHAN_WINDOWS.md)

Để đối chiếu cách chấm mẫu lành và độc, mở **Nhật ký → Model thấy tên mẫu nào?**. Web kiểm từng yêu cầu gửi Qwen và từng quan sát VM trả về. Trong **Hỏi đáp**, nhập “Vì sao verdict của lượt này vẫn chưa đủ bằng chứng để kết luận?” rồi bấm mã câu trong câu trả lời để mở nhận định gốc. [Hai cặp lượt thật và giới hạn của phép đo](docs/DOI_CHIEU_TEN_MAU.md)

**Đã có minh chứng cho mốc buổi 4 và buổi 6.** Trên cùng một bản web đã có ba mẫu thật với nhật ký và năm công cụ khác nhau thành công khi tính gộp. Với bộ thử điều hướng hai mẫu và cùng ngân sách bốn lần tìm mỗi mẫu, agent tìm đúng 3/10 liên kết tham chiếu, quy trình cố định tìm đúng 1/10. Các ngưỡng recall, F1 và verdict toàn mẫu vẫn còn mở. [Bảng đối chiếu ba mẫu](docs/CHAM_BA_MAU_WEB.md) · [So sánh hai quy trình](docs/WEB_DIEU_TRA.md#kết-quả-đối-chứng-trên-hai-mẫu-phát-triển) · [Phân công phần còn lại](docs/CONG_VIEC_CON_LAI.md)

Web dùng trọng số Qwen3 8B có sẵn. Thành phần nhóm đã huấn luyện là bộ xếp hạng chứng cứ, có mã, nhãn, trọng số, loss và bước tái lập trong GitHub Actions. Các lượt demo dùng mẫu công khai thay I/J và công cụ phân tích tĩnh trong VM. [Yêu cầu và thông số mẫu của giảng viên](docs/YEU_CAU_GIANG_VIEN.md) · [Mục tiêu và tiêu chí nghiệm thu](docs/PROJECT_GOAL.md)

## Giảng viên và thành viên nhóm bắt đầu tại đây

Để thành viên khác chấm một lượt điều tra, xuất phiếu theo mã ở tab **Nhật ký**. Mỗi phiếu mang hash của báo cáo và giữ chỗ riêng cho các mục agent bỏ sót. [Cách chấm từng câu và tính lại điểm theo slide](eval/README.md#chấm-một-lượt-điều-tra-trên-máy-nhóm)

Để trình diễn một câu hỏi có thể kiểm ngay trên mã, mở phụ lục Mercurial và để Qwen chọn lời gọi cho VM tìm thân hàm. Bản đồ cho mở lại dòng chứng minh thao tác đọc tệp hoặc thao tác HTTP. Gomorrah có ví dụ agent đã thử ba lần và dừng khi thiếu nguồn. [Kịch bản demo và số liệu đối chứng](docs/DOI_CHIEU_THAN_HAM.md)

Để demo trực tiếp nhánh .NET, dùng profile `techniques-8b` với Mercurial. Lượt v13 tìm được cấu hình webhook ở dòng 37, trích đủ chứng cứ cho T1539 và xác nhận mẫu khớp luật YARA. Khi thầy hỏi về sai số, có thể mở dòng 1928 để giải thích vì sao nhóm loại URL ảnh đại diện khỏi các IOC của kênh gửi. [Lệnh chạy, kết quả và bảng chấm Mercurial](docs/DEMO_COVERAGE.md#demo-mercurial-với-chứng-cứ-ioc-và-attck).

| Cần xem | Tài liệu |
|---|---|
| Mục tiêu, kiến trúc, cách xây dựng, luồng chạy, vì sao chọn model/mẫu | [Thuyết minh chi tiết](docs/THUYET_MINH_DU_AN.md) |
| Thông số I/J, slide, file đề xuất gốc và chỉ tiêu chấm | [Nguồn yêu cầu giảng viên](docs/YEU_CAU_GIANG_VIEN.md) |
| Đã train như thế nào? | [Hồ sơ training](training/README.md): ranker ML đã train thật với loss/checkpoint; SLM chưa fine-tune |
| Những việc chưa xong đến cuối môn | [Backlog có vai trò/điều kiện đóng](docs/CONG_VIEC_CON_LAI.md) |
| Cài và chạy trên máy thành viên | [Hướng dẫn từng bước](docs/TEAM_SETUP.md) |
| Demo, log thực và giới hạn | [Buổi 4](docs/BUOI_4.md), [STATUS](docs/STATUS.md) |

Prompt/schema/guard hoặc tải model không phải huấn luyện trọng số. Yêu cầu train chưa được GV làm rõ là fine-tune SLM hay ML phụ trợ; hồ sơ không có epoch/loss/checkpoint giả.

Dự án trên ổ C. Web điều tra dùng `qwen3:8b`. Cấu hình CLI buổi 4 dùng `qwen2.5-coder:7b` Q4_K_M, 7.615.616.512 tham số, kho model `private/ollama-models` trên C. Model cũ `qwen2.5:1.5b` ở D được giữ nguyên. Runtime Ollama hiện có ở M. Metadata và digest từng lần chạy nằm trong `runs/*/report.private.json`.

## Chạy trên máy đã chuẩn bị

Mở PowerShell trong thư mục dự án. Nếu vừa cập nhật source hoặc dùng lại VM phát triển sau bản sửa CI, làm bước đồng bộ trong [TEAM_SETUP](docs/TEAM_SETUP.md#khi-cập-nhật-source-trên-máy-đã-có-vm) trước demo:

```powershell
.\scripts\Start-Lab.ps1
.\scripts\Run-Demo.ps1 -Sample public_gomorrah.bin
.\scripts\Run-Demo.ps1 -Sample public_python2024.bin
```

Chạy một mẫu có sẵn **bên trong VM**:

```powershell
.\scripts\Run-Demo.ps1 -Sample public_agenttesla.bin
```

Demo chính dùng **mẫu public thật + SLM thật + công cụ thật trong VM**. `Run-Demo.ps1` chỉ nhận tên mẫu trong manifest public, kiểm SHA256 và yêu cầu model ít nhất 7B; không có chế độ mock. Đây là phân tích tĩnh mã độc thật, không thực thi mã độc.

CLI không nhận đường dẫn file host. Mỗi lần chạy tạo thư mục mới trong `runs/`. `completed_with_rejected_claims` nghĩa là vòng công cụ hoàn tất nhưng có nhận định bị loại. Hai lượt buổi 4 trong bảng lịch sử dưới đây đều còn verdict `inconclusive`; không được trình bày thành kết luận độc/lành đã đúng. Các run phát triển sau đó có model/revision/receipt riêng trong STATUS.

| Demo public đã chạy lại | Công cụ thành công | Thời gian toàn vòng | Kết quả |
|---|---:|---:|---|
| Gomorrah .NET | 4 | 100,4 giây | ILSpy hoạt động; nhận định SLM chưa đủ bằng chứng |
| PythonStealer 2024 | 5 | 90,9 giây | pycdc lỗi; pycdas đọc bytecode; chưa phục hồi source đầy đủ |

Bằng chứng đã kiểm hash chain: `deliverables/real-demo-evidence/receipt.json`. Đây là bản trích trường an toàn để chia sẻ; nhật ký gốc đầy đủ vẫn ở máy chạy. Mỗi thành viên chạy lại để có log của mình.

## Thành viên nhóm cài từ đầu

Bắt đầu tại [TEAM_SETUP.md](docs/TEAM_SETUP.md): clone source, tải đúng model/mẫu từ Release, dựng VM với khóa riêng, nhập mẫu bên trong VM và chạy cả hai demo.

Mô hình khoảng 4,68 GB được chia thành 3 asset Release, cùng 5 mẫu public mã hóa và 2 manifest. `config/release-assets.lock.json` khóa SHA256 từng asset. Cài tool từ nguồn chính thức theo `config/setup-assets.lock.json`. Khóa cá nhân, VM chứa khóa và log thô không thuộc gói công khai. Đã upload và kiểm đủ 10 asset: [tải Release](https://github.com/Gera-YCYC/PhanTichMaDoc-Stealer/releases/tag/tai-nguyen-lab-20261127), xem [biên bản phát hành](docs/PUBLISH_STATUS.md).

```powershell
.\scripts\Stop-Lab.ps1
```

Lệnh dừng chỉ xử lý Ollama có PID/path/start-time khớp receipt dự án và yêu cầu VM riêng tắt nhẹ nhàng. Không xóa model hay VM.

## Kiến trúc

```mermaid
flowchart LR
  CLI[Host: agent_react.py] --> SLM[127.0.0.1:11435\nQwen2.5 Coder 7B]
  SLM -->|JSON action| CLI
  CLI -->|tên tool + sample ID| VM[VM host-only\n192.168.56.101:8765]
  VM --> Tools[pefile / ILSpy\npyinstxtractor / pycdc\nstrings / AST / IOC / YARA]
  Tools -->|JSON đặc trưng + dòng chứng cứ| CLI
  CLI --> Log[Nhật ký / Báo cáo / Đánh giá]
```

Linux VM Ubuntu 24.04, 2 GB RAM, 2 vCPU, host-only, không default gateway, không chia sẻ folder/clipboard. Lựa chọn này tiết kiệm RAM trên máy 12 GB và dùng ILSpy CLI để đọc .NET PE. Phân tích động Windows không nằm trong phạm vi đề xuất gốc.

## Công cụ và phạm vi thật

| Công cụ | Backend | Phạm vi |
|---|---|---|
| identify | pefile + nhận dạng header | PE/CLR, hash, size, dấu hiệu PyInstaller |
| detect_it_easy | DIE 4.0.0 | Database/compiler/packer hints, argv cố định trong VM |
| floss | FLOSS 3.2.0 | .NET static-only; native PE có emulation bị giới hạn; không chạy mẫu |
| decompile_dotnet | ILSpy 11.2.0.10050 | Dịch ngược .NET tĩnh |
| unpack_pyinstaller | pyinstxtractor pinned + adapter giới hạn | Tách entry scripts, không chạy bytecode |
| decompile_python | pycdc pinned | Báo lỗi rõ nếu bytecode không được hỗ trợ đầy đủ |
| disassemble_python | pycdas pinned | Đọc opcode/constants khi pycdc lỗi; không coi là phục hồi source đầy đủ |
| strings | UTF-8/ASCII + ASCII-range UTF16LE | Chuỗi tĩnh, offset byte; giữ tiếng Việt; không giải mã |
| python_ast | ast.parse | Đặc trưng cú pháp, không import mẫu |
| extract_ioc | regex | IOC ứng viên từ bằng chứng, không xác nhận exfiltration |
| read/search_evidence | kho bằng chứng VM | Đọc/tìm dòng; không tính thêm công cụ phân tích |
| test_yara | yara-python 4.5.4 | Biên dịch luật thật, kiểm trên manifest cố định |

Agent chọn tool; controller giới hạn lựa chọn, kiểm tên mẫu, hash, backend và chặn kết luận trước khi đủ công cụ. Model chọn citation ID; controller mở rộng thành `evidence_id/line/quote`. Kiểm chuỗi không đồng nghĩa kiểm ngữ nghĩa.

## Kết quả một lượt chạy

- `events.jsonl`: model request/evidence hash, response, action, observation, lỗi, hash chain.
- `model-replies.json`: phản hồi SLM thật.
- `report.private.json`, `report.model-raw.json`: báo cáo đầy đủ tại máy.
- `report.redacted.json`, `report.md`: bản xem cục bộ che pattern/literal đã nhận diện, kể cả khi model nhắc lại literal trong prose; [giới hạn](docs/REPORT_REDACTION.md).

Các tệp raw, mẫu, API key, VM và model bị loại khỏi Git. Cả bản redacted vẫn ở cục bộ, không được mặc định coi là an toàn để đăng. Bản công khai dùng receipt metadata theo danh sách trường cho phép; giữ report/journal riêng để đối chiếu kết quả.

## Kiểm thử và đánh giá

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe eval/score.py eval/adjudications.example.json --output evidence/local/evaluation-pending.json
.\.venv\Scripts\python.exe -m stealer_agent.yara_agent runs/<run-id>
```

Ví dụ đánh giá trống cho ra `null`, không tạo điểm giả. Lệnh `yara_agent` cũ dùng marker fixture lành tính, **không đo TPR trên malware**. Luồng mới dùng model và YARA thật trên 5 mẫu độc + bộ 39 file sạch: xem [cài/chạy YARA corpus](docs/YARA_REAL_CORPUS.md), gồm cả lần phát hiện báo nhầm yt-dlp và cách sửa. Sau khi chuẩn bị corpus v3, chạy:

```powershell
.\scripts\Run-YaraCorpus.ps1 -Profile baseline -CorpusProfile real-v3
```

Xem `eval/README.md` để chấm đúng/sai/bịa/bỏ sót và ổn định 3 lần; kết quả YARA không thay thế điểm chất lượng báo cáo hành vi.

## Tài liệu để trình bày

- `docs/PROJECT_GOAL.md`: truy vết toàn bộ yêu cầu và cập nhật của người dùng.
- `docs/reference/`: 12 ảnh và đề xuất gốc, giữ nguyên.
- `docs/DATASET.md`: nguồn mẫu công khai và tiêu chí chọn.
- `docs/BUOI_4.md`: kịch bản demo và câu hỏi vấn đáp.
- `docs/STATUS.md`: bằng chứng thực tế, giới hạn, việc còn lại.
- `deliverables/StealerLab_Buoi4.pptx`: slide tiến độ 8 trang, có ghi chú nguồn.
- `docs/BAO_CAO_TIEN_DO.md`: tài liệu lịch sử mốc tích hợp; trạng thái mới xem STATUS.
- `docs/PHIEU_DANH_GIA.md`, `eval/review-worksheet.json`: phiếu claim thô, chưa tự gán nhãn đúng/sai.
- `docs/PHAN_CONG.md`: trách nhiệm module để tiếp nhận kỹ thuật, không chờ tên/MSSV.
- `docs/NATIVE_TOOLS_AND_EXPOSURE.md`: tích hợp DIE/FLOSS, Unicode và sửa cách đo injection.
- `docs/KIEN_TRUC.md`: thiết kế, lý do chọn VM, những điểm khác đề xuất gốc.
- `docs/REUSE_DECISIONS.md`, `audit/AUDIT_REPORT.md`: lý do tận dụng/tự xây so với repo ban đầu.

Nhóm demo trực tiếp bằng web trên máy lab. Trạng thái nghiệm thu và bảng điểm từng đợt đo nằm trong [trạng thái sản phẩm](docs/STATUS.md). [Ví dụ hai câu hỏi trên hồ sơ Python](docs/WEB_DIEU_TRA.md#hai-câu-hỏi-để-trình-diễn-trên-hồ-sơ-python)

## Kiểm tra lại môi trường và log

```powershell
.\.venv\Scripts\python.exe scripts/verify_lab.py
.\.venv\Scripts\python.exe eval/audit_injection_exposure.py
```

`evidence/local/final-validation.json` trỏ các run trên bản mã cuối của đợt kiểm chứng. Slide dùng hai run public tổng duyệt có ID cụ thể. `milestone4-latest.json` là lô chạy trước sửa, cần đọc cùng `STATUS.md`.

ZIP source chỉ chứa source/tài liệu. Model/archive nghiên cứu ở Release riêng; xem PUBLISH_STATUS. Đã dựng VM mới và chạy lại trên cùng host; chưa kiểm trên máy vật lý thứ hai. Không chạy provisioning lên VM đang giữ chứng cứ.

## Bổ sung kỹ thuật sau mốc 4

- [Train ranker thực, loss/checkpoint và giới hạn](training/RANKER_EXPERIMENT.md).
- [Giải mã tĩnh Python 3.11 và chuỗi hash](docs/PYTHON_STATIC_DECODING.md).
- [Thí nghiệm báo cáo theo đoạn và giới hạn cache RAM](docs/EVIDENCE_CARDS.md).
- [Đối chiếu đủ nhận định, gồm câu bị loại và các lỗi còn lại](docs/CLAIM_AUDIT.md).
- [Lấy ngữ cảnh caller/callee bằng parser Python/C# trong VM](docs/SYNTAX_CONTEXT.md).
- [Trạng thái nghiệm thu và kết quả chưa đạt](docs/STATUS.md).

Tài liệu bàn giao ở dạng Markdown kỹ thuật; không cần thông tin sinh viên để chạy sản phẩm.
