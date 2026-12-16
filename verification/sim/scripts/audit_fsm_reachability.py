"""Audit the reset-FSM state closure without adjusting any coverage denominator."""
import hashlib
import json
from pathlib import Path
import re

IP_ROOT = Path(__file__).resolve().parents[3]
STATE = "reg_fsm_srst_current_state"
NEXT = "w_fsm_srst_nxt_state"


def inventory(path):
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)
    declaration = re.search(r"typedef\s+enum\s+logic\s+\[\s*(\d+)\s*:\s*0\s*\]\s*\{([^}]+)\}", text)
    if not declaration:
        raise ValueError(f"FSM enum not found: {path}")
    width = int(declaration[1]) + 1
    enum = {name: int(bits, 2) for name, bits in
            re.findall(r"(ENUM_ST_\w+)\s*=\s*\d+'b([01]+)", declaration[2])}

    def scan(lhs, op):
        lists = re.compile(rf"\b{lhs}\s*{op}\s*([^;]+);")
        return [(text.count("\n", 0, hit.start()) + 1, hit[1].strip()) for hit in lists.finditer(text)]

    updates = scan(STATE, "<=")
    combin = scan(NEXT, r"=(?!=)")
    if {expr for _, expr in updates} != {"ENUM_ST_RUN", NEXT}:
        raise ValueError(f"Unexpected register assignments: {updates}")
    if scan(STATE, r"=(?!=)"):
        raise ValueError(f"Unexpected blocking assignment to state: {path}")
    if not combin or any(expr not in enum and expr != STATE for _, expr in combin):
        raise ValueError(f"Unexpected combinational transition assignments: {combin}")
    if not re.search(rf"\b{STATE}\s*<=\s*ENUM_ST_RUN\s*;", text):
        raise ValueError("Reset assignment not found")
    default_line = next(i for i, line in enumerate(text.splitlines(), 1)
                        if "default:" in line and NEXT in line)
    return {
        "path": path.relative_to(IP_ROOT).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "width": width,
        "allowed_codes": enum,
        "invalid_codes": [value for value in range(1 << width) if value not in enum.values()],
        "register_assignments": updates,
        "next_state_assignments": combin,
        "default_line": default_line,
        "argument": "Reset selects RUN. Every next-state update is a declared enum "
                    "or retains the current state. Therefore reset and ordinary clock edges "
                    "preserve enum membership, independently of external inputs.",
        "coverage_policy": "Diagnostic only. The default branch remains in the raw denominator.",
    }


def main():
    library = IP_ROOT.parent / "000_Common/rtl_lib/m_vlsit_afifo_cell_sync.sv"
    library_source = library.read_text(encoding="utf-8").splitlines()
    clamp = [(n, line.strip()) for n, line in enumerate(library_source, 1)
             if re.search(r"\bif\s*\(sim_win_pct\s*(<\s*0|>\s*100)\)", line)]
    if len(clamp) != 2:
        raise ValueError("Expected two aperture guards")
    report = {
        "assumptions": ["Both domain resets are applied before normal traffic.",
                        "Only specified external inputs are driven. No state deposit or forced value."],
        "state_closure": [inventory(IP_ROOT / "rtl" / f"m_vlsit_afifo_{domain}.sv")
                          for domain in ("wr", "rd")],
        "out_of_contract_guards": {
            "path": library.relative_to(IP_ROOT.parent).as_posix(),
            "sha256": hashlib.sha256(library.read_bytes()).hexdigest(),
            "specification": "REQ-VER-001 limits AFIFO_MSYNC_WIN_PCT to 0..100",
            "unreachable_true_branches_under_valid_args": clamp,
            "coverage_policy": "Diagnostic only. The clamp branches remain counted.",
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
