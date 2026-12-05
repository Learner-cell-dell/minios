from copy import deepcopy
from dataclasses import dataclass
from typing import Dict, List, Optional

from minios.pcb import PCB

ALGOS = {"fcfs", "sjf", "srtf", "rr", "priority"}


@dataclass
class ScheduleResult:
    algo: str
    quantum: Optional[int]
    gantt: List[tuple[int, int, str]]
    metrics: Dict[int, dict]
    avg_wt: float
    avg_tat: float
    avg_rt: float
    cpu_util: float
    throughput: float
    switches: int


def run_schedule(processes: List[PCB], algo: str, quantum: Optional[int] = None) -> ScheduleResult:
    # Lecture 7 (Ch. 6): Integer-tick CPU scheduler with deterministic tie-breaking.
    algo = algo.lower()
    if algo not in ALGOS:
        raise ValueError(f"Unsupported algorithm: {algo}")
    if algo == "rr":
        if quantum is None or quantum <= 0:
            raise ValueError("RR requires a positive integer quantum")
    else:
        quantum = None

    if not processes:
        return ScheduleResult(
            algo=algo,
            quantum=quantum,
            gantt=[],
            metrics={},
            avg_wt=0.0,
            avg_tat=0.0,
            avg_rt=0.0,
            cpu_util=0.0,
            throughput=0.0,
            switches=0,
        )

    procs = [deepcopy(p) for p in processes]
    for p in procs:
        p.state = "NEW"
        p.remaining = p.burst
        p.first_run_time = None
        p.finish_time = None

    n = len(procs)
    tick = 0
    ready: List[PCB] = []
    running: Optional[PCB] = None
    q_used = 0
    raw_ticks: List[tuple[int, str]] = []

    def arrivals_at(t: int) -> List[PCB]:
        arrived = [p for p in procs if p.state == "NEW" and p.arrival == t]
        arrived.sort(key=lambda item: (item.arrival, item.pid))
        for p in arrived:
            p.state = "READY"
        return arrived

    while True:
        arrived_now = arrivals_at(tick)
        if sum(1 for p in procs if p.state == "TERMINATED") == n:
            break

        if running is not None and running.remaining == 0:
            running.state = "TERMINATED"
            running.finish_time = tick
            running = None
            q_used = 0

        ready.extend(arrived_now)
        if algo == "rr":
            if running is not None and q_used == quantum:
                running.state = "READY"
                ready.append(running)
                running = None
                q_used = 0
        elif algo == "srtf" and running is not None:
            best = min(ready + [running], key=lambda item: (item.remaining, item.arrival, item.pid))
            if best is not running:
                running.state = "READY"
                ready.append(running)
                running = None
                q_used = 0

        if running is None and ready:
            if algo == "fcfs":
                ready.sort(key=lambda item: (item.arrival, item.pid))
            elif algo == "sjf":
                ready.sort(key=lambda item: (item.burst, item.arrival, item.pid))
            elif algo == "srtf":
                ready.sort(key=lambda item: (item.remaining, item.arrival, item.pid))
            elif algo == "priority":
                ready.sort(key=lambda item: (item.priority, item.arrival, item.pid))
            running = ready.pop(0)
            running.state = "RUNNING"
            if running.first_run_time is None:
                running.first_run_time = tick
            q_used = 0

        if running is not None:
            raw_ticks.append((tick, running.name))
            running.remaining -= 1
            q_used += 1
        else:
            raw_ticks.append((tick, "IDLE"))

        tick += 1

    gantt: List[tuple[int, int, str]] = []
    if raw_ticks:
        start_t = raw_ticks[0][0]
        cur_lbl = raw_ticks[0][1]
        for t, lbl in raw_ticks[1:]:
            if lbl != cur_lbl:
                gantt.append((start_t, t, cur_lbl))
                start_t = t
                cur_lbl = lbl
        gantt.append((start_t, raw_ticks[-1][0] + 1, cur_lbl))

    switches = 0
    prev_proc: Optional[str] = None
    for _, _, lbl in gantt:
        if lbl != "IDLE":
            if prev_proc is not None and lbl != prev_proc:
                switches += 1
            prev_proc = lbl

    total_ticks = tick if tick > 0 else 1
    busy_ticks = sum(1 for _, lbl in raw_ticks if lbl != "IDLE")
    cpu_util = (busy_ticks / total_ticks) * 100.0
    throughput = n / total_ticks

    metrics: Dict[int, dict] = {}
    wts, tats, rts = [], [], []
    for p in sorted(procs, key=lambda item: item.pid):
        ct = p.finish_time if p.finish_time is not None else tick
        tat = ct - p.arrival
        wt = tat - p.burst
        rt = (p.first_run_time if p.first_run_time is not None else ct) - p.arrival
        metrics[p.pid] = {"name": p.name, "ct": ct, "tat": tat, "wt": wt, "rt": rt}
        wts.append(wt)
        tats.append(tat)
        rts.append(rt)

    return ScheduleResult(
        algo=algo,
        quantum=quantum,
        gantt=gantt,
        metrics=metrics,
        avg_wt=sum(wts) / n,
        avg_tat=sum(tats) / n,
        avg_rt=sum(rts) / n,
        cpu_util=cpu_util,
        throughput=throughput,
        switches=switches,
    )


def format_schedule_output(res: ScheduleResult) -> str:
    gantt_str = " ".join(f"[{a}-{lbl}-{b}]" for a, b, lbl in res.gantt)
    lines = [f"GANTT: {gantt_str}", "PID CT TAT WT RT"]
    for pid, m in res.metrics.items():
        lines.append(f"P{pid} {m['ct']} {m['tat']} {m['wt']} {m['rt']}")
    lines.append(
        f"AVG_WT={res.avg_wt:.2f} AVG_TAT={res.avg_tat:.2f} AVG_RT={res.avg_rt:.2f} "
        f"CPU_UTIL={res.cpu_util:.2f}% THROUGHPUT={res.throughput:.2f} SWITCHES={res.switches}"
    )
    return "\n".join(lines)