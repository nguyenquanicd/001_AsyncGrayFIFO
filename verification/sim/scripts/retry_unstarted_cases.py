"""Retry campaign cases that did not run because pilot resource admission failed."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUILD_OPTIONS = argparse.ArgumentParser(add_help=False)
for option in ("config", "cell", "macro", "depth", "width"):
    BUILD_OPTIONS.add_argument(f"--{option}")
BUILD_OPTIONS.add_argument("--synthesis", action="store_true")


def key(entry):
    arguments, _ = BUILD_OPTIONS.parse_known_args(entry["options"])
    return tuple(vars(arguments).items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    args = parser.parse_args()
    out = args.campaign.resolve()
    if not (out / "coverage_summary.json").is_file():
        raise SystemExit("Wait for the campaign to finish before retrying a simulation job")
    budget = json.loads((ROOT / "env/resource_budget.json").read_text(encoding="utf-8"))["limits"]
    required_disk = budget["disk_stop_free_bytes"] + budget["verified_replay_output_estimate_bytes"]
    disk_free = shutil.disk_usage(ROOT).free
    if disk_free < required_disk:
        raise SystemExit(f"Disk admission blocked: free={disk_free} required={required_disk} bytes")
    retry_results = out / "results_after_resource_retries.json"
    source = retry_results if retry_results.is_file() else out / "results.json"
    original = json.loads(source.read_text(encoding="utf-8"))
    accepted = original["accepted"][:]
    failures = original["failed"][:]
    candidates = {}
    for entry in accepted:
        candidates.setdefault(key(entry), entry["run"])
    attempt = Path(tempfile.mkdtemp(prefix="resource-retry-", dir=out))
    with (attempt / "resource-retries.log").open("x", encoding="utf-8") as log:
        for entry in original["failed"]:
            if entry["run"]:
                stopped = Path(entry["run"])
                # An input-snapshot mismatch stops before launching any subprocess.
                if (stopped / "commands.json").exists() or not (stopped / "inputs.json").is_file():
                    continue
            build = candidates.get(key(entry))
            expected = budget["verified_replay_output_estimate_bytes"] if build else budget["expected_max_run_output_bytes"]
            if shutil.disk_usage(ROOT).free < budget["disk_stop_free_bytes"] + expected:
                log.write(f"Disk admission limit reached again for {entry['test']} {entry['options']}.\n")
                log.flush()
                continue
            command = [sys.executable, "-X", "utf8", "scripts/run_verilator.py", *entry["options"],
                       "--test", entry["test"], "--seed", str(entry["seed"]), "--timeout", "180"]
            if build:
                command.extend(("--reuse-build", build, "--frozen-reuse"))
            result = subprocess.run(command, cwd=ROOT, encoding="utf-8", errors="replace",
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            print(result.stdout, end="", flush=True)
            log.write(result.stdout)
            log.flush()
            dirname = next((line.removeprefix("Evidence: ") for line in result.stdout.splitlines()
                            if line.startswith("Evidence: ")), "")
            if result.returncode == 0 and dirname:
                accepted.append(dict(entry, run=dirname, exit_code=0))
                failures.remove(entry)
                candidates.setdefault(key(entry), dirname)
    retained_result = attempt / "results.json"
    retained_result.write_text(json.dumps({"accepted": accepted, "failed": failures}, indent=2)
                               + "\n", encoding="utf-8")
    pointer = attempt / "latest.tmp"
    shutil.copy2(retained_result, pointer)
    pointer.replace(retry_results)
    print(f"PASS={len(accepted)} pending_or_failed={len(failures)}")


if __name__ == "__main__":
    main()
