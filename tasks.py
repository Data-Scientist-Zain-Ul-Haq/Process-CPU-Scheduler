"""
The real tasks (programs) that the scheduler manages.

Each Task has:
  name     - label shown in the results
  command  - the real program to start (list of arguments)
  burst    - seconds of CPU time the scheduler grants to this task in total
  arrival  - seconds after the scheduler starts when the task becomes ready
Edit get_tasks() to change the programs, burst times or arrival times.
"""
import os
import sys
import tempfile


class Task:
    """One real program plus the bookkeeping the scheduler needs."""

    def __init__(self, name, command, burst, arrival, order, new_console=False):
        self.name = name
        self.command = command
        self.burst = burst
        self.arrival = arrival
        self.order = order              # position in the list (used to break ties)
        self.new_console = new_console  # open in its own console window (Windows)
        # filled in while the scheduler runs
        self.proc = None                # the real process (subprocess.Popen)
        self.start = None               # first time it got the CPU
        self.completion = None
        self.run_time = 0.0             # total CPU time it actually received
        self.remaining = float(burst)
        self.finished = False


def find_chrome():
    """Return the path of chrome.exe on Windows, or None if it is not installed."""
    candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def get_tasks():
    """Build a fresh list of tasks (a new list is needed for every run)."""
    here = os.path.dirname(os.path.abspath(__file__))
    worker = os.path.join(here, "worker.py")
    sample = os.path.join(here, "sample.txt")
    py = sys.executable

    if not os.path.exists(sample):
        with open(sample, "w") as f:
            f.write("This file is opened by the CPU scheduler demo.\n")

    if os.name == "nt":                                   # Windows
        chrome = find_chrome()
        if chrome is None:
            raise SystemExit("Google Chrome was not found. Install it or edit tasks.py.")
        profile = os.path.join(tempfile.gettempdir(), "scheduler_chrome_profile")
        specs = [
            ("Open File (Notepad)", ["notepad.exe", sample], 4, 0, False),
            ("Print Job", [py, worker, "Printing page", "60"], 2, 1, True),
            ("Chrome", [chrome, f"--user-data-dir={profile}", "--new-window",
                        "--no-first-run", "--no-default-browser-check",
                        "https://www.google.com"], 6, 2, False),
            ("File Copy", [py, worker, "Copying file", "60"], 3, 3, True),
        ]
    else:                                                 # Linux/macOS: demo tasks only
        specs = [
            ("Open File", [py, worker, "Opening file", "60"], 4, 0, False),
            ("Print Job", [py, worker, "Printing page", "60"], 2, 1, False),
            ("Browser", [py, worker, "Loading page", "60"], 6, 2, False),
            ("File Copy", [py, worker, "Copying file", "60"], 3, 3, False),
        ]
    return [Task(n, cmd, b, a, i, nc) for i, (n, cmd, b, a, nc) in enumerate(specs)]
