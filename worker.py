"""
A small real program used as a task (e.g. a print job or a file copy).
It prints one line per second so you can SEE it running, pausing and resuming.

Usage:  python worker.py "<label>" <steps>
"""
import sys
import time

label = sys.argv[1] if len(sys.argv) > 1 else "Working"
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 60

for i in range(1, steps + 1):
    print(f"[{label}] step {i}/{steps}", flush=True)
    time.sleep(1)
