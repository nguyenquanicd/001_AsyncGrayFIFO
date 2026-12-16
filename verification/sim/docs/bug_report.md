# AsyncGrayFIFO — Bug Report

| Item | Value |
|---|---|
| Document | `verification/sim/docs/bug_report.md` |
| IP | AsyncGrayFIFO, `m_vlsit_afifo_top`, baseline RTL `5d88bbb714a861ee6c9d68c4924750222d1077a1` |
| Version | 0.4 |
| Date | 2026-12-17 |
| Status | Đã đối chiếu bằng chứng sau khi kỹ sư đóng BUG-001. |
| Author | Codex, AI-generated |
| Companion documents | [Báo cáo verification](verification_report.md), [phạm vi fault injection](fsm_fault_injection.md) |

**How to read this report.** Mỗi mục có bằng chứng tái hiện, phân loại và quyết định còn chờ của kỹ sư. Các assertion fail được cố ý tạo và được dự đoán đúng trong fixture qualification không được tính là lỗi của DUT.

## 1. Index

| Bug ID | Title | Severity | Classification | Proposed action | Engineer Confirmation | Status |
|---|---|---|---|---|---|---|
| BUG-001 | Testbench kiểm phục hồi trước cạnh clock không còn force | Medium | Testbench defect | Close | Confirmed | Closed |

## 2. Summary

| Item | Count |
|---|---:|
| Bugs | 1 |
| Critical | 0 |
| High | 0 |
| Medium | 1 |
| Low | 0 |
| Pending confirmation | 0 |
| Engineer confirmed | 1 |
| Closed | 1 |

## 3. Bugs

### BUG-001 Testbench kiểm phục hồi trước cạnh clock không còn force

| Field | Value |
|---|---|
| ID | BUG-001 |
| Title | Testbench kiểm phục hồi trước cạnh clock không còn force |
| Level | block |
| Found by | `CHK_FSM_FAULT write returned to RUN` |
| Testcase | `t_fsm_state_fault`, depth 8, width 32, cell type 1, array, nhánh simulation |
| Seed | 1 |
| Log | [First failure](../runs/20261216-220707-t_fsm_state_fault-4iqxsr98/simulation.log#L13), `simulation.log:13` |
| Reproduction | Chạy command mảng `simulation.argv` từ đúng `cwd` đã lưu trong [commands.json](../runs/20261216-220707-t_fsm_state_fault-4iqxsr98/commands.json), dùng cùng executable và snapshot. |
| Symptom | Ở 320 ns, checker báo FSM write chưa trở về RUN ở cạnh xuống ngay sau release. Test dừng trước khi làm fault trên FSM read. |
| Expected | Default của FSM chọn RUN khi gặp mã bất hợp lệ. Kiểm recovery sau cạnh lên đầu tiên mà thanh ghi không còn bị ép. Đối chiếu `rtl/m_vlsit_afifo_wr.sv:188`, `rtl/m_vlsit_afifo_wr.sv:197` và hợp đồng testcase cố ý inject. |
| Root-cause analysis | Test snapshot `35d902a2e050da236a10b9355538ae62ed6c16c49fe6c672270e0b1c85d52860` tại `tests/t_fsm_state_fault.svh:27` giữ force qua cạnh lên. Verilator chép giá trị đang bị ép vào register lúc release theo mã C++ sinh ra ở `Vtb_afifo___024root__0.cpp:1964` và dòng 1965. Test snapshot kiểm ở cạnh xuống trước cạnh lên kế tiếp, nên giá trị `111` vẫn còn. |
| Evidence | [VCD](../runs/20261216-220707-t_fsm_state_fault-4iqxsr98/checkpoint.vcd) có `wr_fault_state=111` ở 309,999 ns. `wr_fault_next` bằng 000. [Tool output](../runs/20261216-220707-t_fsm_state_fault-4iqxsr98/obj_dir/Vtb_afifo___024root__0.cpp#L1964) giữ hành vi release của build cụ thể. |
| Classification | Testbench defect |
| Confidence | FACT. VCD, sinh mã và mốc lấy mẫu xác nhận nguyên nhân. |
| Severity | Medium. Tester tạo false fail và chặn thu coverage của FSM read trong build lỗi. |
| Regression | 2026-12-17: đối chiếu [receipt](../coverage/full-7cg7bpgm/fsm-fault-results-bug001-regression-r2.json) xác nhận cả 22 cấu hình `tb_afifo` có verdict PASS và hit cả hai default. Receipt lưu 23 lượt PASS, trong đó một cấu hình có hai lượt PASS, và một lượt generate lỗi từ Verilator 5.050. SHA-256 của testcase hiện tại khớp với snapshot của mọi lượt PASS. [Coverage theo cấu hình và instance](../coverage/full-7cg7bpgm/coverage_with_fsm_faults-bug001-regression-r2.json). |
| Regression note | Lượt đầu `fsm-fault-results-bug001-regression.json` dừng ở bước generate của cấu hình depth 8, cell 3, macro 1 vì `PATH` chọn Verilator 5.050 của msys64, báo sai `Concurrent assertion has no clock` tại `env/afifo_checks.sv:19`, dù assertion có `@(posedge clk)`. Đây là lỗi môi trường, không phải DUT hay testcase. Chạy lại với `AFIFO_VERILATOR=C:/Tools/oss-cad-suite/bin/verilator_bin.exe` (5.053, cùng toolchain của campaign) thì pass. Nên ghim biến này cho mọi regression sau. |
| Proposed action | Close: review bản testbench đã chờ thêm một cạnh lên sau release tại `tests/t_fsm_state_fault.svh:30` và dòng 43. [Pilot sau sửa](../runs/20261216-220808-t_fsm_state_fault-0nndvwtx/simulation.log) pass và trace được cả hai default, với catalog line 2.028 điểm giữ nguyên. |
| Conclusion | Lỗi nằm trong thời điểm lấy mẫu của testbench. Lượt fail-before và pass-after đã được giữ lại. Regression 22/22 cấu hình đã pass. Kỹ sư đã xác nhận và đóng bug. |
| Engineer Confirmation | Confirmed - fixed and reviewed |
| Engineer | VLSI Technology |
| Date | 2026-12-17 |
| Resolution | Testbench defect đã sửa: `tests/t_fsm_state_fault.svh` chờ thêm một cạnh lên sau mỗi `release` (dòng 30 và 43). Kỹ sư đã review log fail-before và pass-after; regression 22/22 cấu hình pass và hit cả hai default của FSM. RTL không thay đổi. |
| Status | Closed |

## 4. Closing rules

Đối chiếu độc lập ngày 2026-12-17 đã build lại với Verilator 5.053 và pass testcase seed 1 trên cấu hình tái hiện BUG-001. Hai điểm default được ghi nhận trong raw coverage. [Log](../runs/20261217-025337-t_fsm_state_fault-5fp8vieq/simulation.log), [waveform](../runs/20261217-025337-t_fsm_state_fault-5fp8vieq/checkpoint.vcd), [receipt](../coverage/full-7cg7bpgm/fsm-fault-results-bug001-independent-check.json).

Lượt replay cell type 3 với SRAM macro cũng pass trên executable 5.053 đã lưu và đối chiếu với snapshot thiết kế trong receipt. [Log](../runs/20261217-025604-t_fsm_state_fault-ze4gbhry/simulation.log).

Bộ kiểm tra định dạng của skill từ chối giá trị `Confirmed - fixed and reviewed` vì danh sách của nó chưa có mã xác nhận sửa testbench. Kết quả xác minh mô phỏng ở trên được đối chiếu trực tiếp từ log, waveform và raw coverage. Giá trị Engineer Confirmation của kỹ sư được giữ nguyên.

Kỹ sư xác nhận cách xử lý sau khi đối chiếu log fail-before và pass-after. Các điểm coverage chưa hit không tự động là bug RTL. Mọi điểm vẫn ở catalog ban đầu.

