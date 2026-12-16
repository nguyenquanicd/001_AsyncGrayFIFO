"""AI-generated raw Verilator coverage tally for passing block-level runs."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

RECORD = re.compile(r"^C '(.*)' ([0-9]+)$")
DUT_FILES = re.compile(r"^(m_vlsit_afifo_|VLSIT_CELL_(?:SYNC_|SRAM_1W1R))")


def tally(runs):
    points = defaultdict(dict)
    baselines = defaultdict(set)
    for run in runs:
        settings = json.loads((run / "inputs.json").read_text(encoding="utf-8"))
        cfg = settings["config"]
        if cfg["oracle_only"]:
            raise ValueError(f"Oracle-only run cannot count as DUT coverage: {run}")
        log = (run / "simulation.log").read_text(encoding="utf-8", errors="replace")
        if f"AFIFO_PASS test={cfg['test']} seed={cfg['seed']} errors=0" not in log:
            raise ValueError(f"Missing accepted DUT verdict: {run}")
        raw = run / "coverage.dat"
        hashes = json.loads((run / "hashes.json").read_text(encoding="utf-8"))
        if hashlib.sha256(raw.read_bytes()).hexdigest() != hashes[raw.name]:
            raise ValueError(f"Coverage hash mismatch: {run}")
        config = {key: cfg[key] for key in ("depth", "width", "cell", "macro", "synthesis")}
        config["top"] = "tb_afifo_fixtures" if cfg["config"] == "fixtures" else "tb_afifo"
        base_cells = {"base": (2, 0), "cell": (3, 0), "macro": (2, 1), "full": (4, 1),
                      "fixtures": ("all", "both")}
        if config["cell"] is None:
            config["cell"] = base_cells[cfg["config"]][0]
        if config["macro"] is None:
            config["macro"] = base_cells[cfg["config"]][1]
        build_receipt = run / "reused_build.json"
        baseline = settings["source_snapshot"]
        if build_receipt.is_file():
            if hashlib.sha256(build_receipt.read_bytes()).hexdigest() != hashes[build_receipt.name]:
                raise ValueError(f"Reused build receipt hash mismatch: {run}")
            baseline = json.loads(build_receipt.read_text(encoding="utf-8"))["baseline"]
        design_sources = {p: h for p, h in settings["inputs"].items()
                          if DUT_FILES.match(Path(p).name)}
        if not design_sources:
            raise ValueError(f"No DUT source hashes in {run}")
        design_id = hashlib.sha256(json.dumps({"tool": settings["tool"], "rtl": design_sources},
                                             sort_keys=True).encode()).hexdigest()
        group = (design_id, tuple(config.items()))
        observed = {}
        with raw.open(encoding="utf-8") as handle:
            if handle.readline().strip() != "# SystemC::Coverage-3":
                raise ValueError(f"Unsupported Verilator coverage format: {raw}")
            for record in handle:
                match = RECORD.fullmatch(record.rstrip("\n"))
                if not match:
                    raise ValueError(f"Malformed coverage record: {raw}")
                metadata, hits = match.groups()
                info = dict(field.split("\x02", 1) for field in metadata.split("\x01") if field)
                basename = info.get("f", "").replace("\\", "/").rsplit("/", 1)[-1]
                if not DUT_FILES.match(basename):
                    continue
                point = (info["t"], info.get("h", ""), metadata)
                observed[point] = observed.get(point, 0) + int(hits)
        if group in points and observed.keys() != points[group].keys():
            raise ValueError(f"Coverage point catalog changed for {dict(config)} in {run}; "
                             "refusing to change the denominator")
        if not observed:
            raise ValueError(f"DUT coverage is empty in {run}")
        for point, hits in observed.items():
            points[group][point] = points[group].get(point, 0) + hits
        baselines[group].add(baseline)
    return points, baselines


def summarize(points, baselines):
    all_counts = Counter()
    all_totals = Counter()
    configs = []
    for (design_id, options), records in points.items():
        counts = Counter()
        totals = Counter()
        instance_counts = Counter()
        instance_totals = Counter()
        missing = []
        for (metric, instance, identity), hits in records.items():
            totals[metric] += 1
            instance_totals[metric, instance] += 1
            if hits > 0:
                counts[metric] += 1
                instance_counts[metric, instance] += 1
            else:
                missing.append(dict(field.split("\x02", 1) for field in identity.split("\x01") if field))
        all_counts.update(counts)
        all_totals.update(totals)
        configs.append({
            "design_identity": design_id, "build_baselines": sorted(baselines[design_id, options]),
            "configuration": dict(options),
            "metrics": {k: [counts[k], totals[k]] for k in sorted(totals)},
            "instances": [
                {"metric": metric, "instance": name,
                 "covered": instance_counts[metric, name], "total": total}
                for (metric, name), total in sorted(instance_totals.items())
            ],
            "uncovered_points": missing,
        })
    if not configs:
        raise ValueError("No in-scope points from passing DUT runs")
    return {"counts": {k: [all_counts[k], all_totals[k]] for k in sorted(all_totals)},
            "configurations": configs, "hit_threshold": 1, "exclusions": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="*")
    parser.add_argument("--run-list", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runs = list(args.runs)
    if args.run_list:
        runs.extend(Path(line) for line in args.run_list.read_text(encoding="utf-8").splitlines() if line.strip())
    if not runs:
        parser.error("Specify at least one retained run")
    report = summarize(*tally(runs))
    report["runs"] = [str(run) for run in runs]
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print(json.dumps(report["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
