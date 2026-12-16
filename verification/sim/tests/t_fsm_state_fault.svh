// AI-generated fault testcase, user-authorized for the two reset FSM state registers.
// Purpose: reach each illegal-state default and check a clean return to RUN.
// Checks: forced illegal write code, write default next state, recovered write
// state, forced illegal read code, read default next state, recovered read state,
// reset status and one post-recovery FIFO word.
// Oracle: public status checks and a read-only observation of the next-state
// default assignment. Expected recovery is the RUN state (all zero bits).
// Defect: a trapped illegal encoding or a default that fails to select RUN.
// Replay: python scripts/run_verilator.py --fsm-state-fault --test t_fsm_state_fault --seed 1
// Software flow: no CSR interaction. Start from reset, pause traffic during injection,
// then send a fresh word through the FIFO and drain it.
// Waveform: checkpoint.vcd in the bound run. The four fault probe values are top-level.
wire [2:0] wr_fault_state = dut.u_vlsit_afifo_wr.reg_fsm_srst_current_state;
wire [2:0] wr_fault_next = dut.u_vlsit_afifo_wr.w_fsm_srst_nxt_state;
wire [1:0] rd_fault_state = dut.u_vlsit_afifo_rd.reg_fsm_srst_current_state;
wire [1:0] rd_fault_next = dut.u_vlsit_afifo_rd.w_fsm_srst_nxt_state;

task automatic exercise_fsm_state_fault();
  require(wr_fault_state == '0 && rd_fault_state == '0 && empty && !busy,
          "CHK_FSM_FAULT precondition both domains idle");
  @(negedge clk_wr);
  force dut.u_vlsit_afifo_wr.reg_fsm_srst_current_state =
      type(dut.u_vlsit_afifo_wr.reg_fsm_srst_current_state)'(3'b111);
  #1ps;
  require(wr_fault_state == 3'b111, "CHK_FSM_FAULT write injection active");
  require(wr_fault_next == 3'b000, "CHK_FSM_FAULT write default selects RUN");
  @(posedge clk_wr);
  #1ps;
  release dut.u_vlsit_afifo_wr.reg_fsm_srst_current_state;
  @(posedge clk_wr);
  @(negedge clk_wr);
  require(wr_fault_state == 3'b000 && !busy, "CHK_FSM_FAULT write returned to RUN");

  @(negedge clk_rd);
  force dut.u_vlsit_afifo_rd.reg_fsm_srst_current_state =
      type(dut.u_vlsit_afifo_rd.reg_fsm_srst_current_state)'(2'b11);
  #1ps;
  require(rd_fault_state == 2'b11, "CHK_FSM_FAULT read injection active");
  require(rd_fault_next == 2'b00, "CHK_FSM_FAULT read default selects RUN");
  @(posedge clk_rd);
  #1ps;
  release dut.u_vlsit_afifo_rd.reg_fsm_srst_current_state;
  @(posedge clk_rd);
  @(negedge clk_rd);
  require(rd_fault_state == 2'b00 && !rd_blk && empty, "CHK_FSM_FAULT read returned to RUN");

  fill_words(1);
  drain_fifo();
  require(pushes == 1 && pops == 1 && discarded == 0, "CHK_FSM_FAULT no lost data after recovery");

  // Run legal traffic after both force statements have been released. Cover
  // both toggle directions at every storage address, with static thresholds
  // selected before each independently reset traffic epoch.
  for (int phase = 0; phase < 3; phase++) begin
    monitor_enabled = 0;
    @(negedge clk_wr);
    rst_wr = 0;
    rst_rd = 0;
    full_threshold = phase == 1 ? '1 : '0;
    empty_threshold = phase == 1 ? '1 : '0;
    reset_both();
    monitor_enabled = 1;
    check_thresholds();
    for (int address = 0; address < DEPTH; address++)
      write_request(1, phase == 1 ? '1 : '0);
    write_request(0);
    settle();
    require(full, "CHK_FSM_FAULT_SWEEP exact capacity");
    check_thresholds();
    drain_fifo();
    check_thresholds();
  end
endtask
