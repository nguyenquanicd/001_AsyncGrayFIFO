# Kết quả full regression và coverage Verilator cho AsyncGrayFIFO

## Xác minh lại BUG-001 và coverage bổ sung — 2026-12-17

Verilator 5.053 build lại và chạy pass cấu hình tái hiện BUG-001 từ testcase hiện tại. Lượt replay riêng trên cell type 3 với SRAM macro cũng pass khi dùng snapshot và executable 5.053 đã giữ lại. Kiểm tra độc lập các log, SHA-256 và bộ đếm raw xác nhận 22 cấu hình block pass và đủ 44/44 điểm line default của hai FSM. [Bug report](bug_report.md), [reproducer mới](../runs/20261217-025337-t_fsm_state_fault-5fp8vieq/simulation.log), [replay cell 3 macro](../runs/20261217-025604-t_fsm_state_fault-ze4gbhry/simulation.log), [ma trận fault injection](../coverage/full-7cg7bpgm/fsm-fault-results-bug001-regression-r2.json).

58/58 lượt bổ sung pass, gồm 30 lượt kiểm guard aperture và 28 lượt kiểm clock/metastability. Fixture kiểm dữ liệu đổi cùng timestamp với cạnh lấy mẫu cũng pass. Các ca clamp ngoài miền được chạy khi mô hình delayed capture tắt và chỉ kiểm guard mô phỏng. [Lượt bổ sung](../coverage/full-7cg7bpgm/aperture-directed-results.json), [log fixture](../runs/20261217-025420-t_meta_cell-2a9lqjfd/simulation.log).

| Coverage thô mới nhất | Hit / Tổng | Tỷ lệ |
|---|---:|---:|
| Line | 2.028 / 2.028 | 100,00% |
| Branch | 4.159 / 4.182 | 99,45% |
| Expression | 3.610 / 3.795 | 95,13% |
| Toggle | 53.418 / 56.962 | 93,78% |

Bốn mẫu số vẫn khớp catalog đã đóng băng. RTL không đổi. Branch còn thiếu gồm 13 điểm SRAM đọc-disable tại các instance wrapper luôn bật đọc. Các gap expression/toggle vẫn được giữ theo từng instance trong báo cáo. [Coverage mới nhất](../coverage/full-7cg7bpgm/coverage_aperture_directed.json).

## Full regression gốc

**Full regression pass 161/161 lượt. Coverage thô chưa đạt 100% khi giữ nguyên mẫu số.**

| Phạm vi đã chạy | Kết quả |
|---|---|
| 16 cấu hình FIFO chính | 136/136 lượt pass, đủ 4 cell type × 2 loại bộ nhớ × 2 nhánh define |
| Biến thể kích thước FIFO | 18/18 lượt pass, 6 biến thể |
| Fixture cell và memory | 7/7 lượt pass, gồm bypass, hai reset flavour, các độ trễ cell, aperture cũ/mới và read-during-write trả old word |
| Bổ sung coverage | 15 lượt dùng default metastability plusargs và 5 lượt threshold tập trung, tất cả pass |
| Bằng chứng | 181 database đã được xác minh SHA-256 và tổng hợp theo 24 catalog cấu hình. Từng catalog phải khớp danh tính điểm trước khi được gộp. |

[Kết quả 161 lượt](../coverage/full-7cg7bpgm/results_after_resource_retries.json), [số lần kích hoạt assertion và sự kiện](../coverage/full-7cg7bpgm/functional_events_final.json), [10 waveform và hash nguồn](../coverage/full-7cg7bpgm/testcase_review.csv).

| Coverage raw | Hit / Tổng điểm | Tỷ lệ |
|---|---:|---:|
| Line | 1.984 / 2.028 | 97,83% |
| Branch | 3.815 / 4.182 | 91,22% |
| Expression | 3.554 / 3.795 | 93,65% |
| Toggle | 52.422 / 56.962 | 92,03% |

[Tổng hợp cuối và từng điểm thiếu](../coverage/full-7cg7bpgm/coverage_final.json). Không áp dụng exclusion. Full regression và các lượt bổ sung không sửa RTL.

### Các điểm còn thiếu

- **Line.** 44 điểm chưa hit là hai nhánh FSM `default` trên 22 cấu hình block. Khi reset được áp dụng, tất cả phép gán state tiếp theo giữ hoặc chọn mã enum hợp lệ. Ngay cả nếu hit toàn bộ điểm hợp lệ còn lại, line vẫn tối đa 1.984/2.028 với catalog hiện tại. [Audit cấu trúc](../coverage/fixed-denominator-audit-v2.json).
- **Branch và toggle.** Nhánh clamp aperture cần giá trị ngoài 0–100%, trong khi SRAM wrapper nối toàn bộ bit `BWEB` về 0. Những nhánh/bit cấu hình này không thể hit qua giao diện hợp lệ của block. [Audit aperture](../coverage/fixed-denominator-audit-v2.json), [kết nối macro](../../../../000_Common/rtl_lib/m_vlsit_afifo_ram_macro.sv#L49).
- **Điểm reachable còn thiếu.** Năm lượt threshold tập trung đã tăng toggle từ 52.380 lên 52.422, với cùng 56.962 điểm. Một số toggle threshold, bộ nhớ và mô hình metastability vẫn cần thêm stimulus hoặc phân tích riêng. Batch threshold dừng theo ngưỡng disk đã duyệt. [Kết quả threshold](../coverage/full-7cg7bpgm/threshold-closure-results.json), [mẫu số trước batch](../coverage/full-7cg7bpgm/coverage_with_defaults-sized.json).

Đợt đầu bị giới hạn RAM/disk. Các lượt chưa khởi động đã được chạy lại. Hai lượt reuse bị từ chối khi candidate source thay đổi và được chạy lại từ snapshot giữ nguyên. Các executable trùng SHA-256 được hợp nhất bằng hard link, giữ từng đường dẫn và toàn bộ byte của bằng chứng. [Audit lưu trữ](../coverage/full-7cg7bpgm/storage-hardlink-audit.json), [audit bổ sung](../coverage/full-7cg7bpgm/storage-hardlink-supplement.json).

G5 và G6 chưa duyệt. Kết quả này chưa gồm full formal, CDC/RDC, STA, four-state, mutation cho tất cả property hoặc cold replay theo schema 2. [Đặc tả môi trường as-built](00_plan/dv_spec.md).

### Fault injection bổ sung sau regression

Testcase ép mã trạng thái không hợp lệ cho hai FSM reset đã được triển khai theo yêu cầu của Nguyễn Quân. Pilot phát hiện lỗi lấy mẫu recovery trước cạnh lên đầu tiên sau release. Pilot sau sửa pass, hit hai nhánh default và giữ mẫu số 2.028 điểm line. [Phạm vi force, release và replay](fsm_fault_injection.md), [bug report](bug_report.md).

Batch sau pilot pass trên 10/22 cấu hình block và hit 20/44 điểm default. Bộ chạy tự dừng trước cấu hình tiếp theo khi C: xuống dưới ngưỡng dung lượng đã duyệt. [Kết quả batch](../coverage/full-7cg7bpgm/fsm-fault-results-full.json).

| Coverage raw sau batch fault injection hiện tại | Hit / Tổng |
|---|---:|
| Line | 2.004 / 2.028 |
| Branch | 3.815 / 4.182 |
| Expression | 3.554 / 3.795 |
| Toggle | 52.464 / 56.962 |

[Danh mục gộp theo cấu hình và instance](../coverage/full-7cg7bpgm/coverage_with_fsm_faults-full.json). Danh tính điểm được kiểm trước khi gộp. Mẫu số cả bốn metric giữ nguyên.

## Lịch sử pilot

| Kết quả | Trạng thái |
|---|---|
| Cấp | Block, CFG-BASE, depth 8, width 32, cell type 2, array, nhánh simulation |
| Mô phỏng | 4/4 lượt pilot cùng testcase `t_reset_traffic` PASS với các checker bind |
| Oracle | Queue self-test PASS với mẫu đúng, từ không phải head và dữ liệu cũ sau flush |
| G0 / G1 / G3 | Nguyễn Quân duyệt |
| G5 / G6 | Chưa duyệt closure và sign-off |
| Cơ sở coverage | 4 raw database từ một executable đã kiểm SHA-256. Không có exclusion hay waiver. |

## Kết quả có bằng chứng

| Seed | Write accept | Read khớp | Loại khi flush | Evidence |
|---:|---:|---:|---:|---|
| 1 | 193 | 181 | 12 | [Log](../runs/20261216-205045-t_reset_traffic-8zjlr68q/simulation.log), [wave](../runs/20261216-205045-t_reset_traffic-8zjlr68q/checkpoint.vcd) |
| 17 | 192 | 180 | 12 | [Log](../runs/20261216-205226-t_reset_traffic-xpdggxho/simulation.log), [wave](../runs/20261216-205226-t_reset_traffic-xpdggxho/checkpoint.vcd) |
| 101, phase 1 ns | 226 | 214 | 12 | [Log](../runs/20261216-205304-t_reset_traffic-_uejjjgf/simulation.log), [wave](../runs/20261216-205304-t_reset_traffic-_uejjjgf/checkpoint.vcd) |
| 101, phase 0 ns | 226 | 214 | 12 | [Log](../runs/20261216-205322-t_reset_traffic-7ixrxn2c/simulation.log), [wave](../runs/20261216-205322-t_reset_traffic-7ixrxn2c/checkpoint.vcd) |

Các checker bind báo log activation cho Gray, advance, reject, transfer block và release ở hai miền. Hai run seed 101 cùng bật model. Phase 1 ns không có capture trong aperture. Phase 0 ns cho 58 capture trên hai đường con trỏ, 33 lần chọn giá trị cũ. Hai đường request/ack vẫn chưa có capture trong aperture. Các kiểm tra lỗi chủ động cho những checker này chưa được chạy.

### Kiểm chứng checker reset bằng fixture độc lập

Fixture sử dụng cùng module `afifo_reset_checks` với block và tự cấp tín hiệu cho checker. Các run này kiểm oracle, không đưa vào mẫu số và tử số coverage DUT.

| Đầu vào fixture | Kết quả bắt buộc | Bằng chứng Verilator |
|---|---|---|
| Reset sequence đúng | PASS, các điểm block, ACK và release đều hoạt động | [Log](../runs/20261216-205449-reset_oracle_good-9gajabxb/simulation.log) |
| Accept khi đang block | FAIL bởi `a_no_accept` | [Log](../runs/20261216-205546-reset_oracle_accept_blocked-a8com276/simulation.log) |
| ACK khi con trỏ cục bộ khác 0 | FAIL bởi `a_level_after_clear` | [Log](../runs/20261216-205547-reset_oracle_ack_early-4zva__fj/simulation.log) |
| Nhả block khi Gray đồng bộ khác 0 | FAIL bởi `a_release_flush` | [Log](../runs/20261216-205548-reset_oracle_release_early-_q89vii5/simulation.log) |

Runner xác nhận đúng tên assertion và simulator exit khác 0 cho từng fixture có lỗi. Mutation toàn bộ RTL và fault qualification của các checker còn lại vẫn chưa được thực hiện.

### Kiểm thêm lỗi req/ack khi đồng bộ trễ

| Bài kiểm | Kết quả | Bằng chứng |
|---|---|---|
| Fixture mô phỏng old capture trên req và ack thêm một cạnh | PASS | [Log](../runs/20261216-205723-reset_oracle_delayed_good-yyljez4p/simulation.log) |
| Req hạ trước khi đã nhận ACK đồng bộ | Lỗi bị `a_req_drop` bắt | [Log](../runs/20261216-205825-reset_oracle_req_drop_early-9t51sxi7/simulation.log) |
| ACK hạ trước khi đã thấy req đồng bộ hạ | Lỗi bị `a_ack_drop` bắt | [Log](../runs/20261216-205826-reset_oracle_ack_drop_early-6dx9dhwr/simulation.log) |
| DUT CFG-BASE với model metastability, seed 101 và aperture 35% | PASS. Req có 3 capture trong aperture, 2 chọn giá trị cũ. ACK có 4 capture trong aperture, 3 chọn giá trị cũ. Checker bind hoạt động ở cả hai miền, 216 từ đọc khớp và 12 từ bị flush. | [Log](../runs/20261216-205826-t_reset_traffic-au0pzkb4/simulation.log), [wave](../runs/20261216-205826-t_reset_traffic-au0pzkb4/checkpoint.vcd), [coverage riêng](../runs/20261216-205826-t_reset_traffic-au0pzkb4/coverage_summary.json) |

Pilot 35% dùng clock WR 14 ns, RD 16 ns. Cửa sổ 4,9/5,6 ns nhỏ hơn period nguồn của từng crossing, theo REQ-VER-001. Hai lỗi req/ack được tạo trong fixture. Pilot DUT dùng mô hình metastability tích hợp và không ép tín hiệu nội bộ.

### Pilot trên baseline hiện tại

`t_reset_interrupt` pass cả hai checkpoint reassert trong REL và khoảng busy thấp trong khi write vẫn block. Hardware reset giữa handshake cũng pass trong cùng run. Cùng executable pass `t_reset_traffic` ở seed 1 và seed 101 với aperture 35%. [Interrupt/REL](../runs/20261216-210057-t_reset_interrupt-yhk9ye71/simulation.log), [seed 1](../runs/20261216-210202-t_reset_traffic-rlwshv19/simulation.log), [seed 101](../runs/20261216-210203-t_reset_traffic-k0hpnus5/simulation.log).

| Metric | Điểm hit | Tổng điểm | Tỷ lệ |
|---|---:|---:|---:|
| Line | 111 | 113 | 98,23% |
| Branch | 193 | 244 | 79,10% |
| Expression | 186 | 198 | 93,94% |
| Toggle | 2.379 | 2.434 | 97,74% |

[Raw database đã merge](../coverage/cfg-base-pilot-latest.dat) và [điểm thiếu theo instance](../coverage/cfg-base-pilot-latest.json). Ba run trên dùng chung một baseline. Các bảng khác trong báo cáo giữ số liệu lịch sử, không gộp qua baseline khác.

Replay seed 1 với executable đã đối chiếu SHA-256 cho cùng kết quả. Raw coverage và waveform đều khớp từng byte. [Bằng chứng replay](../runs/20261216-205400-t_reset_traffic-j_f4mdj8/simulation.log).

## Coverage thô của pilot

| Metric do Verilator phát hành | Điểm hit | Tổng điểm | Tỷ lệ |
|---|---:|---:|---:|
| Line | 111 | 113 | 98,23% |
| Branch | 190 | 244 | 77,87% |
| Expression | 183 | 198 | 92,42% |
| Toggle | 2.318 | 2.434 | 95,23% |

[Database đã merge](../coverage/cfg-base-pilot-v3.dat), [mẫu số từng instance và từng điểm thiếu](../coverage/cfg-base-pilot-v3.json). Điểm được tính hit nếu bộ đếm lớn hơn 0. Coverage testbench và assertions không tính vào các tỷ lệ DUT này. Pilot không phát hành điểm FSM riêng. Hai điểm line chưa hit nằm ở các case của write/read reset. Chưa có bằng chứng unreachability cho chúng. Không dùng tỷ lệ này cho các cấu hình còn lại.

## Phạm vi còn thiếu

Còn regression đủ 16 nhánh, kiểm latency trên mọi option, formal, mutation và cold replay từ workspace đã seal. Cell và memory fixtures đã qua Verilator lint trong hai nhánh define, chưa có kết quả mô phỏng. Full regression driver đã vượt kiểm tra dry-run với 24 build group, gồm 16 cấu hình FIFO chính, 6 biến thể kích thước và 2 nhánh fixture. Tài liệu [verification plan](00_plan/verification_plan.md) giữ nguyên mục tiêu và scope. [Ma trận](00_plan/functional_matrix.md) giữ thứ tự testcase.

Pilot native trên một job ghi peak commit 647.852.032 byte và tổng output 8.666.180 byte cho lượt build có bind. Waveform pilot giới hạn độ sâu hierarchy ở mức 1 và ghi cả testcase pilot dài khoảng 9 µs. Giới hạn theo từng cửa sổ checkpoint vẫn phải triển khai cho campaign. [Tài nguyên đã đo](../runs/20261216-205045-t_reset_traffic-8zjlr68q/resource_usage.json).

## Reproduction

Chạy từ `verification/sim`. Chọn đúng Verilator 5.053 native, GCC UCRT và Python 3.12. Mỗi run giữ lệnh thực tế trong `commands.json`.

```sh
python -X utf8 scripts/run_verilator.py --config base --test t_reset_traffic --seed 1
```

## Full regression và mẫu số

Full regression đang được thực hiện sau G3. Đợt đầu ghi nhận 50 lượt pass. 111 lượt không khởi động vì admission tài nguyên, gồm 2 lượt RAM và 109 lượt disk. Không có lượt DUT nào fail trong tập 50 mô phỏng này. Đợt retry giữ các lượt pass gốc và chỉ chạy những lượt chưa được khởi động. [Kết quả đợt đầu](../coverage/full-7cg7bpgm/results.json), [log](../coverage/full-7cg7bpgm/regression.log).

| Chỉ số thô, 7 cấu hình đã phát hành database đợt đầu | Điểm hit | Tổng điểm |
|---|---:|---:|
| Line | 587 | 601 |
| Branch | 971 | 1.214 |
| Expression | 1.124 | 1.204 |
| Toggle | 15.703 | 16.530 |

Bảng là kết quả một phần của full regression. [Coverage đợt đầu theo config/instance](../coverage/full-7cg7bpgm/coverage_summary.json).

Hai nhánh `default` ở `rtl/m_vlsit_afifo_wr.sv:188` và `rtl/m_vlsit_afifo_rd.sv:173` tạo 14 điểm line chưa hit trên 7 cấu hình đã chạy. Reset đưa state về RUN. Mỗi cập nhật tiếp theo giữ state hoặc gán một mã enum hợp lệ. Các điểm này không thể hit bằng stimulus hợp lệ sau reset. Hai nhánh clamp tại `000_Common/rtl_lib/m_vlsit_afifo_cell_sync.sv:161` và dòng 162 cũng cần giá trị aperture ngoài 0–100%, ngoài miền được REQ-VER-001 quy định. Chúng vẫn nằm trong mẫu số raw. [Audit cấu trúc, mã nguồn và SHA-256](../coverage/fixed-denominator-audit-v2.json).

