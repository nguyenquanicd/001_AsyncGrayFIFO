// AI-generated (SPEC v0.1 §§6, 10.3, 10.7, 12 and 15.2).
// Purpose: Run reset/traffic, boundary, clock, array/macro and startup checks.
// Checks: CHK_RESET, CHK_OVERFLOW, CHK_UNDERFLOW, SVA-004/005, SVA-013, CHK_BALANCE.
// Oracle: Qualified queue, per-edge accept and flag checks.
// Defect: Overwrite, stale data, early release or missed request.
// Replay: python scripts/run_verilator.py --config base --test t_reset_traffic --seed 1
// Software flow: No CSR. Apply the active-low flush input in the write domain,
// and observe busy, read block and both interfaces before resuming traffic.
// Waveform: runs/<run-id>/checkpoint.vcd identifies each scenario and seed.
task automatic fill_words(input int count);
  for (int n = 0; n < count; n++) write_request(1, data_pattern());
  write_request(0);
endtask

task automatic drain_fifo();
  read_request(1);
  for (int cycles = 0; expected.size() != 0 && cycles < DEPTH + 20; cycles++)
    @(negedge clk_rd);
  rd_en = 0;
  settle();
  require(empty && expected.size() == 0, "CHK_DRAIN FIFO empty after consumer");
endtask

task automatic check_thresholds();
  require(full_thr == (expected.size() >= int'(full_threshold)), "CHK_FULL_THRESHOLD settled comparator");
  require(empty_thr == (expected.size() <= int'(empty_threshold)), "CHK_EMPTY_THRESHOLD settled comparator");
endtask

task automatic exercise_boundaries();
  int old_overflows, old_underflows;
  check_thresholds();
  fill_words(DEPTH);
  settle();
  require(full && !empty && expected.size() == DEPTH, "CHK_DEPTH full at capacity");
  check_thresholds();
  old_overflows = overflow_hits;
  fill_words(3);
  require(overflow_hits - old_overflows == 3, "CHK_OVERFLOW three rejected requests");
  drain_fifo();
  check_thresholds();
  old_underflows = underflow_hits;
  read_request(1);
  repeat (3) @(negedge clk_rd);
  rd_en = 0;
  settle();
  require(underflow_hits - old_underflows == 3, "CHK_UNDERFLOW three rejected requests");
  require(!overflow && !underflow, "CHK_ERROR_CLEAR errors clear after idle");
endtask

task automatic wait_flush_busy();
  for (int cycles = 0; !busy && cycles < 30; cycles++) @(negedge clk_wr);
  require(busy, "CHK_BUSY request latched");
endtask

task automatic wait_flush_release();
  for (int cycles = 0; (busy || rd_blk) && cycles < 100; cycles++) @(negedge clk_wr);
  require(!busy && !rd_blk, "SVA-014 flush completes");
endtask

task automatic exercise_flush(input int fill_count, input int hold_cycles,
                              input bit interrupt_with_hardware = 0);
  int before_releases, before_overlaps;
  fill_words(fill_count);
  settle();
  before_releases = releases;
  before_overlaps = overlaps;
  @(negedge clk_wr);
  sw_rst = 0;
  wr_en = 1;
  wr_data = '1;
  wait_flush_busy();
  wr_en = 0;
  if (hold_cycles > 1) begin
    // Bring up the read request after RD is blocked so the initial queue is discarded.
    for (int cycles = 0; !rd_blk && cycles < 40; cycles++) @(negedge clk_rd);
    require(rd_blk && empty, "CHK_READ_BLOCK published during flush");
    read_request(1);
    repeat (2) @(negedge clk_rd);
    rd_en = 0;
    repeat (hold_cycles) @(negedge clk_wr);
    require(overlaps > before_overlaps, "CHK_OVERLAP both blocked flags can assert");
  end
  if (interrupt_with_hardware) begin
    reset_both();
    require(!busy && !rd_blk && empty, "CHK_PRIORITY hardware reset interrupts handshake");
  end else begin
    sw_rst = 1;
    wait_flush_release();
    require(releases > before_releases, "CHK_RELEASE observed busy falling");
  end
  settle();
  require(expected.size() == 0 && empty && !full, "CHK_EPOCH no stale FIFO entries");
  check_thresholds();
  fill_words(DEPTH > 2 ? 2 : 1);
  settle();
  drain_fifo();
endtask

task automatic exercise_stream();
  bit enable;
  fork
    begin
      for (int n = 0; n < 256; n++) begin
        enable = (next_random() & 7) != 0;
        write_request(enable, data_pattern());
      end
      write_request(0);
    end
    begin
      repeat (280) begin
        @(negedge clk_rd);
        // A deterministic burst pattern keeps interleaving reproducible.
        rd_en = ($time % 9) != 0;
      end
      read_request(0);
    end
  join
  drain_fifo();
endtask

task automatic exercise_rel_reassert();
  int prior_releases;
  fill_words(DEPTH / 2);
  settle();
  prior_releases = releases;
  @(negedge clk_wr);
  sw_rst = 0;
  wait_flush_busy();
  require(wr_req_probe, "CHK_REL first request launched");
  sw_rst = 1;
  for (int cycles = 0; wr_req_probe && cycles < 50; cycles++) @(negedge clk_wr);
  require(busy && !wr_req_probe, "CHK_REL request fell before first release");
  sw_rst = 0;
  wr_en = 1;
  wr_data = '1;
  for (int cycles = 0; busy && cycles < 50; cycles++) @(negedge clk_wr);
  require(!busy && full && releases == prior_releases + 1, "CHK_REL busy gap but write stays blocked");
  @(negedge clk_wr);
  require(busy && wr_req_probe && full, "CHK_REL second flush captures held request");
  require(!overflow, "CHK_REL no false overflow at second request");
  wr_en = 0;
  sw_rst = 1;
  wait_flush_release();
  require(releases == prior_releases + 2, "CHK_REL two flushes completed");
  settle();
  fill_words(1);
  drain_fifo();
endtask

`ifdef AFIFO_FSM_STATE_FAULT
  `include "t_fsm_state_fault.svh"
`endif

task automatic run_scenario();
`ifdef AFIFO_FSM_STATE_FAULT
  if (test_name != "t_fsm_state_fault") $fatal(1, "Fault build requires t_fsm_state_fault");
  exercise_fsm_state_fault();
`elsif AFIFO_THRESHOLD_CLOSURE
  if (test_name != "t_boundaries") $fatal(1, "Threshold-only build requires t_boundaries");
  exercise_threshold_reprogram();
`else
  case (test_name)
    "t_reset_traffic": begin
      exercise_flush(0, 1);
      exercise_flush(DEPTH / 2, 4);
      exercise_flush(DEPTH, 1);
      exercise_boundaries();
      exercise_stream();
    end
    "t_boundaries": begin
      repeat (3) exercise_boundaries();
      foreach_thresholds();
    end
    "t_reset_interrupt": begin
      exercise_flush(DEPTH, 3, 1);
      exercise_rel_reassert();
    end
    "t_meta_reset": begin
      repeat (8) exercise_flush(DEPTH, 2);
      exercise_stream();
    end
    "t_clock_stream": begin
      exercise_stream();
      exercise_boundaries();
    end
    "t_memory": begin
      exercise_boundaries();
      exercise_stream();
    end
    "t_reset_startup": begin
      fill_words(2);
      settle();
      drain_fifo();
      exercise_boundaries();
    end
    "t_flag_overlap": begin
      exercise_flush(DEPTH, 3);
      exercise_boundaries();
    end
    default: $fatal(1, "Unimplemented or unknown scenario %s", test_name);
  endcase
`endif
endtask

task automatic exercise_threshold_reprogram();
  // Threshold inputs are reprogrammed only across offline reset epochs.
  // 0 -> all bits 1 -> 0 gives both transition directions on each bit.
  for (int setting = 0; setting < 3; setting++) begin
    monitor_enabled = 0;
    @(negedge clk_wr);
    rst_wr = 0;
    rst_rd = 0;
    full_threshold = setting == 1 ? '1 : '0;
    empty_threshold = setting == 1 ? '1 : '0;
    reset_both();
    monitor_enabled = 1;
    check_thresholds();
    fill_words(DEPTH);
    settle();
    require(full, "CHK_THRESH full at capacity");
    check_thresholds();
    drain_fifo();
    check_thresholds();
  end
endtask

task automatic foreach_thresholds();
  // Reconfigure while reset/offline only. Test both extremal programmable codes.
  for (int setting = 0; setting < 2; setting++) begin
    monitor_enabled = 0;
    @(negedge clk_wr);
    full_threshold = setting != 0 ? '1 : '0;
    empty_threshold = setting != 0 ? '0 : '1;
    reset_both();
    monitor_enabled = 1;
    exercise_boundaries();
  end
endtask
