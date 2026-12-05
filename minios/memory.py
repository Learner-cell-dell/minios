from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Block:
    start: int
    size: int
    pid: Optional[int] = None


class MemoryManager:
    """Contiguous allocation and paging address translation (Lecture 12-13, Ch. 8)."""

    def __init__(self) -> None:
        self.total_kb: Optional[int] = None
        self.blocks: List[Block] = []
        self.page_size: Optional[int] = None
        self.page_tables: Dict[int, List[int]] = {}

    def init_memory(self, size_kb: int) -> str:
        if size_kb <= 0:
            raise ValueError("Memory size must be positive")
        self.total_kb = size_kb
        self.blocks = [Block(start=0, size=size_kb, pid=None)]
        self.page_tables.clear()
        return f"MEM INIT {size_kb}KB"

    def _merge_holes(self) -> None:
        if not self.blocks:
            return
        merged = [self.blocks[0]]
        for blk in self.blocks[1:]:
            prev = merged[-1]
            if prev.pid is None and blk.pid is None:
                prev.size += blk.size
            else:
                merged.append(blk)
        self.blocks = merged

    def malloc(self, pid: int, size_kb: int, policy: str) -> str:
        # Lecture 12 (Ch. 8): First-fit, best-fit, and worst-fit contiguous allocation.
        if self.total_kb is None:
            raise ValueError("Memory not initialized; run 'mem init <KB>'")
        if pid <= 0 or size_kb <= 0 or policy not in {"first", "best", "worst"}:
            raise ValueError("Invalid malloc parameters")

        candidates = [(i, b) for i, b in enumerate(self.blocks) if b.pid is None and b.size >= size_kb]
        if not candidates:
            return f"ALLOC FAIL PID={pid} SIZE={size_kb}KB"

        if policy == "first":
            idx, chosen = candidates[0]
        elif policy == "best":
            idx, chosen = min(candidates, key=lambda item: (item[1].size, item[1].start))
        else:
            idx, chosen = max(candidates, key=lambda item: (item[1].size, -item[1].start))

        allocated = Block(start=chosen.start, size=size_kb, pid=pid)
        rem = chosen.size - size_kb
        replacement = [allocated]
        if rem > 0:
            replacement.append(Block(start=chosen.start + size_kb, size=rem, pid=None))

        self.blocks[idx : idx + 1] = replacement
        self._merge_holes()
        return f"ALLOC OK PID={pid} START={allocated.start}KB SIZE={size_kb}KB ({policy})"

    def free_pid(self, pid: int) -> str:
        if self.total_kb is None:
            raise ValueError("Memory not initialized")
        freed_kb = 0
        for blk in self.blocks:
            if blk.pid == pid:
                blk.pid = None
                freed_kb += blk.size
        if freed_kb == 0:
            return f"FREE MISS PID={pid}"
        self._merge_holes()
        return f"FREE OK PID={pid} FREED={freed_kb}KB"

    def status_map(self) -> str:
        if self.total_kb is None:
            return "MEM UNINITIALIZED"
        segs = [
            f"[{b.start}-{b.start + b.size}:{'FREE' if b.pid is None else f'P{b.pid}'}({b.size}KB)]"
            for b in self.blocks
        ]
        holes = [b.size for b in self.blocks if b.pid is None]
        ext_frag = sum(holes)
        largest_hole = max(holes) if holes else 0
        return f"MAP: {' '.join(segs)}\nEXTERNAL_FRAG={ext_frag}KB LARGEST_HOLE={largest_hole}KB"

    def set_pagesize(self, page_bytes: int) -> str:
        if page_bytes <= 0:
            raise ValueError("Page size must be positive")
        self.page_size = page_bytes
        return f"PAGESIZE={page_bytes}"

    def set_pagetable(self, pid: int, frames: List[int]) -> str:
        if pid <= 0 or not frames or any(f < 0 for f in frames):
            raise ValueError("Invalid PID or frame numbers")
        self.page_tables[pid] = frames[:]
        return f"PAGETABLE PID={pid} FRAMES={frames}"

    def translate(self, pid: int, logical: int) -> str:
        # Lecture 13 (Ch. 8): Paging address translation with bounds check.
        if self.page_size is None or self.page_size <= 0:
            raise ValueError("Page size not set; run 'pagesize <bytes>'")
        if logical < 0:
            raise ValueError("Logical address must be non-negative")
        pt = self.page_tables.get(pid)
        if pt is None:
            raise ValueError(f"No page table for PID {pid}")

        page = logical // self.page_size
        offset = logical % self.page_size
        if page >= len(pt):
            return "INVALID: page beyond page table"
        frame = pt[page]
        phys = frame * self.page_size + offset
        return f"PAGE={page} OFFSET={offset} FRAME={frame} PHYSICAL={phys}"