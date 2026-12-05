from dataclasses import dataclass
from typing import Optional

VALID_STATES = {"NEW", "READY", "RUNNING", "WAITING", "TERMINATED"}


@dataclass
class PCB:
    """Process Control Block tracking process lifecycle and timing."""
    pid: int
    name: str
    state: str
    arrival: int
    burst: int
    remaining: int
    priority: int
    first_run_time: Optional[int] = None
    finish_time: Optional[int] = None

    def __post_init__(self) -> None:
        if self.state not in VALID_STATES:
            raise ValueError(f"Invalid state: {self.state}")
        if self.arrival < 0 or self.burst <= 0:
            raise ValueError("Arrival must be non-negative and burst must be positive")
        if self.remaining < 0 or self.remaining > self.burst:
            raise ValueError("Remaining time must be between 0 and burst")
        if self.priority < 0:
            raise ValueError("Priority must be non-negative")