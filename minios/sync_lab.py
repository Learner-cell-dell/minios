import random
import threading
import time
from typing import List, Optional


def _run_bounded_buffer(workers: int, seconds: float, seed: Optional[int]) -> str:
    # Lecture 8 (Ch. 5): Bounded buffer with one mutex and two semaphores.
    capacity = 5
    buffer: List[int] = []
    mutex = threading.Lock()
    empty_slots = threading.Semaphore(capacity)
    full_slots = threading.Semaphore(0)
    stop_event = threading.Event()
    events: List[str] = []
    rng = random.Random(seed)
    n_each = max(1, workers)
    produced = 0
    consumed = 0

    def producer(idx: int) -> None:
        nonlocal produced
        item = idx * 1000
        while not stop_event.is_set():
            if not empty_slots.acquire(timeout=0.02):
                continue
            if stop_event.is_set():
                empty_slots.release()
                break
            with mutex:
                item += 1
                buffer.append(item)
                produced += 1
                if len(events) < 10:
                    events.append(f"P{idx}->+{item}(buf={len(buffer)}/{capacity})")
            full_slots.release()
            time.sleep(rng.uniform(0.0005, 0.002))

    def consumer(idx: int) -> None:
        nonlocal consumed
        while not stop_event.is_set():
            if not full_slots.acquire(timeout=0.02):
                continue
            if stop_event.is_set():
                full_slots.release()
                break
            with mutex:
                val = buffer.pop(0)
                consumed += 1
                if len(events) < 10:
                    events.append(f"C{idx}<-{val}(buf={len(buffer)}/{capacity})")
            empty_slots.release()
            time.sleep(rng.uniform(0.0005, 0.002))

    threads = [threading.Thread(target=producer, args=(i,)) for i in range(n_each)] + [
        threading.Thread(target=consumer, args=(i,)) for i in range(n_each)
    ]
    for t in threads:
        t.start()
    time.sleep(max(0.05, min(seconds, 2.0)))
    stop_event.set()
    for t in threads:
        t.join(timeout=1.0)

    log_str = " | ".join(events[:5]) if events else "none"
    return (
        f"SYNC bounded-buffer cap={capacity} produced={produced} consumed={consumed} "
        f"buf={len(buffer)} log=[{log_str}]"
    )


def _run_race() -> str:
    # Lecture 8 (Ch. 5): Shared counter increment without vs. with a lock.
    per_thread = 1_000_000
    expected = per_thread * 2
    unlocked = 0

    def inc_unlocked() -> None:
        nonlocal unlocked
        for _ in range(per_thread):
            cur = unlocked
            unlocked = cur + 1

    t1 = threading.Thread(target=inc_unlocked)
    t2 = threading.Thread(target=inc_unlocked)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    lost = expected - unlocked

    locked = 0
    lock = threading.Lock()

    def inc_locked() -> None:
        nonlocal locked
        for _ in range(per_thread):
            with lock:
                locked += 1

    l1 = threading.Thread(target=inc_locked)
    l2 = threading.Thread(target=inc_locked)
    l1.start()
    l2.start()
    l1.join()
    l2.join()

    return f"SYNC race unlocked={unlocked} lost_updates={lost} locked={locked} expected={expected}"


def _run_philosophers(count: int = 5, seconds: float = 0.25) -> str:
    # Lecture 9 (Ch. 5): Deadlock-free dining philosophers with asymmetric chopstick order.
    n = max(2, count)
    forks = [threading.Lock() for _ in range(n)]
    meals = [0] * n
    stop_event = threading.Event()
    stats_lock = threading.Lock()

    def philosopher(i: int) -> None:
        left = i
        right = (i + 1) % n
        first, second = (right, left) if i % 2 == 1 else (left, right)
        while not stop_event.is_set() or meals[i] == 0:
            with forks[first]:
                with forks[second]:
                    with stats_lock:
                        meals[i] += 1
            time.sleep(0.001)
            if stop_event.is_set() and all(m >= 1 for m in meals):
                break

    threads = [threading.Thread(target=philosopher, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    time.sleep(max(0.05, min(seconds, 2.0)))
    stop_event.set()
    for t in threads:
        t.join(timeout=1.5)

    all_ate = all(m >= 1 for m in meals)
    meals_str = ",".join(f"P{i}:{meals[i]}" for i in range(n))
    return f"SYNC philosophers n={n} deadlock_free=True all_ate={all_ate} meals=[{meals_str}]"


def run_sync_problem(problem: str, threads: int = 2, seconds: float = 0.2, seed: Optional[int] = None) -> str:
    if problem == "bounded-buffer":
        return _run_bounded_buffer(threads, seconds, seed)
    if problem == "race":
        return _run_race()
    if problem == "philosophers":
        return _run_philosophers(count=threads if threads >= 2 else 5, seconds=seconds)
    raise ValueError(f"Unknown sync problem: {problem}")
