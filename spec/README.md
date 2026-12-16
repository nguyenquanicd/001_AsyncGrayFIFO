# 001_AsyncGrayFIFO Specification Index

## Purpose / Mục đích

This index points to the key specification files and explains the important artifacts and subdirectories. It is not a complete file inventory.

README này dẫn tới các tài liệu đặc tả chính và giải thích chức năng các tệp, thư mục quan trọng. Đây không phải danh sách toàn bộ tệp.

## Key specification documents / Tài liệu đặc tả chính

- [AsyncGrayFIFO_Design_Specification.md](AsyncGrayFIFO_Design_Specification.md) — Detailed design specification, behavioral requirements, depth targets (Section 13) and decisions DEC-001 to DEC-052. / Đặc tả thiết kế chi tiết, yêu cầu hành vi, mục tiêu độ sâu logic (Mục 13) và các quyết định DEC-001 đến DEC-052.

## CSR and register artifacts / Tài liệu CSR và thanh ghi

- The IP has no registers; it is controlled through its ports (Section 11). / IP không có thanh ghi; điều khiển qua các cổng (Mục 11).

## Block diagrams and key figures / Sơ đồ khối và hình chính

Each figure keeps its editable source beside the rendered SVG (DEC-052). / Mỗi hình có nguồn chỉnh sửa được đặt cạnh file SVG (DEC-052).

| Figure / Hình | Rendered / Hình render | Source / Nguồn | Section / Mục |
|---|---|---|---|
| Block diagram / Sơ đồ khối | [afifo_block_diagram.svg](figures/afifo_block_diagram.svg), [.png](figures/afifo_block_diagram.png) | [afifo_block_diagram.drawio](figures/afifo_block_diagram.drawio) (page 2: block tables), [afifo_block_diagram.json](figures/afifo_block_diagram.json) (generator input) | 5.2 |
| Operating modes / Chế độ hoạt động | [afifo_modes.svg](figures/afifo_modes.svg) | [afifo_modes.drawio](figures/afifo_modes.drawio), [afifo_modes.json](figures/afifo_modes.json) | 10.1 |
| Write software-reset FSM / FSM reset phía ghi | [afifo_fsm_srst_wr.svg](figures/afifo_fsm_srst_wr.svg) | [afifo_fsm_srst_wr.drawio](figures/afifo_fsm_srst_wr.drawio), [afifo_fsm_srst_wr.json](figures/afifo_fsm_srst_wr.json) | 10.7.2 |
| Read software-reset FSM / FSM reset phía đọc | [afifo_fsm_srst_rd.svg](figures/afifo_fsm_srst_rd.svg) | [afifo_fsm_srst_rd.drawio](figures/afifo_fsm_srst_rd.drawio), [afifo_fsm_srst_rd.json](figures/afifo_fsm_srst_rd.json) | 10.7.2 |
| Software-reset handshake / Handshake software reset | [afifo_srst_handshake.svg](figures/afifo_srst_handshake.svg) | [afifo_srst_handshake.drawio](figures/afifo_srst_handshake.drawio), [afifo_srst_handshake.json](figures/afifo_srst_handshake.json) | 10.7.2 |

The `.json` beside each diagram is the input of the VLSIT diagram generator that wrote the draw.io file. / File `.json` cạnh mỗi sơ đồ là input của bộ sinh sơ đồ VLSIT đã tạo file draw.io.

## Waveforms / Waveform

`figures/waveforms/` holds 21 timing figures. Each `<name>.svg` is drawn from the WaveJSON `<name>.json` beside it, which is written from the simulation VCD. / `figures/waveforms/` có 21 hình timing. Mỗi file `.svg` được vẽ từ WaveJSON `.json` cùng tên, ghi từ VCD mô phỏng.

| Files / Tệp | Content / Nội dung | Section / Mục |
|---|---|---|
| `fifo_rtl_array_1..5_*` | Write and read with the RTL array: overview, write to empty, read during write, back-to-back, zoom / Ghi và đọc với mảng RTL | 10.6.2, 10.6.5 |
| `fifo_sram_macro_1..5_*` | The same scenarios with the SRAM macro / Cùng kịch bản với macro SRAM | 10.6.3, 10.6.5 |
| `meta_model_S2`, `meta_model_S3` | Metastability model of the synchronizer, 2 and 3 stages / Mô hình metastability của bộ đồng bộ | 10.6.4 |
| `srst_1_*` to `srst_6_*` | Software reset sequence, short pulse, re-assertion, hardware reset during the sequence, `o_sw_rst_busy` / Chuỗi software reset và các trường hợp biên | 10.7.4, 10.7.7 |
| [tables.txt](figures/waveforms/tables.txt), [srst_tables.md](figures/waveforms/srst_tables.md) | Event tables generated with the figures / Bảng sự kiện sinh cùng các hình | 10.6, 10.7 |
| `proto/` | Generator: testbenches, reset prototype, VCD reader and WaveJSON writer, `wavejson_to_svg.py` / Bộ sinh hình: testbench, prototype reset, đọc VCD và ghi WaveJSON | 10.6.6, 10.7.6 |

## Figure location rule / Quy tắc vị trí hình

All specification diagrams, FSM diagrams, waveform sources, and their renderings belong under `spec/figures/`. Keep the editable draw.io source together with its related renderings and source data. This README describes only the key artifacts; it does not claim that a design or verification flow has passed.

Mọi sơ đồ đặc tả, sơ đồ FSM, nguồn waveform và hình đã render phải nằm dưới `spec/figures/`. Đặt file draw.io có thể chỉnh sửa cạnh hình render và dữ liệu nguồn liên quan. README này chỉ mô tả tài liệu chính, không xác nhận design hay verification đã PASS.
