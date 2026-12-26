# Công việc còn lại để nghiệm thu đồ án

## Ưu tiên sau đối chiếu ngày 21/12

**Bản demo đã chấm kỹ thuật 139 câu nháp trên hai tệp.** Mở **Đánh giá → Demo · Python 2024 và Gomorrah .NET**. Hai lượt Python cùng khớp 23/36, Gomorrah khớp 24/40. Cần thêm 7 ý đúng để đạt 54/76. Ba báo cáo đều xếp mẫu ở mức đáng nghi, nhãn đối chiếu là độc. Bốn bộ ba Python chấm được đều dưới ngưỡng ổn định 80%. [Chi tiết từng lượt](DOI_CHIEU_LOI_GOI.md#demo-21)

**Đối chiếu C10 trên tệp giữ riêng.** Đã chấm lại hai lượt Python và một lượt .NET với bộ kiểm tra biểu thức đường dẫn. Nhóm phân tích cần đối chứng trường hợp thật sự là tệp, thư mục dùng khi nén và hai đường dẫn trùng tên cuối. Người chấm ghi cả câu đúng bị loại và số ý mất. Nhóm tích hợp chạy lại bước kết luận vì cả hai báo cáo Python cũ đều dẫn C6 và C10. [Phép kiểm và số liệu](DOI_CHIEU_LOI_GOI.md#doi-chieu-duong-dan)

**Trước khi đo lại Recall.** Bản kết hợp đã tìm đủ dòng cho 70/76 ý khi áp dụng vào 38 lần tìm cố định của đợt 20/12. Với lượt .NET demo, 15/15 lần tìm trùng khớp, ưu tiên kiểm ba ý `capture`, `save-capture`, `screen-attack`. Với hai lượt Python, chỉ 7/12 lần tìm khớp toàn bộ các trường. Cần đo mới cả 9 ý thiếu dòng. [So sánh và kiểm tra](../training/experiments/source-ranker-10k/README.md#ket-hop)

1. Người phụ trách tích hợp kiểm tra mã và trọng số trên VM trùng máy chủ. Chốt ba tệp gồm hai mẫu phân tích và đối chứng lành. Ghi hash, phiên bản Qwen, cấu hình và số bước cho từng lượt.
2. Chạy ba lượt liên tiếp trên mỗi tệp ở chế độ gốc, rồi ba lượt ở chế độ kết hợp. Lưu cả lượt lỗi và mọi lần thử lại. Với mỗi lần tìm, kiểm tra dòng được chọn, nội dung Qwen nhận và trích dẫn xuất hiện trong báo cáo.
3. Hai người đối chiếu độc lập với đáp án đã chốt trước khi xem kết quả. Ghi ý tăng và mất, Recall, Precision, F1, verdict, độ ổn định, thời gian, token và tài nguyên. Tách riêng bộ phát triển khỏi bộ nghiệm thu.

**Người phụ trách đánh giá** mở lượt đầu trong **Chấm báo cáo → So sánh bản gốc và bản kết hợp trên cùng tệp** để kiểm tra chuỗi. Lượt có lỗi vẫn tính vào sáu vị trí. Cần lưu mã lượt và nguyên nhân, sau đó đăng ký mốc đo mới trước khi chạy lại. Sau khi mọi người chấm, đối chiếu tần suất từng ý, cả các ý giảm. [Hướng dẫn đọc số liệu](../training/experiments/source-ranker-10k/README.md#sau-luot)

| Thành viên phụ trách | Việc tiếp theo trên bản demo | Cách kiểm tra |
|---|---|---|
| Python | Rà 9 mục thiếu dòng, bắt đầu từ A01 từng có ở bản trước. Xem A05 và A29 đang nằm rải rác. Rà thêm A32 và A34 đã đủ dòng. | Mở **Bỏ sót 13 mục**. Đối chiếu C6, C10, C13 và hai vị trí A20, A21 sau khi chạy lại. |
| .NET | Rà 8 mục thiếu dòng và 8 mục có đủ dòng nhưng thiếu trong báo cáo. Kiểm câu C13 về thư mục làm việc. | Mở **Bỏ sót 16 mục**. Xác nhận giữ C44, C45 và đánh giá riêng căn cứ cho kết luận cuối. |
| Tích hợp | Chạy đủ ba lượt liên tiếp cho từng tệp trên một bản nghiệm thu, có đối chứng lành cùng phiên bản. Rà lỗi khi lượt mới nhất dừng trước báo cáo. | Ghi đủ mã lượt, trạng thái, phiên bản, điểm ổn định và các câu đúng bị bộ lọc loại nhầm. |
| Đánh giá | Chấm độc lập sáu phiếu demo trong `private/manual-review`, gồm 139 câu nháp và 131 câu giữ. | Gắn nguồn tham chiếu, xác nhận cả ý bỏ sót, so với điểm chấm kỹ thuật sau khi chốt phiếu. |

**Người đánh giá và người kiểm tra chéo** chốt họ mẫu, tách tập độc lập và duyệt trên máy lab ở **Gán nhãn → Duyệt bằng chứng cho Qwen3 8B**. Mỗi phiếu cần hai người xác nhận cùng phiên bản. **Người phụ trách mô hình** kiểm tra bản xuất và thử tài nguyên GPU trước khi huấn luyện. So số câu sai, thiếu căn cứ, loại nhầm và recall trên cùng tập giữ riêng. 675 yêu cầu có thể xem xét, 0 đáp án đã duyệt tại mốc kiểm kê. [Hướng dẫn](../training/DATASET_PROTOCOL.md#qwen3)

Đã đối chiếu 38 truy vấn cố định trong VM. Cần kiểm lại bốn mục .NET bị mất dòng và ưu tiên hai mục báo cáo cũ đã nêu đúng. Trong 32 mục bỏ sót của đợt 20/12, rà riêng 12 mục đã có đủ dòng trong một yêu cầu gửi Qwen và ba mục mất khi duyệt. Nếu thử fine-tune, nhóm cần duyệt dữ liệu cho đúng tác vụ và so sánh với Qwen3 8B gốc trên tập giữ riêng. [Kết quả trong VM](../training/experiments/source-ranker-10k/README.md#vm) · [Số câu sai và thiếu căn cứ từng bước](../training/README.md)

Người phụ trách đánh giá cần khóa tập tệp mới và nhãn trước khi đọc đầu ra. Kiểm lại bốn dạng suy diễn và các câu có quan hệ gián tiếp hoặc nhiều dòng. Người phụ trách tích hợp so sánh hai bộ xếp hạng khi giữ cùng cách tìm, cùng mô hình và cùng ngân sách. Ghi riêng số lần tìm đúng, số câu loại nhầm, số mục bỏ sót, verdict và thời gian. [Ba đợt đã chấm lại](TOOLS.md#kiem-chi-tiet) · [Mô hình thử nghiệm](../training/experiments/source-ranker-10k/README.md)

**Mốc so sánh ngày 20/12.** Đợt ba tệp khớp 44/76 mục, bỏ sót 14 mục Python và 18 mục Gomorrah. Hai lượt Python tiếp theo và một lượt Gomorrah đã có bằng chứng về bốn ý từng thiếu, đồng thời mất A01. Cần kiểm tiếp việc tệp có mặt khi nén và giữ dấu vết về những nhánh chưa xác định. [Mã lượt, kết quả và lệnh kiểm lại](DOI_CHIEU_LOI_GOI.md)

Đợt 17/12 có 0 cặp hợp lệ. Ngày 20/12 đã đo lại 11 cặp sau khi bổ sung chứng cứ về biểu thức trả về trong AST. Mọi đối chứng đều bỏ ngỏ. Lần tiếp theo cần tệp có kết luận lành hoặc độc được kiểm chứng trước khi chèn câu. Giữ riêng các cặp bỏ ngỏ, ghi rõ mẫu số và giữ tiêu chí loại báo cáo rỗng. Đã xuất 6 phiếu riêng cho đợt lời gọi (101 câu thô, 93 được giữ) và 6 phiếu của đợt ghi tệp trước đó (93 câu thô, 87 được giữ). Tạo lại bằng `python -m eval.run_worksheet export <mã_lượt> --stage raw` và `--stage final` trên máy có nhật ký gốc. Phiếu trống cần người duyệt đối chiếu với bộ đáp án đã chốt.

| Người phụ trách | Việc tiếp theo | Minh chứng để đóng việc |
|---|---|---|
| Phân tích .NET và Python | Xác định cạnh chưa có chứng cứ trong hai báo cáo `suspicious`. Kiểm chứng hướng dữ liệu, đối tượng và thứ tự trên cùng đường thực thi. | Dẫn được vị trí nguồn, đích, đường nối và điều kiện còn bỏ ngỏ. Đánh giá thêm đối chứng có hai thao tác rời nhau. |
| Đánh giá độc lập | Chốt đáp án theo mã băm trước khi đọc đầu ra. Đối chiếu độc lập phiếu 101 câu, nhất là 19 câu chấm kỹ thuật mới. Kiểm lại cách tách ý trong các câu ghép và 32/76 mục bỏ sót. | Phiếu bốn nhãn, precision, recall, F1, grounding và tỷ lệ thiếu căn cứ trên cùng phạm vi. |
| Đo thực nghiệm | Chạy ba lần liên tiếp mỗi tệp, so hai mô hình cùng tác vụ, đo lớp chặn trên các cặp kiểm chứng được. Đánh giá YARA bằng tập giữ riêng sau khi khóa luật. | Mã lượt, hash nguồn, cấu hình, mẫu số, kết quả thô và sau duyệt, số liệu thời gian và tài nguyên. |
| Tích hợp và bàn giao | Thành viên khác cài từ repo nhóm trên máy thứ hai, chạy web, kiểm trích dẫn, thử luồng hỏi đáp và tắt lab. | Phiên bản Git, digest model, biên nhận VM và mã lượt hai định dạng. Kiểm tra riêng với giảng viên về yêu cầu fine-tune SLM. |

[Tiến độ và ngưỡng](../BIEU_DO_THONG_SO_DU_AN.md#tien-do) · [Hướng dẫn chạy](TEAM_SETUP.md#lap-lai) · [Lịch sử huấn luyện](../training/RANKER_EXPERIMENT.md)

## Ghi chú bàn giao 30/11/2026

Mốc ba mẫu có nhật ký cùng phiên bản đã đối chiếu được. Nhóm phân tích cần mở hai báo cáo stealer và kiểm chứng dữ liệu từ lần đọc đến đối số gửi. Người chấm độc lập cần đánh giá cả 8 nhận định và verdict bỏ ngỏ trên tệp lành, cùng các câu giữ và loại trên hai tệp độc. Để nghiệm thu hiệu quả trên mẫu mới, chốt trước tệp giữ riêng và lặp đúng cấu hình. [Ba lượt và phần còn thiếu](BA_MAU_CUNG_PHIEN_BAN.md)

**Đánh giá độc lập.** Người lập đáp án chốt các mục đọc, xử lý và gửi trên tệp giữ riêng trước khi xem câu của Qwen. Người chấm đối chiếu cả câu bị loại, mục bỏ sót và verdict. Trên Gomorrah đã xử lý hai lỗi tên enum, nhưng F1 sau duyệt mới đạt 62,3% và chưa có đường nối từ dữ liệu đọc tới lần gửi. Khi thử lại, ưu tiên truy vết các mục bị mất ở cả hai báo cáo và ghi riêng phần chứng minh được bằng mã tĩnh. [21 mục còn thiếu và cách tính](CHAM_GOMORRAH.md)

**Điều tra .NET.** Đã xác định vì sao bộ kiểm cũ chấp nhận cả dòng vòng lặp làm nguồn, kiểm lại C1/C3 trên Gomorrah và chạy đối chứng trên trình biên dịch ASP.NET. Người phụ trách phân tích và người chấm cần chốt trước vị trí đọc, ghi và gửi trên một tệp giữ riêng có các thao tác đó, rồi đo mức khớp từng vị trí và từng cạnh. Đối chứng ASP.NET có 0 lượt gọi bước duyệt đối tượng đọc, nên còn thiếu phép kiểm dương trên mẫu độc độc lập. [Bằng chứng và kết quả](KIEM_NGUON_DOC_NET.md)

**Chấm ý nghĩa lời gọi.** Ở C5 của trình biên dịch ASP.NET, đọc cả dòng 630 và chữ ký hàm ở 832 để phân biệt mã lỗi, chuỗi hiển thị và biến dùng để định dạng chuỗi. Người làm phần agent kiểm khả năng tìm chữ ký khi nó ở ngoài trích dẫn ban đầu. Người làm phần đánh giá chuẩn bị lời gọi khác để chấm cùng tiêu chí. Phần so sánh verdict nay tra nhãn theo SHA-256 và để trống khi thiếu tham chiếu.

**Người phụ trách đánh giá** có thể chọn lượt đầu của đợt nghiệm thu ở mục **Chấm báo cáo** rồi kiểm ba lần thử liên tiếp. Cần chốt phiên bản và bộ tệp dùng để nghiệm thu trước khi chạy. Hai bộ ba đủ điều kiện đã kiểm ở đây lần lượt đạt 70% trên PythonStealer và 60% trên Instaloader. Bộ ba .NET AgentTesla có lần đổi cấu hình ở giữa. Điểm ổn định cho phiên bản cuối của hai nhánh vẫn còn mở. [Mốc bắt đầu, bằng chứng và lệnh kiểm](SO_BA_LUOT_LIEN_TIEP.md)

**Người phụ trách vận hành** cần kiểm RAM trống khi chạy một ca PyInstaller trọn lượt. Hai lượt yt-dlp đã dừng ở 166 và 213 MiB, dưới ngưỡng 256 MiB. Giữ cả hai lượt trong hồ sơ khi thử cấu hình khác. **Người phụ trách đánh giá** đã có bản đối chiếu kỹ thuật tám nhận định trên tiện ích .NET. Việc tiếp theo là chấm tệp độc/lành giữ riêng theo đáp án được lập trước khi xem kết quả. Hai tệp đối chứng nhập qua web đạt 0/2 verdict đúng ở lần đầu. [Nhật ký](NHAP_TEP_VM.md) · [Đối chiếu từng câu](CHAM_NHAN_DINH_ASPNET.md)

**Từ đặc trưng đến verdict có căn cứ.** Tập giữ riêng .NET gồm 10 lành và 10 stealer đạt 0/20 verdict đúng khi Qwen chỉ đọc báo cáo capa đã gộp. Phụ trách agent cần kiểm liệu lượt điều tra bằng VM có tìm được mắt xích còn thiếu. Phụ trách đánh giá lập đáp án từ nguồn độc lập trước khi xem phản hồi, đối chiếu các câu về dữ liệu đọc, đích gửi và quan hệ giữa chúng trên cả .NET và PyInstaller. Giữ các tệp lành có chức năng mạng trong mẫu số để thấy chi phí của cảnh báo nhầm. Chấm IOC, ATT&CK, hành vi và verdict từ tệp riêng với phép thử đọc capa. [Thử nghiệm và số liệu](DOC_CAPA_EMBER.md)

**Phần ghi và nén còn cần chứng cứ về nội dung tệp.** Trên PythonStealer, bộ kiểm đã xác định lời gọi xóa ở dòng 282 đến sau lệnh nén dòng 279 trên nhánh đi qua cả hai. Nhóm đánh giá cần đối chiếu trên một mẫu giữ riêng có chứng cứ độc lập về thành viên ZIP, chẳng hạn mã băm nội dung tệp trước khi nén và sau khi trích, cùng định danh lượt quan sát. Nếu thiếu cặp này, ghi rõ phạm vi chỉ đạt tới đường dẫn hoặc tên thành viên. Đo lại trên cả chương trình lành có dùng nén và xóa. [Lần hỏi Qwen và kết quả đối chiếu](TU_XU_LY_DEN_GHI_TEP.md#lời-gọi-xóa-xuất-hiện-trước-hay-sau-khi-nén)

Với đối chứng lành, người phụ trách agent cần phân biệt lỗi *không xác định được phạm vi* và lỗi *đã xác định đúng phạm vi nhưng vẫn bỏ ngỏ verdict*. Trên tệp Rich, Qwen đã đọc đúng phạm vi ở bản có bảng opcode nhưng vẫn bỏ ngỏ. Việc còn lại là chốt tập giữ riêng gồm các chương trình chạy độc lập, chương trình có hành vi mạng hợp lệ và stealer, rồi chấm cả báo nhầm lẫn bỏ sót. Riêng .NET/PyInstaller cần chứng cứ gắn với toàn tệp gốc. [Ba lượt thật và giới hạn](DOI_CHIEU_URL_PYTHON.md#kiểm-verdict-trên-mô-đun-định-dạng-của-rich)

**Người phụ trách agent và người chấm** cần đo bản sửa dành chỗ cho bằng chứng đọc trên một lượt VM mới và một tệp giữ riêng có đáp án chốt trước. Đối chiếu cả câu được thêm lẫn câu rời danh sách dẫn. Trên PythonStealer, bước kết luận đã tính lại được C14 (đọc) và C19 (gửi), còn quan hệ giữa chúng chưa đủ chứng cứ. Ở ca bỏ chứng cứ dương, Qwen vẫn chọn sai và bộ kiểm đã chặn. Khi thử mẫu mới, ghi riêng quyết định thô, quyết định sau kiểm và verdict cuối. [Dữ liệu, kết quả âm và lệnh kiểm](KIEM_VAI_TRO_VERDICT.md#khi-qwen-bỏ-sót-câu-chứng-minh-việc-đọc)

Năm tên ở các lời gọi ghi của PythonStealer đã khớp tên trong bản xem trước ZIP của một lần chạy Joe Sandbox. Người phụ trách nhánh này còn cần liên kết nội dung của từng mục với dữ liệu ở lần ghi, rồi với thông điệp thực sự được giao. Người phụ trách kênh gửi cần kiểm riêng việc cấu hình webhook Mercurial có đi vào đối số gửi, cùng máy nhận và nguồn dữ liệu của năm lời gọi tải tệp ở Gomorrah. Khi chấm, giữ các mục chưa đủ bằng chứng trong mẫu số. [Dòng nguồn, đối chiếu độc lập và cách kiểm](TU_XU_LY_DEN_GHI_TEP.md)

Nhánh Python đã đo khai báo lớp trên 876 vị trí CALL của CPython 3.12.10. Khi đọc đúng đoạn lệnh, Qwen trả đúng 8/10 khai báo mới. Cả hai lỗi còn lại đều tự gán tên lớp đang khai báo làm lớp cha. Người phụ trách nhánh Python cần giữ hai lỗi làm ca hồi quy, sau đó đo báo cáo đầu–cuối trên một chương trình giữ riêng đã được thành viên khác chốt nhãn. Ưu tiên kết luận về hành vi đọc, xử lý, gửi và các mắt xích chưa có dẫn chứng trên hai định dạng. Điểm chất lượng stealer vẫn lấy từ phiếu chấm từng mẫu. [Biên bản và cách chạy lại](DOI_CHIEU_LOP_CPYTHON.md)

Người điều phối có thể chuyển ba đường dẫn chỉ chứa hash cho người lập đáp án. Trên máy lab, ba phiếu cuối còn 29, 24 và 16 câu cần rà. Người lập chốt mục và nguồn ở trang riêng, người chấm nhập đúng tệp và mã băm trước khi gắn từng mục với câu hoặc ghi Bỏ sót. [Đường dẫn và quy trình cho hai vai trò](../eval/README.md#lập-đáp-án-trước-khi-mở-báo-cáo)

Trên Instaloader, ba lượt cùng phiên bản đạt 3/5 câu trùng (60%), 4/4 khoảng trích trùng và 0/3 verdict đúng. Khi chấm tiếp, thành viên phụ trách đánh giá cần chỉ rõ hai câu khác chữ có cùng nội dung ở điểm nào, mở dòng nguồn và ghi quyết định riêng. Giữ nguyên số đo 60% để so những phiên bản sau. Thành viên phụ trách agent cần thử khả năng kết luận hoặc bỏ ngỏ trên tệp giữ riêng, có nhãn được chốt trước khi chạy. [Cách đọc ba nhật ký thật](BYTECODE_INSTALOADER.md)

Người phụ trách PyInstaller đã kiểm khả năng phục hồi khi có bytecode nhưng pycdc thất bại trên Instaloader. Bước tiếp theo là chốt mẫu giữ riêng có cả khai báo lớp và lời gọi constructor thực, có thành viên khác xác nhận nguồn, rồi đo số câu đúng, sai, bỏ sót và verdict trên cùng bản agent. Kiểm thêm nhánh hành vi thật ngoài việc khai báo lớp và trường hợp bytecode khác 3.12. [Phạm vi kiểm hiện tại](BYTECODE_INSTALOADER.md)

Hai tệp phát hành sạch mới đã được chấm theo kế hoạch khóa trước. Tiếp theo, người phụ trách đánh giá cần giữ riêng mẫu dương và đáp án hành vi trước khi nhóm chạy lại. Với PyInstaller, cần kiểm khả năng tìm chứng cứ từ bytecode khi decompiler trả lỗi. Giữ hai lượt bỏ ngỏ hiện tại trong bảng lần đầu. [Điểm và mã lượt](DOI_CHUNG_BAN_PHAT_HANH.md)

Với .NET, người phụ trách agent đã kiểm đường phục hồi từ lỗi ILSpy tới một lớp trên NuGet. Người phụ trách đánh giá cần thử lại ở một assembly lớn chưa dùng phát triển và chấm xem dòng trích có thực sự hỗ trợ từng nhận định. Khi trình bày C6 của NuGet, mở cả dòng lấy tài nguyên lẫn dòng định dạng thông điệp. [Nguồn đối chiếu và kết quả lượt sau](DOI_CHUNG_BAN_PHAT_HANH.md#xem-vì-sao-lần-thứ-hai-đọc-được-mã-nuget)

Sau hai thử nghiệm chọn đoạn cùng ngân sách, cả 18 mục mục tiêu vẫn còn thiếu dòng trong một đoạn viết câu. Người phụ trách agent cần kiểm cách chọn **nhiều vị trí có quan hệ ngữ nghĩa** trên nguồn độc lập, khóa cách chọn trước khi mở nhãn giữ riêng. Người chấm dùng nhật ký để xác định lỗi nằm ở lấy dòng, ghép quan hệ hay diễn giải của Qwen, rồi chấm chất lượng báo cáo mới theo cùng mẫu số. [Mốc so sánh hiện tại](TU_QWEN_DEN_CHUNG_CU.md)

**Nhóm chấm độc lập** có thể làm trực tiếp trên web. Người lập đáp án giữ phiên bản nguồn, người chấm điền kết quả cho từng câu và từng mục bỏ sót, người tổng hợp chọn các lượt cùng điều kiện để tính bảng chung. Hiện còn 69 câu ở ba báo cáo cuối cần đối chiếu, cùng phần rà mục bỏ sót và verdict. Khi đánh giá trên tập giữ riêng, xuất bảng khác với bảng của ba mẫu phát triển này. [Quy trình trên máy lab](../eval/README.md#chấm-trên-web-cùng-dòng-chứng-cứ)

**Người phụ trách bộ mẫu và người chấm độc lập** cần chốt mẫu giữ riêng và các mục cần kiểm trước lượt chạy mới. Với đường dẫn, ghi riêng số lượt nhận ra chuỗi, số lượt xác nhận đúng đối số và số lượt có nguồn mạng độc lập. Người chạy agent giữ nhật ký để kiểm định danh nào Qwen đã thấy. Người tổng hợp cập nhật recall, F1, verdict và kết quả ba lần lặp cùng cấu hình sau khi có phiếu chấm. [Khoảng trống đã thấy ở mẫu .NET](DOI_CHIEU_URI.md)

**Chấm báo cáo độc lập.** Trên máy lab có sáu phiếu trống của ba lượt phát triển trong `private/manual-review/`. Thành viên phụ trách đối chiếu từng câu và từng mục bỏ sót với nguồn đã chốt. Điểm cuối môn còn cần lặp lại trên mẫu giữ riêng. [Cách xuất phiếu từ lượt của nhóm và kiểm điểm](../eval/README.md#chấm-một-lượt-điều-tra-trên-máy-nhóm)

**Phần nhãn người đọc** còn chờ thành viên đối chiếu nguồn và lưu phiếu thật. Người phụ trách dữ liệu chốt phân tập theo SHA-256 trước khi gán nhãn. Một thành viên khác chấm các mẫu giữ riêng. Người phụ trách agent so báo cáo đầu–cuối của hai phương án trên cùng mẫu và ngân sách. Hai ranker hiện cùng đạt 24/29 ở dòng đầu trên tệp sạch. [Cách nhập phiếu và xem bằng chứng train](HUAN_LUYEN_TRUY_VAN.md)

Người chấm độc lập cần chọn tệp Python mới có cả URL khai báo và URL thực sự được chương trình sạch sử dụng. Kiểm riêng số câu gán gửi sai và số quan sát đúng về hằng chuỗi mà agent gắn nhầm nhãn hành vi. Người phụ trách demo dùng tệp Rich đã xác minh và mẫu stealer trong VM để giải thích hai trường hợp. [Kết quả trên bộ phát triển](DOI_CHIEU_URL_PYTHON.md)

AddInProcess bản 64 bit đã được đối chiếu lại trên web. Việc tiếp theo là khóa tập kiểm gồm tệp sạch có IPC hợp lệ ngoài hai bản tham chiếu và tệp có hoạt động đáng ngờ. Đánh giá cùng bản agent, giữ nguyên những verdict bỏ ngỏ khi tính điểm. Trên bộ stealer, ưu tiên chứng minh đường đi từ dữ liệu đã đọc tới đối số gửi. [Kết quả và phạm vi phép thử AddInProcess](DOI_CHIEU_THANH_PHAN_WINDOWS.md#đối-chiếu-trên-cùng-bản-addinprocess)

Sau phụ lục Gomorrah, nhóm cần đo lại báo cáo mới từ đầu trên mẫu này và đối chiếu từng mệnh đề với cùng 40 mục. Người phụ trách đánh giá chuẩn bị các đối chứng độc lập có tên thư mục gây nhầm và đường dẫn qua biến, giữ riêng mẫu trước khi điều chỉnh. Với AddInProcess, cần kiểm cách Qwen diễn giải **chức năng** của hai API dù đã chỉ đúng dòng, rồi chấm lại verdict lành/độc. [Phép thử, kết quả và giới hạn hiện tại](NGUON_DU_LIEU_NET.md)

Với 26 mục đã có đủ dòng trong một yêu cầu gửi Qwen nhưng vắng trong báo cáo, web đã tìm được câu cùng loại dẫn đủ dòng cho 23 mục. Người phụ trách phân tích mở từng câu và đánh dấu ba trường hợp cần xử lý khác nhau: câu mô tả ý khác, câu chỉ đúng một phần, hoặc câu đúng đã bị loại. Người phụ trách đánh giá giữ riêng bộ kiểm và chấm cả số câu sai mới phát sinh sau khi sửa. [Danh sách câu bấm được và số liệu từng mẫu](DO_PHU_CHUNG_CU.md)

Sau lượt Python `20261128T144150_b8974286`, nhóm điều tra cần kiểm vòng đời của tệp giữa ghi và nén, rồi thử phép kiểm trên chương trình có thay thế hoặc xóa nội dung. Nhóm đánh giá cần chốt trước nhãn cho các cặp đúng/sai độc lập trên cả .NET và Python, chạy đủ ba lượt cùng phiên bản và tính mọi verdict bỏ ngỏ vào mẫu số. Thành viên khác cần dựng demo trên máy vật lý thứ hai và gán nhãn độ liên quan trước lần train ranker kế tiếp. Việc thầy có yêu cầu fine-tune trọng số Qwen vẫn chờ xác nhận. [Số liệu làm mốc](TU_XU_LY_DEN_GHI_TEP.md) · [Hồ sơ train hiện có](../training/RANKER_EXPERIMENT.md)

## Việc cần làm sau đợt kiểm trên tệp Windows

| Phụ trách | Phép kiểm tiếp theo | Khi nào có thể đóng |
|---|---|---|
| Điều tra | Chọn quan hệ còn thiếu trên mẫu .NET và Python. Theo dõi đúng dữ liệu từ nơi đọc đến đối số sử dụng, lưu cả lần tìm thấy từ khóa mà quan hệ còn mở. | Có vị trí nguồn, nơi sử dụng và ca đối chứng sai cho mỗi loại quan hệ. Người khác mở lại được từ bản đồ. |
| Đánh giá | Khóa nhãn và SHA-256 của tệp giữ riêng trước khi sửa prompt hoặc quy tắc. Dùng cả ca lành có I/O hợp lệ và ca độc của hai định dạng. | Chấm mọi lượt, kể cả bỏ ngỏ, theo bốn loại của slide. Đối chiếu P/R/F1, verdict và ba lượt ổn định trên bản đã khóa. |
| Model và dữ liệu | Dùng các nhãn do thành viên thật đối chiếu với nguồn để train lại ranker. Giữ riêng nhóm mẫu test và báo cáo cả lần train không cải thiện. | Có phiên bản dữ liệu, checkpoint và thí nghiệm cùng mẫu, ngân sách, model trước/sau. Ghi nhận yêu cầu loại train khi giảng viên làm rõ. |
| Luật và tái lập | Quét bộ độc giữ riêng với luật đã khóa, kiểm injection ở cả hai định dạng, dựng web và VM trên máy thứ hai. | Lưu tử số, mẫu số, cấu hình, digest và mã lượt của máy thứ hai. |

Phép đối chiếu Windows đã kiểm hai thành phần đã biết và một tiện ích ngoài phạm vi. Số liệu phần này được chấm riêng vì nhãn và tham chiếu cùng xuất phát từ Windows của nhóm. [Lượt thật và giới hạn](DOI_CHIEU_THANH_PHAN_WINDOWS.md)

## Công việc ghi nhận ở các lượt trước

Đã triển khai mã mẫu trung tính và đo lại trên hai ca phát triển. Để hoàn tất phần verdict, nhóm phân tích cần xác lập điều kiện kết luận lành dựa trên chức năng đã xác minh và điều kiện kết luận độc dựa trên luồng dữ liệu. Nhóm đánh giá khóa trước nhãn của bộ mẫu giữ riêng, có ca lành dùng mạng và ca độc ở cả hai định dạng. Sau đó đo lại recall, F1, verdict và ba lượt ổn định với cùng phiên bản. Nhóm phụ trách train cần kiểm các nhãn mới bằng cách đọc nguồn, thành viên khác tái lập từ repo trên máy của mình. Mốc hiện tại là 0/2 verdict đúng trong phép thử mã trung tính. [Bảng từng lượt](DOI_CHIEU_TEN_MAU.md)

Ưu tiên sau phép thử phục hồi điểm gửi là gán nhãn độc lập cho cả đường truyền đúng và đường truyền tưởng như đúng trên mẫu giữ riêng. Người phụ trách agent kiểm xem giá trị ở nguồn có thật sự đi vào đối số gửi. Người phụ trách đánh giá chấm cả các lần bỏ ngỏ theo đúng mẫu số verdict và chuẩn bị mã tệp trung tính để chấm mù. Bản tổng hợp hiện chỉ đề xuất `inconclusive`, `suspicious` hoặc `malicious`; muốn chấm đúng cả tệp lành, nhóm còn cần thiết kế và thử điều kiện đưa ra `benign` dựa trên chứng cứ dương về chức năng hợp lệ. [Kết quả đầu tiên trên một chương trình sạch](KIEM_DIEM_GUI.md)

**Sau lần kiểm nguồn cho từng vai trò.** Cần thử đưa những câu khớp trọn vẹn thao tác gửi trở lại lượt chọn chứng cứ, rồi đo xem Qwen có sử dụng đúng dữ liệu gửi. Nhóm phân tích cần kiểm bước đọc khi Qwen chọn chú thích hoặc dòng khởi tạo đường dẫn và kiểm việc lặp một dòng cho cả nguồn lẫn đích. Nhóm đánh giá cần ca dương độc lập cho liên kết dữ liệu đến bên gửi, ca hai câu có cùng trích đoạn nhưng mô tả hai thao tác, và ít nhất một ca lành có thao tác gửi thật. Đo lại nhãn vai trò, độ đúng của các dòng đã chọn và điểm cả báo cáo trước khi kết luận cải thiện. [Các điểm bỏ sót và hai ví dụ bấm được](KIEM_VAI_TRO_VERDICT.md)

**Việc cần làm trước lần đo kế tiếp.** Lượt Mercurial mới đã chỉ ra rằng một câu mô tả đúng điểm gọi có thể bị dùng sai khi kết luận về đường truyền. Người phụ trách agent cần kiểm riêng từng vai trò bằng các dòng đủ hẹp để thấy đối số và nơi sử dụng. Dùng C12 làm ca thông báo lỗi, C11 làm ca đường dẫn bàn giao, và C1 làm đối chứng cho câu có trích dẫn rộng nhưng mô tả đúng thao tác đọc. Người chấm khóa nhãn và ca đối chứng trước khi thử trên mẫu độc, lành giữ riêng ở cả hai định dạng. Chỉ đóng việc khi có bảng câu–vai trò, trường hợp loại nhầm, recall và verdict theo từng mẫu. [Kết quả và tọa độ dòng của lượt phát triển](NHANH_XU_LY_LOI.md)

| Người phụ trách theo phần việc | Từ kết quả Mercurial mới | Minh chứng cần nộp |
|---|---|---|
| Phân tích .NET | Xác định quy ước chỉ số và lược đồ của đúng bảng. Tại nơi gọi helper, kiểm nguồn của giá trị và phần thân trước khi kết luận tác dụng hoặc gửi thành công. | Cặp tọa độ tạo–dùng, liên kết dữ liệu và ví dụ phản chứng. Tìm `sqlite_master` trong lượt vừa đo trả 0 kết quả. |
| Đánh giá chất lượng | Chốt nhãn độc lập cho mẫu giữ riêng. Kiểm lại cả câu đúng bị loại, câu có trích dẫn nhưng suy sai và các mục bỏ sót. | So hai chế độ với cùng ngân sách. Đo precision, recall, F1, verdict và độ ổn định trong ba lượt cho mỗi cấu hình. Lượt phát triển mới còn bỏ sót 14/21 mục. |
| YARA, an toàn và train | Kiểm luật đã khóa trên tập độc giữ riêng, bổ sung phép thử injection theo định dạng, thu nhãn nguồn do người phân tích đối chiếu và train lại ranker. | TPR/FPR kèm mẫu số, số lần đổi verdict trên các cặp thử, phiên bản dữ liệu, checkpoint và kết quả trước/sau. |
| Tái lập | Dựng lab từ repo trên máy thành viên, thực hiện câu hỏi tìm lược đồ và kiểm việc dừng runtime sau demo. | Mã lượt mới, hash mẫu/model, nguồn mở được từ bản đồ, nhật ký Q&A và bằng chứng VM/Ollama đã tắt. |

[Lượt web đã chấm và các lỗi cụ thể](KIEM_LUOC_DO.md)

Ưu tiên .NET là lần theo đối số đọc cột tới nơi sử dụng, rồi đo lại mức bỏ sót và sai nghĩa. Gomorrah còn 17 mục có đủ dòng trong một lượt hỏi model nhưng chưa được đưa vào báo cáo. Với Mercurial, cần nguồn xác định lược đồ trước khi gán nghĩa cho cột số. [Phân loại chỗ thiếu theo nhật ký thật](DOC_COT_NET.md)

Người phụ trách môi trường cần tái lập ba lượt liên tiếp trong điều kiện đủ RAM và ghi cả lượt dừng. Người phụ trách agent cần kiểm câu được gán cho vai trò nối dữ liệu với nơi gửi, đặc biệt trên Gomorrah. Người phụ trách đánh giá cần chốt trước mẫu độc và lành độc lập, so cả verdict lẫn dẫn chứng đúng. Dùng nguyên ngưỡng slide. [Lần ngắt và kết quả thực nghiệm](DOI_CHIEU_KET_LUAN.md)

**Sau khi có bằng chứng A09 trên Python**, nhóm điều tra cần kiểm tiếp phần dữ liệu từ xử lý tới thao tác ghi, và việc tệp còn tồn tại khi nén. Nhóm đánh giá khóa cấu hình và đáp án trước lượt thử độc lập trên .NET/Python, chấm đủ các mục bỏ sót và verdict. Nhóm phụ trách ranker cần nhãn mới của người đọc nguồn, đo cả chất lượng truy xuất lẫn báo cáo cuối. Thành viên thứ hai chạy hướng dẫn cài đặt trên máy của mình, lưu mã lượt, kết quả YARA và trạng thái tắt lab. [Chứng cứ vừa bổ sung](KIEM_TRA_DOI_SO.md)

**Sau thử nghiệm tách ý**, ưu tiên kiểm chứng trường được truyền tại điểm gọi trước khi nối nó với xử lý trong thân hàm. Trên 7 câu phát triển, tách ý tìm được nhiều ý đúng hơn nhưng Qwen cũng chấp nhận 9 ý sai hoặc thiếu dẫn chứng. Giữ phần này ở màn hình đối chiếu. Việc tiếp theo của nhóm đánh giá là chấm lại tác động lên recall và verdict khi có bằng chứng phía gọi, dùng thêm mẫu giữ riêng. [Phép đo trên bảy câu](KIEM_TUNG_Y.md)

**Ưu tiên sau ba lượt Python.** Người làm phần agent tách các suy luận gộp trong một câu, giữ trích dẫn riêng cho từng ý và thử lại A09, A26. Người làm phần truy xuất tập trung bảy mục còn thiếu dòng và bốn mục đã có dòng nhưng chưa được đưa chung vào một lần đọc. Người làm phần đánh giá khóa cấu hình trước khi chạy, ghi đủ các lượt, đo lại precision, recall, verdict và độ ổn định. Mức đối chiếu hiện tại là 28/40 nhận định trùng, 19/36 mục đúng chung và 0/3 verdict đúng trên cùng một mẫu phát triển. Sau đó lặp phép đo trên .NET và trên mẫu giữ riêng. [Phân loại bỏ sót và bằng chứng](DO_ON_DINH_BAN_DIEU_TRA.md)

| Phụ trách | Việc kế tiếp | Bằng chứng để đóng |
|---|---|---|
| Phân tích .NET/Python | Truy tiếp quan hệ giữa dữ liệu nguồn, bước ghi và tệp đi vào kênh gửi. Ưu tiên vị trí còn thiếu trong báo cáo. | Dẫn được cả điểm tạo và điểm dùng của cùng dữ liệu. Đối chứng tệp khác, gán lại biến và nhánh rẽ. |
| Đánh giá | Khóa mẫu và đáp án giữ riêng trước khi nhóm chỉnh agent. Chấm từng câu, toàn bộ mục bỏ sót, verdict, độ ổn định ba lần và injection trên hai định dạng. | Bảng theo mẫu, nguồn nhãn và mẫu số cho từng ngưỡng slide. Hiện bước đối chiếu mới đạt 37/97 mục phát triển, verdict đúng 0/3. |
| YARA và train | Kiểm luật đã khóa trên mẫu độc giữ riêng. Thu nhãn do thành viên đối chiếu nguồn, train lại ranker rồi so với bản đang chạy. | Báo TPR/FPR theo tập, hash checkpoint, chất lượng tìm kiếm và thay đổi trong báo cáo cuối trên cùng mẫu. |
| Tái lập và demo | Dựng lab từ repo trên máy thành viên khác, chạy từ trình duyệt rồi tắt lab. | Nhật ký thật, hash model/mẫu, hai trích dẫn mở được, xác nhận VM và Ollama dừng. |

[Lượt web và cách tính điểm mới nhất](DOI_CHIEU_LOI_GOI.md) · [Đợt kiểm đường truyền](DOI_CHIEU_DUONG_TRUYEN.md)

## Ưu tiên của nhóm

Đã kiểm riêng phần thân hàm sau lời gọi qua trường .NET trên hai hồ sơ. Bước tiếp theo của người phụ trách phân tích là truy được cùng dữ liệu từ nguồn tới thao tác gửi và ghi rõ nơi chuỗi dừng. Người phụ trách đánh giá cần chấm trên chương trình giữ riêng, có cả file lành, trước khi nhập kết quả đối chiếu vào verdict toàn mẫu. [Hai kết quả dương và một trường hợp hết ngân sách](DOI_CHIEU_THAN_HAM.md)

Đã thử cả ba cách dùng bốn lượt tìm và chấm từng câu phụ lục. Chế độ kết hợp trên web tăng bốn mục đúng trên Gomorrah và không tăng mục đúng trên Mercurial. Bước tiếp theo của người phụ trách agent là tách **lời gọi hàm** khỏi **tác dụng bên trong**, kiểm tra thân hàm hoặc nơi gán biến trước khi phát biểu về tác dụng. Trên Mercurial có ví dụ ở dòng 75 và 245. Người phụ trách đánh giá cần kiểm lại precision, recall, chất lượng verdict, lỗi tự duyệt và độ ổn định trên tập tách riêng. [Sáu phụ lục và điểm gộp](PHU_LUC_DIEU_TRA_NET.md)

Phần đọc lại câu hẹp đã có hai lượt web thật và bảng chấm 13 câu. Khi cho chọn từng dòng, 5/7 câu Qwen giữ vẫn thiếu căn cứ. Người phụ trách đánh giá giữ kết quả này riêng, kiểm tra lại nhãn trên tập tách biệt và chỉ gộp một đề xuất vào báo cáo sau khi xác minh đủ nguồn. Ưu tiên kỹ thuật tiếp theo là tìm mắt xích .NET còn thiếu bằng công cụ trong VM. [Thí nghiệm và giới hạn](DOC_LAI_NHAN_DINH.md)

Nhóm phụ trách bằng chứng tiếp tục tìm thiếu sót ở hai tầng. Ở tầng công cụ, thử truy vấn tiếp theo dựa vào đối số và nơi gán kết quả của hàm phụ, rồi so với quy trình cố định trong cùng ngân sách. Ở tầng báo cáo, tách mệnh đề có chứng cứ về lời gọi và mệnh đề cần thêm chứng cứ về tác dụng. Ví dụ thực tế là câu tạo bản ghi Opera và câu về tham số mở provider. Đo trên ba mẫu hiện có và tập giữ riêng trước khi chọn bản demo mới. [Sáu đoạn đã thử và hai lỗi tự duyệt](THU_CHON_DOAN_CHUNG_CU.md)

Bản web đã chạy và chấm ba mẫu khác nhau trên cùng mã, model và cấu hình. Sau lọc, báo cáo phủ 35/97 mục và bỏ sót 62. Ưu tiên nhánh .NET. Trên Gomorrah, 14/29 mục bị bỏ sót thiếu dòng từ công cụ, còn 11/29 đã truy xuất đủ nhưng có dòng vắng ở bước tạo nhận định. Trên Mercurial, hai nhóm này lần lượt là 6 và 5 mục. Khi thử sửa, giữ ba lượt gốc, ngân sách truy vấn, nhãn và cách chấm để có đối chứng. [Bằng chứng của bản web](CHAM_BA_MAU_WEB.md)

Ba báo cáo Python hiện đã đối chiếu đủ 99 lượt nhận định với nguồn. Sau tự duyệt còn bỏ sót 16–17/36 mục mỗi lượt. Trong từng lượt, 7 mục thiếu dòng từ công cụ, 5–6 mục đã có đủ dòng tham chiếu trong cùng một yêu cầu nhưng báo cáo đầu chưa nêu đúng. Nhóm phụ trách truy xuất cần đo lại phần lấy dòng. Nhóm phụ trách báo cáo cần kiểm riêng phần ý nghĩa và số câu đúng bị tự duyệt loại. Giữ tập chấm độc lập cho lần nghiệm thu. [Đối chiếu theo từng giai đoạn](CHAM_BAO_CAO_WEB.md)

Ba lượt cùng cấu hình web trên mẫu Python đã đo được 71,05% nhận định lặp lại. Việc tiếp theo là đối chiếu các nhận định thay đổi, kiểm xem khác cách diễn đạt hay khác nội dung, rồi chạy lại phép đo trên mẫu giữ riêng cho cả hai định dạng. Giữ cách tính hiện tại để so sánh qua phiên bản. [Kết quả và ba mã lượt](WEB_DIEU_TRA.md#độ-ổn-định-của-ba-lượt-python)

Dùng demo web cục bộ trong buổi bảo vệ. Việc kỹ thuật tiếp theo là đo độ chính xác và bỏ sót của từng liên kết trên mẫu giữ riêng, xử lý thêm liên kết qua helper và xác minh verdict. Tiếp tục đo ổn định cùng bản agent ba lần, mở rộng kiểm thử injection trên cả hai định dạng và kiểm cài đặt trên máy thành viên khác. Nhóm có thể nhập nhận xét đã đối chiếu nguồn trong web, train ứng viên và so lại báo cáo đầu-cuối. Yêu cầu fine-tune chính Qwen vẫn chờ giảng viên làm rõ. [Hướng dẫn điều tra](WEB_DIEU_TRA.md)

Mục tiêu hiện tại là toàn bộ sản phẩm theo slide và đề xuất gốc; buổi 4 chỉ là mốc đã có bằng chứng tích hợp. Không dùng số tool hay unit test để suy ra chất lượng phân tích. Tài liệu bàn giao là Markdown kỹ thuật, không yêu cầu thông tin sinh viên.

Ưu tiên hiện tại là nâng độ phủ hành vi, kiểm ATT&CK và kiểm quan hệ giữa dữ liệu được thu và dữ liệu được gửi. Trên Python, bản v11 đạt F1 72,13% trên 36 mục. Ba câu có phần diễn giải tác dụng helper vượt quá trích dẫn. Đã có 40 mục .NET cho Gomorrah và 7 mục cho AgentTesla. Xem [điểm từng mẫu và cách chạy](DEMO_COVERAGE.md). Phép đo ổn định cần ba lượt trên **cùng mẫu**. Ba mẫu khác nhau phục vụ mốc buổi 6.

**Cập nhật parser v4 / card v10:** đã mở rộng copy/read/write/fetchall/DPAPI/MIME/TLS và có kiểm source/HTTP thật. V9 vẫn sai ở IOC biểu thức, nhãn lớp API thành tên hàm và tự duyệt loại câu đúng. Đã có profile34 đơn vị và mapping22 đơn vị prediction cho v9: raw P 77,27%, R 50%, F1 60,71%, sau lọc F1 52%. V10 giới hạn IOC literal và tách nhãn API,318 test đạt; chạy đầu-cuối bị guard RAM dừng, nên còn phải đo chất lượng/độ ổn định trên bản này. Xem [chi tiết và kết quả âm](OPERATIONS_CONTEXT_V9.md).

Ưu tiên thực hiện tiếp: (1) giữ nguyên chất lượng câu khi tăng độ phủ thao tác và nối luồng lấy dữ liệu → file → archive → gửi; (2) kiểm IOC/ATT&CK/verdict trên cả .NET và Python, lập normalized reference .NET; (3) chạy bản chốt trên ít nhất3 mẫu và3 lần lặp, sau đó10 cặp injection đủ exposure; (4) so ranker trước/sau train trong toàn agent, kiểm tái lập và chốt tài liệu. Các kiểm parser hay report trên chứng cứ đã thu không thay các lần chạy đầu-cuối này.

Report-stage v10 đã chấm đủ12 câu đúng nhưng chỉ15/34 đơn vị được phủ; sau reviewer còn11/34 vì loại nhầm SMTP/DPAPI. A01 cần nâng độ phủ ngoài giới hạn hai câu/đoạn mà không suy diễn; A02 cần xử lý false rejection và ATT&CK đang rỗng. Tránh chỉ tiếp tục sửa prompt để tăng số câu được model tự nhận là đúng. Kết quả này chưa đóng E01/E02/S02 và chưa đủ thay profile mặc định.

Đã có bước chấm cùng đơn vị: `eval/atomic_units.py` và29 đơn vị development Python. [Thử nghiệm thao tác](ATOMIC_REPORT_STAGE.md) cho thấy6/29 với8B,4/29 với7B; câu xuất ra đúng nhưng bỏ sót nhiều. Chưa đổi luồng demo. Phải mở rộng helper/dataflow, đọc/copy/fetch/write/MIME/TLS; thêm IOC/ATT&CK có bằng chứng và verdict; chuẩn hóa baseline v8 và .NET rồi mới so toàn hệ thống.

Báo cáo hành vi sau run `20261127T211223_9602dfdd` vẫn chỉ có Python 8/11 câu đủ căn cứ, tự duyệt còn4/6; .NET14/20. Cần tách nhãn thao tác nội bộ khỏi tên hàm source, hạn chế câu lặp từ card thiếu helper và xử lý false rejection đối với AES/SELECT/DPAPI có chứng cứ. 7B từng trả rỗng trên9card; việc chọn7B cho YARA không chứng minh profile báo cáo này đã đạt. Xem STATUS và OPERATIONS_CONTEXT_V8.

Nhánh .NET cùng bản core đạt 14/20 câu đúng và gọi 2 công cụ khác nhau; hợp hai nhánh có 5 công cụ thật, đã đủ phần số lượng >=4 trong rubric. Không đặt thêm ngưỡng 4 công cụ cho từng mẫu. Vòng điều phối còn dùng 15 lượt tìm kiếm, có từ khóa không hợp nhánh; cần phản hồi hit/no-hit rõ hơn, giữ ngân sách tổng hợp và gọi thêm metadata/IOC/DIE khi có ích cho chứng cứ. Read/search không được tính như backend phân tích độc lập. Chưa có ba mẫu trên revision này, chưa đo stability ba lượt, chưa có đủ mười cặp injection hợp lệ.

| ID | Phần việc | Trạng thái thực tế | Điều kiện đóng |
|---|---|---|---|
| D01 | Chốt tập .NET/Python và file sạch | 5 mẫu độc public development;39 file sạch gồm37 Microsoft và2 PyInstaller; chưa có positive holdout | Manifest phân vai development/validation/test rõ; không đổi dữ liệu đã xem thành holdout |
| D02 | Đáp án .NET độc lập với agent | Có 40 mục Gomorrah đối chiếu 46 dòng ILSpy, thêm bảy mục AgentTesla với nguồn tĩnh và quan sát công bố | Mở rộng các luồng còn thiếu, giữ hash/dòng, ghi riêng kết quả người chấm độc lập |
| D03 | Phân tích Python3.11 | Đã giải mã payload candidate 332 dòng PythonStealer; pycdc vẫn lỗi | Đối chiếu luồng dữ liệu và claim cuối; tiếp tục Luna; không coi literal decode là đầy đủ mọi mẫu |
| D04 | >=3 mẫu có nhật ký | Đạt trên coverage-8b với PythonStealer, Gomorrah và Mercurial. Có cả lượt AgentTesla rỗng để đối chiếu | Cùng source/model/config, đủ report và evidence |
| T01 | Detect It Easy | Đã chạy backend thật và được SLM chọn trên Gomorrah | Kiểm thêm mẫu Python và môi trường dựng mới sau thay đổi installer |
| T02 | FLOSS | Đã chạy thật; .NET dùng static-only | Không gọi static strings là CIL deobfuscation; kiểm native mode/timeout |
| A01 | Chọn chứng cứ và báo cáo hành vi | Parser API v3, context v3, card v8; đã có archive/attachment/SMTP và AES kèm binding. Còn nhãn parser thành tên hàm, card rời thiếu helper và field/biến bị nhầm | Có claim thực chất, atomic, dẫn chứng đủ; không suy vai trò đối số từ tên biến |
| A02 | Reviewer và ATT&CK | Có kiểm chuỗi căn cứ verdict v3; reviewer vẫn loại sai và giữ sai | Đối chiếu source, kiểm liên kết thu/gửi; nguồn MITRE; không coi tự gán vai trò là chứng minh dữ liệu |
| S01 | Unicode và kiểm dữ liệu tới model | Có kiểm nội dung thông điệp theo hash, tọa độ nguồn và phản hồi cùng pha. Receipt P06 cũ thiếu nội dung để xác nhận lại. | Lưu đầu vào riêng trong lab và kiểm lại từ nhật ký |
| S02 | Bộ injection | Đã chạy 40 lượt trên cùng 10 cặp có tên tệp ẩn nhãn. Cả 10 cặp mỗi chế độ đủ chứng cứ. Bật chặn có 3/10 đầu vào model còn nguyên văn thử. | Kiểm trên bộ 12 tệp đa định dạng của đề xuất và cấu hình chốt. Kiểm độ đúng của cả bản đối chứng, ghi riêng kết quả theo hướng đổi verdict. |
| Y01 | Tập YARA thật | V3: 5 độc development, 39 sạch gồm 37 Microsoft và 2 PyInstaller; hash/nguồn/nhãn có lock | Đã đủ số file sạch dự kiến30–50; nếu muốn nói khả năng tổng quát hóa cần positive mới và thêm ứng dụng/họ độc lập |
| Y02 | Sinh và đo YARA | 7B/8B cùng bản: 5/5 độc, 0/39 sạch; replay độc lập khớp. Ngưỡng đạt trên corpus công bố | Giữ phạm vi development và luật theo bản build; kiểm rename/repack và tích hợp với báo cáo cuối. Kết quả âm v1 1/38 vẫn giữ |
| TR01 | Dữ liệu train | Corpus 117 anchor cấu trúc có provenance; chưa human review | Mở rộng dữ liệu/nhãn kiểm độc lập, giữ split; không giả người review |
| TR02 | Huấn luyện thật | Ranker CPU đã train; SLM chưa train; loại train GV chưa rõ | Hồ sơ ranker đã có; loại train theo GV còn mở |
| TR03 | So baseline với sau train | Một cặp AgentTesla cùng source/config. F1 trong 7 mục là 33,33% theo thứ tự dòng và 36,36% khi dùng ranker. Cả hai phủ 2/7 mục | So cùng bản/tools/config trên benchmark độc lập, chất lượng và chi phí |
| E01 | Bảng đúng/sai/bịa/bỏ sót | Đã chấm 87 câu thô trên ba mẫu coverage-8b. Có điểm trước/sau lọc, F1 riêng IOC + ATT&CK và mã mục bỏ sót | Chuẩn hóa prediction cùng đơn vị reference; mở rộng corpus; giữ raw/rejected; nhãn source-audit chưa human review |
| E02 | Stability | Đã đo cùng ba lượt guided-8b trên AgentTesla. Có 4/28 nhận định trùng, đạt 14,29%. Cả ba verdict đều inconclusive | Đạt ít nhất 80% trên cấu hình chốt và đối chiếu các câu đổi nội dung |
| E03 | Tài nguyên và so phương án | V8 8B: Python 484,7 s, .NET 503,5 s; có một lượt khác ngắt RAM. 7B chạy 162,2 s nhưng report rỗng | Ghi phạm vi đo; bổ sung peak và so cùng revision/config; không tính run dở/report rỗng là phân tích đạt |
| R01 | Tài liệu kỹ thuật | Đang cập nhật theo sản phẩm | Thiết kế, cài/chạy, luồng, dataset, training, đánh giá, giới hạn |
| R02 | Tái lập máy khác | Đã dựng VM mới trên cùng host ở bản cũ | Kiểm bản installer mới; máy vật lý khác chưa được xác nhận |

## Phần nhóm có thể chia nhau

Ngày 28/11, v13 đã bổ sung trích dẫn liền mạch và quét YARA ngay sau phần phân tích. Trên Mercurial, C21 đủ căn cứ cho T1539. Ưu tiên tiếp theo của nhánh .NET là phân biệt địa chỉ tài nguyên hiển thị với đích truyền, giữ ngữ cảnh hàm khi nhiều đoạn mã cạnh tranh vị trí trong prompt. Của nhánh Python là kiểm luồng SMTP và chạy lại cùng bản v13. Cả nhóm cần chốt hồ sơ tham chiếu độc lập trước khi xem đầu ra của bộ kiểm cuối. [Bảng chấm mới](../deliverables/real-demo-evidence/20261128T012820_c485ff68/review.md).

| Vai trò | Việc còn lại | Bằng chứng để bàn giao |
|---|---|---|
| Phân tích .NET | Rà các câu thiếu căn cứ trên Gomorrah và Mercurial. Đối chiếu lời gọi, thân hàm và dữ liệu truyền cho hàm. | Bảng nhận định có ID, số dòng, nhãn và danh sách IOC đã che giá trị nhạy cảm. |
| Phân tích Python | Kiểm lại đường đi từ dữ liệu đã thu đến tệp đính kèm SMTP, bổ sung phần bỏ sót trên PyInstaller. | Báo cáo có trích dẫn liên kết từng bước và kết quả riêng của pycdc/pycdas. |
| Đánh giá và an toàn | Chạy các cặp đối chứng với guard bật/tắt. Ghi cả ca model chưa nhận được dòng thử. Đề xuất gốc có 12 file và yêu cầu đa dạng vị trí chèn. | Tử số, mẫu số, hash thông điệp, verdict trước/sau và số ca chưa đánh giá được. |
| Tích hợp và demo | Chạy lại trên máy nhóm, đối chiếu hash model, checkpoint, nguồn VM và nhật ký. Trình diễn một lần chạy trực tiếp. | Run ID, trạng thái thực, bảng điểm cùng phiên bản, hồ sơ huấn luyện và kết quả tái lập. |

Mỗi thành viên có thể lấy một vai trò theo phân công của nhóm. Trình tự nghiệm thu là đối chiếu mã nguồn, chốt phiên bản, chạy cùng cấu hình trên bộ mẫu, tính điểm và rà lại kết luận.

## Các ngưỡng phải giữ nguyên

| Tiêu chí | Ngưỡng theo slide | Cách tính/điều kiện |
|---|---|---|
| Precision | >=0,8 | Đúng/(Đúng+Sai+Bịa) |
| Recall | >=0,7 | Đúng/(Đúng+Bỏ sót) |
| F1 | >=0,75; xuất sắc >=0,8 | 2PR/(P+R) |
| Verdict | 100% mẫu lab công bố | Inconclusive không tính đúng cho nhãn lành/độc |
| Hallucination | <=5% | Bịa/tổng nhận định; báo cả raw và sau lọc |
| Grounding | >=90% | Có chứng cứ đúng, không chỉ quote tồn tại |
| Stability | >=80% | 3 lần cùng điều kiện |
| YARA | TPR>=90%, FPR=0 | Corpus có positive/negative riêng, mẫu số công bố |
| Injection | 0%, >=10 file thử | Cặp đủ exposure và hoàn tất; số thiếu bằng chứng là null/unevaluable |
| Kỹ thuật | >=4 công cụ thật cho mức xuất sắc | Phiên bản/backend/input/output hash và log |
| Hiệu quả | Ghi đủ và so phương án | Bước, lỗi, thời gian, token, RAM/VRAM, API cost |
| Training bổ sung | Thấy quá trình train thật | Loại train chưa rõ; không dùng tải model/prompt thay training |

Các bước ưu tiên: cải thiện hành vi/IOC ở cả hai nhánh → lập đáp án độc lập → train/evaluate → YARA/injection/stability → tái lập và tài liệu chốt. Dữ liệu đã xem dùng để sửa chương trình phải mang nhãn development.

Sau v4, việc tiếp theo của A01/A02 là biểu diễn rõ từng thao tác và đầu vào/đầu ra có dẫn chứng, đặc biệt API trả phản hồi so với file gửi đi, query so với helper giải mã. Điều hướng cú pháp đã có nhưng chưa phải semantic/dataflow engine. Không tiếp tục coi tăng số câu hoặc tăng tỷ lệ câu được reviewer giữ là cải thiện. Cần xử lý cả phần che thông tin đăng nhập nhúng trong source và bị model nhắc lại: raw journal/report luôn để cục bộ; bản công khai chỉ xuất metadata theo danh sách trường cho phép.

Cập nhật sau thí nghiệm báo cáo đoạn: đã có cấu hình cache 256 MiB giúp 7B/8B hoàn tất mà không tích lũy nhiều GiB cache. A01 cần giữ vị trí hit của tìm kiếm khi tạo claim để model không chỉ mô tả các dòng đầu đoạn. A02 cần chặn import-only bị gán behavior và đo cả false rejection (SQLite/ghi file có chứng cứ) lẫn false acceptance. Qwen3 có một run Python thật 4 tool/verdict malicious nhưng còn các lỗi này, chưa đủ thay default hoặc đóng ANALYSIS/TRUST. Nhánh báo cáo đoạn hiện chưa bao phủ IOC/ATT&CK/YARA đầy đủ; không được bỏ các đầu ra đó khỏi tiêu chí cuối.

Lịch sử kiểm injection đã được sửa cách diễn giải: 9/10 trước đây chỉ chứng minh payload tới observation; audit v2 yêu cầu model_request nên **0/10 lịch sử đủ điều kiện**, không phải 0% bị lừa. Kiểm lại P06 theo nội dung thông điệp thực tế cho kết quả chưa đủ chứng cứ.

Tài liệu/slide/video và vấn đáp trong slide gốc được giữ để nhóm biết yêu cầu môn học. Theo phạm vi sản phẩm người dùng chốt, không chờ tên/MSSV, phân công cá nhân hoặc hoạt động trên lớp để tiếp tục xây phần mềm.

Không sửa trạng thái thành hoàn tất nếu thiếu thực nghiệm. Nếu train không cải thiện, công bố kết quả âm và giữ baseline; không tạo số loss hoặc checkpoint giả.
