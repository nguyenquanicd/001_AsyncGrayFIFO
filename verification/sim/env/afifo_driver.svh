// AI-generated. Set inputs on falling boundaries, before the next rising edge.
task automatic write_request(input bit enable, input word_t data = '0);
  @(negedge clk_wr);
  wr_en = enable;
  wr_data = data;
endtask

task automatic read_request(input bit enable);
  @(negedge clk_rd);
  rd_en = enable;
endtask

task automatic reset_both();
  #2ns;
  rst_wr = 0;
  rst_rd = 0;
  sw_rst = 1;
  wr_en = 0;
  rd_en = 0;
  repeat (3) @(negedge clk_wr);
  @(posedge clk_wr); #1ps; rst_wr = 1;
  repeat (3) @(negedge clk_rd);
  @(posedge clk_rd); #1ps; rst_rd = 1;
  settle();
  require(empty && !full && !overflow && !underflow && !busy && !rd_blk,
          "CHK_RESET startup flags and busy");
endtask

task automatic settle();
  repeat (10) @(negedge clk_wr);
  repeat (10) @(negedge clk_rd);
endtask

function automatic int unsigned next_random();
  random_state ^= random_state << 13;
  random_state ^= random_state >> 17;
  random_state ^= random_state << 5;
  return random_state;
endfunction

function automatic word_t data_pattern();
  word_t data;
  int unsigned random_word;
  for (int bit_index = 0; bit_index < WIDTH; bit_index++) begin
    if (bit_index % 32 == 0) random_word = next_random();
    data[bit_index] = random_word[bit_index % 32];
  end
  return data;
endfunction
