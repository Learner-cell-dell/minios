import csv
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List


def _read_status_switches(pid: int) -> tuple[int, int]:
    vol = 0
    nonvol = 0
    path = Path(f"/proc/{pid}/status")
    if path.is_file():
        try:
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("voluntary_ctxt_switches:"):
                    vol = int(line.split(":", 1)[1].strip())
                elif line.startswith("nonvoluntary_ctxt_switches:"):
                    nonvol = int(line.split(":", 1)[1].strip())
        except (OSError, ValueError):
            pass
    return vol, nonvol


def _read_stat_times(pid: int) -> tuple[float, float]:
    clk_tck = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
    path = Path(f"/proc/{pid}/stat")
    if path.is_file():
        try:
            raw = path.read_text(encoding="utf-8", errors="ignore")
            r_paren = raw.rfind(")")
            if r_paren != -1:
                fields = raw[r_paren + 2 :].split()
                if len(fields) > 12:
                    return int(fields[11]) / clk_tck, int(fields[12]) / clk_tck
        except (OSError, ValueError, ZeroDivisionError):
            pass
    return 0.0, 0.0


def _cpu_work() -> None:
    acc = 0
    for i in range(1, 1_500_000):
        acc += (i * 2654435761) % 1000003


def _io_work(scratch: Path) -> None:
    for _ in range(250):
        with scratch.open("w", encoding="utf-8") as fh:
            fh.write("x" * 4096)
        with scratch.open("r", encoding="utf-8") as fh:
            _ = fh.read()
        time.sleep(0.001)


def run_probe(results_dir: str = "results") -> str:
    # Lecture 3, 4, 7: Linux scheduler probe across CPU vs I/O workloads and nice values.
    if not results_dir or not results_dir.strip():
        raise ValueError("results_dir must be a non-empty path")
    out_dir = Path(results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "probe.csv"
    sys_path = out_dir / "system.txt"

    jobs: List[tuple[str, int]] = [("cpu", n) for n in (0, 5, 10)] + [("io", n) for n in (0, 5, 10)]
    rows: List[Dict[str, object]] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        for idx, (kind, nice_val) in enumerate(jobs):
            scratch = tmp_path / f"job_{idx}.dat"
            t0 = time.perf_counter()
            pid = os.fork()
            if pid == 0:
                exit_code = 0
                try:
                    try:
                        os.nice(nice_val)
                    except OSError:
                        pass
                    if kind == "cpu":
                        _cpu_work()
                    else:
                        _io_work(scratch)
                except Exception:
                    exit_code = 1
                os._exit(exit_code)

            subprocess.run(
                ["taskset", "-pc", "0", str(pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )

            vol, nonvol = _read_status_switches(pid)
            utime, stime = _read_stat_times(pid)
            _, status = os.waitpid(pid, 0)
            wall = time.perf_counter() - t0

            rows.append({
                "pid": pid,
                "workload_type": kind,
                "nice": nice_val,
                "exit_status": os.WEXITSTATUS(status) if os.WIFEXITED(status) else -1,
                "voluntary_ctxt_switches": vol,
                "nonvoluntary_ctxt_switches": nonvol,
                "utime_s": round(utime, 6),
                "stime_s": round(stime, 6),
                "wall_s": round(wall, 6),
            })

    cols = [
        "pid", "workload_type", "nice", "exit_status",
        "voluntary_ctxt_switches", "nonvoluntary_ctxt_switches",
        "utime_s", "stime_s", "wall_s",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()
        writer.writerows(rows)

    sys_parts = []
    for cmd in [["uname", "-r"], ["ps", "-eo", "pid,ni,pri,stat,comm"], ["pstree", "-p"]]:
        try:
            cp = subprocess.run(cmd, capture_output=True, text=True, check=False)
            sys_parts.append(f"$ {' '.join(cmd)}\n{cp.stdout}{cp.stderr}")
        except FileNotFoundError as exc:
            sys_parts.append(f"$ {' '.join(cmd)}\nERR: {exc}")
    sys_path.write_text("\n".join(sys_parts), encoding="utf-8")

    summary = [f"PROBE SAVED -> {csv_path} & {sys_path}", "TYPE  NICE  VOL   NONVOL  WALL_S"]
    for r in rows:
        summary.append(
            f"{str(r['workload_type']):<4}  {str(r['nice']):<4}  "
            f"{str(r['voluntary_ctxt_switches']):<5}  {str(r['nonvoluntary_ctxt_switches']):<8}  "
            f"{r['wall_s']}"
        )
    return "\n".join(summary)
