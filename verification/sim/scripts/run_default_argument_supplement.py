"""Run a coverage supplement for legal default metastability arguments."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--size-variants", action="store_true")
    args = parser.parse_args()
    campaign = args.campaign.resolve()
    if not (campaign / "coverage_summary.json").exists():
        raise SystemExit("The original regression must finish before starting an additional simulation job")
    results_after_retries = campaign / "results_after_resource_retries.json"
    initial_path = results_after_retries if results_after_retries.is_file() else campaign / "results.json"
    initial = json.loads(initial_path.read_text(encoding="utf-8"))
    build_groups = {}
    for entry in initial["accepted"]:
        run = Path(entry["run"])
        settings = json.loads((run / "inputs.json").read_text(encoding="utf-8"))
        config = settings["config"]
        sized = config["depth"] != 8 or config["width"] != 32
        if config["synthesis"] or sized != args.size_variants:
            continue
        if not (run / "generate.log").is_file():
            continue
        key = config["config"], config["cell"], config["macro"], config["depth"], config["width"]
        build_groups[key] = (run, config)
    results = []
    for run, config in build_groups.values():
        test = "t_cell" if config["config"] == "fixtures" else "t_reset_traffic"
        command = [
            sys.executable, "-X", "utf8", "scripts/run_verilator.py", "--config", config["config"],
            "--test", test, "--seed", "1", "--omit-meta-args", "--reuse-build", str(run), "--frozen-reuse",
            "--no-wave", "--wr-half", "7", "--rd-half", "8", "--rd-phase", "0",
        ]
        for option in ("cell", "macro", "depth", "width"):
            if config[option] is not None:
                command.extend((f"--{option}", str(config[option])))
        completed = subprocess.run(command, cwd=ROOT, encoding="utf-8", errors="replace",
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(completed.stdout, end="", flush=True)
        evidence = next((line.removeprefix("Evidence: ") for line in completed.stdout.splitlines()
                         if line.startswith("Evidence: ")), "")
        results.append({"source_run": str(run), "run": evidence, "exit": completed.returncode})
    extra_name = "-sized" if args.size_variants else ""
    retained = campaign / f"default-argument-results{extra_name}.json"
    with retained.open("x", encoding="utf-8") as output:
        json.dump(results, output, indent=2)
        output.write("\n")
    merged = results
    if args.size_variants:
        merged = json.loads((campaign / "default-argument-results.json").read_text(encoding="utf-8")) + results
    subprocess.run([
        sys.executable, "-X", "utf8", "scripts/summarize_coverage.py",
        *[item["run"] for item in initial["accepted"]],
        *[item["run"] for item in merged if item["run"] and item["exit"] == 0],
        "--output", str(campaign / f"coverage_with_defaults{extra_name}.json"),
    ], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
