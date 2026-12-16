"""Coalesce hash-identical generated executables without removing retained paths."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    runs = (ROOT / "runs").resolve(strict=True)
    report = args.report.resolve()
    if not report.is_relative_to(ROOT) or report.exists():
        raise SystemExit("The audit destination must be a new path in the simulation workspace")
    groups = defaultdict(list)
    for record in sorted(runs.glob("*/hashes.json")):
        expected = json.loads(record.read_text(encoding="utf-8")).get("simulate.exe")
        binary = record.parent / "simulate.exe"
        if expected and binary.is_file() and binary.resolve().is_relative_to(runs):
            groups[expected].append(binary)
    before = shutil.disk_usage(runs).free
    changes = []
    for expected, items in groups.items():
        if len(items) < 2:
            continue
        source = items[0]
        if digest(source) != expected:
            raise ValueError(f"Reference executable hash changed: {source}")
        for target in items[1:]:
            if os.path.samefile(source, target):
                continue
            if digest(target) != expected:
                raise ValueError(f"Executable copy hash changed: {target}")
            temporary = target.with_name("simulate-identical-next.exe")
            os.link(source, temporary)
            try:
                os.replace(temporary, target)
            except OSError:
                temporary.unlink(missing_ok=True)
                raise
            if not os.path.samefile(source, target) or digest(target) != expected:
                raise ValueError(f"Retained executable verification failed: {target}")
            changes.append({"path": target.relative_to(ROOT).as_posix(),
                            "identical_to": source.relative_to(ROOT).as_posix(),
                            "sha256": expected, "logical_bytes": target.stat().st_size})
    after = shutil.disk_usage(runs).free
    with report.open("x", encoding="utf-8") as output:
        json.dump({"free_before": before, "free_after": after, "files": changes}, output, indent=2)
        output.write("\n")
    print(f"Verified {len(changes)} hash-identical executable paths, free before={before}, after={after}")


if __name__ == "__main__":
    main()
