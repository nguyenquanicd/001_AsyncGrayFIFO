"""AI-generated runner for retained, native Verilator block verification."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[2]
PROFILES = {"base": (2, 0), "cell": (3, 0), "macro": (2, 1), "full": (4, 1),
            "fixtures": (2, 0)}
RESET_FAULTS = {
    "reset_oracle_accept_blocked": "a_no_accept",
    "reset_oracle_ack_early": "a_level_after_clear",
    "reset_oracle_release_early": "a_release_flush",
    "reset_oracle_req_drop_early": "a_req_drop",
    "reset_oracle_ack_drop_early": "a_ack_drop",
}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def json_file(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def executable(override, candidates):
    for name in [override, *candidates]:
        if name and (result := shutil.which(name)):
            return Path(result).resolve()
    raise SystemExit(f"Executable unavailable: {candidates}")


def ram_available():
    if os.name == "nt":
        fields = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)]
        fields += [(f"value{n}", ctypes.c_ulonglong) for n in range(7)]
        class MemoryStatus(ctypes.Structure):
            _fields_ = fields
        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.value1
    elif hasattr(os, "sysconf"):
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    raise SystemExit("Available RAM could not be measured")


def admit_ram(limits, reuse_build):
    # Pilot commit was about 648 MB during compile, and under 64 MiB
    # when replaying an already compiled binary.
    minimum = (64 if reuse_build else 768) * 1024**2
    deadline = time.monotonic() + 90
    while True:
        available = ram_available()
        effective_limit = min(limits["simulation_ram_budget_bytes"],
                              available - limits["reserved_host_ram_bytes"])
        if effective_limit >= minimum:
            return available, effective_limit
        if time.monotonic() >= deadline:
            raise SystemExit(f"Pilot RAM admission limit: {available} bytes available after 90 seconds")
        time.sleep(3)


def run_logged(command, *, cwd, env, log, timeout, ram_limit):
    if os.name != "nt":
        result = subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                stderr=subprocess.STDOUT, timeout=timeout, check=False)
        return result.returncode, None

    class JobLimits(ctypes.Structure):
        _fields_ = [
            ("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
            ("flags", wintypes.DWORD), ("minimum_working_set", ctypes.c_size_t),
            ("maximum_working_set", ctypes.c_size_t), ("active_processes", wintypes.DWORD),
            ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
            ("scheduling", wintypes.DWORD),
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [("basic", JobLimits), ("io", ctypes.c_ulonglong * 6),
                    ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
                    ("peak_process_memory", ctypes.c_size_t), ("peak_job_memory", ctypes.c_size_t)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
    ]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    ntdll = ctypes.WinDLL("ntdll")
    ntdll.NtResumeProcess.argtypes = [wintypes.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    data = ExtendedLimits()
    data.basic.flags = 0x200 | 0x2000  # job memory cap and kill on close
    data.job_memory = ram_limit
    try:
        if not kernel.SetInformationJobObject(job, 9, ctypes.byref(data), ctypes.sizeof(data)):
            raise ctypes.WinError(ctypes.get_last_error())
        with subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                              creationflags=0x4) as process:  # CREATE_SUSPENDED
            try:
                if not kernel.AssignProcessToJobObject(job, process._handle):
                    raise ctypes.WinError(ctypes.get_last_error())
                if ntdll.NtResumeProcess(process._handle):
                    raise OSError("Could not resume process under the pilot memory cap")
                code = process.wait(timeout=timeout)
            except BaseException:
                if process.poll() is None:
                    process.kill()
                raise
            if kernel.QueryInformationJobObject(job, 9, ctypes.byref(data), ctypes.sizeof(data), None):
                return code, data.peak_job_memory
            return code, None
    finally:
        kernel.CloseHandle(job)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", choices=PROFILES, default="base")
    parser.add_argument("--test", default="t_reset_traffic")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--depth", type=int, default=8)
    parser.add_argument("--width", type=int, default=32)
    parser.add_argument("--cell", type=int, choices=range(1, 5))
    parser.add_argument("--macro", type=int, choices=(0, 1))
    parser.add_argument("--synthesis", action="store_true")
    parser.add_argument("--meta", action="store_true")
    parser.add_argument("--meta-window", type=int, default=10)
    parser.add_argument("--aperture-clamp-test", type=int, choices=(-1, 101),
                        help="Exercise the simulation-model aperture guard with metastability disabled")
    parser.add_argument("--omit-meta-args", action="store_true",
                        help="Exercise documented model defaults without any AFIFO_MSYNC plusargs")
    parser.add_argument("--wr-half", type=int, default=5)
    parser.add_argument("--rd-half", type=int, default=7)
    parser.add_argument("--rd-phase", type=int, default=1)
    parser.add_argument("--oracle-only", action="store_true")
    parser.add_argument("--reset-oracle", action="store_true", help="Qualify reset assertions without the DUT")
    parser.add_argument("--threshold-only", action="store_true",
                        help="Build the focused threshold toggle and occupancy scenario")
    parser.add_argument("--fsm-state-fault", action="store_true",
                        help="Build the isolated invalid reset-FSM-state testcase")
    parser.add_argument("--reuse-build", type=Path, help="Retained run with matching inputs and build options")
    parser.add_argument("--frozen-reuse", action="store_true",
                        help="Replay with the retained executable and its original input snapshot")
    parser.add_argument("--no-wave", action="store_true")
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    if args.frozen_reuse and not args.reuse_build:
        parser.error("Frozen replay requires a retained build")
    if args.config == "fixtures" and (args.oracle_only or args.reset_oracle
                                       or args.test not in ("t_cell", "t_meta_cell", "t_memory")):
        parser.error("Fixture configuration supports t_cell, t_meta_cell or t_memory")
    if args.reset_oracle and args.test not in ("reset_oracle_good", "reset_oracle_delayed_good", *RESET_FAULTS):
        parser.error("Select a reset oracle qualification case")
    if args.reset_oracle:
        args.oracle_only = True
    if args.threshold_only and (args.oracle_only or args.config == "fixtures" or args.test != "t_boundaries"):
        parser.error("The focused threshold build is a block-level t_boundaries run")
    if args.fsm_state_fault and (args.oracle_only or args.config == "fixtures"
                                 or args.threshold_only or args.test != "t_fsm_state_fault"):
        parser.error("The FSM fault build requires the standalone t_fsm_state_fault block case")
    if args.depth < 2 or args.depth & (args.depth - 1) or args.width < 1:
        parser.error("Illegal depth or width")
    if min(args.wr_half, args.rd_half, args.timeout) < 1 or args.rd_phase < 0:
        parser.error("Illegal clock configuration or timeout")
    if args.meta and args.synthesis:
        parser.error("The metastability model requires the simulation branch")
    if args.omit_meta_args and (args.meta or args.meta_window != 10 or args.synthesis):
        parser.error("Default model arguments require the simulation branch and default options")
    if args.aperture_clamp_test is not None and (
        args.oracle_only or args.meta or args.omit_meta_args or args.synthesis
        or args.meta_window != 10 or args.test == "t_meta_cell"
    ):
        parser.error("Aperture clamp characterization requires the simulation model with delayed capture disabled")
    if not 0 <= args.meta_window <= 100:
        parser.error("Metastability aperture percentage must be in the interval 0..100")
    budget = json.loads((ROOT / "env/resource_budget.json").read_text(encoding="utf-8"))
    if budget["review"]["decision"] != "approved":
        raise SystemExit("Pilot resource budget is pending approval")
    limits = budget["limits"]
    output_estimate = (limits["verified_replay_output_estimate_bytes"] if args.reuse_build
                       else limits["expected_max_run_output_bytes"])
    if args.threshold_only and not args.reuse_build:
        output_estimate = limits["focused_threshold_output_estimate_bytes"]
    free_before = shutil.disk_usage(ROOT).free
    if free_before < limits["disk_stop_free_bytes"] + output_estimate:
        raise SystemExit("Pilot disk admission limit")
    available_ram, ram_limit = admit_ram(limits, args.reuse_build)

    ver = executable(os.environ.get("AFIFO_VERILATOR"), [
        "verilator_bin.exe", "verilator", "C:/Tools/oss-cad-suite/bin/verilator_bin.exe",
    ])
    cxx = executable(os.environ.get("CXX"), ["g++.exe", "g++"])
    verilator_root = Path(os.environ.get("VERILATOR_ROOT", str(ver.parent.parent / "share/verilator")))
    include = verilator_root / "include"
    env = os.environ.copy()
    env["VERILATOR_ROOT"] = str(verilator_root)
    env["PATH"] = os.pathsep.join((str(ver.parent), str(cxx.parent), env["PATH"]))
    cell, macro = PROFILES[args.config]
    cell = cell if args.cell is None else args.cell
    macro = macro if args.macro is None else args.macro

    rtl = (ROOT / "env/filelists/afifo.f").read_text(encoding="utf-8").splitlines()
    dependencies = [ROOT / entry for entry in rtl if entry and not entry.startswith("#")]
    dependencies += [file for folder in ("tb", "tests", "env", "models", "scripts")
                     for file in (ROOT / folder).rglob("*")
                     if file.is_file() and file.suffix in {".sv", ".svh", ".py", ".f", ".json"}]
    sources = sorted({file.resolve() for file in dependencies})
    inputs = {file.relative_to(WORKSPACE).as_posix(): digest(file) for file in sources}
    baseline = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    if args.frozen_reuse:
        retained = args.reuse_build.resolve(strict=True)
        if not retained.is_relative_to((ROOT / "runs").resolve()):
            raise SystemExit("Frozen replay requires a build retained in this workspace")
        original_inputs = json.loads((retained / "inputs.json").read_text(encoding="utf-8"))
        inputs = original_inputs["inputs"]
        baseline = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        if baseline != original_inputs["source_snapshot"]:
            raise SystemExit("Retained build input manifest does not reproduce its baseline hash")
    snapshot = ROOT / "snapshots" / baseline
    if not snapshot.is_dir():
        if args.frozen_reuse:
            raise SystemExit("Retained build snapshot is missing")
        snapshot.mkdir(parents=True)
        for file in sources:
            archived = snapshot / file.relative_to(WORKSPACE)
            archived.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, archived)
        json_file(snapshot / "source_hashes.json", inputs)
    for path, hash_value in inputs.items():
        source = (snapshot / path).resolve()
        if not source.is_relative_to(snapshot) or digest(source) != hash_value:
            raise SystemExit(f"Retained source failed hash check: {path}")
    build_root = snapshot / ROOT.relative_to(WORKSPACE)
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=f"{time.strftime('%Y%m%d-%H%M%S')}-{args.test}-", dir=runs))
    coverage_file = run / "coverage.dat"
    waveform = run / "checkpoint.vcd"
    commands = []
    measured_peaks = []
    start = time.monotonic()
    version = subprocess.check_output([str(ver), "--version"], env=env, text=True).strip()

    def call(name, command, timeout, expected_assertion=None):
        command = [str(word) for word in command]
        commands.append({"stage": name, "argv": command, "cwd": str(build_root), "timeout_s": timeout})
        json_file(run / "commands.json", commands)
        with (run / f"{name}.log").open("wb") as log:
            code, peak = run_logged(command, cwd=build_root, env=env, log=log,
                                    timeout=timeout, ram_limit=ram_limit)
        if peak is not None:
            measured_peaks.append(peak)
        if expected_assertion:
            result_text = (run / f"{name}.log").read_text(encoding="utf-8", errors="replace")
            if code and any("Assertion failed" in line and f".{expected_assertion}" in line
                            for line in result_text.splitlines()):
                print(f"QUAL_FAULT_DETECTED test={args.test} assertion={expected_assertion}")
                return
            print(result_text[-4000:])
            raise SystemExit(f"Injected fault did not fail its intended assertion: {run}")
        if code:
            print((run / f"{name}.log").read_text(encoding="utf-8", errors="replace")[-8000:])
            raise SystemExit(f"{name} failed with exit {code}. Evidence: {run}")

    obj = run / "obj_dir"
    top = "tb_afifo"
    if args.reset_oracle:
        top = "tb_reset_oracle"
    elif args.config == "fixtures":
        top = "tb_afifo_fixtures"
    args_cc = [
        ver, "--cc", "--exe", "--main", "--timing", "--assert", "--trace-vcd", "--trace-depth", "1",
        "--coverage", "--coverage-per-instance", "--make", "json", "-Wno-fatal",
        "--top-module", top, "--Mdir", obj, "-Ienv", "-Imodels", "-Itests",
    ]
    if args.reset_oracle:
        args_cc += ["env/afifo_checks.sv"]
    else:
        args_cc += [f"-GDEPTH={args.depth}", f"-GWIDTH={args.width}"]
        if args.config != "fixtures":
            args_cc += [f"-GCELL_TYPE={cell}", f"-GMEMORY_MACRO={macro}"]
    if args.oracle_only:
        args_cc += ["+define+AFIFO_ORACLE_ONLY"]
    else:
        args_cc += ["-f", "env/filelists/afifo.f"]
    if args.synthesis:
        args_cc += ["+define+VLSIT_SYNTHESIS"]
    if args.threshold_only:
        args_cc += ["+define+AFIFO_THRESHOLD_CLOSURE"]
    if args.fsm_state_fault:
        args_cc += ["+define+AFIFO_FSM_STATE_FAULT"]
    try:
        binary = run / ("simulate.exe" if os.name == "nt" else "simulate")
        if args.reuse_build:
            previous = args.reuse_build.resolve()
            original = json.loads((previous / "inputs.json").read_text(encoding="utf-8"))
            prior_hashes = json.loads((previous / "hashes.json").read_text(encoding="utf-8"))
            compilation_keys = ("config", "depth", "width", "cell", "macro", "synthesis",
                                "oracle_only", "reset_oracle", "threshold_only", "fsm_state_fault")
            def design_inputs(records):
                return {name: value for name, value in records.items()
                        if Path(name).suffix in {".sv", ".svh", ".f"}
                        and ("/sim/tb/" not in name or Path(name).stem == top)}
            if (original["tool"] != version
                or any(original["config"].get(key, False) != getattr(args, key) for key in compilation_keys)
                or design_inputs(original["inputs"]) != design_inputs(inputs)):
                raise SystemExit("Retained build differs from requested sources, tool or options")
            origin_binary = previous / binary.name
            if digest(origin_binary) != prior_hashes[binary.name]:
                raise SystemExit("Retained executable hash mismatch")
            shutil.copy2(origin_binary, binary)
            json_file(run / "reused_build.json", {"path": str(previous),
                      "binary_sha256": prior_hashes[binary.name], "baseline": original["source_snapshot"]})
        else:
            call("generate", [*args_cc, f"tb/{top}.sv"], args.timeout)
            gen = json.loads((obj / f"V{top}.json").read_text(encoding="utf-8"))
            keys = ("classes_slow", "classes_fast", "support_slow", "support_fast", "user_classes")
            cpp = list(dict.fromkeys((obj / item).resolve() for key in keys
                                     for item in gen["sources"].get(key, [])))
            flags = ["-std=c++20", "-O0", "-pthread", "-DVM_COVERAGE=1",
                     "-DVM_TRACE=1", "-DVM_TRACE_VCD=1", "-DVM_TIMING=1", "-DVL_TIME_CONTEXT"]
            inc_flags = ["-I", include, "-I", include / "vltstd"]
            # Verilator's global runtime is model-independent. Retain and hash
            # these objects so the single approved compile job can reuse them.
            runtime_tree = {item.relative_to(include).as_posix(): digest(item)
                            for item in sorted(include.rglob("*")) if item.is_file()
                            and item.suffix in {".h", ".hpp", ".cpp", ".inc", ".inl"}}
            runtime_contract = {"compiler_sha256": digest(cxx), "tool": version,
                                "flags": flags, "verilator_include": str(include),
                                "runtime_inputs": runtime_tree}
            runtime_key = hashlib.sha256(json.dumps(runtime_contract, sort_keys=True).encode()).hexdigest()
            runtime_cache = ROOT / "obj_runtime_cache" / runtime_key
            runtime_cache.mkdir(parents=True, exist_ok=True)
            runtime_objects = []
            runtime_evidence = {}
            for item in gen["sources"].get("global", []):
                source = (obj / item).resolve()
                relative = source.relative_to(include.resolve()).as_posix()
                if relative not in runtime_tree:
                    raise SystemExit(f"Global runtime source not in captured tool inventory: {source}")
                cached = runtime_cache / f"{source.stem}.o"
                checksum = cached.with_suffix(".sha256")
                if not cached.is_file() or not checksum.is_file():
                    artifact = obj / f"runtime-{source.stem}.o"
                    call(f"runtime_{source.stem}", [cxx, *flags, *inc_flags, "-c", source,
                                                    "-o", artifact], args.timeout)
                    shutil.copy2(artifact, cached)
                    checksum.write_text(digest(cached), encoding="ascii")
                actual = digest(cached)
                if actual != checksum.read_text(encoding="ascii"):
                    raise SystemExit(f"Cached runtime object failed integrity check: {cached}")
                runtime_objects.append(cached)
                runtime_evidence[str(cached)] = {"source": relative, "sha256": actual}
            json_file(run / "runtime_objects.json", {"contract": runtime_contract, "objects": runtime_evidence})
            call("compile", [cxx, *flags, *inc_flags, "-I", obj, *cpp, *runtime_objects, "-o", binary],
                 max(240, args.timeout))
        simulation = [
            binary, f"+test={args.test}", f"+seed={args.seed}", f"+wr_half={args.wr_half}",
            f"+rd_half={args.rd_half}", f"+rd_phase={args.rd_phase}",
            f"+verilator+coverage+file+{coverage_file}",
        ]
        if not args.omit_meta_args:
            window = args.meta_window if args.aperture_clamp_test is None else args.aperture_clamp_test
            simulation += [f"+AFIFO_MSYNC_EN={int(args.meta or args.test == 't_meta_cell')}",
                           f"+AFIFO_MSYNC_SEED={args.seed}", f"+AFIFO_MSYNC_WIN_PCT={window}"]
        if not args.no_wave and not args.oracle_only:
            simulation.append(f"+wave={waveform}")
        expected_assertion = RESET_FAULTS.get(args.test) if args.reset_oracle else None
        call("simulation", simulation, args.timeout, expected_assertion)
        log = (run / "simulation.log").read_text(encoding="utf-8", errors="replace")
        if expected_assertion:
            json_file(run / "qualification.json", {"test": args.test,
                      "expected_assertion": expected_assertion, "detected": True})
        elif f"AFIFO_PASS test={args.test} seed={args.seed} errors=0" not in log or not coverage_file.is_file():
            raise SystemExit(f"No accepted verdict or coverage file. Evidence: {run}")
        if args.aperture_clamp_test is not None:
            observed = re.findall(r"^AFIFO_MSYNC: .* enable=(\d+) window=(\d+)%", log, re.M)
            expected_window = str(max(0, min(100, args.aperture_clamp_test)))
            if not observed or any(value != ("0", expected_window) for value in observed):
                raise SystemExit(f"Aperture guard check failed for {args.aperture_clamp_test}. Evidence: {run}")
            json_file(run / "aperture_clamp_result.json", {
                "input": args.aperture_clamp_test, "observed_window_pct": int(expected_window),
                "instances_checked": len(observed), "metastability_enabled": False,
            })
            print(f"APERTURE_GUARD input={args.aperture_clamp_test} result={expected_window} instances={len(observed)}")
        print("\n".join(line for line in log.splitlines() if line.startswith(("HITS", "AFIFO_PASS", "ORACLE"))))
    finally:
        json_file(run / "resource_usage.json", {
            "free_disk_before": free_before, "free_disk_after": shutil.disk_usage(ROOT).free,
            "output_estimate_bytes": output_estimate,
            "output_bytes": sum(path.stat().st_size for path in run.rglob("*") if path.is_file()),
            "available_ram_before_bytes": available_ram, "effective_ram_limit_bytes": ram_limit,
            "peak_job_commit_bytes": max(measured_peaks, default=None),
            "peak_ram_method": "Windows Job Object peak commit" if measured_peaks else "not_measured",
            "elapsed_seconds": time.monotonic() - start,
            "waveform": {"status": "captured" if waveform.exists() else "not_captured",
                         "scope": "top-level port and checker signals", "path": waveform.name},
        })
        json_file(run / "inputs.json", {"source_snapshot": baseline, "inputs": inputs,
                                         "tool": version, "config": {key: str(value) if isinstance(value, Path)
                                                                     else value for key, value in vars(args).items()}})
        json_file(run / "hashes.json", {p.name: digest(p) for p in run.iterdir() if p.is_file()})
        print(f"Evidence: {run}")


if __name__ == "__main__":
    main()
