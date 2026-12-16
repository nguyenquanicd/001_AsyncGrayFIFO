// AI-generated assertions derived from SPEC §§9, 10.7 and 15.3.
module afifo_pointer_checks #(
  parameter int PTR_W = 4
) (
  input logic clk, reset_n, soft_block, advance, reject_request,
  input logic [PTR_W-1:0] binary_ptr, gray_ptr
);
  timeunit 1ns;
  timeprecision 1ps;
  int unsigned gray_hits, advance_hits, reject_hits;
  bit past_enabled;
  always @(posedge clk or negedge reset_n) begin
    if (!reset_n) past_enabled <= 0;
    else past_enabled <= !soft_block;
  end
  a_gray_onehot: assert property (@(posedge clk) disable iff (!reset_n)
      (past_enabled && !soft_block) |-> $onehot0(gray_ptr ^ $past(gray_ptr)));
  a_advance: assert property (@(posedge clk) disable iff (!reset_n)
      (advance && !soft_block) |=> (soft_block || binary_ptr == $past(binary_ptr) + PTR_W'(1)));
  a_reject: assert property (@(posedge clk) disable iff (!reset_n)
      (reject_request && !soft_block) |=> (soft_block || $stable(binary_ptr)));
  always @(posedge clk) begin
    if (reset_n && !soft_block) begin
      if (past_enabled) gray_hits++;
      if (advance) advance_hits++;
      if (reject_request) reject_hits++;
    end
  end
  final $display("ASSERT_HITS %m gray=%0d advance=%0d reject=%0d",
                 gray_hits, advance_hits, reject_hits);
endmodule

module afifo_reset_checks #(
  parameter int PTR_W = 4,
  parameter bit WRITE_SIDE = 0
) (
  input logic clk, reset_n, source_level, synchronized_level, local_level,
  input logic [PTR_W-1:0] binary_ptr, synchronized_gray,
  input logic blocked, accept_transfer
);
  timeunit 1ns;
  timeprecision 1ps;
  int unsigned block_hits, level_hits, release_hits;
  bit previous_level, previous_block;
  a_no_accept: assert property (@(posedge clk) disable iff (!reset_n)
      blocked |-> !accept_transfer);
  a_level_after_clear: assert property (@(posedge clk) disable iff (!reset_n)
      $rose(local_level) |-> (WRITE_SIDE || binary_ptr == '0));
  a_release_flush: assert property (@(posedge clk) disable iff (!reset_n)
      $fell(blocked) |-> (!synchronized_level && synchronized_gray == '0 && binary_ptr == '0));
  if (WRITE_SIDE) begin : req_order
    a_req_drop: assert property (@(posedge clk) disable iff (!reset_n)
        $fell(local_level) |-> $past(synchronized_level && source_level && binary_ptr == '0));
  end else begin : ack_order
    a_ack_drop: assert property (@(posedge clk) disable iff (!reset_n)
        $fell(local_level) |-> !$past(synchronized_level));
  end
  always @(posedge clk) begin
    if (reset_n) begin
      if (blocked) block_hits++;
      if (local_level && !previous_level) level_hits++;
      if (!blocked && previous_block) release_hits++;
    end
    previous_level <= reset_n && local_level;
    previous_block <= reset_n && blocked;
  end
  final $display("ASSERT_HITS %m block=%0d level=%0d release=%0d",
                 block_hits, level_hits, release_hits);
endmodule

`ifndef AFIFO_ORACLE_ONLY
bind m_vlsit_afifo_wr afifo_pointer_checks #(.PTR_W($bits(reg_wbin))) wr_pointer_checks (
  .clk(i_clk_wr), .reset_n(i_rst_n_wr), .soft_block(w_wr_blk),
  .advance(o_mem_wr_en), .reject_request(i_wr_en && o_full),
  .binary_ptr(reg_wbin), .gray_ptr(reg_wgray)
);
bind m_vlsit_afifo_rd afifo_pointer_checks #(.PTR_W($bits(reg_rbin))) rd_pointer_checks (
  .clk(i_clk_rd), .reset_n(i_rst_n_rd), .soft_block(w_rd_blk),
  .advance(i_rd_en && !o_empty), .reject_request(i_rd_en && o_empty),
  .binary_ptr(reg_rbin), .gray_ptr(reg_rgray)
);
bind m_vlsit_afifo_wr afifo_reset_checks #(.PTR_W($bits(reg_wbin)), .WRITE_SIDE(1)) wr_reset_checks (
  .clk(i_clk_wr), .reset_n(i_rst_n_wr), .source_level(i_rst_n_sw),
  .synchronized_level(w_ack_s), .local_level(o_req_wr), .binary_ptr(reg_wbin),
  .synchronized_gray(w_rgray_s), .blocked(w_wr_blk), .accept_transfer(o_mem_wr_en)
);
bind m_vlsit_afifo_rd afifo_reset_checks #(.PTR_W($bits(reg_rbin))) rd_reset_checks (
  .clk(i_clk_rd), .reset_n(i_rst_n_rd), .source_level(1'b0),
  .synchronized_level(w_req_s), .local_level(o_ack_rd), .binary_ptr(reg_rbin),
  .synchronized_gray(w_wgray_s), .blocked(w_rd_blk), .accept_transfer(i_rd_en && !o_empty)
);
`endif
