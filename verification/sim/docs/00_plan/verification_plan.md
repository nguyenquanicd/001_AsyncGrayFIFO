# Kế hoạch verification AsyncGrayFIFO bằng Verilator

| Mục | Giá trị |
|---|---|
| Cấp | Block. Design Under Test (DUT) là `m_vlsit_afifo_top`. |
| Đặc tả cơ sở | VLSIT-AFIFO-SPEC v0.1 ở commit `5d88bbb714a861ee6c9d68c4924750222d1077a1`. SHA-256 `01329ae841b64e341224854c0ab8b0fef1ac179d5aa59e3347700e5e3d81cd6e`. |
| Phê duyệt | Nguyễn Quân đã xác nhận baseline, quyết định SVA-001 và duyệt phạm vi, mục tiêu G0. Xem [signoff.md](signoff.md). |
| Nguồn khi lập kế hoạch | Đặc tả §§3–15, §20 và quyết định S1. Tác giả kế hoạch chưa đọc Register-Transfer Level (RTL) của DUT hay phân tích waveform để xác định hành vi. |
| Truy vết | [Danh sách yêu cầu](requirements.txt), [vplan.csv](vplan.csv), [ma trận](functional_matrix.md). Tài liệu do AI soạn. |

## 2. Phạm vi

Phạm vi số liệu coverage gồm RTL của FIFO và các wrapper/cell/macro được thiết kế hoặc mô hình tham chiếu tương ứng trong các cấu hình dưới đây. Hành vi cần đo gồm giao dịch được nhận và bị từ chối, ngưỡng, reset, clock bất đồng bộ, hai kiểu memory và bộ đồng bộ. Cổng `o_rd_blk` được kiểm theo §6.2 và REQ-SRST-003. Giao diện FIFO là giao diện riêng theo REF-001. Không có chuẩn bus hoặc Verification Intellectual Property (VIP) được chỉ định. Kiểm kê chỉ tìm thấy một testcase cấp cell tại `000_Common/lib_tests/tb_afifo_cell_sync.sv`. Đưa testcase này vào rà soát tích hợp để xác định phần dùng lại. Môi trường cấp block dùng thành phần cục bộ.

### 2.1 Cấu hình dự kiến

| Nhóm trong vplan | Cấu hình |
|---|---|
| FIFO_MATRIX | Ma trận 16 nhánh gồm hai kiểu memory × cell type 1, 2, 3, 4 × hai giá trị define `VLSIT_SYNTHESIS`. Có đủ CFG-BASE, CFG-CELL, CFG-MACRO và CFG-FULL. Cấu hình mặc định depth 8, width 32. Mẫu bổ sung depth 2, 4 và 64, width 1 và 128, phân bổ để kiểm biên và hai loại memory. §§4.2, 8, 14.1, 15.1. |
| FIFO_META | Các cấu hình FIFO phù hợp, compile không define `VLSIT_SYNTHESIS`. Chạy model off và on. Kiểm ba seed 1, 17, 101 cho các bài metastability, bao gồm request và acknowledge của reset. |
| CELL_FIXTURE | Wrapper riêng, cell type 0 tới 4, reset value 0 và 1, hai giá trị define. Bypass type 0 chỉ chạy ở wrapper riêng. §§8, 14.4, TEST-009. |
| CELL_FIXTURE_META | Wrapper riêng, type 1 tới 4, mô hình có bật với pha trong/ngoài cửa sổ và điều kiện ở REQ-VER-001. |
| MEM_FIXTURE | Hai loại storage. Kiểm read/write cùng địa chỉ ở cạnh trùng, đọc old word rồi quan sát từ mới ở lần đọc sau. §6.2, §10.5, DEC-043. |
| FORMAL_D2_D4_D8 | Depth 2, 4, 8, `VLSIT_SYNTHESIS`, mô hình clock/synchronizer có assumptions và covers được review theo §15.4. |
| PROJECT_CONSTRAINTS | Kiểm static timing analysis (STA) và ràng buộc ở §17 bằng luồng riêng khi đủ đầu vào. |

Depth 64, width 128 và bộ seed là lựa chọn của kế hoạch để đại diện cho kích thước lớn và để replay. Miền độ sâu và chiều rộng theo §8 không có cận trên. Mỗi lớp config của vplan sẽ được mở rộng thành obligation riêng theo config/dimension trong hợp đồng coverage trước campaign.

### 2.2 Giới hạn

Hành vi ngoài miền tham số §8 và §14.4 là undefined. Trường hợp reset cứng một miền sau khi FIFO đã được dùng chỉ kiểm ưu tiên reset cục bộ và khởi tạo lại cả hai miền trước khi chạy tiếp, theo ASM-005 và ERR-003. Design không có thanh ghi phần mềm, chỉ có tín hiệu reset phần mềm. Không có mục tiêu throughput, power hoặc area trong §13. Các kiểm tra cấu trúc clock-domain crossing (CDC), reset-domain crossing (RDC), STA, netlist, và khả năng nhận biết giá trị X cần bằng chứng riêng ngoài code coverage Verilator. Mục X của SVA-004 theo §15.3 được ghi dưới dạng khoảng trống công cụ nếu chỉ có kết quả mô phỏng hai trạng thái.

## 3. Yêu cầu và phương pháp

| Nhóm | Test và oracle |
|---|---|
| REQ-FUNC-001..018 và REQ-CLK-001..004 | Hàng đợi theo giao dịch đã nhận, model visibility độc lập dựa trên cạnh clock, assertion Gray/flags và review cấu trúc. Formal kiểm các invariant hữu hạn. |
| REQ-PARAM-001..003 và REQ-IF-001 | Kiểm độ sâu, độ rộng dữ liệu và cổng trên các build hợp lệ. |
| REQ-RESET-001..002 và REQ-SRST-001..018 | Scoreboard theo epoch và assertion về block, thứ tự handshake, flush/release và busy, cùng formal cho control state. |
| REQ-ERR-001..002 | Cố ý yêu cầu khi full/empty, kiểm xung lỗi, giữ state và kết quả drain. |
| REQ-VER-001..003 | Kiểm latency bộ đồng bộ và capture, so sánh hai nhánh define, kiểm giữ dữ liệu khi va chạm ở memory. |
| REQ-RTL-001..003, REQ-DFT-001, REQ-PD-001, REQ-PERF-001 và REQ-PPA-001 | Review topology/lint, cấu hình và constraint riêng cho các mục áp dụng. Ghi rõ các mục không có target. |

### 3.1 Ma trận chức năng

[Ma trận test → chức năng và chức năng → test](functional_matrix.md) được tạo từ vplan. `t_reset_traffic` kiểm bảy nhóm chức năng và được ưu tiên viết/chạy đầu tiên trong các bài mô phỏng sau khi oracle đã qua self-test.

## 4. Failure mode theo nhóm

| Nhóm | Lỗi cần phát hiện |
|---|---|
| Luồng và kích thước | Mất, lặp hoặc đảo thứ tự từ. Mất bit cao. Nhận thừa một từ hoặc wrap sai địa chỉ. |
| Cờ, ngưỡng và xử lý lỗi | Early deassert của full/empty. Sai biên ≥/≤. Ghi đè khi full, tiến con trỏ khi empty, pulse thiếu/thừa. |
| Bộ đồng bộ, clock và memory | Sai một tầng hoặc reset flavour, Gray đổi nhiều bit, nhận cờ muộn lệch đặc tả, macro trả sai old word ở va chạm. |
| Reset phần mềm | Bỏ xung một chu kỳ, nhận write chu kỳ đầu, ack trước clear, nhả khi snapshot pointer chưa flush, mất yêu cầu thứ hai ở REL, tái sử dụng dữ liệu cũ. |
| Reset phần cứng | FSM/pointer không clear, reset cứng không override, traffic khởi động trước khi hai miền hoạt động. |
| Oracle | Scoreboard bỏ qua accepted read khi sai order. Assertion không bao giờ được kích hoạt. Verdict overlap lấy hai snapshot như cùng một miền. |

## 5. Môi trường đề xuất

Nguyễn Quân chọn SystemVerilog không Universal Verification Methodology (UVM), theo DEC-015 và §15.1. Test driver chạy tách cạnh lấy mẫu. Monitor thụ động ghi pre-edge request/flag/show-ahead và quan sát output update sau cạnh. Hàng đợi độc lập kiểm thứ tự, tổng số từ theo epoch và queue rỗng sau drain. Bộ dự báo pointer visibility dùng số giao dịch, cạnh clock và độ trễ theo đặc tả. Assertion bind hoặc probe chỉ đọc kiểm reset handshake và Gray. Kịch bản dùng lại và seed do testlist điều khiển. Chi tiết ở [đặc tả môi trường](dv_spec.md).

Self-test trước stimulus campaign sẽ đưa giao dịch đã biết vào oracle, sau đó chèn mismatch dữ liệu, full/empty sai, lỗi pulse và lỗi thứ tự flush. In verdict, số lần được kích hoạt và lỗi của từng checker. Các run thường giữ mọi checker áp dụng bật. Khi clocks trùng cạnh phải chụp cả hai giao dịch từ cùng trạng thái pre-edge rồi cập nhật mô hình, tránh phụ thuộc thứ tự callback. Mốc xoá queue software reset là điểm phía đọc bị chặn theo REQ-SRST-014, đồng thời kiểm các write bị block ngay tại yêu cầu.

Workspace độc lập theo skill nằm ở `verification/sim/`, cùng cấu trúc tài liệu cấp dự án. Giữ `verification/docs/` và các thư mục hiện hữu theo layout của README IP. Chỉ đưa file đã snapshot vào filelist mô phỏng tương đối ở phase tích hợp.

| Công cụ | Kiểm tra hiện tại |
|---|---|
| Verilator và verilator_coverage | Native executable của OSS CAD Suite trả `5.053 devel rev v5.052-352-gc265bd444 (mod)`. Đã kiểm parse các lựa chọn coverage line, expr, toggle, FSM, user và per-instance khi in version. |
| Python, compiler và make | Python 3.12 và native GCC UCRT 16.2.0. MSYS2 Make bị sandbox chặn. Đã kiểm thành công build, chạy và ghi/merge coverage của ví dụ Verilator kèm bộ cài bằng manifest `--make json` và GCC C++20. Chưa chạy AsyncGrayFIFO. |
| Formal | SymbiYosys trả version `v0.69`. Chưa chạy proof hoặc cover ở cấp DUT. |

## 6. Kịch bản ưu tiên đo waveform

Mỗi dòng chọn một lần chạy riêng và lưu waveform của cửa sổ liên quan. Mỗi checkpoint dưới đây được phân rã thành checker/coverage event trong vplan hoặc nhóm con của checker, với tiêu chí theo điều khoản đã dẫn.

| Hạng | Test | Kịch bản và ít nhất năm checkpoint thực thi dự kiến |
|---:|---|---|
| 1 | `t_reset_traffic` | Flush khi empty, partial và full, dưới traffic. CK1 latch xung low; CK2 block write ngay; CK3 read còn hợp lệ trước block; CK4 `o_rd_blk` và empty khi block; CK5 reset pointer và bốn pha; CK6 nhả read trước write; CK7 bỏ dữ liệu cũ; CK8 cờ lỗi im lặng trong block. §10.7, TEST-020/021/023. |
| 2 | `t_meta_reset` | Chạy nhiều seed với trễ mô phỏng đường handshake. CK1 capture req S/S+1; CK2 capture ack S/S+1; CK3 read pointer 0 khi ack lên; CK4 mỗi phía đợi pointer sync 0; CK5 nhả đúng thứ tự; CK6 tiến triển khi SW reset được nhả. REQ-VER-001, TEST-022. |
| 3 | `t_reset_interrupt` | Reassert ở REL, dừng/chạy lại từng clock và hardware reset ở giữa handshake. CK1 write vẫn block; CK2 busy gap đúng một chu kỳ; CK3 sequence kế tiếp bắt đầu; CK4 phần bị reset về giá trị đúng; CK5 reset hai miền cho phép restart; CK6 không rò từ trước reset. TEST-024, CC-09. |
| 4 | `t_boundaries` | Fill đến full, write bị từ chối, đọc đến empty và read bị từ chối. CK1 depth; CK2 overflow và dữ liệu giữ; CK3 underflow và pointer giữ; CK4 show-ahead ở hai phía wrap; CK5 ngưỡng dưới/bằng/trên và ở hai đầu miền; CK6 queue rỗng. TEST-002..005. |
| 5 | `t_clock_stream` | Clock WR nhanh, RD nhanh, gần bằng và lệch pha. CK1 giao dịch đúng miền; CK2 thứ tự; CK3 wrap Gray; CK4 visibility cờ; CK5 đủ bit theo width; CK6 không dư giao dịch ở cuối. TEST-006/012/013. |
| 6 | `t_memory` | Hai storage chạy traffic, kiểm thêm collision riêng. CK1 write enable; CK2 đủ bit; CK3 show-ahead; CK4 old word khi cùng địa chỉ và cạnh; CK5 dữ liệu mới sau đó; CK6 không khác thời điểm cờ và traffic giữa hai kiểu storage. §6.2, TEST-010. |
| 7 | `t_flag_overlap` | Flush khi cả hai phía đang block và burst nhanh qua hai miền. CK1 kiểm cờ phía ghi; CK2 kiểm cờ phía đọc; CK3 kiểm occupancy vật lý ngoài reset; CK4 `o_rd_blk` đúng và overlap hợp lệ; CK5 verify ngừng overlap khi lý do cho phép đã hết theo model visibility. Quyết định S1, REQ-FUNC-008/009, REQ-SRST-003/004/017. |
| 8 | `t_cell` | Cell 0..4 ở fixture và 1..4 trên FIFO. CK1 bypass; CK2 active-low reset-to-0; CK3 active-low set-to-1; CK4 latency từng S; CK5 full deassert; CK6 empty deassert với data valid. TEST-007/009. |
| 9 | `t_meta_cell` | Test standalone với clock aperture. CK1 latency nominal khi disabled; CK2 nominal ngoài aperture; CK3 nominal tại cạnh trùng theo quy tắc capture chuẩn; CK4 old/new trong aperture; CK5 Gray đúng thứ tự ở miền tỷ lệ được quy định. REQ-VER-001, TEST-008. |
| 10 | `t_reset_startup` | Assert cả hai reset và nhả staggered. CK1 pointer WR 0; CK2 pointer RD 0; CK3 full 0 và empty 1; CK4 overflow clear; CK5 underflow clear và pulse hợp lệ sau nhả; CK6 từ đầu tiên đi qua đúng. TEST-001/014. |

### 6.1a Ma trận tham chiếu

[Thứ tự viết test và tương tác được kiểm](functional_matrix.md). Hạng waveform dựa trên rủi ro. Thứ tự viết test theo số chức năng kết hợp.

### 6.2 Regression tiers

| Tier | Tập kiểm tra và giới hạn ban đầu để review |
|---|---|
| Smoke | CFG-BASE, seed 1. `t_reset_traffic`, `t_boundaries`, `t_reset_startup`. Một job, timeout 60 giây/run sau khi build. |
| Nightly | 16 nhánh FIFO, testcase áp dụng. Seed 1 cho bài directed, ba seed cho metastability. Timeout 120 giây/run. |
| Full | Nightly + kích thước bổ sung, cell/memory fixtures và sweep cửa sổ capture. Formal và review được chạy theo luồng tương ứng. Timeout mô phỏng 180 giây/run. |
| Waves | Trace cổng, pointer/req/ack và cờ chỉ ở cửa sổ checkpoint. Giữ một waveform riêng cho mỗi test trong bảng rủi ro. |

Timeout và seed là giá trị cấu hình testcase. Tần số và độ dài clock pause do testcase chọn theo điều kiện của kiểm tra. Timeout không trở thành yêu cầu vật lý của FIFO. Trước chạy phải có budget RAM/disk được review và log công cụ, seed, cấu hình, timeout, exit code, raw coverage và waveform.

## 7. Formal và CDC

Ở depth 2, 4, 8, chứng minh Gray thay đổi tối đa một bit, cờ không lạc quan, không tăng pointer khi bị từ chối, thứ tự handshake và điều kiện flush. Liveness chỉ đánh giá dưới giả thiết clock tiếp tục, SW reset nhả và các assumption được ghi rõ. Kiểm mỗi assertion có cover activation và báo riêng kết quả bounded. CDC/RDC rà soát CDC-001..006 theo §7.2 và §15.4. Bằng chứng formal chỉ có hiệu lực trong phạm vi model và assumptions được ghi.

## 8. Coverage

| Chỉ số | Mục tiêu cho G0 |
|---|---|
| Line/branch, expression, toggle và FSM mà Verilator phát hành | 100% điểm thiết kế đủ điều kiện đã được hit (tối thiểu 1 lần), báo theo từng metric và instance/config. Lưu thêm số raw trước exclusion. |
| Functional | 100% bin bắt buộc được đóng băng từ vplan và COV-001..007. Ngưỡng và clock ratio có bin cho cả hai hướng. |
| Requirement và assertion | 100% obligation áp dụng có bằng chứng và mọi assertion áp dụng có activation, không lỗi. |
| Mutation | Mỗi testcase ưu tiên phải bác ít nhất một lỗi đại diện hoặc đưa bằng chứng qualifier bị kích thích với input sai tương đương. Báo killed/survived/equivalent/invalid riêng. |

Gộp raw coverage theo point identity và config, rồi báo cả sổ hợp và từng instance. Báo từng loại Verilator thực sự xuất. Một metric không có điểm được báo N/A với lý do. Không trộn điểm testbench vào tỷ lệ DUT. Theo dõi phần thiếu gồm vị trí, thuộc tính, nhánh, cấu hình và kịch bản hoặc chứng cứ unreachability. Mọi exclusion cần bằng chứng và người duyệt trước khi được trừ. Chưa có exclusion hoặc waiver được duyệt. Đóng băng config/dimension và catalog trước campaign, phân tích delta theo test và phân loại survivor trước khi thêm stimulus.

## 9. Tiêu chí hoàn thành

Test có verdict hợp lệ, bám baseline source hash, assertion/checker được kích hoạt, nguồn coverage truy đến run cụ thể, có báo cáo coverage raw và exclusions riêng. Coverage closure phải do kỹ sư xác nhận tại G5. G6 ghi nhận quyết định sign-off của người phụ trách. Xem trạng thái tại [signoff.md](signoff.md).

## 10. Quyết định và rủi ro

Đặc tả §5.4, §15.3 và §10.7 có mô tả overlap khác nhau. Quyết định S1 của người yêu cầu quy định verdict cho kế hoạch và không làm mất kiểm tra cờ độc lập. Thống kê metastability chứng minh exercise của model, còn metastability vật lý cần phương pháp khác. X-check, RDC/CDC, STA và proof áp dụng được báo riêng. Phiên bản native đã được xác nhận. Đường build, mô phỏng và replay của DUT còn phải thử sau khi duyệt.

## 11. Kiểm nhất quán vplan

Từ thư mục `verification/sim`, với `SKILL` trỏ tới thư mục skill và Python 3 trong PATH.

```sh
python "$SKILL/scripts/vlsit_verify_plan.py" check docs/00_plan/vplan.csv --spec-index docs/00_plan/requirements.txt
python "$SKILL/scripts/vlsit_verify_plan.py" matrix docs/00_plan/vplan.csv
```

Check ngày 2026-12-16 trả 94 dòng, 59 ID, 0 lỗi và 0 finding. Lệnh này mới kiểm tính nhất quán của plan.
