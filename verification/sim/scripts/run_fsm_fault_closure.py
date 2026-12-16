"""Run authorized reset-FSM fault injections against the frozen raw catalog."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from summarize_coverage import RECORD

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {"m_vlsit_afifo_wr.sv": "188", "m_vlsit_afifo_rd.sv": "173"}


def case_hits(run):
    hits = {module: 0 for module in TARGETS}
    with (Path(run) / "coverage.dat").open(encoding="utf-8") as raw:
        if raw.readline().strip() != "# SystemC::Coverage-3":
            raise ValueError(f"Unsupported raw coverage in {run}")
        for line in raw:
            match = RECORD.fullmatch(line.rstrip("\n"))
            if not match:
                raise ValueError(f"Invalid coverage record in {run}")
            metadata, count = match.groups()
            point = dict(field.split("\x02", 1) for field in metadata.split("\x01") if field)
            module = point.get("f", "").replace("\\", "/").rsplit("/", 1)[-1]
            if (module in TARGETS and point.get("t") == "line"
                    and point.get("l") == TARGETS[module] and point.get("o") == "case"):
                hits[module] += int(count)
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--one", action="store_true", help="Run the first eligible configuration only")
    parser.add_argument("--iteration", default="01")
    parser.add_argument("--prior", type=Path,
                        help="Earlier FSM fault run receipts to preserve and skip after recovery")
    args = parser.parse_args()
    campaign = args.campaign.resolve(strict=True)
    frozen = json.loads((campaign / "coverage_final.json").read_text(encoding="utf-8"))
    budget = json.loads((ROOT / "env/resource_budget.json").read_text(encoding="utf-8"))["limits"]
    required = budget["disk_stop_free_bytes"] + budget["expected_max_run_output_bytes"]
    receipt = campaign / f"fsm-fault-results-{args.iteration}.json"
    report = campaign / f"coverage_with_fsm_faults-{args.iteration}.json"
    if receipt.exists() or report.exists():
        raise SystemExit("Select a new iteration to preserve earlier evidence")
    records = json.loads(args.prior.read_text(encoding="utf-8")) if args.prior else []
    successful = {tuple(record["config"].items()) for record in records
                  if record["exit"] == 0 and all(record.get("default_hits", {}).values())
                  and record.get("default_hits")}
    for group in frozen["configurations"]:
        config = group["configuration"]
        if config["top"] != "tb_afifo" or tuple(config.items()) in successful:
            continue
        free = shutil.disk_usage(ROOT).free
        if free < required:
            print(f"Stopped before simulation: free={free}, approved admission requires {required}")
            break
        command = [sys.executable, "-X", "utf8", "scripts/run_verilator.py",
                   "--config", "base", "--fsm-state-fault", "--test", "t_fsm_state_fault",
                   "--seed", "1", "--timeout", "120"]
        for name in ("cell", "macro", "depth", "width"):
            command.extend((f"--{name}", str(config[name])))
        if config["synthesis"]:
            command.append("--synthesis")
        result = subprocess.run(command, cwd=ROOT, encoding="utf-8", errors="replace",
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout, end="", flush=True)
        location = next((line.removeprefix("Evidence: ") for line in result.stdout.splitlines()
                         if line.startswith("Evidence: ")), "")
        hits = case_hits(location) if result.returncode == 0 and location else {}
        observed = bool(hits) and all(hits.values())
        records.append({"config": config, "run": location, "exit": result.returncode,
                        "default_hits": hits})
        if result.returncode == 0 and not observed:
            print(f"Functional PASS without measured hits for both frozen default points: {hits}")
        if args.one or result.returncode or not observed:
            break
    with receipt.open("x", encoding="utf-8") as output:
        json.dump(records, output, indent=2)
        output.write("\n")
    valid = [row["run"] for row in records if row["run"] and row["exit"] == 0
             and row.get("default_hits") and all(row["default_hits"].values())]
    if not valid:
        raise SystemExit("No accepted FSM injection run")
    subprocess.run([sys.executable, "-X", "utf8", "scripts/summarize_coverage.py",
                    *frozen["runs"], *valid, "--output", str(report)], cwd=ROOT, check=True)
    merged = json.loads(report.read_text(encoding="utf-8"))
    before = {kind: count[1] for kind, count in frozen["counts"].items()}
    after = {kind: count[1] for kind, count in merged["counts"].items()}
    if before != after:
        raise SystemExit(f"Raw denominator changed: original={before}, new={after}")
    print(f"Verified unchanged raw denominators {before}. Accepted FSM injection configurations: {len(valid)}")
    untouched = sum(point["t"] == "line" and point["o"] == "case"
                    and TARGETS.get(point["f"].replace("\\", "/").rsplit("/", 1)[-1]) == point["l"]
                    for cfg in merged["configurations"] for point in cfg["uncovered_points"])
    print(f"Frozen reset-FSM default points still uncovered: {untouched}")
    if untouched and not args.one:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
