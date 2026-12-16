"""Exercise aperture guard branches and diverse metastability phases with retained builds."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--base-report", type=Path, required=True)
    parser.add_argument("--fixture-coincident-run", type=Path)
    args = parser.parse_args()
    campaign = args.campaign.resolve(strict=True)
    report = json.loads(args.base_report.read_text(encoding="utf-8"))
    regression = json.loads((campaign / "results_after_resource_retries.json").read_text(encoding="utf-8"))
    builds = {}
    for result in regression["accepted"]:
        run = Path(result["run"])
        options = json.loads((run / "inputs.json").read_text(encoding="utf-8"))["config"]
        if options["synthesis"] or not (run / "generate.log").is_file():
            continue
        key = tuple(options[k] for k in ("config", "depth", "width", "cell", "macro"))
        builds[key] = (run, options)
    results = []
    minimum = 4294967296 + 67108864
    for run, options in builds.values():
        fixture = options["config"] == "fixtures"
        scenarios = [("t_cell" if fixture else "t_reset_traffic", 1, ["--aperture-clamp-test", str(value)])
                     for value in (-1, 101)]
        if not fixture:
            scenarios.extend(
                ("t_meta_reset", seed, ["--meta", "--meta-window", "35",
                                        "--wr-half", str(wr), "--rd-half", str(rd), "--rd-phase", str(phase)])
                for seed, wr, rd, phase in ((251, 8, 9, 0), (509, 9, 8, 1))
            )
        for test, seed, extra in scenarios:
            if shutil.disk_usage(ROOT).free < minimum:
                break
            command = [sys.executable, "-X", "utf8", "scripts/run_verilator.py",
                       "--config", options["config"], "--test", test, "--seed", str(seed),
                       "--reuse-build", str(run), "--frozen-reuse", "--no-wave", *extra]
            for key in ("depth", "width", "cell", "macro"):
                if options[key] is not None:
                    command.extend((f"--{key}", str(options[key])))
            result = subprocess.run(command, cwd=ROOT, encoding="utf-8", errors="replace",
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            print(result.stdout, end="", flush=True)
            recorded = next((line.removeprefix("Evidence: ") for line in result.stdout.splitlines()
                             if line.startswith("Evidence: ")), "")
            results.append({"source_run": str(run), "run": recorded, "exit": result.returncode,
                            "test": test, "seed": seed, "purpose": extra})
    target = campaign / "aperture-directed-results.json"
    with target.open("x", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
        handle.write("\n")
    accepted = [entry["run"] for entry in results if entry["run"] and entry["exit"] == 0]
    if args.fixture_coincident_run:
        accepted.append(str(args.fixture_coincident_run.resolve(strict=True)))
    # Use STDIN for additional long run lists on Windows. Response-file
    # expansion keeps original hashes and canonical point IDs unchanged.
    runlist = campaign / "aperture-directed-merge-runs.txt"
    with runlist.open("x", encoding="utf-8") as handle:
        handle.write("\n".join([*report["runs"], *accepted]) + "\n")
    subprocess.run([sys.executable, "-X", "utf8", "scripts/summarize_coverage.py",
                    "--run-list", str(runlist),
                    "--output", str(campaign / "coverage_aperture_directed.json")], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
