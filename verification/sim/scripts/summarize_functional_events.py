"""Summarize functional events observed in accepted AsyncGrayFIFO runs."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import re

CLOCK_CLASS = ("write_faster", "read_faster", "near_equal")
APERTURE = re.compile(r"^AFIFO_MSYNC_STAT: (\S+) window_captures=(\d+) old_value_captures=(\d+)")
COUNTERS = ("full", "empty", "overflow", "underflow", "wr_block", "rd_block", "overlap",
            "release", "full_thr_up", "full_thr_down", "empty_thr_up", "empty_thr_down")


def summarize(results):
    totals, clock_classes, tests, configurations = Counter(), Counter(), Counter(), set()
    assertion_hits = defaultdict(Counter)
    captures = defaultdict(Counter)
    for entry in results["accepted"]:
        run = Path(entry["run"])
        config = json.loads((run / "inputs.json").read_text(encoding="utf-8"))["config"]
        log_file = run / "simulation.log"
        expected_hashes = json.loads((run / "hashes.json").read_text(encoding="utf-8"))
        if hashlib.sha256(log_file.read_bytes()).hexdigest() != expected_hashes[log_file.name]:
            raise ValueError(f"Untrusted simulation log: {run}")
        log = log_file.read_text(encoding="utf-8", errors="replace")
        verdict = f"AFIFO_PASS test={entry['test']} seed={entry['seed']} errors=0"
        if verdict not in log:
            raise ValueError(f"No successful verdict for the declared test and seed: {run}")
        cell = config["cell"] if config["cell"] is not None else 2
        macro = config["macro"] if config["macro"] is not None else 0
        key = f"{config['config']}:D{config['depth']}:W{config['width']}:C{cell}:M{macro}:S{int(config['synthesis'])}"
        configurations.add(key)
        tests[entry["test"]] += 1
        if config["config"] != "fixtures":
            wr, rd = config["wr_half"], config["rd_half"]
            if wr < rd:
                clock_classes[CLOCK_CLASS[0]] += 1
            if rd < wr:
                clock_classes[CLOCK_CLASS[1]] += 1
            if max(wr, rd) <= min(wr, rd) * 1.2:
                clock_classes[CLOCK_CLASS[2]] += 1
        for line in log.splitlines():
            if line.startswith("HITS "):
                hits = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line)}
                totals.update({name: hits.get(name, 0) for name in COUNTERS})
                totals.update({name: hits[name] for name in ("nominal_cell", "delayed_cell") if name in hits})
            elif line.startswith("ASSERT_HITS "):
                parts = line.split()
                assertion_hits[f"{key}/{parts[1]}"].update(
                    {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line)})
            elif match := APERTURE.match(line):
                instance, window, old = match.groups()
                captures[f"{key}/{instance}"].update(
                    old_capture=int(old), new_capture=int(window) - int(old))
    return {
        "test_pass_counts": tests, "configurations": sorted(configurations),
        "functional_event_counts": totals, "clock_classes": clock_classes,
        "assertion_activity": assertion_hits, "model_aperture_captures": captures,
        "evidence_limit": "Observed events only. Not an assessment of every frozen vplan obligation.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = summarize(json.loads(args.results.read_text(encoding="utf-8")))
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(evidence, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(evidence["functional_event_counts"], sort_keys=True))


if __name__ == "__main__":
    main()
