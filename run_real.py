"""
Console program for the real-process CPU scheduler.

Run:  python run_real.py
"""
import os
import random
import time

from tasks import get_tasks
from real_scheduler import Scheduler, calculate_metrics


# ------------------------------------------------------------ user input ----
def ask_number(prompt, default, minimum, allow_equal):
    """Ask for a number; Enter keeps the default. Re-asks until the value is valid."""
    while True:
        text = input(f"{prompt} (Enter = {default:g}s): ").strip()
        if text == "":
            return default
        try:
            value = float(text)
            if value > minimum or (allow_equal and value == minimum):
                return value
        except ValueError:
            pass
        print("  Please enter a valid number.")


def configure_tasks(tasks):
    """Let the user choose the arrival times and (optionally) the burst times."""
    print("\nArrival times of the tasks:")
    print("  1. All tasks arrive together (time 0) - the scheduler picks the order")
    print("  2. Different arrival times (I type them)")
    print("  3. Automatic - the scheduler picks the arrival times itself")
    while True:
        mode = input("Choose 1, 2 or 3: ").strip()
        if mode in {"1", "2", "3"}:
            break
        print("  Please type 1, 2 or 3.")

    if mode == "1":
        for t in tasks:
            t.arrival = 0
    elif mode == "2":
        print("Enter the arrival time of each task in seconds.")
        for t in tasks:
            t.arrival = ask_number(f"  {t.name}", t.arrival, 0, True)
    else:
        # the scheduler generates a random arrival time (0-5 s) for every task,
        # then shifts them so that the first task arrives at time 0
        times = [round(random.uniform(0, 5), 1) for _ in tasks]
        first = min(times)
        for t, a in zip(tasks, times):
            t.arrival = round(a - first, 1)

    if input("\nChange the burst times too? (y/n): ").strip().lower() == "y":
        print("Enter the burst time (seconds the task may run) for each task.")
        for t in tasks:
            t.burst = ask_number(f"  {t.name}", t.burst, 0, False)
            t.remaining = float(t.burst)


# --------------------------------------------------------------- output -----
def print_gantt(gantt):
    """Text Gantt chart with real times in seconds."""
    line1, line2 = "|", " "
    for name, s, e in gantt:
        width = max(len(name) + 2, 8)
        line1 += name.center(width) + "|"
        line2 += f"{s:.1f}".ljust(width + 1)
    line2 += f"{gantt[-1][2]:.1f}"
    print(line1)
    print(line2)


def show_results(title, tasks, gantt):
    """Print the table, averages, CPU utilization and Gantt chart."""
    rows, (tat, wt, rt), util = calculate_metrics(tasks, gantt)
    print(f"\n=== {title} ===")
    print(f"{'Task':<22}{'AT':>6}{'CPU':>7}{'CT':>8}{'TAT':>8}{'WT':>8}{'RT':>8}")
    for name, at, cpu, ct, t, w, r in rows:
        print(f"{name:<22}{at:>6.1f}{cpu:>7.2f}{ct:>8.2f}{t:>8.2f}{w:>8.2f}{r:>8.2f}")
    print(f"Avg TAT: {tat:.2f}s   Avg WT: {wt:.2f}s   Avg RT: {rt:.2f}s")
    print(f"CPU Utilization: {util:.1f}%")
    print_gantt(gantt)


def plot_gantt(gantt, title):
    """Optional matplotlib Gantt chart (also saved in the charts/ folder)."""
    import matplotlib.pyplot as plt
    names = sorted({n for n, s, e in gantt if n != "IDLE"})
    cmap = plt.get_cmap("tab10")
    colors = {n: cmap(i % 10) for i, n in enumerate(names)}
    colors["IDLE"] = "lightgrey"
    fig, ax = plt.subplots(figsize=(11, 2.8))
    for name, s, e in gantt:
        ax.barh(0, e - s, left=s, color=colors[name], edgecolor="black")
        ax.text((s + e) / 2, 0, name, ha="center", va="center", fontsize=8)
    ax.set_yticks([])
    ax.set_xlabel("Time (seconds)")
    ax.set_title(title)
    plt.tight_layout()
    os.makedirs("charts", exist_ok=True)
    safe = "_".join("".join(c if c.isalnum() else " " for c in title).split())
    path = f"charts/real_{safe}.png"
    plt.savefig(path, dpi=150)
    print(f"Chart saved to {path}")
    plt.show()


# ----------------------------------------------------------------- main -----
def main():
    while True:
        print("\n" + "=" * 44)
        print("   REAL-PROCESS CPU SCHEDULER")
        print("=" * 44)
        print("1. FCFS")
        print("2. SJF (Shortest Job First)")
        print("3. Round Robin")
        print("0. Exit")
        choice = input("Choose: ").strip()
        if choice == "0":
            print("Goodbye!")
            break
        if choice not in {"1", "2", "3"}:
            print("Invalid choice.")
            continue

        quantum = 2
        if choice == "3":
            try:
                quantum = float(input("Time quantum in seconds (default 2): ") or 2)
                if quantum <= 0:
                    raise ValueError
            except ValueError:
                print("Quantum must be a positive number.")
                continue

        name = {"1": "FCFS", "2": "SJF", "3": "Round Robin"}[choice]
        tasks = get_tasks()
        configure_tasks(tasks)

        print("\nTasks to schedule:")
        for t in tasks:
            print(f"  {t.name:<22} arrives at {t.arrival:g}s, burst {t.burst:g}s")
        print("\nClose any open Chrome/Notepad windows first. Starting in 3 seconds...")
        time.sleep(3)

        label = f"{name} (q={quantum:g}s)" if choice == "3" else name
        done, gantt = Scheduler(tasks).run(name, quantum)
        show_results(label, done, gantt)
        if input("\nShow graphical Gantt chart? (y/n): ").lower() == "y":
            plot_gantt(gantt, f"Gantt Chart - {label}")


if __name__ == "__main__":
    main()