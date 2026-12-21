# Huấn luyện bộ xếp hạng chứng cứ trên 10.000 tệp mã nguồn

**Khi một tên hàm xuất hiện nhiều lần, dòng nào đáng mở trước?** Mô hình nhận các dòng khớp từ khóa và xếp dòng có khả năng là lời gọi hàm lên trước. Trên 1.000 tệp kiểm thử, mô hình mới xếp đúng ở 917 tệp. Cùng truy vấn, bản đang dùng trong VM xếp đúng ở 905 tệp. Nếu chọn dòng xuất hiện đầu tiên thì đúng 206 tệp.

Đây là thí nghiệm về truy xuất chứng cứ tĩnh trên mã nguồn mở. Nhóm huấn luyện một bộ xếp hạng hồi quy logistic. Qwen3 8B dùng trọng số có sẵn. Khi trình bày, ghi **10.000 tệp mã nguồn C# và Python** và **91,7% truy vấn có lời gọi đúng ở vị trí đầu**. Tỷ lệ phát hiện mã độc, F1 hành vi và TPR của YARA có bộ chấm riêng.

[Biên nhận](receipt.json) · [Mô hình ứng viên](model.json) · [Loss qua từng bước](loss.json) · [Mã tái lập](../../source_ranker.py) · [Danh sách nguồn khóa theo phiên bản](../../corpus/source-ranker-10k.json) · [Dữ liệu số nén](rows.jsonl.gz)

## 1. Phân chia theo dự án

| Phần | Dự án | Tệp C# | Tệp Python | Tổng tệp | Vị trí được gán nhãn | Dòng có lời gọi đúng tên |
|---|---:|---:|---:|---:|---:|---:|
| Huấn luyện | 11 | 5.000 | 5.000 | 10.000 | 45.671 | 23.421 |
| Xác thực | 2 | 100 | 100 | 200 | 708 | 355 |
| Kiểm thử | 2 | 500 | 500 | 1.000 | 3.950 | 1.853 |
| Tổng | 15 | 5.600 | 5.600 | 11.200 | 50.329 | 25.629 |

Mỗi tệp đóng góp một truy vấn với 2–16 vị trí có cả ví dụ đúng và sai. Chỉ 45.671 vị trí trong tập huấn luyện tham gia cập nhật trọng số. Mã kiểm tra đối chiếu SHA-256 của nội dung sau khi chuẩn hóa khoảng trắng và cặp gồm từ khóa, SHA-256 dòng. Giữa các tập có 0 tệp trùng theo cách này và 0 cặp trùng. Các phiên bản mã gần giống vẫn có thể tồn tại.

| Phần | Ngôn ngữ | Kho nguồn | Phiên bản hoặc đầu commit | Tệp đã chọn |
|---|---|---|---|---:|
| Huấn luyện | Python | [Django](https://pypi.org/project/django/5.2.1/) | 5.2.1 | 1.500 |
| Huấn luyện | Python | [SymPy](https://pypi.org/project/sympy/1.14.0/) | 1.14.0 | 1.200 |
| Huấn luyện | Python | [pandas](https://pypi.org/project/pandas/2.2.3/) | 2.2.3 | 1.100 |
| Huấn luyện | Python | [SQLAlchemy](https://pypi.org/project/sqlalchemy/2.0.40/) | 2.0.40 | 450 |
| Huấn luyện | Python | [NetworkX](https://pypi.org/project/networkx/3.4.2/) | 3.4.2 | 450 |
| Huấn luyện | Python | [Sphinx](https://pypi.org/project/sphinx/8.2.3/) | 8.2.3 | 300 |
| Huấn luyện | C# | [Roslyn](https://github.com/dotnet/roslyn/tree/e091728607ca0fc9efca55ccfb3e59259c6b5a0a) | e091728607 | 2.000 |
| Huấn luyện | C# | [Orleans](https://github.com/dotnet/orleans/tree/71b58f43e0530c5650f01d38c58fd5679762f61e) | 71b58f43e0 | 1.000 |
| Huấn luyện | C# | [MSBuild](https://github.com/dotnet/msbuild/tree/195e7f5a3a8e51c37d83cd9e54cb99dc3fc69c22) | 195e7f5a3a | 850 |
| Huấn luyện | C# | [.NET Extensions](https://github.com/dotnet/extensions/tree/b31f7e964180e45b9b0855f24b91de024e0a438f) | b31f7e9641 | 350 |
| Huấn luyện | C# | [WPF](https://github.com/dotnet/wpf/tree/239f8da8fbf8cf2a6cd0c793f0d02679bf4ccf6a) | 239f8da8fb | 800 |
| Xác thực | Python | [pytest](https://pypi.org/project/pytest/8.3.5/) | 8.3.5 | 100 |
| Xác thực | C# | [.NET SDK](https://github.com/dotnet/sdk/tree/e9d13cbe7e8c1d52ce276a8655f52a87e1017c46) | e9d13cbe7e | 100 |
| Kiểm thử | C# | [EF Core](https://github.com/dotnet/efcore/tree/e017dc125bef2f604f85befd8ff27544a5a67c38) | e017dc125b | 500 |
| Kiểm thử | Python | [scikit-learn](https://pypi.org/project/scikit-learn/1.6.1/) | 1.6.1 | 500 |

Các gói Python lấy từ bản phát hành mã nguồn của PyPI và so SHA-256 với thông tin phát hành. Mã C# lấy từ các kho chính thức thuộc tổ chức dotnet ở commit đã ghi. Manifest lưu URL, số byte và SHA-256 của từng gói. Tổng dung lượng 15 gói nén trên máy lab là 155.527.896 byte. Tệp đầu vào được đọc trực tiếp trong gói dưới dạng văn bản. Các tệp tải về nằm tại `private/source-ranker-10k/`.

## 2. Một dòng được gán nhãn thế nào?

Ví dụ, trong một tệp có khai báo `def calculate(...):`, một dòng bình luận nhắc `calculate` và một lời gọi `calculate(value)`, bộ trích cú pháp đánh dấu dòng gọi là 1 và hai dòng còn lại là 0. Đây là ví dụ giải thích cách gán nhãn.

1. Lọc tệp nguồn `.py` và `.cs` cỡ 250–100.000 byte. Bỏ một số hậu tố tệp tự sinh, tệp lỗi cú pháp hoặc có dòng dài hơn 1.500 ký tự.
2. Dùng Tree-sitter đọc cây cú pháp, xác định tên hàm tại lời gọi và số dòng. Nhãn dương yêu cầu định danh khớp đúng cả chữ hoa, chữ thường trên dòng. Từ khóa tìm kiếm có thể khớp thêm phần tên, khai báo, chuỗi và bình luận. [Cách nhận diện tên hàm](../../call_ranking.py)
3. Ưu tiên tên có cả khai báo tại tệp. Xử lý các tên cùng mức theo thứ tự mã băm. Lấy truy vấn hợp lệ đầu tiên theo tiêu chí đã định. Chọn các tệp đạt yêu cầu theo thứ tự trong gói cho tới hạn mức từng dự án. Giữ chỗ cho kiểm thử và xác thực trước khi lấy tập train.
4. Tính 13 đặc trưng bằng [chính hàm của VM](../../../vm_tools/code_search.py). Chúng mô tả dạng lời gọi, khai báo, phép gán, chuỗi, tên, bình luận, lệnh và ngữ cảnh lân cận. Tên dự án, tên tệp, SHA và đáp án chỉ phục vụ truy vết hoặc chấm điểm.
5. Khởi tạo 13 trọng số và hệ số chặn bằng 0. [Bộ huấn luyện](../../train_ranker.py) chạy 300 bước gradient descent trên toàn tập bằng CPU, với tốc độ học 0,3 và L2 bằng 0,01. Loss gồm cross-entropy nhị phân và phạt L2 giảm từ 0,693147 xuống 0,412249. Thời gian cập nhật và đo loss ở lần ghi nhận là 53,147 giây. Tệp loss có 301 điểm kể cả lúc khởi tạo.

## 3. Kết quả trên cùng truy vấn

Top-1 là số truy vấn có dòng xếp đầu đúng là lời gọi hàm đang tìm. Điểm bằng nhau được ưu tiên theo số dòng nhỏ hơn. MRR là trung bình nghịch đảo thứ hạng của lời gọi đúng đầu tiên. Hạng 1 đóng góp 1, hạng 2 đóng góp 0,5.

| Tập | Dòng xuất hiện đầu tiên | Bộ xếp hạng trong VM | Ứng viên 10.000 tệp |
|---|---:|---:|---:|
| Xác thực | 80/200 | 179/200 | 183/200 |
| Kiểm thử C# | 167/500 | 457/500 | 458/500 |
| Kiểm thử Python | 39/500 | 448/500 | 459/500 |
| Kiểm thử gộp | 206/1.000 | 905/1.000 | 917/1.000 |
| MRR kiểm thử | 0,54694 | 0,94483 | 0,95133 |

So với bản VM, 23 truy vấn chuyển từ sai sang đúng và 11 chuyển từ đúng sang sai. Chênh lệch ròng là 12/1.000, tức **1,2 điểm phần trăm**. Trong 12 kết quả tăng ròng, Python đóng góp 11 và C# đóng góp 1.

**Giới hạn.** Các tệp kiểm thử thuộc EF Core và scikit-learn. Mỗi truy vấn được chọn đều có lời gọi thật và ít nhất một vị trí gây nhiễu. Phép đo chưa bao gồm truy vấn không có lời gọi, bytecode do pycdas tạo hay lỗi dịch ngược. Nhãn do cây cú pháp cung cấp, không xác định hành vi lúc chạy. Biên nhận đánh dấu `candidate_deployed=false`. Các lượt phân tích VM trước đây dùng bộ xếp hạng đã triển khai. Muốn đánh giá tác động lên nhận định cuối, cần đối chiếu hai bản trên cùng bộ mẫu lab và cùng ngân sách.

<a id="vm"></a>

## 4. Đổi bộ xếp hạng giúp tìm thêm bằng chứng nào trong VM?

Ngày 21/12, nhóm chạy lại 38 lượt tìm từ đợt web 20/12 trong VM cô lập. Hai bộ xếp hạng dùng cùng dữ liệu phân tích tĩnh đã lưu, câu tìm kiếm, tùy chọn kiểm tra, giới hạn hai vị trí và cách mở rộng ngữ cảnh. Các trang đọc cố định được giữ ở đúng bước cũ. Bản đang dùng tái lập đúng cả 38 lượt theo số kết quả, vị trí, khoảng dòng và mã băm nội dung. [Kết quả từng bước](../../../deliverables/real-demo-evidence/ranker-vm-10k.json) · [Mã chấm](../../../eval/ranker_vm_study.py) · [Phép đo trong VM](../../../eval/ranker_vm_worker.py)

Một mục tính là **đủ dòng** khi tất cả các dòng trong đáp án đã xuất hiện tính đến bước đang xét, kể cả khi nằm ở nhiều lượt tìm. Có 10/38 lượt trả về tập dòng khác sau khi thay trọng số.

| Tệp | Lượt tìm | Đổi tập dòng | Đủ dòng với bản VM | Đủ dòng với bản mới | Thêm / mất |
|---|---:|---:|---:|---:|---:|
| PythonStealer 2024 | 12 | 4 | 30/36 | 35/36 | +5 / 0 |
| Gomorrah .NET | 15 | 4 | 32/40 | 31/40 | +3 / −4 |
| ASP.NET Compiler | 11 | 2 | Chưa có bộ đáp án | Chưa có bộ đáp án | — |
| Tổng | 38 | 10 | 62/76 | 66/76 | +8 / −4 |

Bản mới bổ sung đủ dòng cho PY24-A10 đến A14. Gomorrah mất bốn mục, gồm hai mục báo cáo cũ từng nêu đúng. Vì vậy VM vẫn dùng bộ xếp hạng cũ. Số 66/76 đo dữ liệu công cụ đã trả về. Qwen có thể chỉ nhận một phần trong số đó. Recall của báo cáo gốc là 44/76, cần một lần điều tra mới để đo lại.

Chạy `python -m eval.ranker_vm_study` từ Git để tính lại bảng từ các khoảng dòng. Thêm `--verify-private` trên máy lab để đối chiếu với nhật ký gốc. Khi VM của dự án đang chạy và còn các bản ghi chứng cứ gốc, dùng `--replay-vm` để so lại cả hai bộ xếp hạng. Lệnh chỉ đọc các bản ghi phân tích và tính thứ hạng trong bộ nhớ. [Giới hạn khi diễn giải](../../README.md)

<a id="ket-hop"></a>
### 4.1. Khi nào nên dùng kết quả của bản 10.000 tệp?

Hai bộ xếp hạng đọc cùng một truy vấn trên cùng nguồn. Mỗi bản chọn tối đa hai dòng trung tâm cách nhau hơn 18 dòng. Bộ điều khiển ưu tiên bản gốc. Nó lấy trọn bộ kết quả từ bản 10.000 tệp khi hai danh sách khác nhau, có ít nhất một dòng chung và bản mới đưa ra ít nhất bằng số vị trí của bản gốc. Nếu hai bản chọn lại cùng hai dòng theo thứ tự khác, thứ tự của bản mới được dùng. Hàm chọn chỉ nhận hai danh sách số dòng. [Quy tắc chọn](../../../stealer_agent/ranker_policy.py) · [Tìm trong VM](../../../vm_tools/evidence.py)

Ví dụ, bản gốc chọn dòng 1 và 23, bản mới chọn 1 và 45. Hai bên cùng chọn dòng 1, nên kết quả cuối lấy 1 và 45. Nếu bản mới chỉ trả dòng 1, hệ thống giữ 1 và 23. Phần tìm ban đầu có ngân sách 5.200 ký tự gồm cả phần dự trù cho mỗi dòng. VM chỉ mở rộng ngữ cảnh cú pháp cho bộ được chọn. Chi phí tính điểm tăng vì phải chạy cả hai bộ xếp hạng.

| Cách chọn | Đúng ngay dòng đầu trên 1.000 truy vấn sạch | Có lời gọi trong các vị trí đã chọn | Python đủ dòng | .NET đủ dòng | Tổng | Thêm / mất so với gốc |
|---|---:|---:|---:|---:|---:|---:|
| Gốc | 905 | 946 | 30/36 | 32/40 | 62/76 | — |
| 10.000 tệp | 917 | 950 | 35/36 | 31/40 | 66/76 | +8 / −4 |
| Kết hợp | 914 | 949 | 35/36 | 35/40 | 70/76 | +8 / 0 |

Trên 200 tệp xác thực, ba cách lần lượt đúng 179, 183, 181 ở dòng đầu. Trên 1.000 tệp kiểm thử, bản kết hợp chọn kết quả mới 111 lần, sửa được 13 truy vấn và làm sai thêm 4 truy vấn từng đúng ở dòng đầu. Nhóm chọn quy tắc sau khi đã xem kết quả hai bản trên dữ liệu phát triển. Cần giữ riêng một bộ mới để kiểm tra khả năng tổng quát.

| Đợt 20/12 | Bước dùng bản 10.000 tệp | Số dòng riêng biệt khi so với gốc | Các ý mới đủ dòng |
|---|---|---|---|
| Python 2024 | 6, 8, 10, 12 | 253 → 281 | PY24-A10 đến PY24-A14 |
| Gomorrah .NET | 6 | 696 → 732 | capture, save-capture, screen-attack |
| ASP.NET Compiler | 17 | Chỉ đối chứng | Chưa có đáp án từng ý |

Trong 38 lần tìm đã lưu, 6 lần dùng bản mới. Sáu ý Python đã đủ dòng ở bản gốc xuất hiện muộn hơn khi kết hợp. Nếu agent dừng sớm hoặc thay đổi câu hỏi, độ phủ có thể khác. Con số 70/76 (92,11%) đo các dòng mà công cụ trả về trên các truy vấn đã chốt. Qwen còn phải đọc đúng, trích dẫn, vượt bước kiểm tra và giữ ý đó trong báo cáo. Điểm Recall đã chấm của đợt 20/12 vẫn là 44/76. [Biên nhận đã lọc](../../../deliverables/real-demo-evidence/ranker-consensus.json) · [Mã tính lại](../../../eval/ranker_consensus.py)

**Kiểm tra từ bản sao Git.** Dùng `python -m eval.ranker_consensus` để kiểm lại trọng số, tập dữ liệu, các dòng đã lưu và cả ba cách chọn. Trên máy lab có nhật ký gốc, dùng thêm `--verify-private`. Lệnh `python -m eval.demo_review --verify-private` so khớp nguồn, trang cố định, câu tìm, tùy chọn, vị trí và mã băm dòng trả về với ba lượt demo. Khi so tổng độ phủ, các lần tìm có thể đổi thứ tự. Lượt .NET trùng cả 15/15 lần, ba ý nêu trên nằm trong tám ý thiếu dòng. Hai lượt Python có mã băm đầu ra khác và chỉ trùng 7/12 lần. Điểm demo vẫn là 47/76 ý, mỗi tệp tính một lần.

**Thử ở lần điều tra tiếp theo.** Khởi động lab bằng quy trình đồng bộ VM của nhóm. Trên web chọn **Cách chọn đoạn mã → Kết hợp bản gốc và bản 10.000 tệp**. Khi dùng CLI thêm `--consensus-ranker` vào lệnh điều tra. Mỗi lượt dùng một chế độ. Xem **Nhật ký** để so dòng của hai bản và lựa chọn thực tế. Với mã Python/C# đã trích, nhật ký gốc lưu `ranker_comparison` và `retrieval_model_sha256`. Nhánh bytecode dùng cách tìm cũ. Các lần đo cần lưu lại cùng phiên bản mã, mô hình, tệp, ngân sách và cấu hình ngoài tùy chọn xếp hạng.

<a id="sau-luot"></a>
### 4.2. Đo tác động lên báo cáo qua sáu lần điều tra

Phép đo này kiểm tra câu hỏi khó hơn việc chọn đúng dòng. Khi dùng cùng tệp, cùng Qwen, cùng ngân sách, bản kết hợp có giúp báo cáo giữ thêm nhận định đúng hay gây mất ý từng có?

1. Chốt mã nguồn, phiên bản mô hình, VM, công cụ và tệp đáp án có nguồn độc lập cho từng mẫu. Giữ chế độ ẩn tên mẫu. Đồng bộ cả hai bộ trọng số trước khi bắt đầu. Lưu mã lượt đầu ngay khi chạy và giữ nhật ký của tất cả lần thử.
2. Trên cùng tệp, chạy ba lượt **Xếp hạng gốc trong VM**, sau đó ba lượt **Kết hợp bản gốc và bản 10.000 tệp**. Mỗi lượt bắt đầu từ cuộc điều tra mới. Sử dụng cùng đường khởi chạy và cấu hình cho cả sáu. Tệp khác xen giữa được tách theo SHA-256. Một lượt dừng sớm vẫn chiếm vị trí của nó trong chuỗi.
3. Mở lần đầu trong **Lịch sử → Chấm báo cáo → So sánh bản gốc và bản kết hợp trên cùng tệp → Kiểm tra sáu lượt**. Mở **Tra mã lượt và nguồn chấm** để kiểm mã kết thúc nhật ký, phiên bản mã nguồn và các tệp khác lượt đầu.
4. Đối chiếu từng báo cáo cuối trong **Chấm báo cáo**. Dùng cùng một tệp đáp án cho cả sáu lượt, đánh dấu nhận định đúng, sai, bịa, kiểm dẫn chứng, chỉ ra các ý thiếu và lưu phiếu. Sau khi lưu đủ, quay về lượt đầu và kiểm lại. Từng thành viên cần kiểm tra độc lập theo phân công. Chỉ số phần mềm dựa trên bản phiếu đã lưu.
5. Lặp lại cho mỗi tệp của đợt đánh giá. Khi đổi phiên bản hoặc gián đoạn, giữ kết quả đợt cũ kèm nguyên nhân và ghi mốc bắt đầu đợt mới trước khi chạy lại.

**Cách đọc số liệu.** Cột Qwen ghi số phản hồi trên số yêu cầu. Cột Tìm mã ở bản kết hợp ghi số lần dùng bản 10.000 tệp trên số truy vấn mã nguồn thành công. Bảng chi phí dùng trung bình mỗi lượt. RAM là đỉnh của tiến trình, VRAM là số đo cho mô hình sau lượt. Ô thiếu số đo hiện dấu gạch ngang. Độ ổn định bằng số nhận định trùng cả ba lượt chia cho số nhận định khác nhau trong ba lượt. Kết luận đối chiếu với nhãn đã biết theo SHA-256 khi có.

Bảng chất lượng cần sáu phiếu cuối có cùng mã băm đáp án. Precision, Recall, F1, tỷ lệ bịa, tỷ lệ dẫn chứng và verdict được tính từng lượt rồi lấy trung bình trong mỗi nhóm ba lượt. Tỷ lệ bao phủ đáp án tính trên các mục của tệp đáp án. Một câu có thể khớp nhiều mục. Bảng tần suất cho biết từng mục xuất hiện trong bao nhiêu báo cáo ở mỗi chế độ. Ví dụ, 1/3 lên 3/3 cho thấy một mục xuất hiện đều đặn hơn trên chính tệp đang đo.

**Đối chiếu số lần gọi Qwen.** Trong **Tra mã lượt và nguồn chấm**, mỗi báo cáo hoàn tất có tổng số lần gọi và token. Ví dụ, lượt `20261127T160346_4685a56a` ghi 16/16 phản hồi và thêm một lần duyệt nhận định riêng. Báo cáo ghi tổng cộng 17 lần gọi, 55.694 token đầu vào và 1.785 token sinh. Nhật ký này thiếu tên giai đoạn nên chỉ dùng để tra cứu. Với định dạng mới, nếu đã có phản hồi ở giai đoạn `legacy_semantic_review`, hệ thống đối chiếu nội dung và chi phí của dòng duyệt kế tiếp rồi chỉ tính một lần.

**Đọc lại bằng PowerShell trên máy có nhật ký.** Lệnh dưới kiểm tra mốc Python ngày 20/12. Mở bộ nhật ký cũ để kiểm tra cách hệ thống phát hiện đợt đo thiếu điều kiện.

```powershell
.\.venv\Scripts\python.exe -m eval.ranker_trials 20261220T194939_0453aef6
```

| Mã lượt | Chế độ | Phản hồi / yêu cầu Qwen | Lượt tìm mã | Trạng thái |
|---|---|---:|---:|---|
| `20261220T194939_0453aef6` | Gốc | 59/59 | 12 | Hoàn tất, 465,43 giây |
| `20261221T003700_fa49d93a` | Gốc | 62/62 | 12 | Hoàn tất, 517,92 giây |
| `20261221T032403_1f81d848` | Gốc | 30/31 | 12 | Thiếu sự kiện kết thúc |

Lượt thứ ba khác lượt đầu ở `claim_qualifiers.py`, `evidence_cards.py` và `grounding.py`. Đây là ba lượt gốc, một lượt thiếu kết thúc và mã nguồn đã thay đổi. Phép so sánh sáu lượt còn chờ dữ liệu mới. [Mã kiểm tra](../../../eval/ranker_trials.py) · [Kiểm tra tính ổn định](../../../eval/consecutive_runs.py)

## 5. Cách kiểm tra trước lớp

Từ thư mục gốc dự án, với Python 3.11 của dự án, mở PowerShell và chạy lệnh sau. Chế độ mặc định đọc bộ dữ liệu số đã khóa, huấn luyện lại và so trọng số, quá trình giảm loss, số lượng tệp và các chỉ số với biên nhận.

```powershell
.\.venv\Scripts\python.exe -m training.source_ranker
```

Để tạo lại dữ liệu số từ các gói nguồn đã lưu, dùng `--rebuild`. Trên máy thành viên cần tải các gói còn thiếu, dùng lệnh bên dưới với các thư viện Tree-sitter đúng phiên bản trong [kế hoạch](../../corpus/source-ranker-10k.json).

```powershell
.\.venv\Scripts\python.exe -m training.source_ranker --rebuild --fetch
```

`--record` dành cho lần ghi đầu tiên khi thư mục chưa có mô hình, loss và biên nhận. Mỗi dòng trong `rows.jsonl.gz` gồm dự án, tệp thành viên, SHA-256 tệp, tập dữ liệu, tên truy vấn và dãy các vị trí. Mỗi vị trí có số dòng, nhãn, vector 13 chiều và SHA-256 dòng. Dữ liệu dùng để chạy lại từ Git gồm các vector và thông tin nguồn.

Trong tab **Gán nhãn**, chọn **Train lại và kiểm tra 10.000 tệp**. Nút này gọi lệnh mặc định trên CPU, dùng bộ dữ liệu số kèm Git. Web chỉ xác nhận thành công khi các trọng số, loss, số tệp và điểm khớp hồ sơ đã chốt. Mỗi lần xác nhận có thời gian thực và mã lượt tại `private/web-source-ranker/<mã_lượt>/verification.json`. Thời gian trên web gồm cả đọc và kiểm tra dữ liệu. Mở `splits.train` và `metrics.test.all` trong [biên nhận gốc](receipt.json) để giải thích kết quả.

Nút **Train lại 300 bước trên CPU** ở phần kế tiếp chạy [thí nghiệm 341 vị trí](../../../docs/HUAN_LUYEN_TRUY_VAN.md). Chế độ chỉ xem lịch sử cho phép đọc bảng kết quả đã lưu.
