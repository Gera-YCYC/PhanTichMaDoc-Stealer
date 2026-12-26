# Thiết lập và vận hành

## Máy hiện tại đã dựng xong

Dùng `scripts/Start-Lab.ps1`, `scripts/Run-Demo.ps1` và `scripts/verify_lab.py` theo README. Không chạy lại provisioning vào VM hiện có. File VM, model và asset riêng nằm trong `private/`, mẫu plaintext chỉ ở bên trong VM.

Ollama executable hiện ở `M:\Tools\Mountain-Ollama\0.40.17\runtime\ollama.exe`. Dữ liệu model mới ở `private/ollama-models` trên C. Đổi runtime bằng tham số `-OllamaExe` của `Start-LocalModel.ps1` nếu chuyển máy; không đổi endpoint sang cloud. `Start-Lab.ps1` kiểm PID/path/start-time và kho model trước khi dùng listener đã chạy.

Nếu VM vừa boot, chờ SSH/health sẵn sàng rồi chạy demo. Mỗi lần run có thư mục mới. Không chạy `sync_vm.py` hoặc restart tool service giữa một run vì kho evidence ID hiện nằm trong session service. Log cũ vẫn còn trên đĩa nhưng không được tự giả định ID đó tồn tại sau restart.

## Cài sang máy mới

Dùng [hướng dẫn cài mới](CAI_MAY_MOI.md) cho Windows 10 VM hoặc Ubuntu 24.04 VM. Bản Windows dùng đĩa công cụ riêng, bản Ubuntu tạo VM bằng ảnh cơ sở. Tệp mẫu lành tính Rich có trong cả hai bản.

## Khi có lỗi

| Hiện tượng | Kiểm tra |
|---|---|
| Exact model tag not installed | Server đang dùng đúng kho model C và cổng11435 chưa? Chạy metadata preflight |
| VM health unavailable | VM đã boot, đúng IP host-only, service có hoạt động và token đúng chưa? |
| Existing port owner differs | Cổng đang do tiến trình khác giữ. Không dừng tiến trình đó mù quáng; kiểm receipt trước |
| Evidence ID not found | Service đã restart hoặc ID thuộc mẫu/session khác. Chạy lại một run mới |
| pycdc diagnostics | Giữ lỗi; dùng disassemble_python nếu có, ghi rõ chưa phục hồi source đầy đủ |
| Report inconclusive / claims bị loại | Mở raw claim và citations. Không thay bằng benign để demo trông đẹp |

`Stop-Lab.ps1` gửi tắt nhẹ VM và dừng server Ollama đúng receipt. Chu kỳ tắt lab gốc → dựng/test lab mới → tắt lab mới → bật lại lab gốc đã thực hiện ngày 27/11/2026. Sau khi bật lại, health sẵn sàng, source host/VM khớp và không có default route. Chỉ bật một StealerLab tại một thời điểm do dùng cùng IP.
