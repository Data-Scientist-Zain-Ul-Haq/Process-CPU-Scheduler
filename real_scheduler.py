"""
CPU scheduler that manages REAL processes.

The scheduler starts real programs, lets each one run for the time its
algorithm allows, and controls them with the operating system:
  start    -> subprocess.Popen
  pause    -> psutil suspend()   (Round Robin: end of a time slice)
  resume   -> psutil resume()
  finish   -> terminate the process (and its child processes)

All times are real seconds measured with the system clock.
Algorithms: FCFS, SJF (non-preemptive), Round Robin.
"""
import os
import subprocess
import time
from collections import deque

import psutil

POLL = 0.05          # how often (seconds) the scheduler checks on a running task


# ------------------------------------------------------- process control ----
def launch(task):
    """Start the real program for this task."""
    flags = subprocess.CREATE_NEW_CONSOLE if (task.new_console and os.name == "nt") else 0
    task.proc = subprocess.Popen(task.command, creationflags=flags)


def tree(task):
    """The task's process plus all its child processes (Chrome uses many)."""
    try:
        parent = psutil.Process(task.proc.pid)
        return [parent] + parent.children(recursive=True)
    except psutil.Error:
        return []


def is_alive(task):
    """True while the real program is still running."""
    return task.proc is not None and task.proc.poll() is None


def suspend(task):
    """Pause the task (it keeps its state but gets no CPU)."""
    for p in tree(task):
        try:
            p.suspend()
        except psutil.Error:
            pass


def resume(task):
    """Let a paused task run again."""
    for p in tree(task):
        try:
            p.resume()
        except psutil.Error:
            pass


def terminate(task):
    """Close the task's process and all its children."""
    procs = tree(task)
    for p in procs:
        try:
            p.resume()          # a paused process cannot exit until it is resumed
            p.terminate()
        except psutil.Error:
            pass
    _, alive = psutil.wait_procs(procs, timeout=2)
    for p in alive:
        try:
            p.kill()
        except psutil.Error:
            pass


# ------------------------------------------------------------- scheduler ----
class Scheduler:
    def __init__(self, tasks):
        self.tasks = tasks
        self.gantt = []          # [(name, start, end), ...] in real seconds
        self.t0 = None

    def now(self):
        """Seconds since the scheduler started."""
        return time.monotonic() - self.t0

    def idle(self, until):
        """CPU has nothing to run: wait until time 'until'."""
        start = self.now()
        while self.now() < until:
            time.sleep(POLL)
        self.gantt.append(("IDLE", start, self.now()))

    def run_slice(self, task, seconds):
        """Give the CPU to 'task' for up to 'seconds' (first time: start it)."""
        start = self.now()
        if task.start is None:
            task.start = start
            launch(task)
            print(f"  t={start:5.2f}s  START   {task.name}")
        else:
            resume(task)
            print(f"  t={start:5.2f}s  RESUME  {task.name}")
        while self.now() < start + seconds and is_alive(task):
            time.sleep(POLL)
        end = self.now()
        task.run_time += end - start
        task.remaining = max(0.0, task.burst - task.run_time)
        self.gantt.append((task.name, start, end))
        return end

    def finish(self, task):
        """Task is complete: record the time, then close it."""
        task.completion = self.now()              # record BEFORE closing the program
        if task.run_time < task.burst * 0.5:
            print(f"  WARNING: {task.name} ended early (it may have handed over "
                  f"to an already-open window). Close other windows and retry.")
        terminate(task)
        task.finished = True
        print(f"  t={task.completion:5.2f}s  FINISH  {task.name}")

    # ---- FCFS and SJF share one routine; only the selection rule differs ---
    def run_non_preemptive(self, key):
        pending = list(self.tasks)
        while pending:
            ready = [t for t in pending if t.arrival <= self.now()]
            if not ready:
                self.idle(min(t.arrival for t in pending))
                continue
            task = min(ready, key=key)
            self.run_slice(task, task.burst)        # runs to completion
            self.finish(task)
            pending.remove(task)

    def fcfs(self):
        """First Come First Serve: earliest arrival first."""
        self.run_non_preemptive(key=lambda t: (t.arrival, t.order))

    def sjf(self):
        """Shortest Job First: shortest burst among the arrived tasks."""
        self.run_non_preemptive(key=lambda t: (t.burst, t.arrival, t.order))

    def round_robin(self, quantum):
        """Round Robin: each task runs one quantum, then is paused."""
        waiting = sorted(self.tasks, key=lambda t: (t.arrival, t.order))
        queue = deque()
        done = 0

        def admit():                                 # move arrived tasks to the queue
            while waiting and waiting[0].arrival <= self.now():
                queue.append(waiting.pop(0))

        while done < len(self.tasks):
            admit()
            if not queue:
                self.idle(waiting[0].arrival)
                continue
            task = queue.popleft()
            self.run_slice(task, min(quantum, task.remaining))
            admit()                                  # new arrivals go BEFORE this task
            if task.remaining <= 0.01 or not is_alive(task):
                self.finish(task)
                done += 1
            else:
                suspend(task)
                print(f"  t={self.now():5.2f}s  PAUSE   {task.name}")
                queue.append(task)

    # ------------------------------------------------------------- run ------
    def run(self, algorithm, quantum=2):
        """Run the chosen algorithm. Always cleans up any leftover process."""
        self.t0 = time.monotonic()
        try:
            if algorithm == "FCFS":
                self.fcfs()
            elif algorithm == "SJF":
                self.sjf()
            else:
                self.round_robin(quantum)
        finally:
            for t in self.tasks:                     # e.g. after Ctrl+C
                if is_alive(t):
                    terminate(t)
        self.gantt = merge(self.gantt)
        return self.tasks, self.gantt


def merge(gantt):
    """Join back-to-back blocks of the same task into one block."""
    merged = []
    for name, s, e in gantt:
        if merged and merged[-1][0] == name and abs(merged[-1][2] - s) < 0.2:
            merged[-1] = (name, merged[-1][1], e)
        else:
            merged.append((name, s, e))
    return merged


# --------------------------------------------------------------- metrics ----
def calculate_metrics(tasks, gantt):
    """Return per-task rows and the averages (all in real seconds)."""
    rows = []
    for t in tasks:
        tat = t.completion - t.arrival            # turnaround
        wt = tat - t.run_time                     # waiting = turnaround - CPU time used
        rt = t.start - t.arrival                  # response
        rows.append((t.name, t.arrival, t.run_time, t.completion, tat, wt, rt))
    n = len(rows)
    avg = tuple(sum(r[i] for r in rows) / n for i in (4, 5, 6))
    busy = sum(e - s for name, s, e in gantt if name != "IDLE")
    util = busy / gantt[-1][2] * 100
    return rows, avg, util