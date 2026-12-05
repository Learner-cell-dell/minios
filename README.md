# MiniOS Simulator & Linux Probe

## Overview

MiniOS is an interactive operating systems simulator and Linux scheduler probe in Python covering process control blocks (`pcb`), CPU scheduling (`scheduler`), Banker's deadlock avoidance (`banker`), contiguous allocation and paging (`memory`), concurrency primitives (`sync_lab`), shell and CLI execution (`shell`, `__main__`), benchmarking (`bench`), and Linux `/proc` profiling (`probe`).

## CLI & Verification Commands

- Interactive shell: `python3 -m minios --seed 42`
- Script mode: `python3 -m minios --script path/to/script.txt`
- Unit tests: `python3 -m unittest discover -s tests -v` (or `python3 -m pytest -v`)
- Benchmark analysis & plots: `python3 analysis.py`

## Shell Commands

- Process & shell control: `help`, `load <file>`, `ps`, `spawn <name> <arrival> <burst> <priority>`, `kill <pid>`, `reset`, `exit`
- CPU scheduling: `sched <algo> [quantum]` (`fcfs`, `sjf`, `srtf`, `rr`, `priority`)
- Synchronization lab: `sync <problem> [threads] [seconds]` (`bounded-buffer`, `race`, `philosophers`)
- Deadlock avoidance: `bankers <file>`, `request <pid> <r1 r2 ...>`
- Memory & paging: `mem init <KB>`, `malloc <pid> <KB> <first|best|worst>`, `free <pid>`, `mem`, `pagesize <bytes>`, `pagetable <pid> <f0 f1 f2 ...>`, `translate <pid> <logical>`
- Linux probe & benchmarks: `probe`, `bench`

## Key Results

- **Scheduling Policies (`bench.csv`)**: Across 270 runs (`99.36%` mean CPU utilization, `0.16` mean throughput), `srtf` (`212.37` mean waiting time, `210.34` response time) and `sjf` (`213.20` mean waiting time) achieve the lowest waiting and turnaround times, while `rr` (`q=1` to `q=16`) trades higher context switches (`638.57` down to `73.47` mean switches) against lower response time (`20.96` ticks at `q=1`).
- **Synchronization (`sync_lab`)**: Bounded-buffer semaphores and mutexes coordinate producers and consumers, mutex locking eliminates lost counter updates under concurrency, and asymmetric fork ordering prevents deadlock in dining philosophers.
- **Linux `/proc` Probe (`probe.csv` & `system.txt`)**: On WSL2 kernel `6.18.33.2-microsoft-standard-WSL2` with `taskset -pc 0`, `cpu` tasks (`nice` `0, 5, 10`) averaged `0.162006 s` wall time with `0` voluntary and `1` non-voluntary switch, while `io` tasks averaged `0.383504 s` wall time and `1.666667` voluntary switches.

## Known Limitations

- `secret.csv` was not present in the repository at report compilation time; `load <file>` supports loading any external workload CSV when provided.
- Separate `crA` and `crB` change-request prompts and Git tags were not present in the shared project materials; recent commits document validation, `/proc` hardening, test additions, and documentation updates.
- Scheduling simulation uses deterministic discrete integer ticks rather than wall-clock kernel threads, and `probe.py` runs under WSL2 pinned to CPU core `0` (`taskset -pc 0`).