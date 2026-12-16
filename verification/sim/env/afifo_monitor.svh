// AI-generated passive port checks. Snapshot before both rising edges.
int full_hits, empty_hits, overflow_hits, underflow_hits;
int wr_blocks, rd_blocks, overlaps, releases;
int full_thr_up, full_thr_down, empty_thr_up, empty_thr_down;
bit last_full_thr, last_empty_thr, last_rd_blk;
bit monitor_enabled;
int wr_pause, rd_pause;

task automatic sample_edges(input bit wr_edge, input bit rd_edge);
  bit aw, ar, blocked_write, check_ports, old_overflow, old_underflow;
  bit old_busy;
  check_ports = monitor_enabled && rst_wr && rst_rd;
  old_busy = busy;
  blocked_write = !sw_rst || busy;
  if (!rst_wr || !rst_rd) begin
    if (expected.size() != 0) cut_epoch();
    flushing = 0;
  end
  if (check_ports) begin
    if (rd_blk && !last_rd_blk) begin
      cut_epoch();
      flushing = 1;
    end
    last_rd_blk = rd_blk;
    if (!blocked_write && !rd_blk) flushing = 0;
    if (wr_edge && blocked_write) begin
      wr_blocks++;
      require(full && full_thr == (full_threshold == 0), "CHK_BLOCK_WR full and threshold");
    end
    if (rd_edge && rd_blk) begin
      rd_blocks++;
      require(empty && empty_thr, "CHK_BLOCK_RD empty and threshold");
    end
    if (full && empty) overlaps++;
    if (!flushing && !rd_blk && rd_edge && !empty)
      require(expected.size() != 0, "SVA-005 empty pessimism");
    if (!flushing && !blocked_write && wr_edge && !full)
      require(expected.size() < DEPTH, "SVA-005 full pessimism");
    aw = wr_edge && wr_en && !full && !blocked_write;
    ar = rd_edge && rd_en && !empty && !rd_blk;
    old_overflow = wr_en && full && !blocked_write;
    old_underflow = rd_en && empty && !rd_blk;
    // A coincident read checks the head before a same-timestamp write.
    if (ar) accept_read(rd_data);
    if (aw) accept_write(wr_data);
  end
  if (wr_edge) clk_wr = 1;
  if (rd_edge) clk_rd = 1;
  #1ps;
  if (check_ports) begin
    if (wr_edge) begin
      require(overflow == old_overflow, "CHK_OVERFLOW rejected write pulse");
      if (overflow) overflow_hits++;
      if (full) full_hits++;
      if (full_thr && !last_full_thr) full_thr_up++;
      if (!full_thr && last_full_thr) full_thr_down++;
      last_full_thr = full_thr;
      if (old_busy && !busy) begin
        releases++;
        require(!rd_blk, "SVA-013 read released before write");
      end
    end
    if (rd_edge) begin
      require(underflow == old_underflow, "CHK_UNDERFLOW rejected read pulse");
      if (underflow) underflow_hits++;
      if (empty) empty_hits++;
      if (empty_thr && !last_empty_thr) empty_thr_up++;
      if (!empty_thr && last_empty_thr) empty_thr_down++;
      last_empty_thr = empty_thr;
    end
  end
endtask

initial begin : clocks
  int tick = 0;
  bit wr_toggle, rd_toggle;
  wait (clocks_ready);
  forever begin
    #999ps;
    tick++;
    wr_toggle = (tick % wr_half == 0) && tick >= wr_pause;
    rd_toggle = (tick > rd_phase) && ((tick - rd_phase) % rd_half == 0) && tick >= rd_pause;
    if (wr_toggle && clk_wr) begin
      clk_wr = 0;
      wr_toggle = 0;
    end
    if (rd_toggle && clk_rd) begin
      clk_rd = 0;
      rd_toggle = 0;
    end
    sample_edges(wr_toggle, rd_toggle);
  end
end
