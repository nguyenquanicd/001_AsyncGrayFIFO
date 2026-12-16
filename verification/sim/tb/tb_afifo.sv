// AI-generated block harness. Behavioral expectations are sourced from SPEC v0.1.
module tb_afifo #(
    parameter int DEPTH = 8, WIDTH = 32, CELL_TYPE = 2, MEMORY_MACRO = 0
);
  timeunit 1ns;
  timeprecision 1ps;
  localparam int PTR_W = $clog2(DEPTH) + 1;
  bit clk_wr, clk_rd, rst_wr = 1, rst_rd = 1, sw_rst = 1;
  bit wr_en, rd_en, clocks_ready;
  logic [WIDTH-1:0] wr_data, rd_data;
  logic full, empty, full_thr, empty_thr, overflow, underflow, busy, rd_blk;
  wire wr_req_probe;
  logic [PTR_W-1:0] full_threshold, empty_threshold;
  int wr_half = 5, rd_half = 7, rd_phase = 1;
  int unsigned seed = 1, random_state;
  string test_name = "t_reset_traffic", wave_path;

  `include "afifo_reference.svh"
  `include "afifo_driver.svh"
  `include "afifo_monitor.svh"
  `include "afifo_scenarios.svh"

`ifndef AFIFO_ORACLE_ONLY
  m_vlsit_afifo_top #(
    .PARA_AFIFO_DEPTH(DEPTH), .PARA_AFIFO_DATA_W(WIDTH),
    .PARA_AFIFO_CELL_TYPE(CELL_TYPE), .PARA_AFIFO_MEM_USE_MACRO(MEMORY_MACRO)
  ) dut (
    .i_clk_wr(clk_wr), .i_clk_rd(clk_rd), .i_rst_n_wr(rst_wr), .i_rst_n_rd(rst_rd),
    .i_rst_n_sw(sw_rst), .i_wr_en(wr_en), .i_wr_data(wr_data), .i_rd_en(rd_en),
    .i_full_thr(full_threshold), .i_empty_thr(empty_threshold), .o_rd_data(rd_data),
    .o_full(full), .o_empty(empty), .o_full_thr(full_thr), .o_empty_thr(empty_thr),
    .o_overflow(overflow), .o_underflow(underflow), .o_sw_rst_busy(busy), .o_rd_blk(rd_blk)
  );
  // Passive probe for the documented REQ-to-REL handshake transition.
  assign wr_req_probe = dut.u_vlsit_afifo_wr.o_req_wr;
`else
  assign wr_req_probe = 1'b0;
`endif

  initial begin
    if ($value$plusargs("test=%s", test_name)) begin end
    if ($value$plusargs("seed=%d", seed)) begin end
    if ($value$plusargs("wr_half=%d", wr_half)) begin end
    if ($value$plusargs("rd_half=%d", rd_half)) begin end
    if ($value$plusargs("rd_phase=%d", rd_phase)) begin end
    if ($value$plusargs("wave=%s", wave_path)) begin
      $dumpfile(wave_path);
      $dumpvars(1, tb_afifo);
    end
    random_state = seed == 0 ? 1 : seed;
    $display("START %s seed=%0d d=%0d w=%0d cell=%0d macro=%0d", test_name, seed,
             DEPTH, WIDTH, CELL_TYPE, MEMORY_MACRO);
    qualify_oracle();
`ifndef AFIFO_ORACLE_ONLY
    full_threshold = PTR_W'(DEPTH / 2);
    empty_threshold = PTR_W'(DEPTH / 2);
    clocks_ready = 1;
    reset_both();
    monitor_enabled = 1;
    run_scenario();
    verify_balance();
    require(comparisons != 0, "CHK_ACTIVE data scoreboard must compare");
`endif
    $display("HITS wr=%0d rd=%0d discard=%0d compared=%0d full=%0d empty=%0d overflow=%0d underflow=%0d wr_block=%0d rd_block=%0d overlap=%0d release=%0d full_thr_up=%0d full_thr_down=%0d empty_thr_up=%0d empty_thr_down=%0d",
             pushes, pops, discarded, comparisons, full_hits, empty_hits, overflow_hits,
             underflow_hits, wr_blocks, rd_blocks, overlaps, releases,
             full_thr_up, full_thr_down, empty_thr_up, empty_thr_down);
    $display("AFIFO_PASS test=%s seed=%0d errors=%0d", test_name, seed, errors);
    $finish;
  end

  initial begin
    #1ms;
    $fatal(1, "scenario watchdog");
  end
endmodule
