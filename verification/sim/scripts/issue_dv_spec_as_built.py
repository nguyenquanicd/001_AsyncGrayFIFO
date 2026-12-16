"""Issue an as-built design verification document from retained regression evidence."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--coverage", required=True, type=Path)
    args = parser.parse_args()
    plan = ROOT / "docs/00_plan"
    design = plan / "dv_spec.md"
    retained = plan / "dv_spec_design_v0.1.md"
    if not retained.exists():
        with retained.open("xb") as output:
            output.write(design.read_bytes())
    original = retained.read_text(encoding="utf-8")
    source = args.campaign / "results_after_resource_retries.json"
    run_records = json.loads(source.read_text(encoding="utf-8"))
    evidence = json.loads((args.campaign / "functional_events_final.json").read_text(encoding="utf-8"))
    coverage = json.loads(args.coverage.read_text(encoding="utf-8"))
    relative = args.campaign.resolve().relative_to(ROOT).as_posix()
    data_link = args.coverage.resolve().relative_to(ROOT).as_posix()
    run_ref = f"../../{relative}/results_after_resource_retries.json"
    coverage_ref = f"../../{data_link}"
    events_ref = f"../../{relative}/functional_events_final.json"
    table = [
        "| Testcase | Lượt PASS | Bằng chứng |",
        "|---|---:|---|",
        *[f"| `{test}` | {n} | [Run records]({run_ref}) |"
          for test, n in evidence["test_pass_counts"].items()],
    ]
    metrics = [
        "| Verilator metric | Điểm hit | Raw denominator | Tỷ lệ |",
        "|---|---:|---:|---:|",
        *[f"| {kind} | {hit} | {total} | {hit/total:.2%} |"
          for kind, (hit, total) in coverage["counts"].items()],
    ]
    start = original.index("## 9. Test inventory")
    end = original.index("## 13. Risks")
    result = f"""## 9. Test inventory

{chr(10).join(table)}

Có waveform riêng cho 10 testcase. Source và waveform SHA-256 đã đối chiếu, người duyệt testcase còn trống. [Danh sách review](../../{relative}/testcase_review.csv).

## 10. Results

### 10.1 Summary

| Campaign | PASS | FAIL | Not evidenced |
|---|---:|---:|---:|
| Verilator full regression | {len(run_records["accepted"])} | {len([x for x in run_records["failed"] if x["run"]])} | {len([x for x in run_records["failed"] if not x["run"]])} |

[Run records ]({run_ref}), [functional event và assertion counters]({events_ref}).

### 10.2 Failing tests

Kết quả sau retry lấy từ `results_after_resource_retries.json`. Log đợt đầu giữ những lượt bị chặn trước mô phỏng do RAM và dung lượng. Chúng không được tính PASS hay ghi là lỗi DUT trước khi có run mới.

## 11. Coverage and assertion status

{chr(10).join(metrics)}

[Raw point catalog và per-instance coverage]({coverage_ref}). Mẫu số không có exclusion. [Assertion hits thực tế]({events_ref}). Các phép fault injection xác nhận oracle reset; chưa có mutation đầy đủ cho mọi property.

## 12. Known gaps

### 12.1 Inconsistencies between files

1. Mục tiêu coverage cố định mẫu số gặp các điểm ngoài phạm vi stimulus hợp lệ. Hai nhánh FSM default không reach sau reset và clamp aperture cần giá trị ngoài cấu hình đặc tả. Các điểm này còn nguyên trong mẫu số. [Audit RTL](../../coverage/fixed-denominator-audit-v2.json), [danh sách raw points]({coverage_ref}).
2. SVA-001 được áp dụng theo S1 cho overlap hợp lệ. Checker đánh giá cờ từng miền. [Signoff](signoff.md), [event counts]({events_ref}).

### 12.2 Gaps of the method

| Gap | State and impact |
|---|---|
| Formal, CDC/RDC, STA và four-state | Không có bằng chứng campaign cho các luồng này. |
| Coverage closure độc lập | Còn điểm raw thiếu. Không có ngoại lệ hoặc phép đổi mẫu số. |
| Cold replay schema 2 và human review | Chưa seal theo toàn bộ schema 2. Có replay so hash của một binary giữ nguyên. G5 và G6 chưa duyệt. |
| Checkpoint trace | Kết quả pass theo case và event counters đã đo. Hồ sơ chưa đóng toàn bộ 94 obligation ở từng configuration/dimension. |

"""
    built = (original[:start] + result + original[end:])
    built = built.replace("| Version | 0.1 |","| Version | 0.2 |",1)
    built = built.replace("| Issue | Design |","| Issue | As-built |",1)
    built = built.replace(
        "Các file source được ghi là dự kiến cho đến khi triển khai. Việc soạn bản này chưa sửa thiết kế hoặc testcase.",
        "Bản as-built giữ phần dự kiến đã duyệt để đối chiếu với số liệu tại mục 9–12. "
        "Việc phát hành tài liệu không sửa DUT hoặc testcase.")
    built = built.replace("Actual commands sẽ lấy từ evidence bundle khi có run.",
                          "Lệnh và seed thực tế nằm trong commands.json của từng run ở mục 10.")
    built = re.sub(r"(?m)^(\| G1 \|.*)$",
                   r"\1\n| G3 | Nguyễn Quân | Duyệt | Full regression và coverage giữ nguyên mẫu số |"
                   r"\n| G5 / G6 | Chưa có người duyệt | Chờ | Raw coverage chưa đạt 100% |", built)
    design.write_text(built, encoding="utf-8")


if __name__ == "__main__":
    main()

