# AsyncGrayFIFO Verilator workspace

## Tiếng Việt

Workspace cấp block cho AsyncGrayFIFO. Nguồn thiết kế chính ở `../../rtl/`. Đặc tả hiện dùng là [VLSIT-AFIFO-SPEC v0.1](../../spec/AsyncGrayFIFO_Design_Specification.md). Plan, quyết định về SVA-001, nhóm coverage và cấu hình được ghi trong [kế hoạch](docs/00_plan/verification_plan.md) và [signoff](docs/00_plan/signoff.md). Cấu trúc testbench dự kiến và cách thêm testcase nằm trong [đặc tả môi trường](docs/00_plan/dv_spec.md).

Baseline công cụ đã thử trên Windows gồm Python 3.12, Verilator và verilator_coverage 5.053 devel cùng GCC UCRT 16.2.0. Đặt executable tương ứng trong PATH hoặc khai báo khi runner hỗ trợ. Luồng native dùng manifest Verilator `--make json` để lấy source C++ cần link. Một ví dụ đi kèm bộ cài đã build, chạy và ghi raw coverage bằng luồng này.

### Lệnh chạy CFG-BASE

```sh
python scripts/run_verilator.py --config base --test t_reset_traffic --seed 1
python scripts/run_verilator.py --reset-oracle --test reset_oracle_delayed_good --no-wave
```

Để chạy fault fixture mà không build lại, truyền `--reuse-build` trỏ đến thư mục run hợp lệ của cùng fixture. Runner kiểm SHA-256 executable và input build. Ví dụ, `--reset-oracle --test reset_oracle_req_drop_early --no-wave --reuse-build RUN_DIR` chỉ trả thành công nếu đúng assertion `a_req_drop` báo lỗi và simulator trả exit khác 0. Các run fixture không được tính là coverage DUT.

Mỗi lượt chạy dùng thư mục mới trong `runs/`, giữ testcase, config, seed, lệnh, timeout, log checker, raw coverage và waveform. [Báo cáo full regression](docs/verification_report.md) ghi kết quả 161/161 pass và coverage thô với mẫu số cố định. Cold replay theo schema 2 còn chờ.

## English

This is the standalone block verification workspace for AsyncGrayFIFO. The design lives at `../../rtl/` and follows [VLSIT-AFIFO-SPEC v0.1](../../spec/AsyncGrayFIFO_Design_Specification.md). The [verification plan](docs/00_plan/verification_plan.md) records the approved scope. The [design verification specification](docs/00_plan/dv_spec.md) describes the proposed testbench and replay command. [Signoff](docs/00_plan/signoff.md) records decisions and open gates.

The Windows tool probe used Python 3.12, Verilator and verilator_coverage 5.053 devel, and GCC UCRT 16.2.0. It built and ran a bundled Verilator example through the `--make json` native build path, wrote coverage and merged the result. That tool probe did not exercise the FIFO.

Launch the commands shown above from this directory. Each run keeps its command, inputs, seed, checks, logs, and available raw coverage and waveform. The [resource budget](env/resource_budget.json) records the limits. See the [full regression report](docs/verification_report.md) for measured coverage and remaining gaps.

