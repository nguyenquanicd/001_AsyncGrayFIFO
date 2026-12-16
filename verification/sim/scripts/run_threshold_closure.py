"""Run focused legal threshold changes on configurations with uncovered threshold toggles."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = ("i_full_thr[", "i_empty_thr[")


def key_for(config):
    return tuple(config[key] for key in ("depth", "width", "cell", "macro", "synthesis"))


def missing_threshold(catalog):
    return sum(point["t"] == "toggle" and point["o"].startswith(THRESHOLDS)
               for point in catalog["uncovered_points"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--existing", type=Path, action="append", default=[])
    parser.add_argument("--base-report", type=Path,
                        help="Existing merged catalog, including any already accepted fault or threshold runs")
    parser.add_argument("--iteration", default="01", help="New retained report suffix for a resumed run")
    args = parser.parse_args()
    campaign = args.campaign.resolve()
    source_report = args.base_report or campaign / "coverage_with_defaults-sized.json"
    prior = json.loads(source_report.read_text(encoding="utf-8"))
    records_path = campaign / f"threshold-closure-results-{args.iteration}.json"
    coverage_path = campaign / f"coverage-threshold-{args.iteration}.json"
    if records_path.exists() or coverage_path.exists():
        raise SystemExit("Use a new iteration to retain the prior results")
    limits = json.loads((ROOT / "env/resource_budget.json").read_text(encoding="utf-8"))["limits"]
    required_disk = limits["disk_stop_free_bytes"] + limits["focused_threshold_output_estimate_bytes"]
    records = []
    completed_keys = set()
    for run in args.existing:
        conf = json.loads((run / "inputs.json").read_text(encoding="utf-8"))["config"]
        completed_keys.add(key_for(conf))
        records.append({"run": str(run.resolve()), "exit": 0})
    pending = sorted((c for c in prior["configurations"] if missing_threshold(c)),
                     key=missing_threshold, reverse=True)
    for catalog in pending:
        conf = catalog["configuration"]
        if key_for(conf) in completed_keys:
            continue
        if shutil.disk_usage(ROOT).free < required_disk:
            print("Threshold build admission stopped at the approved disk reserve.", flush=True)
            break
        command = [sys.executable, "-X", "utf8", "scripts/run_verilator.py", "--config", "base",
                   "--test", "t_boundaries", "--threshold-only", "--seed", "1", "--no-wave",
                   "--timeout", "120"]
        for option in ("cell", "macro", "depth", "width"):
            command.extend((f"--{option}", str(conf[option])))
        if conf["synthesis"]:
            command.append("--synthesis")
        result = subprocess.run(command, cwd=ROOT, encoding="utf-8", errors="replace",
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout, end="", flush=True)
        evidence = next((line.removeprefix("Evidence: ") for line in result.stdout.splitlines()
                         if line.startswith("Evidence: ")), "")
        records.append({"run": evidence, "exit": result.returncode, "configuration": conf})
    with records_path.open("x", encoding="utf-8") as out:
        json.dump(records, out, indent=2)
        out.write("\n")
    successful = [item["run"] for item in records if item["run"] and item["exit"] == 0]
    subprocess.run([
        sys.executable, "-X", "utf8", "scripts/summarize_coverage.py", *prior["runs"], *successful,
        "--output", str(coverage_path),
    ], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
