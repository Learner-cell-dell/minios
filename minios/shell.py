import csv
import random
from pathlib import Path
from typing import Dict, List, Optional, TextIO

from minios.banker import BankerEngine
from minios.bench import run_benchmarks
from minios.memory import MemoryManager
from minios.pcb import PCB
from minios.probe import run_probe
from minios.scheduler import format_schedule_output, run_schedule
from minios.sync_lab import run_sync_problem


class MiniOSError(Exception):
    """Error formatted as ERR <code>: <message>."""
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def __str__(self) -> str:
        return f"ERR {self.code}: {self.message}"


class MiniOSShell:
    """Interactive shell and process table manager (Lecture 4, Ch. 3)."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.processes: Dict[int, PCB] = {}
        self.next_pid: int = 1
        self.current_tick: int = 0
        self.banker = BankerEngine()
        self.memory = MemoryManager()

    def reset(self) -> None:
        self.processes.clear()
        self.next_pid = 1
        self.current_tick = 0
        self.rng = random.Random(self.seed)
        self.banker = BankerEngine()
        self.memory = MemoryManager()

    def spawn(self, name: str, arrival: int, burst: int, priority: int) -> PCB:
        if not name or arrival < 0 or burst <= 0 or priority < 0:
            raise MiniOSError("BAD_ARG", "Invalid spawn arguments")
        pid = self.next_pid
        self.next_pid += 1
        state = "READY" if arrival <= self.current_tick else "NEW"
        pcb = PCB(pid, name, state, arrival, burst, burst, priority)
        self.processes[pid] = pcb
        return pcb

    def kill(self, pid: int) -> PCB:
        if pid not in self.processes:
            raise MiniOSError("NO_PID", f"Unknown PID {pid}")
        pcb = self.processes[pid]
        if pcb.state != "TERMINATED":
            pcb.state = "TERMINATED"
            pcb.remaining = 0
            if pcb.finish_time is None:
                pcb.finish_time = self.current_tick
        return pcb

    def load_workload(self, file_path: str) -> int:
        # Lecture 4 (Ch. 3): Loads CSV rows into PCB records for the process table.
        path = Path(file_path)
        if not path.is_file():
            raise MiniOSError("NO_FILE", f"File not found: {file_path}")
        loaded: List[PCB] = []
        try:
            with path.open("r", newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                req = {"pid", "name", "arrival", "burst", "priority"}
                if not reader.fieldnames or not req.issubset({c.strip() for c in reader.fieldnames}):
                    raise MiniOSError("BAD_HEADER", "Missing required CSV columns")
                for row in reader:
                    pid = int(row["pid"].strip())
                    name = row["name"].strip()
                    arrival = int(row["arrival"].strip())
                    burst = int(row["burst"].strip())
                    priority = int(row["priority"].strip())
                    if pid <= 0 or not name or arrival < 0 or burst <= 0 or priority < 0:
                        raise MiniOSError("BAD_ROW", f"Invalid row for PID {pid}")
                    state = "READY" if arrival <= self.current_tick else "NEW"
                    loaded.append(PCB(pid, name, state, arrival, burst, burst, priority))
        except MiniOSError:
            raise
        except Exception as exc:
            raise MiniOSError("CSV_ERR", str(exc)) from exc

        self.reset()
        for pcb in loaded:
            if pcb.pid in self.processes:
                raise MiniOSError("DUP_PID", f"Duplicate PID {pcb.pid}")
            self.processes[pcb.pid] = pcb
        if self.processes:
            self.next_pid = max(self.processes.keys()) + 1
        return len(loaded)

    def format_ps(self) -> str:
        # Lecture 4 (Ch. 3): Formats PCB table columns for active and completed processes.
        headers = ["PID", "NAME", "STATE", "ARR", "BURST", "REM", "PRIO", "FIRST", "FINISH"]
        rows = [
            [
                str(p.pid), p.name, p.state, str(p.arrival), str(p.burst),
                str(p.remaining), str(p.priority),
                "-" if p.first_run_time is None else str(p.first_run_time),
                "-" if p.finish_time is None else str(p.finish_time),
            ]
            for p in sorted(self.processes.values(), key=lambda x: x.pid)
        ]
        widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)] if rows else [len(h) for h in headers]
        fmt = "  ".join(f"{{:<{w}}}" for w in widths)
        lines = [fmt.format(*headers), fmt.format(*["-" * w for w in widths])]
        for r in rows:
            lines.append(fmt.format(*r))
        return "\n".join(lines)

    def execute_line(self, line: str) -> tuple[bool, Optional[str]]:
        # Lecture 4 (Ch. 3): Parses shell input and prints ERR <code>: <message> on errors.
        s = line.strip()
        if not s or s.startswith("#"):
            return True, None
        parts = s.split()
        cmd = parts[0].lower()
        args = parts[1:]

        try:
            if cmd == "help":
                return True, (
                    "Commands: help | load <file> | ps | spawn <name> <arr> <burst> <prio> | "
                    "kill <pid> | reset | exit | sched <algo> [quantum] | "
                    "sync <problem> [threads] [seconds] | bankers <file> | request <pid> <r...> | "
                    "mem init <KB> | malloc <pid> <KB> <first|best|worst> | free <pid> | mem | "
                    "pagesize <bytes> | pagetable <pid> <f...> | translate <pid> <logical> | "
                    "probe | bench [seeds]"
                )
            if cmd == "exit":
                return False, None
            if cmd == "reset":
                self.reset()
                return True, "RESET OK"
            if cmd == "ps":
                return True, self.format_ps()
            if cmd == "load":
                if len(args) != 1:
                    raise MiniOSError("BAD_ARGS", "Usage: load <file>")
                return True, f"LOADED {self.load_workload(args[0])}"
            if cmd == "spawn":
                if len(args) != 4:
                    raise MiniOSError("BAD_ARGS", "Usage: spawn <name> <arrival> <burst> <priority>")
                pcb = self.spawn(args[0], int(args[1]), int(args[2]), int(args[3]))
                return True, f"SPAWNED PID={pcb.pid}"
            if cmd == "kill":
                if len(args) != 1:
                    raise MiniOSError("BAD_ARGS", "Usage: kill <pid>")
                pcb = self.kill(int(args[0]))
                return True, f"KILLED PID={pcb.pid}"
            if cmd == "sched":
                if not args or len(args) > 2:
                    raise MiniOSError("BAD_ARGS", "Usage: sched <algo> [quantum]")
                if not self.processes:
                    raise MiniOSError("NO_PROCS", "No processes loaded")
                q = int(args[1]) if len(args) == 2 else None
                res = run_schedule(list(self.processes.values()), args[0].lower(), q)
                return True, format_schedule_output(res)
            if cmd == "sync":
                if not args:
                    raise MiniOSError("BAD_ARGS", "Usage: sync <problem> [threads] [seconds]")
                threads = int(args[1]) if len(args) >= 2 else 2
                seconds = float(args[2]) if len(args) >= 3 else 0.2
                if threads <= 0 or seconds <= 0:
                    raise MiniOSError("BAD_VALUE", "Threads and seconds must be positive")
                return True, run_sync_problem(args[0].lower(), threads=threads, seconds=seconds, seed=self.seed)
            if cmd == "bankers":
                if len(args) != 1:
                    raise MiniOSError("BAD_ARGS", "Usage: bankers <file>")
                return True, self.banker.load_and_check(args[0])
            if cmd == "request":
                if len(args) < 2:
                    raise MiniOSError("BAD_ARGS", "Usage: request <pid> <r1 r2 ...>")
                return True, self.banker.handle_request(int(args[0]), [int(x) for x in args[1:]])
            if cmd == "mem":
                if args and args[0].lower() == "init":
                    if len(args) != 2:
                        raise MiniOSError("BAD_ARGS", "Usage: mem init <KB>")
                    return True, self.memory.init_memory(int(args[1]))
                if not args:
                    return True, self.memory.status_map()
                raise MiniOSError("BAD_ARGS", "Usage: mem or mem init <KB>")
            if cmd == "malloc":
                if len(args) != 4:
                    raise MiniOSError("BAD_ARGS", "Usage: malloc <pid> <KB> <first|best|worst>")
                return True, self.memory.malloc(int(args[0]), int(args[1]), args[2].lower())
            if cmd == "free":
                if len(args) != 1:
                    raise MiniOSError("BAD_ARGS", "Usage: free <pid>")
                return True, self.memory.free_pid(int(args[0]))
            if cmd == "pagesize":
                if len(args) != 1:
                    raise MiniOSError("BAD_ARGS", "Usage: pagesize <bytes>")
                return True, self.memory.set_pagesize(int(args[0]))
            if cmd == "pagetable":
                if len(args) < 2:
                    raise MiniOSError("BAD_ARGS", "Usage: pagetable <pid> <f0 f1 f2 ...>")
                return True, self.memory.set_pagetable(int(args[0]), [int(x) for x in args[1:]])
            if cmd == "translate":
                if len(args) != 2:
                    raise MiniOSError("BAD_ARGS", "Usage: translate <pid> <logical>")
                return True, self.memory.translate(int(args[0]), int(args[1]))
            if cmd == "probe":
                return True, run_probe()
            if cmd == "bench":
                seeds = int(args[0]) if args else 10
                if seeds <= 0:
                    raise MiniOSError("BAD_VALUE", "Seeds must be positive")
                base = self.seed if self.seed is not None else 100
                return True, run_benchmarks(seeds=seeds, base_seed=base)

            raise MiniOSError("UNKNOWN_CMD", f"Unknown command: {parts[0]}")
        except MiniOSError as err:
            return True, str(err)
        except ValueError as exc:
            return True, str(MiniOSError("BAD_VALUE", str(exc)))
        except Exception as exc:
            return True, str(MiniOSError("RUNTIME_ERR", str(exc)))

    def run_stream(self, stream: TextIO, interactive: bool = False) -> None:
        while True:
            if interactive:
                print("minios> ", end="", flush=True)
            line = stream.readline()
            if line == "":
                break
            keep_going, out = self.execute_line(line)
            if out is not None:
                print(out)
            if not keep_going:
                break