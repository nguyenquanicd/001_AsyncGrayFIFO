// AI-generated standalone FIFO storage and synchronizer fixture.
// SPEC §§6.2, 10.6.4 and 14.4. All stimulus drives public ports.
module tb_afifo_fixtures #(parameter int DEPTH = 8, WIDTH = 32);
  timeunit 1ns;
  timeprecision 1ps;
  localparam int AW = $clog2(DEPTH);
  bit clk;
  bit reset_n = 1, cell_data;
  bit coincident_request;
  logic [1:0] cell_data_out[0:4];
  bit mem_write;
  bit [AW-1:0] wr_addr, rd_addr;
  logic [WIDTH-1:0] mem_in;
  logic [WIDTH-1:0] mem_out[0:1];
  string test_name;
  int seed;
  int nominal_hits, delayed_hits;

  always begin
    #10ns;
    if (!clk && coincident_request) begin
      // Record the data event before the capture, at the same simulation time.
      cell_data = !cell_data;
      #0;
      coincident_request = 0;
    end
    clk = !clk;
  end

  for (genvar cell_type = 0; cell_type <= 4; cell_type++) begin : cell_types
    for (genvar reset_value = 0; reset_value <= 1; reset_value++) begin : flavours
      m_vlsit_afifo_cell_sync #(
        .PARA_AFIFO_CELL_TYPE(cell_type), .PARA_AFIFO_CELL_RST_VAL(reset_value)
      ) cell_model (.i_clk_dst(clk), .i_rst_n_dst(reset_n), .i_d(cell_data),
                    .o_q(cell_data_out[cell_type][reset_value]));
    end
  end
  for (genvar macro_mode = 0; macro_mode <= 1; macro_mode++) begin : memory_modes
    m_vlsit_afifo_mem #(
      .PARA_AFIFO_DEPTH(DEPTH), .PARA_AFIFO_DATA_W(WIDTH), .PARA_AFIFO_MEM_USE_MACRO(macro_mode)
    ) memory_model (.i_clk_wr(clk), .i_wr_en(mem_write), .i_wr_addr(wr_addr), .i_wr_data(mem_in),
                    .i_clk_rd(clk), .i_rd_addr(rd_addr), .o_rd_data(mem_out[macro_mode]));
  end

  task automatic sample();
    @(posedge clk);
    #1ps;
  endtask

  task automatic verify(input bit ok, input string id);
    if (!ok) $fatal(1, "%s test=%s seed=%0d time=%0t", id, test_name, seed, $time);
  endtask

  task automatic exercise_cells(input bit meta_enabled);
    bit next_value;
    int first_change[1:4][0:1];
    int stages;
    @(negedge clk);
    cell_data = 0;
    reset_n = 0;
    #1ps;
    for (int option_index = 1; option_index <= 4; option_index++)
      verify(cell_data_out[option_index] == 2'b10, "CELL_RN_SN asynchronous reset/set");
    cell_data = 1;
    #1ps;
    verify(cell_data_out[0] == 2'b11, "CELL_BYPASS follows input in reset");
    repeat (2) sample();
    verify(cell_data_out[1] == 2'b10 && cell_data_out[4] == 2'b10, "CELL_RESET_HOLD");
    @(negedge clk);
    reset_n = 1;
    repeat (6) sample();
    for (int option_index = 0; option_index <= 4; option_index++)
      verify(cell_data_out[option_index] == 2'b11, "CELL_RESET_RELEASE");
    for (int transition = 0; transition < 72; transition++) begin
      @(negedge clk);
      next_value = !cell_data;
      if (meta_enabled && transition >= 8) #9ns;
      cell_data = next_value;
      #1ps;
      verify(cell_data_out[0] == {2{next_value}}, "CELL_BYPASS zero latency");
      foreach (first_change[i, j]) first_change[i][j] = 0;
      for (int edge_num = 1; edge_num <= 5; edge_num++) begin
        sample();
        foreach (first_change[i, j])
          if (first_change[i][j] == 0 && cell_data_out[i][j] == next_value)
            first_change[i][j] = edge_num;
      end
      foreach (first_change[i, j]) begin
        stages = i == 1 ? 2 : i;
        if (meta_enabled && transition >= 8)
          verify(first_change[i][j] == stages || first_change[i][j] == stages + 1,
                 "CELL_APERTURE bounded latency");
        else
          verify(first_change[i][j] == stages, "CELL_NOMINAL exact latency");
        if (first_change[i][j] == stages) nominal_hits++;
        if (first_change[i][j] == stages+1) delayed_hits++;
      end
    end
    if (meta_enabled)
      verify(nominal_hits > 0 && delayed_hits > 0, "CELL_APERTURE both decisions observed");
  endtask

  task automatic exercise_coincident_capture();
    bit expected_bit;
    for (int transition = 0; transition < 4; transition++) begin
      @(negedge clk);
      expected_bit = !cell_data;
      coincident_request = 1;
      for (int edge_num = 1; edge_num <= 4; edge_num++) begin
        sample();
        for (int option_index = 1; option_index <= 4; option_index++) begin
          int stages;
          stages = option_index == 1 ? 2 : option_index;
          verify(cell_data_out[option_index] == {2{edge_num >= stages ? expected_bit : !expected_bit}},
                 "CELL_COINCIDENT nominal latency for change at capture time");
        end
      end
    end
  endtask

  task automatic compare_mem(input logic [WIDTH-1:0] expected, input string id);
    verify(mem_out[0] === expected && mem_out[1] === expected, id);
  endtask

  task automatic exercise_memory();
    @(negedge clk);
    wr_addr = 0; rd_addr = 0; mem_write = 1; mem_in = '0;
    sample();
    @(negedge clk);
    wr_addr = 1; mem_in = '1;
    sample();
    compare_mem('0, "MEM_INDEPENDENT_ADDRESS read while writing other address");
    @(negedge clk);
    wr_addr = 0; mem_in = '1;
    sample();
    compare_mem('0, "MEM_COLLISION old word");
    @(negedge clk);
    mem_write = 0; mem_in = '0;
    sample();
    compare_mem('1, "MEM_COLLISION committed new word");
    @(negedge clk);
    rd_addr = 1;
    sample();
    compare_mem('1, "MEM_ADDRESS_OTHER storage retained");
    @(negedge clk);
    rd_addr = 0;
    sample();
    compare_mem('1, "MEM_WRITE_DISABLED storage retained");
  endtask

  initial begin
    string wave;
    if (!$value$plusargs("test=%s", test_name)) $fatal(1, "Missing fixture test");
    if (!$value$plusargs("seed=%d", seed)) $fatal(1, "Missing fixture seed");
    if ($value$plusargs("wave=%s", wave)) begin
      $dumpfile(wave);
      $dumpvars(1, tb_afifo_fixtures);
    end
    case (test_name)
      "t_cell": exercise_cells(0);
      "t_meta_cell": begin
        exercise_cells(1);
        exercise_coincident_capture();
      end
      "t_memory": exercise_memory();
      default: $fatal(1, "Unknown fixture %s", test_name);
    endcase
    $display("HITS nominal_cell=%0d delayed_cell=%0d", nominal_hits, delayed_hits);
    $display("AFIFO_PASS test=%s seed=%0d errors=0", test_name, seed);
    $finish;
  end

  initial begin
    #100us;
    $fatal(1, "fixture watchdog");
  end
endmodule
