# Fault injection cho hai FSM reset

Nguyễn Quân yêu cầu bổ sung fault injection trạng thái không hợp lệ trong testbench, giữ nguyên mẫu số Verilator và không sửa RTL. Đây là kịch bản phục hồi lỗi trạng thái ngoài luồng giao dịch hợp lệ. Không dùng kết quả này để thay thế regression FIFO thông thường.

| Trường | Nội dung |
|---|---|
| Test | `t_fsm_state_fault`, một lượt riêng trên từng cấu hình block trong catalog hiện hữu |
| Tín hiệu write | `dut.u_vlsit_afifo_wr.reg_fsm_srst_current_state`, ép mã `3'b111` |
| Tín hiệu read | `dut.u_vlsit_afifo_rd.reg_fsm_srst_current_state`, ép mã `2'b11` |
| Lý do | Hai nhánh default không thể vào bằng cổng hợp lệ sau reset, theo audit trạng thái có SHA-256. |
| Phương án đã loại | Tạo thêm transaction từ cổng không sinh mã enum bất hợp lệ. Việc sửa RTL hoặc bỏ điểm coverage trái yêu cầu. |
| Thời điểm và thời lượng | Từng tín hiệu một, từ cạnh xuống tới khi qua một cạnh lên của domain tương ứng. Cả hai giao diện idle trong thời gian ép. |
| Checkpoint | Xác nhận mã ép, next-state default chọn RUN, nhả force và xác nhận hồi phục, sau đó truyền và đọc khớp một từ mới qua FIFO. |
| Hủy áp dụng | `release` sau cạnh bắt xung; chỉ biên dịch force trong profile `--fsm-state-fault`. Các testcase thông thường không biên dịch force. |
| Người sở hữu và phạm vi phê duyệt | Nguyễn Quân, chỉ hai FSM reset đã chỉ định trong yêu cầu. |
| Bằng chứng | [Testbench](../tests/t_fsm_state_fault.svh), [catalog gốc](../coverage/full-7cg7bpgm/coverage_final.json), [audit](../coverage/fixed-denominator-audit-v2.json). |

Mỗi run dùng `--coverage-per-instance`. Runner chỉ gộp hit khi catalog theo cấu hình khớp chính xác danh tính điểm của hồi quy đã được ghi nhận. Theo dõi 44 điểm line riêng tại `rtl/m_vlsit_afifo_wr.sv:188` và `rtl/m_vlsit_afifo_rd.sv:173` trên 22 cấu hình block. Hai nhóm fixture không có FSM reset.

## Các điểm branch, expression và toggle

Ưu tiên chạy tiếp các cấu hình còn thiếu test threshold tập trung, kiểm miền ngưỡng tĩnh, rồi dùng lịch clock và cửa sổ metastability hợp lệ để nhắm các expression còn thiếu. Fixture `t_meta_cell` có thêm thay đổi input cùng timestamp với cạnh capture để kiểm latency danh định và nhắm biểu thức thời điểm capture. Fixture đã qua lint. Kiểm định danh theo từng instance trước khi gộp. Kết quả thuộc fixture riêng không được dùng để cộng hit vào instance khác. Các bit `BWEB` được nối cứng ở SRAM wrapper và các nhánh aperture ngoài 0–100% vẫn nằm trong mẫu số. Quyền ép trạng thái chỉ áp dụng cho hai thanh ghi FSM ở bảng trên.

## Trạng thái

Lệnh khôi phục từ `verification/sim` khi admission cho phép. Lệnh giữ 10 lượt đã pass và chỉ chạy các cấu hình còn thiếu.

```powershell
python -X utf8 scripts/run_fsm_fault_closure.py coverage/full-7cg7bpgm --iteration resume --prior coverage/full-7cg7bpgm/fsm-fault-results-full.json
```

Lint Verilator đã qua với cả hai nhánh `VLSIT_SYNTHESIS`. Pilot đầu phát hiện checkpoint recovery lấy mẫu sớm sau release, xem [BUG-001](bug_report.md#bug-001-testbench-kiểm-phục-hồi-trước-cạnh-clock-không-còn-force). Pilot sau sửa pass. Batch đầu được 10 cấu hình, hit 20/44 điểm default và tăng line lên 2.004/2.028. Các mẫu số raw vẫn đúng catalog. Batch tự dừng khi C: dưới ngưỡng đã duyệt. [Bằng chứng batch](../coverage/full-7cg7bpgm/fsm-fault-results-full.json), [coverage theo từng instance](../coverage/full-7cg7bpgm/coverage_with_fsm_faults-full.json).

