"""AI-generated serial regression matrix for the approved AsyncGrayFIFO scope."""
import argparse
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CASE_FILE = ROOT / "tests/testlist.yaml"  # JSON syntax is a YAML subset.


def jobs(tier):
    if tier == "smoke":
        yield [], [("t_reset_traffic", 1, ()), ("t_boundaries", 1, ()),
                   ("t_reset_startup", 1, ())]
        return
    for cell, macro, synth in itertools.product(range(1, 5), (0, 1), (False, True)):
        opts = ["--cell", str(cell), "--macro", str(macro)]
        if synth:
            opts.append("--synthesis")
        cases = [
            ("t_reset_traffic", 1, ()),
            ("t_clock_stream", 1, ("--wr-half", "7", "--rd-half", "5")),
            ("t_boundaries", 1, ()),
            ("t_memory", 1, ()),
            ("t_reset_interrupt", 1, ()),
            ("t_reset_startup", 1, ()),
            ("t_flag_overlap", 1, ()),
        ]
        if not synth:
            for seed, wr, rd, phase in [(1, 5, 7, 1), (17, 7, 5, 1), (101, 7, 8, 0)]:
                cases.append(("t_meta_reset", seed, ("--meta", "--meta-window", "35",
                              "--wr-half", str(wr), "--rd-half", str(rd), "--rd-phase", str(phase))))
        yield opts, cases

    if tier == "full":
        for depth, width in ((2, 1), (4, 8), (64, 128)):
            for macro in (0, 1):
                yield ["--depth", str(depth), "--width", str(width), "--macro", str(macro)], [
                    ("t_reset_traffic", 1, ()), ("t_boundaries", 1, ()),
                    ("t_clock_stream", 101, ()),
                ]
        for synth in (False, True):
            opts = ["--config", "fixtures"]
            if synth:
                opts.append("--synthesis")
            cases = [("t_cell", 1, ()), ("t_memory", 1, ())]
            if not synth:
                cases += [("t_meta_cell", seed, ()) for seed in (1, 17, 101)]
            yield opts, cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier", choices=("smoke", "nightly", "full"), default="full")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    tests = json.loads(CASE_FILE.read_text(encoding="utf-8"))
    declared = {case["id"] for case in tests["tests"] if case["implemented"]}
    scope = list(jobs(args.tier))
    if not {test for _, cases in scope for test, _, _ in cases} <= declared:
        raise SystemExit("The regression schedules a testcase outside the implemented testlist")
    if args.dry_run:
        for config, cases in scope:
            print(" ".join(config) or "base", ":", ", ".join(f"{test}/{seed}" for test, seed, _ in cases))
        return
    signoff = (ROOT / "docs/00_plan/signoff.md").read_text(encoding="utf-8")
    if not any(line.startswith("| G3 |") and "| Duyệt G3." in line
               for line in signoff.splitlines()):
        raise SystemExit("The approved block model gate G3 is not yet recorded")
    folder = ROOT / "coverage"
    folder.mkdir(exist_ok=True)
    campaign = Path(tempfile.mkdtemp(prefix=f"{args.tier}-", dir=folder))
    print(f"Campaign: {campaign}", flush=True)
    accepted, failed = [], []
    seen_waves = set()
    timeout = {"smoke": 60, "nightly": 120, "full": 180}[args.tier]
    with (campaign / "regression.log").open("w", encoding="utf-8") as logfile:
        for config, cases in scope:
            build = None
            for test, seed, options in cases:
                run_args = [sys.executable, "-X", "utf8", "scripts/run_verilator.py",
                            *config, *options, "--test", test, "--seed", str(seed),
                            "--timeout", str(timeout)]
                if build:
                    run_args += ["--reuse-build", build]
                capture = test not in seen_waves
                if not capture:
                    run_args.append("--no-wave")
                completed = subprocess.run(run_args, cwd=ROOT, text=True, encoding="utf-8",
                                           errors="replace", stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT, env=os.environ.copy())
                run = next((line.removeprefix("Evidence: ")
                            for line in reversed(completed.stdout.splitlines())
                            if line.startswith("Evidence: ")), "")
                row = {"test": test, "seed": seed, "options": [*config, *options],
                       "run": run, "exit_code": completed.returncode}
                print(json.dumps(row), flush=True)
                logfile.write(json.dumps(row) + "\n" + completed.stdout + "\n")
                logfile.flush()
                if completed.returncode or not run:
                    failed.append(row)
                else:
                    accepted.append(row)
                    if capture:
                        seen_waves.add(test)
                    if build is None:
                        build = run
                (campaign / "results.json").write_text(
                    json.dumps({"accepted": accepted, "failed": failed}, indent=2) + "\n",
                    encoding="utf-8")
    if accepted:
        subprocess.run([sys.executable, "-X", "utf8", "scripts/summarize_coverage.py",
                        *[item["run"] for item in accepted],
                        "--output", str(campaign / "coverage_summary.json")],
                       cwd=ROOT, check=True)
    if failed or not accepted:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
