# 001_AsyncGrayFIFO

[1. Overview and features](#1-overview-and-features) · [2. Block diagram](#2-block-diagram) · [3. Verification status](#3-verification-status) · [4. RTL and simulation](#4-rtl-and-simulation) · [5. Tổng quan](#5-tổng-quan)

## 1. Overview and features

AsyncGrayFIFO transfers data in order between write and read clocks that are unrelated. The write and read pointers cross the clock domains as Gray codes through configurable synchronizers. For clocks derived from a common source, use [002_SyncFIFO](https://github.com/nguyenquanicd/002_SyncFIFO).

**[Asynchronous Gray-Code FIFO Design Specification](spec/AsyncGrayFIFO_Design_Specification.md)**

- Configurable data width and power-of-two depth. The defaults are 32 bits and 8 entries.
- Show-ahead reads, full and empty flags, programmable occupancy thresholds, and overflow and underflow pulses.
- A choice of synchronizer cell (bypass, two flip-flop cells, or a 2-, 3- or 4-stage cell) and of RTL array or SRAM macro storage. The simulation branch of the cell models metastability.
- Hardware reset in each clock domain and a coordinated software reset to flush the FIFO. Writes and reads are blocked during the reset sequence, and `o_rd_blk` reports the read block to the user.

## 2. Block diagram

![AsyncGrayFIFO block diagram showing the write module, read module, FIFO array, and the Gray-pointer and software-reset handshake paths](spec/figures/afifo_block_diagram.svg)

[Editable draw.io diagram](spec/figures/afifo_block_diagram.drawio) · [Architecture in the design specification](spec/AsyncGrayFIFO_Design_Specification.md#52-block-diagram)

## 3. Verification status

- **Verilator regression.** 161/161 simulations passed across 4 cell types, 2 storage types, 2 define branches and 6 depth variants. Raw coverage reached 100% line, 99.45% branch, 95.13% expression and 93.78% toggle, with no exclusions. [Regression and coverage](verification/sim/docs/verification_report.md)
- **Reset.** Illegal state codes forced on both software-reset FSMs return to RUN in all 22 block configurations. BUG-001, a testbench sampling defect, is closed. [Bug report](verification/sim/docs/bug_report.md)
- **Timing goal.** 20 generic gate levels per clock; no frequency target is specified. The default configuration measured 13 levels, and the 64-entry configuration measured 25 levels, accepted by DEC-051. Physical timing sign-off requires STA. [Design specification, Section 13](spec/AsyncGrayFIFO_Design_Specification.md#13-performance-power-and-area)

## 4. RTL and simulation

The top module is `m_vlsit_afifo_top`. Use [`rtl/filelist.f`](rtl/filelist.f) for the design sources. The synchronizer cell wrapper, the SRAM macro wrapper and the library cells come from the parent repository’s `000_Common` directory.

With the Verilator executable and a compatible C++ compiler on `PATH`, run a traffic test and the FSM fault test from `verification/sim/`. Each run writes a new folder under `runs/`.

```text
python scripts/run_verilator.py --config base --test t_reset_traffic --seed 1 --synthesis
python scripts/run_verilator.py --config base --fsm-state-fault --test t_fsm_state_fault --seed 1 --synthesis
```

| Path | Contents |
|---|---|
| [`spec/`](spec/README.md) | Design specification, diagrams, and waveforms |
| [`rtl/`](rtl/filelist.f) | Synthesizable RTL and design filelist |
| [`verification/`](verification/docs/verificationREADME.md) | Verification plans and supporting documentation |
| [`verification/sim/`](verification/sim/README.md) | Verilator testbench, reference model, testcases, and verification reports |

## 5. Tổng quan

AsyncGrayFIFO truyền dữ liệu đúng thứ tự giữa hai clock ghi và đọc không liên quan. Con trỏ ghi và đọc đi qua miền clock dưới dạng mã Gray qua bộ đồng bộ cấu hình được. IP hỗ trợ độ rộng và độ sâu lũy thừa của 2 cấu hình được, đọc show-ahead, ngưỡng mức đầy, nhiều loại cell đồng bộ và bộ nhớ dạng mảng RTL hoặc macro SRAM. Software reset xóa FIFO, chặn ghi và đọc trong lúc reset và báo trạng thái chặn đọc qua `o_rd_blk`.

[Đặc tả thiết kế](spec/AsyncGrayFIFO_Design_Specification.md) · [Báo cáo lỗi](verification/sim/docs/bug_report.md) · [Báo cáo regression và coverage](verification/sim/docs/verification_report.md)
