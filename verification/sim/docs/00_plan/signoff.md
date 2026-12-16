# Quyết định và các gate verification AsyncGrayFIFO

## Quyết định về đặc tả

| ID | Ngày | Người quyết định | Nội dung xác nhận |
|---|---|---|---|
| S0 | 2026-12-16 | Người yêu cầu trong phiên này | “Dùng v0.1 trong repo, ví dụ lấy §15 làm nguồn cho testcase và checker” |
| S1 | 2026-12-16 | Người yêu cầu trong phiên này | “Cho phép cùng bằng 1 khi hai phía bị chặn hoặc khi cờ còn trễ đồng bộ. Ví dụ lúc flush, kiểm chứng từng cờ theo miền clock và số phần tử thực. (Đề xuất)” |

S1 giải quyết phần mâu thuẫn giữa INV-002/SVA-001 (§5.4/§15.3) và REQ-SRST-004/017 (§3, §10.7). Việc mô tả chính thức lại yêu cầu trong tài liệu thiết kế thuộc người sở hữu đặc tả.

## Gate

| Gate | Điều kiện | Kết quả | Người duyệt | Ngày | Bằng chứng |
|---|---|---|---|---|---|
| G0 | Chốt plan, phạm vi, mục tiêu coverage | “Duyệt G0. Dùng phạm vi và mục tiêu trong kế hoạch.” | Nguyễn Quân | 2026-12-16 | [Verification plan](verification_plan.md), [vplan](vplan.csv), [ma trận](functional_matrix.md). |
| G1 | Chọn và duyệt kiến trúc kiểm thử | Duyệt bản thiết kế A và ngân sách pilot | Nguyễn Quân | 2026-12-16 | [Đặc tả môi trường](dv_spec.md), [ngân sách](../../env/resource_budget.json). |
| G2 | Qualification thành phần/VIP nếu áp dụng | Đánh giá phạm vi khi review | | | Các oracle cục bộ vẫn cần self-test và known-bad qualification. |
| G3 | Review model cấp block và coverage model | Duyệt G3. Chạy full regression Verilator cho 16 cấu hình FIFO và các fixture theo kế hoạch đã duyệt. Tiếp tục xử lý các điểm còn thiếu đến khi đạt coverage 100%, giữ nguyên mẫu số. | Nguyễn Quân | 2026-12-16 | [Báo cáo pilot và fault injection](../verification_report.md). |
| G4 | SoC use cases | N/A | | | Phạm vi block. |
| G5 | Coverage closure | Chưa đủ điều kiện. Full regression pass nhưng coverage raw còn dưới 100% với mẫu số cố định. | | | [Báo cáo full regression](../verification_report.md). |
| G6 | Sign-off | Chờ | | | |

## Phạm vi fault injection được bổ sung

Nguyễn Quân yêu cầu fault injection mã trạng thái không hợp lệ cho hai FSM reset, giữ nguyên mẫu số và không sửa RTL. Phê duyệt chỉ áp dụng cho hai thanh ghi state của DUT, trong testcase riêng có thao tác release và kiểm tra hồi phục. [Quy trình và tín hiệu được phép force](../fsm_fault_injection.md).

## Checklist của skill

- [x] 1–3. Đọc quy tắc, tìm Python, xác định cấp block.
- [x] 4. Thu thập đặc tả, công cụ và chốt hai câu hỏi về hợp đồng hành vi.
- [ ] 4b. Hoàn tất workspace replay và budget. Mới tạo thư mục kế hoạch, chưa chạy mô phỏng.
- [x] 5. Lập và chạy check kế hoạch. Nguyễn Quân đã duyệt phạm vi và mục tiêu G0 trong phiên này.
- [ ] 5b–9. Đặc tả môi trường, source, chạy tool, đo coverage, tái chạy và review.

