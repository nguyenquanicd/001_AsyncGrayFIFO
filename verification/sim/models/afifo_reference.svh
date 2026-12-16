// AI-generated from REQ-FUNC-003/008/009/017 and REQ-SRST-014.
typedef logic [WIDTH-1:0] word_t;
word_t expected[$];
int pushes, pops, discarded, comparisons;
bit flushing;
int errors;
task automatic require(input bit ok, input string id);
  if (!ok) begin
    errors++;
    $error("%s test=%s seed=%0d time=%0t occupancy=%0d", id, test_name,
           seed, $time, expected.size());
  end
endtask
function automatic bit head_matches(input word_t data);
  return expected.size() != 0 && expected[0] === data;
endfunction
task automatic accept_read(input word_t data);
  word_t unused_word;
  require(head_matches(data), "SVA-004 accepted word must match queue head");
  unused_word = expected.pop_front();
  pops++;
  comparisons++;
endtask
task automatic accept_write(input word_t data);
  require(expected.size() < DEPTH, "SVA-005 no write beyond capacity");
  expected.push_back(data);
  pushes++;
endtask
task automatic cut_epoch();
  discarded += expected.size();
  expected.delete();
endtask
task automatic verify_balance();
  require(expected.size() == 0, "CHK_DRAIN no unmatched words");
  require(pushes == pops + discarded, "CHK_BALANCE account for accepted writes");
endtask
task automatic qualify_oracle();
  accept_write(word_t'(1));
  accept_write(word_t'(0));
  require(head_matches(word_t'(1)), "QUAL expected head");
  require(!head_matches(word_t'(0)), "QUAL reject reordered/corrupt word");
  accept_read(word_t'(1));
  require(head_matches(word_t'(0)), "QUAL next word");
  cut_epoch();
  require(!head_matches(word_t'(0)), "QUAL reject stale word");
  verify_balance();
  $display("ORACLE_QUALIFIED comparisons=%0d discard=%0d", comparisons, discarded);
  pushes = 0;
  pops = 0;
  comparisons = 0;
  discarded = 0;
endtask
