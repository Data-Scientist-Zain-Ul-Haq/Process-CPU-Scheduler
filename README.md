# Real-Process CPU Scheduler

**Course:** Operating Systems Lab (Project-Based Learning) - Project 1
**Institute:** Institute of Space Technology (IST), Department of Computing
**Instructor:** Dr. Madiha Tahir
**Batch / Group:** DS-01 / 04

| Member | Registration No. |
|---|---|
| Zain Ul Haq | 241201023 |
| M.Ahsan Shah | 241201049 |

---

## 1. About the project

A small "mini operating system" written in Python that schedules **real
programs**, not dummy numbers. The scheduler starts actual applications
(Notepad, Google Chrome and two console programs), decides which one gets the
CPU next using a scheduling algorithm, and controls them through the operating
system: it starts, pauses, resumes and closes them.

All waiting, turnaround and response times are measured with the **real system
clock** while the programs are running.

**Algorithms implemented**

1. First Come First Serve (FCFS)
2. Shortest Job First (SJF), non-preemptive
3. Round Robin (RR) with a user-defined time quantum

---

## 2. The tasks being scheduled

| Task | Real program | Default arrival (s) | Default burst (s) |
|---|---|---|---|
| Open File (Notepad) | `notepad.exe` opening `sample.txt` | 0 | 4 |
| Print Job | Python console window printing pages (`worker.py`) | 1 | 2 |
| Chrome | Google Chrome in its own profile, opening google.com | 2 | 6 |
| File Copy | Python console window copying a file (`worker.py`) | 3 | 3 |

- **Notepad and Chrome** are genuine applications. **Print Job and File Copy** are small Python programs (`worker.py`) that show progress in their own console window, standing in for a print job and a file copy.
- **Arrival time** is the number of seconds after the scheduler starts when the task becomes ready.
- **Burst time** is the number of seconds of CPU time the scheduler grants to the task in total. A real program has no fixed burst, so the burst is the time the scheduler lets it run before the task counts as complete.
- The values above are only **defaults**. At run time the user chooses the arrival times (or lets the scheduler generate them automatically) and can change the burst times (see section 5).

The tasks themselves (programs and default values) can be changed by editing `get_tasks()` in `tasks.py`.

---

## 3. Requirements

- **Windows 10/11** (the Notepad and Chrome tasks)
- **Python 3.8 or newer**
- **Google Chrome** installed
- Python libraries: `psutil` (process control) and `matplotlib` (optional chart)

Install the libraries:

```
pip install -r requirements.txt
```

> On Linux/macOS the program still runs, using four demo console tasks
> instead of Notepad and Chrome.

---

## 4. Project structure

```
real_scheduler/
├── run_real.py        Console menu, user choices, results table, Gantt charts
├── real_scheduler.py  Scheduler: FCFS, SJF, Round Robin, process control, metrics
├── tasks.py           Definition of the real tasks (programs, default burst/arrival)
├── worker.py          Small console program used by the Print Job and File Copy tasks
├── requirements.txt   Python libraries
├── sample.txt         File opened by Notepad (created automatically)
├── charts/            Saved Gantt chart images (created automatically)
└── README.md
```

---

## 5. How to run

1. **Close all open Chrome and Notepad windows.** If one is already open, a new
   launch may hand over to the existing window and exit at once, and the scheduler
   cannot track it (it prints a warning).
2. Open a terminal in the `real_scheduler` folder and run:

```
python run_real.py
```

3. Choose an algorithm from the menu:

```
1. FCFS
2. SJF (Shortest Job First)
3. Round Robin
0. Exit
```

4. For Round Robin, enter the time quantum in seconds (default 2).
5. Choose how the tasks arrive:

```
1. All tasks arrive together (time 0) - the scheduler picks the order
2. Different arrival times (I type them)
3. Automatic - the scheduler picks the arrival times itself
```

   - **Option 1:** every task is ready at time 0 and the algorithm alone decides who runs first.
   - **Option 2:** type an arrival time for each task, or press Enter to keep its default.
   - **Option 3:** the scheduler generates a random arrival time (0-5 s) for every task and shifts them so the first task arrives at time 0. The arrival times are different on every run and are printed before the tasks start.
6. Answer `y` to "Change the burst times too?" to type your own burst time for each task, or `n` to keep the defaults.
7. The scheduler waits 3 seconds, then starts the tasks. You will see the real programs open, pause and close on your screen.
8. When it finishes, the results table, averages, CPU utilization and a text Gantt chart are printed. You are asked whether to show the graphical Gantt chart (also saved in `charts/`).

---

## 6. How it works

| Action | How it is done |
|---|---|
| Start a task | `subprocess.Popen(command)` starts the real program |
| Run it for its turn | the scheduler waits (polling every 0.05 s) until the time slice ends or the program exits |
| Pause it (Round Robin) | `psutil` `suspend()` on the process **and all its child processes** (Chrome uses many) |
| Resume it | `psutil` `resume()` |
| Finish it | the completion time is recorded, then the process and its children are terminated |
| Cleanup | a `finally` block closes any program still running, even after Ctrl+C |

**Algorithms**

- **FCFS:** among the arrived tasks, run the one that arrived first; it runs to completion.
- **SJF:** when the CPU is free, run the arrived task with the shortest burst; it runs to completion.
- **Round Robin:** a queue of ready tasks. The front task runs for at most one quantum, then it is paused and goes to the back of the queue. Tasks that arrived during its slice join the queue **before** it.
- **Idle time:** if no task has arrived yet, the scheduler waits and records an `IDLE` block.

**Tie-break rules**

| Algorithm | Selection | Ties are broken by |
|---|---|---|
| FCFS | earliest arrival | position in the task list |
| SJF | shortest burst | earlier arrival, then position in the list |
| Round Robin | queue order | new arrivals join before the paused task |

---

## 7. Metrics (all in real seconds)

| Metric | Formula |
|---|---|
| Completion time (CT) | time at which the task is finished |
| Turnaround time (TAT) | CT - Arrival |
| Waiting time (WT) | TAT - CPU time the task actually received |
| Response time (RT) | First time on the CPU - Arrival |
| CPU utilization | (busy time / total time) x 100 |

Averages of TAT, WT and RT are shown for each run.

---

## 8. Sample results

One run on Windows with the default arrival times (0, 1, 2, 3 s), default burst
times (4, 2, 6, 3 s) and quantum 2 s. Times vary by a few hundredths of a second
on every run because the real clock is used.

| Algorithm | Avg TAT | Avg WT | Avg RT | Execution order |
|---|---|---|---|---|
| FCFS | 8.10 s | 4.31 s | 4.21 s | Notepad, Print Job, Chrome, File Copy |
| SJF | 7.28 s | **3.50 s** | 3.40 s | Notepad, Print Job, File Copy, Chrome |
| Round Robin (q=2) | 8.90 s | 5.12 s | **2.10 s** | interleaved, tasks paused and resumed |

- SJF has the lowest waiting time because it runs File Copy (3 s) before Chrome (6 s).
- Round Robin has the best response time because every task gets the CPU quickly, but its waiting time is higher because tasks are interrupted.
- Small gaps between blocks are the real time needed to close one program and start the next.

With **"all tasks arrive together"** (option 1), SJF runs the shortest task first
(Print Job, File Copy, Notepad, Chrome). In one Windows run it gave Avg TAT 7.83 s,
Avg WT 4.07 s and Avg RT 4.07 s. FCFS on the same tasks would give an average
waiting time of 5.50 s (hand calculation), so the difference between the two
algorithms is clearer.

With **automatic arrival times** (option 3) the arrival times are random, so the
averages change from run to run. The order chosen by each algorithm still follows
its own rule.

---

## 9. Troubleshooting

| Problem | Cause and fix |
|---|---|
| `WARNING: ... ended early` | Chrome or Notepad was already open and handed over to the existing window. Close all their windows and run again. |
| `Google Chrome was not found` | Install Chrome, or change the Chrome task in `tasks.py`. |
| `ModuleNotFoundError: psutil` | Run `pip install -r requirements.txt`. |
| Chart does not open | `matplotlib` is missing. Install it, or answer `n` to the chart question. |
| Numbers differ slightly between runs | Normal. The times come from the real clock. |

---

## 10. Limitations

- A Python program cannot replace the real Windows scheduler. It manages programs by starting, pausing, resuming and closing them.
- Arrival and burst times are assigned (defaults in `tasks.py`, typed by the user, or generated randomly by the scheduler in automatic mode). They are not measured from the programs, and the random arrival times are a simulation, since a real operating system receives processes when they are actually started.
- Print Job and File Copy are demonstration programs; they do not use a real printer or copy real files.
- Chrome starts slowly, so part of its first time slice is spent loading.
- If the user closes a program by hand during its turn, the scheduler treats it as finished early.
- Only three algorithms are implemented (FCFS, SJF, Round Robin).

---

## 11. Contribution of members

| Member | Contribution |
|---|---|
| Zain Ul Haq | FCFS, SJF, metrics, text Gantt chart, testing |
| M.Ahsan Shah |  Round Robin, process control with psutil, tasks, charts |

---

## 12. References

- Silberschatz, Galvin, Gagne - *Operating System Concepts* (CPU Scheduling chapter)
- Python `subprocess` module: https://docs.python.org/3/library/subprocess.html
- `psutil` documentation: https://psutil.readthedocs.io/
- matplotlib documentation: https://matplotlib.org/stable/
- AI assistance: Claude (Anthropic) was used for learning and code guidance. All members reviewed and understand the code.