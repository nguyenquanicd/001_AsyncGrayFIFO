// AI-generated standalone qualification of the software reset checker.
// REQ-SRST-003, REQ-SRST-005 and REQ-SRST-010. No DUT is instantiated.
module tb_reset_oracle;
  timeunit 1ns;
  timeprecision 1ps;

  bit clk, reset_n, req_sync, ack, blocked, accept_transfer;
  bit req, ack_sync, sw_reset_n = 1, wr_blocked;
  logic [3:0] binary_ptr, synchronized_gray;
  string test_name = "reset_oracle_good";
  int seed = 1;

  always #5ns clk = !clk;

  afifo_reset_checks #(.PTR_W(4)) checker_under_test (
    .clk(clk), .reset_n(reset_n), .source_level(1'b0), .synchronized_level(req_sync),
    .local_level(ack), .binary_ptr(binary_ptr), .synchronized_gray(synchronized_gray),
    .blocked(blocked), .accept_transfer(accept_transfer)
  );
  afifo_reset_checks #(.PTR_W(4), .WRITE_SIDE(1)) writer_under_test (
    .clk(clk), .reset_n(reset_n), .source_level(sw_reset_n), .synchronized_level(ack_sync),
    .local_level(req), .binary_ptr(4'b0), .synchronized_gray(4'b0),
    .blocked(wr_blocked), .accept_transfer(1'b0)
  );

  task automatic delayed_handshake();
    // Deterministic old captures: delay each synchronized transition by
    // one additional destination edge, independent of the original signal.
    @(negedge clk);
    reset_n = 1;
    sw_reset_n = 0;
    blocked = 1;
    wr_blocked = 1;
    req = 1;
    repeat (3) @(negedge clk);
    req_sync = 1;
    @(negedge clk);
    ack = 1;
    sw_reset_n = 1;
    @(negedge clk);
    if (test_name == "reset_oracle_req_drop_early") req = 0;
    repeat (2) @(negedge clk);
    ack_sync = 1;
    @(negedge clk);
    req = 0;
    @(negedge clk);
    if (test_name == "reset_oracle_ack_drop_early") ack = 0;
    repeat (2) @(negedge clk);
    req_sync = 0;
    @(negedge clk);
    ack = 0;
    blocked = 0;
    repeat (3) @(negedge clk);
    ack_sync = 0;
    @(negedge clk);
    wr_blocked = 0;
    @(negedge clk);
  endtask

  initial begin
    if ($value$plusargs("test=%s", test_name)) begin end
    if ($value$plusargs("seed=%d", seed)) begin end
    if (test_name inside {"reset_oracle_delayed_good", "reset_oracle_req_drop_early",
                          "reset_oracle_ack_drop_early"}) begin
      delayed_handshake();
      if (test_name != "reset_oracle_delayed_good")
        $fatal(1, "Expected delayed-handshake assertion never triggered");
      $display("AFIFO_PASS test=%s seed=%0d errors=0", test_name, seed);
      $finish;
    end
    @(negedge clk);
    reset_n = 1;
    binary_ptr = 4'd3;
    synchronized_gray = 4'd4;
    @(negedge clk);
    req_sync = 1;
    blocked = 1;
    accept_transfer = test_name == "reset_oracle_accept_blocked";
    @(negedge clk);
    accept_transfer = 0;
    if (test_name != "reset_oracle_ack_early") binary_ptr = '0;
    ack = 1;
    @(negedge clk);
    req_sync = 0;
    @(negedge clk);
    ack = 0;
    blocked = 0;
    if (test_name != "reset_oracle_release_early") synchronized_gray = '0;
    @(negedge clk);
    if (test_name != "reset_oracle_good")
      $fatal(1, "Expected reset assertion never triggered");
    $display("AFIFO_PASS test=%s seed=%0d errors=0", test_name, seed);
    $finish;
  end
  initial begin
    #1us;
    $fatal(1, "Reset oracle watchdog");
  end
endmodule
