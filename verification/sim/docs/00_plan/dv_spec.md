# AsyncGrayFIFO — Design Verification Specification

| Field | Value |
|---|---|
| Version | 0.2 |
| Issue | As-built |
| Date | 2026-12-16 |
| Status | Draft for engineering review. This issue grants no sign-off. |
| Author | Codex, AI-generated |
| Companion documents | [Plan](verification_plan.md), [vplan](vplan.csv), [ma trận](functional_matrix.md), [signoff](signoff.md) |
| Diagram source | figures/option_sv.drawio, figures/option_cpp.drawio, figures/testbench_structure.drawio, figures/reference_model.drawio |

**How to read this document.** Mục 1–3 định nghĩa phạm vi và quyết định kiến trúc. Mục 4–8 mô tả môi trường dự kiến và điều kiện pass. Mục 9–12 ghi trạng thái thực thi. Đường dẫn `spec/` tính từ thư mục IP, còn đường dẫn build tính từ `verification/sim/`. Đặc tả và plan được đọc ngày 2026-12-16. Bản as-built giữ phần dự kiến đã duyệt để đối chiếu với số liệu tại mục 9–12. Việc phát hành tài liệu không sửa DUT hoặc testcase.

## 1. Introduction

### 1.1 Purpose

Cho phép review cách stimulus, oracle, assertion, coverage, waveform và bằng chứng Verilator được triển khai cho FIFO, theo `verification/sim/docs/00_plan/verification_plan.md:11`.

### 1.2 Scope

In scope gồm DUT cấp block, memory và cell fixture độc lập, hai nhánh `VLSIT_SYNTHESIS`, bộ đồng bộ metastability có random latency và kiểm formal cho điều khiển. Xem `spec/AsyncGrayFIFO_Design_Specification.md:1275`.

Out of scope đối với tỷ lệ coverage Verilator gồm kiểm netlist công nghệ, STA, CDC/RDC và bằng chứng 4-state. Những mục này cần evidence riêng. Hành vi tham số ngoài miền là undefined. Xem `spec/AsyncGrayFIFO_Design_Specification.md:175` và `spec/AsyncGrayFIFO_Design_Specification.md:1337`.

### 1.3 References

| Key | Document |
|---|---|
| SPEC | [VLSIT-AFIFO-SPEC v0.1](../../../../spec/AsyncGrayFIFO_Design_Specification.md), §§3, 6–10, 14–15, 20. |
| PLAN | [Verification plan](verification_plan.md), được Nguyễn Quân duyệt tại G0. |
| S1 | [Quyết định](signoff.md) về overlap cờ full/empty. |

### 1.4 Abbreviations

| Term | Meaning |
|---|---|
| DUT | Design Under Test |
| FIFO | First-In, First-Out |
| RTL | Register-Transfer Level |
| SVA | SystemVerilog Assertions |
| BFM | Bus Functional Model |
| FSM | Finite-State Machine |
| CDC / RDC | Clock-Domain Crossing / Reset-Domain Crossing |
| STA | Static Timing Analysis |
| UVM | Universal Verification Methodology |
| VIP | Verification Intellectual Property |
| RAM / SRAM | Random Access Memory / Static Random Access Memory |
| WR / RD | Write / read clock domain |
| REQ / INV / TEST / COV | Requirement / invariant / testcase / functional coverage identifier |

### 1.5 DUT boundary

| Item | Value | Source |
|---|---|---|
| Top and parameters | `m_vlsit_afifo_top`. Depth 8, data width 32, cell type 2, array memory ở default. Override theo bảng config G0. | `spec/AsyncGrayFIFO_Design_Specification.md:470` |
| Inside the DUT | Write, read, memory và các dependency của synchronizer/macro. | `spec/AsyncGrayFIFO_Design_Specification.md:232` |
| Environment | Hai tác nhân clock/traffic, nguồn reset và cấu hình ngưỡng. Chạy thêm các fixture standalone cho cell và memory. | `spec/AsyncGrayFIFO_Design_Specification.md:1275` |
| Clocks and resets | Cạnh lên độc lập. Hai reset phần cứng active-low assert bất đồng bộ, nhả theo miền. Reset phần mềm active-low tác động qua write clock và req/ack. | `spec/AsyncGrayFIFO_Design_Specification.md:445` |

### 1.6 Superseded documents

| Earlier document | What it held | Replaced by section |
|---|---|---|
| `verification/docs/legacy_planREADME.md` | Chỉ mục của tài liệu plan cũ. | PLAN điều khiển phạm vi. Mục 4–8 của tài liệu này điều khiển môi trường. |

## 2. Verification strategy

### 2.1 Goals

1. Đọc đúng từng từ được ghi và giữ đúng thứ tự, kiểm bằng queue độc lập và số lần accept. SPEC REQ-FUNC-003.
2. Kiểm không overrun/underrun vật lý, cờ và lỗi đúng cạnh bằng dự báo visibility, assertion và formal. SPEC REQ-FUNC-008/009, REQ-ERR-001/002.
3. Chứng minh thứ tự reset, sự cô lập từng epoch và recovery bằng monitor theo pha, queue và assertion. SPEC REQ-SRST-001..018.
4. Đo latency ở mỗi cell/memory branch, kích hoạt model metastability theo điều kiện cửa sổ và kiểm cả hai kết quả capture. SPEC REQ-VER-001..003.

### 2.2 Levels

| Level | Scope | Location | Tool | Oracle |
|---|---|---|---|---|
| Qualification | Known-good và known-bad transaction streams | `models/`, `tests/` | Verilator | Mẫu dự kiến từ SPEC |
| Unit fixture | Cell selectors, reset flavours, macro/array timing | `tb/` | Verilator | Dự báo latency và old-word |
| Block | FIFO top và các cấu hình PLAN §2.1 | `tb/`, `tests/` | Verilator | Queue, assertions, functional bins |
| Formal control | Pointer, safety và flush ở depth nhỏ | `formal/` | SBY | Assertions, reachability và assumptions đã review |

### 2.3 Principles

Khai báo stimulus từ SPEC và quyết định S1. Queue chỉ đọc transaction ở cổng. Checker timing cấu tạo từ số giao dịch và quy tắc visibility của SPEC. Verdict lấy từ subprocess exit và checker summary. Hash filelist, input, seed, lệnh và dữ liệu coverage được giữ tại `runs/` và `snapshots/`. Giới hạn tài nguyên trong `env/resource_budget.json` được review trước khi chạy DUT.

### 2.4 Method allocation

| Feature group | Unit level | Block level | Oracle/checks | Status |
|---|---|---|---|---|
| Luồng và độ sâu | Memory fixture | `t_boundaries`, `t_clock_stream` | Queue, SVA-004 | Planned |
| Cờ và lỗi | Mẫu lỗi qualifier | `t_boundaries`, formal | Dự báo occupancy, SVA-003/005/006 | Planned |
| Reset | Known-bad handshake | `t_reset_traffic`, `t_reset_interrupt`, `t_meta_reset` | SVA-007..016, queue epoch | Planned |
| Cell, macro và aperture | Cell và memory fixture | `t_cell`, `t_memory`, `t_meta_cell` | Independent delay và old-word models | Planned |
| Cấu trúc, CDC/RDC và constraint | Review PLAN §§3, 7 | Luồng riêng | Kiểm topology và constraints | Not measured |

### 2.5 Goals that drive the environment

| Goal | Value | Source |
|---|---|---|
| Interface | FIFO trực tiếp, clock WR/RD độc lập | SPEC §6 |
| Reference model | SystemVerilog queue và lịch visibility, nối bằng quan sát port | PLAN §5 |
| Vertical reuse | Có thể lấy monitor/assertion thụ động cho integration. Nhu cầu SoC cụ thể unknown. | PLAN §5 |
| Horizontal reuse | BFM và queue có tham số width/depth. Dùng lại phần phù hợp của fixture common sau review. | PLAN §§2, 5 |
| Configurations | 16 nhánh FIFO với kích thước mẫu, và cell/memory riêng | PLAN §2.1 |
| Expected testcase count | 10 bài mô phỏng, 1 nhóm formal và 3 mục review | [Ma trận](functional_matrix.md) |
| Tools | Verilator 5.053, GCC UCRT 16.2.0, Python 3.12, SBY v0.69 | PLAN §5 |
| Schedule/team experience | Unknown. Chưa được người dùng cung cấp. | [Signoff](signoff.md) |

### 2.6 Traceability

Vplan là dữ liệu nguồn. Sinh danh sách đầy đủ bằng lệnh sau. Mỗi hàng còn ở trạng thái planned. Chưa có source-bound run.

```sh
python -X utf8 "$SKILL/scripts/vlsit_verify_plan.py" export docs/00_plan/vplan.csv --format markdown
```

| Requirement inventory | Testcases | Checks | Coverage bins | Latest result |
|---|---|---|---|---|
| [59 ID và 94 obligation dự kiến](vplan.csv) | Cột `test` | Cột `checker` và `assertion` | Cột `coverage_bin` | Not run |

Kiểm tra đầy đủ danh sách bằng `vlsit_verify_plan.py check`. Không có ID bị thiếu trong inventory ở kết quả G0.

## 3. Environment options

### 3.1 Option summaries

#### Option A SystemVerilog không UVM

[Sơ đồ Option A](figures/option_sv.drawio). Driver, queue, bind và coverage đều là SystemVerilog. Test mới khai báo config và gọi các task như `fill()`, `sw_flush()`, `drain()`. Monitor và checker có thể dùng ở simulator khác nếu hỗ trợ construct tương ứng.

#### Option B Scheduler C++ và assertion SystemVerilog

[Sơ đồ Option B](figures/option_cpp.drawio). C++ điều khiển từng lần Verilator eval, xếp edge và giữ queue. Test mới trộn event từ thư viện C++ và sử dụng checker bind chung. Có thể dùng lại case API qua C++ trong hệ sinh thái Verilator.

### 3.2 Comparison

| Criterion | Option A | Option B |
|---|---|---|
| Reuse across tests | Dùng task library | Dùng event library |
| Vertical reuse | Monitor/bind thụ động | Port adapter cần API model |
| Horizontal reuse | Package tham số và bind | Scheduler/queue độc lập với wrapper |
| Effort per test | Dự kiến chỉ ghép task, chưa đo | Dự kiến cần ghép event, chưa đo |
| Build effort | Chưa đo | Chưa đo |
| Simulation speed | Chưa đo | Chưa đo |
| Random and coverage | Seed chung, user coverage và event hits | Seed C++ và event hits, thêm bridge cho nhận dạng case |
| Reference model | Queue SystemVerilog | Queue C++ |
| Debug | Trace các nhóm tín hiệu và assertion | Trace DUT và log scheduler |
| Tools/licenses | Verilator/Python/GCC, không cần UVM | Verilator/Python/GCC, cần wrapper model public |
| Team learning curve | Unknown | Unknown |
| Main risk | Race lấy mẫu và điều phối hai clock | Quy tắc eval/pre-post edge phụ thuộc wrapper |
| Fit for DUT | Trực tiếp theo SPEC §15.1 | Hợp luồng Verilator, cần review thay đổi so với §15.1 |

### 3.3 Recommendation

A theo SPEC §15.1 và DEC-015, hỗ trợ dùng lại case với simulator khác và dùng bind cùng simulator.

### 3.4 User's choice

| Decision | Value |
|---|---|
| Chosen option | A |
| User's reason or own idea (verbatim) | A. SystemVerilog không UVM, vì phù hợp §15.1 và dễ dùng lại assertion, testcase. Ví dụ testcase flush ghép các task từ thư viện scenario. (Đề xuất) |
| Date and person | 2026-12-16, Nguyễn Quân |

## 4. Environment architecture

### 4.1 Block diagrams

![Figure 1 - Environment](figures/option_sv.drawio)

*Figure 1 - Environment. Đường DUT được đánh dấu màu vàng. Bind chỉ đọc tín hiệu nội bộ.*

![Figure 2 - Testbench structure](figures/testbench_structure.drawio)

*Figure 2 - Testbench structure. Case selector, clock/reset và scenario tasks ở top, còn checker cắm riêng qua bind hoặc read-only observation.*

Legend nằm trong từng hình. Xanh lam đánh dấu lớp chủ động. Xanh lục đánh dấu lớp quan sát. Mũi tên chỉ hướng truyền đợt giao dịch hoặc nhóm tín hiệu. Cấu hình dự kiến có write/read period 10/14 ns và đảo lại, cùng trường hợp gần bằng với pha lệch. Đổi pha có chủ ý trong bài aperture theo SPEC §10.6.4. Cấu hình không bật model dùng kiểm exact latency. Reset cứng nhả theo từng miền và traffic chỉ bắt đầu sau cả hai nhả.

### 4.2 Layers

| Layer | Contents |
|---|---|
| Test | Chọn config và gọi scenario. |
| Scenario library | Reset, fill, drain, traffic đồng thời, flush, reassert, clock pause. |
| Environment | Driver, monitor, model, bound checks và coverage. |
| DUT and integration | Top, fixture, filelists và signaling. |

### 4.3 File map

| File | Role | Status |
|---|---|---|
| `tb/tb_afifo.sv` | Top, clocks, port wiring và chọn testcase. | Planned |
| `env/afifo_driver.svh` | Tác vụ điều khiển tín hiệu ở cạnh an toàn. | Planned |
| `env/afifo_monitor.svh` | Quan sát accepted transfers và pre/post edge. | Planned |
| `models/afifo_reference.svh` | Queue và model visibility/occupancy. | Planned |
| `env/afifo_checks.sv` | Các assertion và property hits. | Planned |
| `env/afifo_coverage.svh` | Số lần hit bin/checkpoint và summary. | Planned |
| `tests/afifo_scenarios.svh`, `tests/t_*.svh` | Task tái sử dụng và case. | Planned |
| `env/filelists/afifo.f`, `scripts/run_verilator.py` | Filelist tương đối và runner build, run, merge. | Planned |

### 4.4 Configuration

| Field | Range | Default | Effect |
|---|---|---|---|
| Depth × width | PLAN §2.1, giới hạn hợp lệ SPEC §8 | 8 × 32 | Queue capacity, data width, pointer width |
| Cell type | FIFO 1–4, wrapper fixture 0–4 | 2 | Số stages |
| Memory macro | 0, 1 | 0 | Array hoặc macro |
| VLSIT_SYNTHESIS | Defined/undefined | Undefined trong nhánh model | Chọn implementation của cell |
| AFIFO_MSYNC_EN và AFIFO_MSYNC_WIN_PCT | 0/1 và 0–100 theo REQ-VER-001, regression chính 0 hoặc 10% | Runner chọn theo case | Trễ mô phỏng của bộ đồng bộ |
| Seed / timeout | Seed in khi chạy, limit theo tier PLAN §6.2 | 1 / 60 giây smoke | Replay và chống hang |

### 4.5 Directory layout

`verification/sim/` chứa `dut/`, `env/`, `models/`, `tb/`, `tests/`, `docs/`, `scripts/`, `runs/`, `coverage/`, `snapshots/` và `formal/`. Chỉ runner ghi build output trong thư mục run.

### 4.6 Interfaces and signals

Theo SPEC `spec/AsyncGrayFIFO_Design_Specification.md:301` và `spec/AsyncGrayFIFO_Design_Specification.md:316`. Cả WR và RD lấy mẫu ở cạnh lên. `N` bằng DATA_W, `P` bằng log2(depth)+1.

| Interface | Signals | Direction | Clock | Reset | Protocol/revision | Driver / observer |
|---|---|---|---|---|---|---|
| Write clock and reset | `i_clk_wr`, `i_rst_n_wr` (1 bit mỗi tín hiệu) | In | WR | `i_rst_n_wr` active-low | SPEC v0.1 §7 | Driver / monitor |
| Write control/data | `i_wr_en`, `i_wr_data[N]`, `i_full_thr[P]`, `i_rst_n_sw` | In | WR | `i_rst_n_wr` | SPEC v0.1 §6.2 | Driver / monitor |
| Write status | `o_full`, `o_full_thr`, `o_overflow`, `o_sw_rst_busy` (1 bit mỗi tín hiệu) | Out | WR | `i_rst_n_wr` | SPEC v0.1 §6.2 | DUT / monitor |
| Read clock and reset | `i_clk_rd`, `i_rst_n_rd` (1 bit mỗi tín hiệu) | In | RD | `i_rst_n_rd` active-low | SPEC v0.1 §7 | Driver / monitor |
| Read control | `i_rd_en`, `i_empty_thr[P]` | In | RD | `i_rst_n_rd` | SPEC v0.1 §6.2 | Driver / monitor |
| Read outputs | `o_rd_data[N]`, `o_empty`, `o_empty_thr`, `o_underflow`, `o_rd_blk` | Out | RD | `i_rst_n_rd` | SPEC v0.1 §6.2 | DUT / monitor |
| Internal observation | Binary/Gray pointer, FSM state, request/ack, active blocks và synchronized pointer | From DUT to checker only | WR/RD | corresponding HW reset | SPEC v0.1 §§9, 10.7 | DUT / bind checker |
| Verification event | time, domain, accept, status, data, epoch | Monitor → model/coverage | Same simulator epoch | Validity from monitor | Proposed contract | Monitor / queue and coverage |

### 4.7 Build flow

`SIM_ROOT` là thư mục `verification/sim/`. Các lệnh sau là giao diện dự kiến. Native runner sử dụng manifest từ `verilator --make json` và C++20 GCC nếu không có GNU Make. Build options và per-instance coverage được ghi vào log của từng config.

| Config | Filelist | Command from SIM_ROOT |
|---|---|---|
| CFG-BASE | `env/filelists/afifo.f` | `python scripts/run_verilator.py --config base --test t_reset_traffic --seed 1` |
| CFG-CELL | `env/filelists/afifo.f` | `python scripts/run_verilator.py --config cell --test t_cell --seed 1` |
| CFG-MACRO | `env/filelists/afifo.f` | `python scripts/run_verilator.py --config macro --test t_memory --seed 1` |
| CFG-FULL | `env/filelists/afifo.f` | `python scripts/run_verilator.py --config full --test t_clock_stream --seed 17` |
| Cell/memory fixtures | `env/filelists/fixtures.f` | `python scripts/run_verilator.py --config fixtures --test t_cell --seed 1` |

## 5. Component description

### 5.1 afifo_driver

**Purpose.** WR/RD clocks, reset và traffic tasks từ `afifo_driver.svh`. Drive theo clock falling hoặc trước rising edge có setup, giữ input ổn định qua điểm sample. Wr và rd enable được điều khiển độc lập, để gửi request khi full/empty trong bài fault-path đã khai báo.

**Limitations.** Model timing theo simulation ở clock edge, không mô phỏng điện hoặc setup/hold analog.

**Internal diagram.** Không cần hình riêng. Figure 2 mô tả kết nối driver, case, clocks và cổng đầy đủ.

### 5.2 afifo_monitor

**Purpose.** Chụp dữ liệu pre-edge và cờ post-update. Với timestamp trùng, chụp đồng thời hai miền trước update. Chỉ phát sự kiện đầy đủ tới model và coverage.

**Limitations.** Không đánh giá 4-state ở Verilator hoặc phân tích CDC vật lý.

**Internal diagram.** Không cần hình riêng. Figure 2 hiển thị input và hai consumer của monitor.

### 5.3 afifo_reference

**Purpose.** Hàng đợi kiểu word có tham số data width. Hạch toán accept, read, discard và dữ liệu cuối epoch. So expected head với read data pre-edge. Lịch visibility xuất phát từ số giao dịch đã accept, cạnh clock và độ trễ SPEC §10.3, không dùng dữ liệu do DUT trả để xây expected.

**Limitations.** Trong model metastability không dự đoán lựa chọn ngẫu nhiên riêng của DUT. Kiểm cửa sổ hợp lệ, nominal hoặc nominal+1, cùng invariant flags. Reset một miền trong lúc có dữ liệu sẽ dừng so khớp transaction cho đến khi reset đầy đủ được thực hiện.

**Internal diagram.** [Queue, event và kết quả](figures/reference_model.drawio).

### 5.4 afifo_checks

**Purpose.** SVA/predicate có label truy vết, bind vào miền clock và reset đúng. Theo dõi Gray, pointer hold, req/ack, flush, release và busy. Mỗi property có activity và failure count.

**Limitations.** Quan sát chỉ đọc nội bộ cần kiểm signal map khi integrate. Hardware reset hợp lệ có thể hủy pending assertion và phải được đếm riêng.

**Internal diagram.** Không cần hình riêng vì đây là tập các property độc lập trên cùng nhóm tín hiệu ở Figure 2.

### 5.5 afifo_coverage

**Purpose.** Tích lũy bin per-case theo event model và assertion hits. Phát summary có định danh case/config/seed. Chỉ runner phân tích raw code coverage.

**Limitations.** Hit đánh dấu sự kiện đã xảy ra. Verdict phụ thuộc active checker và kiểm end-of-test.

**Internal diagram.** Không cần hình riêng. Figure 2 có hai nguồn event và checker.

## 6. Methodology and reuse design

### 6.1 Methodology

Tạo oracle từ SPEC, chạy qualifier với known-good/known-bad, sau đó tích hợp source RTL và chạy formal theo khả năng công cụ. Chạy `t_reset_traffic` đầu tiên trong nhóm case theo ma trận. Ưu tiên chạy từng job vì máy có hạn chế tài nguyên. Giữ raw evidence và log cho cả pass/fail.

### 6.2 Reuse design

Case chỉ chọn config và ghép task. Driver, monitor, reference, coverage và checker luôn được giữ dùng chung. Nâng cấp task hoặc model ở lớp dùng lại, với thay đổi mục đích và run lịch sử được ghi.

### 6.3 Coverage strategy

| Metric | Target |
|---|---|
| DUT line/branch, expression, toggle, FSM | 100% điểm áp dụng cho từng metric được Verilator phát hành, ít nhất một hit |
| Functional bins, assertion activity | 100% bin và property áp dụng |
| Requirement evidence | 100% obligation theo config/dimension đã được review |
| Mutation | Mỗi bài priority bác ít nhất một lỗi đại diện hoặc kiểm known-bad oracle tương đương |

- Merge: gộp bằng identity của coverage point và cấu hình, giữ số per-instance và report thiếu từng mục.
- Exclusions chỉ có hiệu lực khi có technical evidence, scope, thời hạn và tên người duyệt trong hồ sơ review.
- Fast closure: dùng gap-driven stimulus theo đặc tả, ranking đóng góp và formal reachability. Giữ bài tái hiện lỗi.

### 6.4 Regression and branches

| Tier | Tests | Seeds | Time budget |
|---|---|---|---|
| Smoke | Reset/traffic, boundaries, startup | 1 | 60 giây/run |
| Nightly | 16 nhánh FIFO | 1, 17, 101 khi chạy model | 120 giây/run |
| Full | Nightly + fixture + các kích thước mẫu | 1, 17, 101 khi chạy model | 180 giây/run |

| Branch | Applies | Command or reason |
|---|---|---|
| RTL | Yes | Dùng runner mục 4.7 với lựa chọn define cho từng nhánh. |
| Metastability | Yes | Bỏ define, bật `AFIFO_MSYNC_EN` và replay từng seed cho `t_meta_cell`, `t_meta_reset`. |
| Netlist | Pending | Chưa có netlist công nghệ và baseline tích hợp. |
| Four-state and low power | Refer separately | SPEC §15.3 yêu cầu xem xét X khi data hợp lệ. Không có chế độ low-power. |

## 7. How to write a test

### 7.1 File template

Ví dụ dưới đây là API dự kiến trong tài liệu, chỉ tạo source sau G1.

```systemverilog
// Test/priority: t_reset_traffic / high
// Purpose: Flush a partial FIFO while requests continue on both domains.
// Requirements: REQ-SRST-003/008/009/011/014/017 and REQ-FUNC-003
// Configuration: CFG-BASE, both domains out of hardware reset.
// Software flow: No CSR. Drive i_rst_n_sw low for one write clock then release.
// Stimulus: Fill partially, start simultaneous traffic, flush, write and drain.
// Checks: wr_block, rd_block, four_phase, release_order, flush_epoch, blocked_errors.
// Oracle: afifo_reference and afifo_checks are enabled throughout.
// Defect: A stale pre-flush word is made visible after write release.
// Replay: python scripts/run_verilator.py --config base --test t_reset_traffic --seed 1
// Waveform: the same test and seed under its recorded run folder.
task automatic t_reset_traffic;
  reset_both();
  fill_partial();
  flush_during_traffic();
  write_then_drain();
endtask
```

### 7.2 Build-time configuration

Chọn depth, data width, cell type, memory và `VLSIT_SYNTHESIS` qua config. Chọn clock ratio, software reset length, seed và cửa sổ qua runner. Xem §4.4.

### 7.3 Environment API

| API | Contract and bound |
|---|---|
| `reset_both()` | Giữ reset, nhả theo từng miền và kiểm giá trị khởi động trong budget của tier. |
| `fill_partial()` / `fill()` | Đặt traffic có đủ write edge, chờ event accept tối đa thời hạn cấu hình. |
| `flush_during_traffic()` | Tạo SW reset với traffic vẫn yêu cầu. Chờ release hoặc báo timeout theo scenario. |
| `write_then_drain()` | Ghi các từ mới, drain đến queue rỗng, kết sổ số lượng. |

### 7.4 Rules for a test

1. Mỗi expected value đi qua scoreboard hoặc checker và truy vết đến SPEC.
2. Mỗi bài xâm phạm backpressure phải gọi scenario được khai báo cho overflow/underflow hoặc reset block, với thời gian hữu hạn.
3. Cấm test ép tín hiệu nội bộ. Dùng bind để đọc và chọn seed để lặp lại.
4. Đăng ký config, testcase và timeout trong testlist. Giữ bằng chứng checkpoint.

### 7.5 Worked example

`t_reset_traffic` ở §7.1 ghép fill, traffic WR/RD, reset phần mềm, release và drain bằng cùng reference queue. Counter discard tăng tại điểm read block. Thứ tự req/ack, blocked errors và dữ liệu sau flush được chấm bằng các checker độc lập. Xem PLAN §6.

### 7.6 Running a test

Lệnh dự kiến từ SIM_ROOT sau khi runner được triển khai.

```sh
python scripts/run_verilator.py --config base --test t_reset_traffic --seed 1
```

### 7.7 Review checklist for a new or changed test

| Question | Evidence |
|---|---|
| Mỗi expected value truy ra requirement nào? | Vplan/checkpoint ID |
| Case có đi đến ít nhất năm checkpoint? | Hit table |
| Oracle phát hiện được known-bad nào? | Qualifier hoặc mutation log |
| Case có thể replay seed từ run folder? | Command/seed receipt |
| Queue được drain hoặc discard có giải thích theo reset? | End-of-test balance |
| Waveform có hiển thị các cạnh checkpoint cần thiết? | Run waveform riêng |

### 7.8 Testcase structure, randomization and self-checking

Mỗi testcase khởi động theo cấu hình, thực hiện scenario, drain hoặc ghi nhận discard hợp lệ và xuất checkpoint summary. Dùng một seed bắt buộc cho random traffic và nhập lại seed đó qua runner để replay. Quy tắc self-check yêu cầu mọi verdict được tính trong run từ checker hoặc scoreboard.

## 8. How correctness is ensured

### 8.1 Oracles

| Oracle | Source of expectation | Reads | Detects | What it cannot detect |
|---|---|---|---|---|
| Queue | REQ-FUNC-003/017, REQ-SRST-014 | Accepted data, reset/flush | Loss, duplicate, reorder, stale data | Sai timing của cờ khi vẫn không mất từ |
| Flag visibility | REQ-FUNC-008..010/018, §10.3, S1 | Time, accepted WR/RD, flags, reset/block | Pessimism, threshold, error pulse | Trạng thái X trong mô phỏng hai trạng thái |
| Bind checks | §15.3, REQ-SRST-001..018 | Pointer, req/ack, FSM, busy | Early release, pointer corruption, order | Tất cả trạng thái chưa được reach trong simulation |
| Cell/memory fixture | REQ-VER-001..003 và §6.2 | Capturing edges và output data | Sai latency, reset polarity, collision data | Hành vi analog của cell thật |

### 8.2 Qualification of the oracles

| Oracle | Planned qualification | Evidence |
|---|---|---|
| Queue | Known-good two-word stream, data corruption, loss, duplicate và stale epoch | Planned logs |
| Flag and reset | Mẫu đúng, full-drop sớm, lỗi underflow, nút reset release sớm | Planned logs |
| Fixtures | Độ trễ đúng, lệch một chu kỳ, sai old word tại collision | Planned logs |

### 8.3 Allowance rule

Overflow/underflow là stimulus được ghi rõ. Chỉ cho phép trong scenario có checkpoint tương ứng. Trong SW reset, request tiếp tục nhưng block phải chặn giao dịch và xung lỗi. S1 xử lý overlap full/empty khi điều kiện từng miền hợp lệ.

### 8.4 Pass rule

Pass khi runner nhận exit 0, testcase ghi đúng case/config/seed, mọi checkpoint bắt buộc có hit, không error và số từ ghi bằng tổng số đọc + discard hợp lệ sau khi drain. Runner chưa được implement ở issue này.

### 8.5 Evidence and reproducibility

Một run giữ command/env, version, timeout, input SHA-256, raw logs, coverage database, assertion table, resource usage và waveform riêng nếu thuộc priority. Giữ runtime input trong snapshot. Không ghi giá trị secret vào log.

### 8.6 Fail-before / pass-after for bug fixes

Dùng đúng cấu hình và seed ở hai baseline, giữ log/waveform và báo lỗi đầu tiên. Biên bản bug thuộc `sim/docs/bug_report.md` khi phát hiện lỗi cụ thể.

### 8.7 Residual risk of the method

Mẫu kích thước và độ dài regression hữu hạn. Verilator mô phỏng hai trạng thái. Chứng cứ model aperture chỉ đánh giá hành vi số. Code coverage không thay thế proof hoặc kiểm mạch vật lý.

### 8.8 Assertions and checkers

| Checker | Bind | Requirement | Hit count | Reset/disable |
|---|---|---|---|---|
| Gray and pointer hold | Write/read domain modules | REQ-FUNC-002, REQ-ERR-001/002 | Count pointer change, rejection antecedents và completion | Reset phần cứng, epoch reset theo property |
| Reset protocol | Write/read domain modules | REQ-SRST-001..018 | Count req/ack edges, block, flush wait trước release, busy edges | Disable khi HW reset, đo cancellation |
| Port safety | FIFO top test observation | REQ-FUNC-008/009/010, INV-002 với S1 | Count physical full/empty, threshold eq, overlap reasons | Guard startup và reset phases khác nhau |

Mọi unexercised checker hoặc assertion được ghi gap, verdict không được tính pass cho obligation đó.

### 8.9 Scoreboard and reference model

| Model | Input sampling | Matching | End-of-test | Error count |
|---|---|---|---|---|
| Queue transaction | WR/RD accepted ở pre-edge, cut theo event reset | Head in order theo epoch, so toàn bộ bit | Queue rỗng, `writes == reads + discards` | 0 |
| Visibility and flags | Pre-edge transfer, post-edge flags, ratios và S | Timestamp theo miền, expected full/empty/threshold | Kết sổ expected các cửa sổ cờ đến hạn | 0 |
| Cell observation | Input/polarity và đếm cạnh đến output | Nominal exact hoặc S/S+1 theo cửa sổ | Mọi pulse có nghĩa được phân loại, đủ nominal và delayed hits | 0 |

## 9. Test inventory

| Testcase | Lượt PASS | Bằng chứng |
|---|---:|---|
| `t_boundaries` | 22 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_cell` | 2 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_clock_stream` | 22 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_flag_overlap` | 16 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_memory` | 18 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_meta_cell` | 3 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_meta_reset` | 24 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_reset_interrupt` | 16 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_reset_startup` | 16 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |
| `t_reset_traffic` | 22 | [Run records](../../coverage/full-7cg7bpgm/results_after_resource_retries.json) |

Có waveform riêng cho 10 testcase. Source và waveform SHA-256 đã đối chiếu, người duyệt testcase còn trống. [Danh sách review](../../coverage/full-7cg7bpgm/testcase_review.csv).

## 10. Results

### 10.1 Summary

| Campaign | PASS | FAIL | Not evidenced |
|---|---:|---:|---:|
| Verilator full regression | 161 | 0 | 0 |

[Run records ](../../coverage/full-7cg7bpgm/results_after_resource_retries.json), [functional event và assertion counters](../../coverage/full-7cg7bpgm/functional_events_final.json).

### 10.2 Failing tests

Kết quả sau retry lấy từ `results_after_resource_retries.json`. Log đợt đầu giữ những lượt bị chặn trước mô phỏng do RAM và dung lượng. Chúng không được tính PASS hay ghi là lỗi DUT trước khi có run mới.

## 11. Coverage and assertion status

| Verilator metric | Điểm hit | Raw denominator | Tỷ lệ |
|---|---:|---:|---:|
| branch | 3815 | 4182 | 91.22% |
| expr | 3554 | 3795 | 93.65% |
| line | 1984 | 2028 | 97.83% |
| toggle | 52422 | 56962 | 92.03% |

[Raw point catalog và per-instance coverage](../../coverage/full-7cg7bpgm/coverage_final.json). Mẫu số không có exclusion. [Assertion hits thực tế](../../coverage/full-7cg7bpgm/functional_events_final.json). Các phép fault injection xác nhận oracle reset; chưa có mutation đầy đủ cho mọi property.

## 12. Known gaps

### 12.1 Inconsistencies between files

1. Mục tiêu coverage cố định mẫu số gặp các điểm ngoài phạm vi stimulus hợp lệ. Hai nhánh FSM default không reach sau reset và clamp aperture cần giá trị ngoài cấu hình đặc tả. Các điểm này còn nguyên trong mẫu số. [Audit RTL](../../coverage/fixed-denominator-audit-v2.json), [danh sách raw points](../../coverage/full-7cg7bpgm/coverage_final.json).
2. SVA-001 được áp dụng theo S1 cho overlap hợp lệ. Checker đánh giá cờ từng miền. [Signoff](signoff.md), [event counts](../../coverage/full-7cg7bpgm/functional_events_final.json).

### 12.2 Gaps of the method

| Gap | State and impact |
|---|---|
| Formal, CDC/RDC, STA và four-state | Không có bằng chứng campaign cho các luồng này. |
| Coverage closure độc lập | Còn điểm raw thiếu. Không có ngoại lệ hoặc phép đổi mẫu số. |
| Cold replay schema 2 và human review | Chưa seal theo toàn bộ schema 2. Có replay so hash của một binary giữ nguyên. G5 và G6 chưa duyệt. |
| Checkpoint trace | Kết quả pass theo case và event counters đã đo. Hồ sơ chưa đóng toàn bộ 94 obligation ở từng configuration/dimension. |

## 13. Risks and review items

| Priority | Issue | Owner |
|---|---|---|
| 1 | Review scoreboard cut và clock coincidence để tránh race hoặc mất từ hợp lệ. | Người duyệt G1 |
| 2 | Review scope của mỗi metric và mọi gap 4-state. | Người duyệt G1/G5 |
| 3 | Review budget, test timeout, resource log và waveform dài nhất. | Người duyệt budget |

## 14. Approval

| Gate | Person | State | Scope |
|---|---|---|---|
| G0 | Nguyễn Quân | Duyệt | [Plan](verification_plan.md) |
| G1 | Nguyễn Quân | Duyệt issue Design | Kiến trúc, oracle, checker, replay và ngân sách pilot |
| G3 | Nguyễn Quân | Duyệt | Full regression và coverage giữ nguyên mẫu số |
| G5 / G6 | Chưa có người duyệt | Chờ | Raw coverage chưa đạt 100% |

## Appendix A - Reproduction

- [Xác thực vplan và ma trận](verification_plan.md#11-kiểm-nhất-quán-vplan).
- Mục 4.7 và 7.6 giữ giao diện dự kiến của runner. Lệnh và seed thực tế nằm trong commands.json của từng run ở mục 10.

