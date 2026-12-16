## Test to function matrix

Order: combined tests first, the test with the most functions first (R-246).

| Order | Test | Kind | Test type | Priority | Functions exercised | Count | Interaction checked | Requirements |
|---:|---|---|---|---|---|---:|---|---|
| 1 | t_reset_traffic | combined | combined | high | Reset phần mềm; Reset phần cứng; Luồng dữ liệu; Cờ FIFO; Lỗi biên; Clock bất đồng bộ; Ngưỡng | 7 | Chạy traffic hai phía qua flush, kiểm mất dữ liệu ngoài điểm cắt hợp lệ và nhả block sai thứ tự. | REQ-SRST-001; REQ-SRST-003; REQ-SRST-004; REQ-SRST-005; REQ-SRST-007; REQ-SRST-008; REQ-SRST-009; REQ-SRST-011; REQ-SRST-012; REQ-SRST-014; REQ-SRST-017; REQ-SRST-018; REQ-FUNC-003; REQ-FUNC-010 |
| 2 | t_clock_stream | combined | combined | high | Clock bất đồng bộ; Luồng dữ liệu; Cờ FIFO; Đồng bộ; Kích thước FIFO; Mô hình metastability | 6 | Chạy độ rộng và độ sâu mẫu qua các tỷ lệ clock để phát hiện đảo thứ tự, sai Gray ở wrap và mất backpressure. | REQ-FUNC-001; REQ-FUNC-003; REQ-FUNC-018; REQ-CLK-001; REQ-PARAM-001; REQ-PARAM-002; REQ-FUNC-002; REQ-VER-001 |
| 3 | t_boundaries | combined | combined | high | Luồng dữ liệu; Cờ FIFO; Lỗi biên; Ngưỡng; Kích thước FIFO | 5 | Fill, drain và wrap trên cùng hàng đợi để phát hiện cờ sai, ghi đè hoặc bỏ dữ liệu ở biên. | REQ-FUNC-004; REQ-FUNC-005; REQ-FUNC-008; REQ-FUNC-009; REQ-FUNC-010; REQ-FUNC-017; REQ-ERR-001; REQ-ERR-002 |
| 4 | t_meta_reset | combined | combined | high | Reset phần mềm; Mô hình metastability; Đồng bộ; Clock bất đồng bộ; Cờ FIFO | 5 | Làm trễ đường request/ack và con trỏ để phát hiện nhả sớm, không hoàn thành hoặc cờ lạc quan. | REQ-SRST-010; REQ-SRST-013; REQ-FUNC-008; REQ-VER-001; REQ-SRST-005; REQ-SRST-011 |
| 5 | t_memory | combined | combined | high | Bộ nhớ; Luồng dữ liệu; Cờ FIFO; Kích thước FIFO | 4 | So sánh array và macro với hàng đợi độc lập và kiểm tra đọc-ghi cùng địa chỉ ở mức bộ nhớ. | REQ-FUNC-016; REQ-CLK-003; REQ-VER-002; REQ-FUNC-017; REQ-PARAM-002 |
| 6 | t_reset_interrupt | combined | combined | high | Reset phần cứng; Reset phần mềm; Luồng dữ liệu; Cờ FIFO | 4 | Chèn reset cứng và yêu cầu reset mới trong REL để phát hiện busy bị kẹt, bỏ lần reset hoặc rò dữ liệu. | REQ-SRST-015; REQ-SRST-016; REQ-FUNC-003; REQ-SRST-017; REQ-SRST-018; REQ-SRST-013 |
| 7 | t_cell | combined | combined | medium | Đồng bộ; Luồng dữ liệu; Cờ FIFO; Reset phần cứng | 4 | Kiểm riêng reset 0/1 và độ trễ cell, sau đó xác nhận độ trễ visibility trên cả hai miền của FIFO. | REQ-FUNC-013; REQ-FUNC-014; REQ-VER-003; REQ-FUNC-017; REQ-FUNC-009; REQ-FUNC-008; REQ-RESET-002 |
| 8 | t_reset_startup | combined | combined | medium | Reset phần cứng; Luồng dữ liệu; Cờ FIFO; Lỗi biên | 4 | Nhả reset lệch pha, đợi đủ hai miền và kiểm giao dịch đầu tiên cùng trạng thái sạch. | REQ-RESET-002; REQ-FUNC-003; REQ-FUNC-009; REQ-ERR-001; REQ-ERR-002 |
| 9 | t_flag_overlap | combined | combined | high | Cờ FIFO; Reset phần mềm; Clock bất đồng bộ | 3 | Quan sát cả hai cờ trong flush và khi nhận con trỏ trễ, kiểm cờ theo miền và occupancy vật lý ngoài flush. | INV-002; REQ-FUNC-008; REQ-FUNC-009; REQ-SRST-004; REQ-SRST-017 |
| 10 | t_meta_cell | combined | combined | medium | Mô hình metastability; Đồng bộ | 2 | Đổi pha cạnh đến để tách độ trễ ngoài cửa sổ, capture cũ/mới và thứ tự Gray. | REQ-VER-001; REQ-FUNC-013; REQ-FUNC-002 |
| 11 | t_formal_control | single | formal | high | Đồng bộ; Cờ FIFO; Lỗi biên; Reset phần mềm | 4 | - | REQ-FUNC-002; REQ-FUNC-008; REQ-FUNC-009; REQ-ERR-001; REQ-ERR-002; REQ-SRST-009; REQ-SRST-010; REQ-SRST-013 |
| 12 | t_review_parameters | single | compliance | medium | Kích thước FIFO | 1 | - | REQ-FUNC-007; REQ-PARAM-003 |
| 13 | t_review_structure | single | compliance | medium | Cấu trúc | 1 | - | REQ-FUNC-006; REQ-FUNC-011; REQ-FUNC-012; REQ-FUNC-015; REQ-IF-001; REQ-CLK-002; REQ-CLK-004; REQ-RESET-001; REQ-SRST-002; REQ-SRST-006; REQ-RTL-001; REQ-RTL-002; REQ-RTL-003; REQ-DFT-001 |
| 14 | t_review_physical | single | compliance | low | Ràng buộc vật lý | 1 | - | REQ-PERF-001; REQ-PPA-001; REQ-PD-001 |

## Function to test matrix

| Function | Combined tests | Single-function tests | Status |
|---|---|---|---|
| Cấu trúc | - | t_review_structure | no combination: Kiểm bằng kiểm tra tĩnh theo phạm vi yêu cầu. |
| Ràng buộc vật lý | - | t_review_physical | no combination: Kiểm bằng kiểm tra tĩnh theo phạm vi yêu cầu. |
| Clock bất đồng bộ | t_clock_stream; t_reset_traffic; t_meta_reset; t_flag_overlap | - | combined covered |
| Luồng dữ liệu | t_clock_stream; t_boundaries; t_cell; t_memory; t_reset_startup; t_reset_traffic; t_reset_interrupt | - | combined covered |
| Cờ FIFO | t_clock_stream; t_boundaries; t_cell; t_memory; t_reset_startup; t_reset_traffic; t_meta_reset; t_reset_interrupt; t_flag_overlap | t_formal_control | combined covered |
| Đồng bộ | t_clock_stream; t_cell; t_meta_reset; t_meta_cell | t_formal_control | combined covered |
| Kích thước FIFO | t_clock_stream; t_boundaries; t_memory | t_review_parameters | combined covered |
| Mô hình metastability | t_clock_stream; t_meta_reset; t_meta_cell | - | combined covered |
| Lỗi biên | t_boundaries; t_reset_startup; t_reset_traffic | t_formal_control | combined covered |
| Reset phần mềm | t_reset_traffic; t_meta_reset; t_reset_interrupt; t_flag_overlap | t_formal_control | combined covered |
| Ngưỡng | t_boundaries; t_reset_traffic | - | combined covered |
| Reset phần cứng | t_cell; t_reset_startup; t_reset_traffic; t_reset_interrupt | - | combined covered |
| Bộ nhớ | t_memory | - | combined covered |
