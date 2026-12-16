"""Render the WaveJSON sources written by run_waveforms.py and run_srst_waveforms.py to SVG (DEC-052).

Usage:  python wavejson_to_svg.py <figure_dir> <path of vlsit_waveform_svg.py>
For every <name>.json with a <name>.scale beside it, runs
    vlsit_waveform_svg.py render <name>.json --out <name>.svg --cell <pixels per cycle> --force
with pixels per cycle = max(2, round(pixels per ns x ns per cycle)), the horizontal scale of the
original figure. vlsit_waveform_svg.py is the WaveJSON renderer of the vlsit-asic-ip-microspec skill.
"""
import glob, os, subprocess, sys

DIR, TOOL = os.path.abspath(sys.argv[1]), sys.argv[2]
for js in sorted(glob.glob(os.path.join(DIR, '*.json'))):
    sc = js[:-5] + '.scale'
    if not os.path.exists(sc):
        continue
    px_ns, ns_cyc, _ = open(sc).read().split()
    cell = max(2, round(float(px_ns) * float(ns_cyc)))
    r = subprocess.run([sys.executable, TOOL, 'render', js, '--out', js[:-5] + '.svg', '--cell', str(cell), '--force'],
                       capture_output=True, text=True)
    print(os.path.basename(js), 'cell', cell, (r.stdout.strip().splitlines() or ['?'])[-1])
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
