from pathlib import Path
from typing import List, Optional, Tuple


class BankerEngine:
    """Banker's algorithm safety and resource request engine (Lecture 10-11, Ch. 7)."""

    def __init__(self) -> None:
        self.available: List[int] = []
        self.allocation: List[List[int]] = []
        self.max_demand: List[List[int]] = []
        self.need: List[List[int]] = []

    def load_file(self, file_path: str) -> None:
        # Lecture 10 (Ch. 7): Parses available, allocation, and max matrices and computes Need.
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Banker file not found: {file_path}")

        avail: Optional[List[int]] = None
        alloc: List[List[int]] = []
        mx: List[List[int]] = []
        section: Optional[str] = None

        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            tokens = line.split()
            head = tokens[0].lower()
            if head == "available":
                avail = [int(x) for x in tokens[1:]]
                section = None
                continue
            if head == "allocation":
                section = "alloc"
                continue
            if head == "max":
                section = "max"
                continue
            row = [int(x) for x in tokens]
            if section == "alloc":
                alloc.append(row)
            elif section == "max":
                mx.append(row)

        if avail is None or not alloc or len(alloc) != len(mx):
            raise ValueError("Invalid Banker input format")

        n, m = len(alloc), len(avail)
        if n <= 0 or m <= 0:
            raise ValueError("Banker matrices must be non-empty")
        if any(x < 0 for x in avail):
            raise ValueError("Available resources must be non-negative")

        need: List[List[int]] = []
        for i in range(n):
            if len(alloc[i]) != m or len(mx[i]) != m:
                raise ValueError("Matrix column count mismatch")
            if any(x < 0 for x in alloc[i]) or any(x < 0 for x in mx[i]):
                raise ValueError(f"Negative resource value for P{i}")
            need_row = [mx[i][j] - alloc[i][j] for j in range(m)]
            if any(v < 0 for v in need_row):
                raise ValueError(f"Allocation exceeds max for P{i}")
            need.append(need_row)

        self.available = avail
        self.allocation = alloc
        self.max_demand = mx
        self.need = need

    def is_safe(self, avail: List[int], alloc: List[List[int]], need: List[List[int]]) -> Tuple[bool, List[str]]:
        # Lecture 10 (Ch. 7): Safety check finding a safe execution sequence.
        n, m = len(alloc), len(avail)
        work = avail[:]
        finish = [False] * n
        seq: List[str] = []

        while len(seq) < n:
            progressed = False
            for i in range(n):
                if not finish[i] and all(need[i][j] <= work[j] for j in range(m)):
                    for j in range(m):
                        work[j] += alloc[i][j]
                    finish[i] = True
                    seq.append(f"P{i}")
                    progressed = True
            if not progressed:
                return False, []
        return True, seq

    def load_and_check(self, file_path: str) -> str:
        self.load_file(file_path)
        safe, seq = self.is_safe(self.available, self.allocation, self.need)
        lines = ["NEED:"] + [" ".join(str(x) for x in row) for row in self.need]
        lines.append(f"SAFE: {', '.join(seq)}" if safe else "UNSAFE")
        return "\n".join(lines)

    def handle_request(self, pid: int, req: List[int]) -> str:
        # Lecture 11 (Ch. 7): Resource-request validation and safety check.
        if not self.available or pid < 0 or pid >= len(self.allocation):
            raise ValueError("Invalid PID or Banker state not loaded")
        m = len(self.available)
        if len(req) != m or any(x < 0 for x in req):
            raise ValueError("Invalid resource request vector")

        if any(req[j] > self.need[pid][j] for j in range(m)):
            return "DENIED (exceeds need)"
        if any(req[j] > self.available[j] for j in range(m)):
            return "DENIED (insufficient available)"

        cand_avail = [self.available[j] - req[j] for j in range(m)]
        cand_alloc = [row[:] for row in self.allocation]
        cand_need = [row[:] for row in self.need]
        for j in range(m):
            cand_alloc[pid][j] += req[j]
            cand_need[pid][j] -= req[j]

        safe, _ = self.is_safe(cand_avail, cand_alloc, cand_need)
        if not safe:
            return "DENIED (unsafe state)"

        self.available = cand_avail
        self.allocation = cand_alloc
        self.need = cand_need
        return "GRANTED"