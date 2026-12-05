import csv
import random
from pathlib import Path
from typing import List

from minios.pcb import PCB
from minios.scheduler import run_schedule


def generate_workload(kind: str, seed: int, count: int = 50) -> List[PCB]:
    # Lecture 7 (Ch. 6): Generates seeded workloads across three profiles.
    if count <= 0:
        raise ValueError("Process count must be positive")
    profile = kind.lower()
    rng = random.Random(seed)
    procs: List[PCB] = []
    arrival = 0
    for pid in range(1, count + 1):
        arrival += rng.randint(0, 2)
        prio = rng.randint(1, 5)
        if profile == "cpu_heavy":
            burst = rng.randint(15, 40)
        elif profile == "interactive":
            burst = rng.randint(1, 5)
        elif profile == "mixed":
            burst = rng.randint(1, 5) if rng.random() < 0.8 else rng.randint(15, 35)
        else:
            raise ValueError(f"Unknown workload kind: {kind}")
        procs.append(
            PCB(
                pid=pid,
                name=f"P{pid}",
                state="NEW",
                arrival=arrival,
                burst=burst,
                remaining=burst,
                priority=prio,
            )
        )
    return procs


def run_benchmarks(seeds: int = 10, base_seed: int = 100, out_csv: str = "results/bench.csv") -> str:
    # Lecture 7 (Ch. 6): Runs full algorithm and RR quantum benchmark sweep.
    if seeds <= 0:
        raise ValueError("Seeds must be positive")
    n_seeds = max(10, seeds)
    out_path = Path(out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    workloads = ["cpu_heavy", "interactive", "mixed"]
    algos = ["fcfs", "sjf", "srtf", "priority"]
    quanta = [1, 2, 4, 8, 16]

    cols = [
        "workload", "seed", "algo", "quantum",
        "avg_wt", "avg_tat", "avg_rt", "cpu_util", "throughput", "switches",
    ]
    rows_written = 0

    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()

        for w_idx, kind in enumerate(workloads):
            for s_idx in range(n_seeds):
                seed = base_seed + w_idx * 1000 + s_idx
                procs = generate_workload(kind, seed=seed, count=50)

                for algo in algos:
                    res = run_schedule(procs, algo, quantum=None)
                    writer.writerow({
                        "workload": kind,
                        "seed": seed,
                        "algo": algo,
                        "quantum": "",
                        "avg_wt": f"{res.avg_wt:.4f}",
                        "avg_tat": f"{res.avg_tat:.4f}",
                        "avg_rt": f"{res.avg_rt:.4f}",
                        "cpu_util": f"{res.cpu_util:.4f}",
                        "throughput": f"{res.throughput:.4f}",
                        "switches": res.switches,
                    })
                    rows_written += 1

                for q in quanta:
                    res = run_schedule(procs, "rr", quantum=q)
                    writer.writerow({
                        "workload": kind,
                        "seed": seed,
                        "algo": "rr",
                        "quantum": q,
                        "avg_wt": f"{res.avg_wt:.4f}",
                        "avg_tat": f"{res.avg_tat:.4f}",
                        "avg_rt": f"{res.avg_rt:.4f}",
                        "cpu_util": f"{res.cpu_util:.4f}",
                        "throughput": f"{res.throughput:.4f}",
                        "switches": res.switches,
                    })
                    rows_written += 1

    return f"BENCHMARK COMPLETE -> {out_path} ({rows_written} rows)"
