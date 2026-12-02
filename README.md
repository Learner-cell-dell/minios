# MiniOS

MiniOS is an interactive operating systems simulator and Linux scheduler probe built in Python using the standard library (`pcb`, `shell`, `scheduler`, `sync_lab`, `banker`, `memory`, `probe`, `bench`), with `pandas` and `matplotlib` for benchmark analysis and plotting.

## Setup & Usage

- Run unit tests: `python3 -m pytest -v`
- Run CLI: `python3 -m minios --seed 42`
- Generate plots: `python3 analysis.py`

## Key Findings

- Pre-emptive `srtf` and short-quantum `rr` reduce waiting and response time on short/mixed bursts compared to `fcfs`, while small quanta increase context switches.
- Mutex locking prevents lost updates in concurrent counter increments, and asymmetric fork ordering avoids deadlock in dining philosophers.
- Under `taskset -c 0`, I/O-bound tasks show voluntary context switches and longer wall time than CPU-bound tasks.
