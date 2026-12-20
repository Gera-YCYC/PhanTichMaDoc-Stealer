# Đối chiếu báo cáo web ngày 20/12/2026

Ba lượt điều tra dùng Qwen3 8B cục bộ và công cụ phân tích tĩnh trong VM. Sau tự duyệt, hai báo cáo stealer khớp **44/76 mục**, tăng 5 so với 14/12. Mẫu lành có kết luận đúng ở lần chạy lại. Hai stealer dừng ở `suspicious` vì vẫn thiếu liên kết đến dữ liệu gửi. [Kế hoạch và SHA-256](../eval/corpora/web-writer-20261220.json) · [Biên nhận đã lọc](../deliverables/real-demo-evidence/web-writer-20261220.json) · [Phiếu 93 câu](../deliverables/real-demo-evidence/web-writer-review.json)

## Cách kiểm tra khi trình bày

1. Chọn **Đánh giá → Ba mẫu chạy cùng bản agent → 20/12 · Kiểm chứng đối số ghi tệp**. Đọc mã lượt và cột verdict so với nhãn.
2. Tại **Thay đổi so với báo cáo ngày 14/12**, chọn **PY24-A16 · C38**. Trên máy có nhật ký, trang mở câu trong đúng báo cáo. Xem vị trí gán biến ở 299, vị trí gọi ở 308 và đối số tương ứng tại 116–124. Đối chiếu với C39 dùng 300 và 309.
3. Quay lại phần đánh giá và chọn **PythonStealer → Bỏ sót 14 mục sau tự duyệt**. A20 và A21 có dòng liên quan trong yêu cầu gửi Qwen, nhưng báo cáo cuối thiếu ý đủ cụ thể.
4. Chọn **Gomorrah → Bỏ sót 18 mục sau tự duyệt**. Hai ý có căn cứ bị mất khi hai câu chứa cả suy diễn bị loại. Máy chỉ có repo xem được số liệu, mã câu, vùng dòng và lý do chấm. [Cách bật web và chạy mới](TEAM_SETUP.md#lap-lai)

## Mã lượt và phạm vi đo

| Mẫu | Mã lượt | Qwen / VM | Lỗi công cụ | Giây | Giữ / loại | Verdict / nhãn |
|---|---|---:|---:|---:|---:|---|
| ASP.NET Compiler | `20261220T124936_1f0befd0` | 30 / 17 | 0 | 266,57 | 3 / 0 | benign / benign |
| PythonStealer | `20261220T125409_a835931a` | 58 / 17 | 1 | 494,17 | 40 / 3 | suspicious / malicious |
| Gomorrah | `20261220T130226_4ac86491` | 63 / 17 | 0 | 551,97 | 44 / 3 | suspicious / malicious |

**Lần đầu của từng mẫu cho 0/3 verdict đúng.** Trước bộ ba trên, lượt ASP.NET `20261220T124752_9f95a981` dừng sau 34,99 giây với HTTP 500 khi nạp mô hình, trước khi gọi công cụ. Lượt này có trong `earlier_attempts` cùng mã băm nhật ký. Sau khi chạy lại ASP.NET, ba báo cáo hoàn tất cho 1/3 verdict đúng. Các phép chấm theo câu bên dưới dùng ba báo cáo đó. Giữ nguyên lần dừng khi đánh giá khả năng chạy thành công lần đầu.

**Tài nguyên.** Ở bước kiểm RAM 47 của lượt ASP.NET chạy lại, agent tạm dừng hai giây, đo lại được 663.011.328 byte trống và tiếp tục. Mức tối thiểu vẫn là 256 MiB. Mỗi lượt có tối đa hai lần phục hồi giữa các yêu cầu sau phản hồi đầu tiên. Mỗi lần đo lại tối đa tám lượt, thử nhả mô hình ở lượt thứ tư. Nếu đã xuống dưới ngưỡng mà chưa xác nhận phục hồi, agent dừng. [Mã điều phối](../stealer_agent/engine.py)

**Công cụ.** 51 lượt gọi trong ba báo cáo, 50 lượt thành công. Công cụ dịch ngược Python báo không khả dụng. VM vẫn trả dữ liệu qua phân rã bytecode và đọc hằng tĩnh. Năm công cụ đã trả kết quả gồm `identify`, `decompile_dotnet`, `unpack_pyinstaller`, `disassemble_python` và `decode_python_literals`. Quét YARA sau báo cáo khớp cả hai stealer và bỏ qua tệp lành. Cả ba tệp thuộc tập phát triển.

## Thay đổi so với 14/12

Hai đợt dùng cùng SHA-256 đầu vào, mô hình, cấu hình và bộ đáp án. Mã nguồn agent và bộ công cụ VM đã thay đổi. Chênh lệch dưới đây đo kết quả chung của hai phiên bản. [Phiếu ngày 14/12](../deliverables/real-demo-evidence/web-component-v5-review.json)

| Bản sau duyệt | Python | Gomorrah | Đúng / sai / thiếu căn cứ / bỏ sót theo ý | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 14/12 | 19/36 | 20/40 | 39 / 1 / 3 / 37 | 90,70% | 51,32% | 65,55% |
| 20/12 | 22/36 | 22/40 | 44 / 2 / 1 / 32 | 93,62% | 57,89% | 71,54% |

| Mẫu và câu | Mục mới | Căn cứ | Giới hạn |
|---|---|---|---|
| Python C38 và C39 | PY24-A16, A17 | Hai cặp biến và tên đầu ra khớp vị trí đối số của hàm ghi | C40 và C41 có căn cứ riêng và nằm ngoài 36 mục |
| Python C42 | PY24-A26 | Đường dẫn trả về đi vào tham số đính kèm | Còn thiếu bằng chứng tệp đầu ra có mặt trong bản nén |
| Gomorrah C42 và C43 | opera-origin_url, chrome-origin_url | Xác nhận bảng và trường trên đúng đối tượng đọc của từng nhánh | Tên nguồn trong biểu thức khởi tạo chưa đủ để chấm câu khẳng định đã mở thành công |

Agent giữ cả 39 mục cũ. C37 trên Python mô tả đường đi có điều kiện đến thao tác ghi. C38 và C39 bổ sung tên đầu ra theo đúng lời gọi. Mỗi đề xuất phải khớp chứng cứ của VM, phép gán cùng biến, vị trí đối số, tham số tạo tên tệp và đối tượng nhận phép ghi. [Kiểm tra đối số](../stealer_agent/writer_destinations.py) · [Đề xuất để Qwen duyệt](../stealer_agent/flow_review.py)

**Vì sao sáu mục có thêm dòng lại khác năm mục ghi điểm?** Thí nghiệm 27 truy vấn cố định dùng lại truy vấn cũ. Khi tự điều tra, Qwen chọn chuỗi truy vấn khác trên Python, có 21 thao tác đủ điều kiện so với 25 ở thí nghiệm cố định. A16, A26 và hai mục địa chỉ gốc khớp trong cả danh sách sáu mục cần kiểm và báo cáo mới. A17 đến từ kiểm tra đối số mới. A20 và A21 vẫn thiếu trong báo cáo. C43 Python chỉ chứng minh A19. [Thí nghiệm 27 truy vấn](DO_PHU_THAO_TAC.md)

## Kiểm tra điểm và việc còn lại

Trong 93 câu, 56 câu trùng bản 14/12, 5 câu trùng các phiếu trước nữa và 32 câu có đánh giá kỹ thuật mới. Chỉ dùng lại nhãn khi nội dung, giá trị và chứng cứ khớp. Chưa có người chấm độc lập. Sáu phiếu trống trước và sau duyệt nằm ở `private/manual-review` trên máy lab.

- **Ba báo cáo** còn 87 câu có trích dẫn khớp nguồn, gồm 82 đúng, 4 sai và 1 thiếu căn cứ. Kiểm lại ASP.NET C1, Python C6, C7, C12 và Gomorrah C13. Hai câu Python C6, C7 cùng mắc một lỗi tên bảng. C12 nhầm kiểu đích giữa tệp và thư mục.
- **Hai stealer** còn 32 mục thiếu. Trong đó 14 mục thiếu dòng ngay ở công cụ, 13 mục đủ dòng trong một lần hỏi, 2 mục nằm rải rác ở nhiều lần hỏi, 1 mục thiếu dòng khi gửi Qwen và 2 mục mất lúc tự duyệt. Kiểm lại hai câu Gomorrah C6, C8 ở bản thô. Sau khi tách hai ý ở mỗi câu, Qwen đã giữ mô tả lời gọi trên bộ truy vấn cố định. [Đợt toàn trình sau đó đã tìm thấy hai ý ở C44 và C45](DOI_CHIEU_LOI_GOI.md). [Đối chiếu C6 và C8](DO_PHU_THAO_TAC.md)
- **Điều kiện nghiệm thu** cần thêm ít nhất 10 mục đúng để đạt 54/76, ba lần đo cùng bản trên từng tệp, đối chứng có kết luận xác định và tập giữ riêng. [Bảng 4.1](../BIEU_DO_THONG_SO_DU_AN.md#tien-do)

Từ thư mục dự án sau khi kích hoạt môi trường Python, chạy hai lệnh sau để kiểm tra biên nhận và tính lại điểm công khai. Thêm `--verify-private` vào từng lệnh trên máy giữ nhật ký để đối chiếu cả đầu vào, lần lỗi, câu thô, trích dẫn, quyết định duyệt và vị trí mất điểm.

```powershell
python -m eval.web_integration --plan eval/corpora/web-writer-20261220.json --receipt deliverables/real-demo-evidence/web-writer-20261220.json
python -m eval.web_v5_review --writer
```
