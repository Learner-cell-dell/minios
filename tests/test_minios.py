import unittest
from minios.banker import BankerEngine
from minios.memory import MemoryManager
from minios.pcb import PCB
from minios.scheduler import run_schedule
from minios.shell import MiniOSShell


class MiniOSTests(unittest.TestCase):
    def _sample(self):
        return [
            PCB(1, "P1", "NEW", 0, 5, 5, 2),
            PCB(2, "P2", "NEW", 1, 3, 3, 1),
            PCB(3, "P3", "NEW", 2, 8, 8, 4),
            PCB(4, "P4", "NEW", 3, 6, 6, 3),
        ]

    def test_fcfs_sample(self):
        res = run_schedule(self._sample(), "fcfs")
        self.assertAlmostEqual(res.avg_wt, 5.75, places=2)
        self.assertAlmostEqual(res.avg_tat, 11.25, places=2)
        self.assertAlmostEqual(res.avg_rt, 5.75, places=2)
        self.assertEqual(res.switches, 3)

    def test_sjf_sample(self):
        res = run_schedule(self._sample(), "sjf")
        self.assertAlmostEqual(res.avg_wt, 5.25, places=2)
        self.assertAlmostEqual(res.avg_tat, 10.75, places=2)
        self.assertAlmostEqual(res.avg_rt, 5.25, places=2)
        self.assertEqual(res.switches, 3)

    def test_srtf_sample(self):
        res = run_schedule(self._sample(), "srtf")
        self.assertAlmostEqual(res.avg_wt, 5.00, places=2)
        self.assertAlmostEqual(res.avg_tat, 10.50, places=2)
        self.assertAlmostEqual(res.avg_rt, 4.25, places=2)
        self.assertEqual(res.switches, 4)

    def test_rr_q4_sample(self):
        res = run_schedule(self._sample(), "rr", quantum=4)
        self.assertAlmostEqual(res.avg_wt, 9.25, places=2)
        self.assertAlmostEqual(res.avg_tat, 14.75, places=2)
        self.assertAlmostEqual(res.avg_rt, 4.00, places=2)
        self.assertEqual(res.switches, 6)

    def test_empty_schedule(self):
        res = run_schedule([], "fcfs")
        self.assertEqual(res.gantt, [])
        self.assertEqual(res.avg_wt, 0.0)
        self.assertEqual(res.throughput, 0.0)

    def test_pcb_validation(self):
        with self.assertRaises(ValueError):
            PCB(1, "P1", "NEW", 0, 4, 5, 1)
        with self.assertRaises(ValueError):
            PCB(1, "P1", "NEW", 0, 4, 4, -1)

    def test_same_tick_arrival_before_preempted(self):
        procs = [PCB(1, "P1", "NEW", 0, 4, 4, 1), PCB(2, "P2", "NEW", 2, 2, 2, 1)]
        res = run_schedule(procs, "rr", quantum=2)
        self.assertEqual([lbl for _, _, lbl in res.gantt], ["P1", "P2", "P1", "IDLE"])

    def test_idle_gap(self):
        procs = [PCB(1, "P1", "NEW", 2, 3, 3, 1)]
        res = run_schedule(procs, "fcfs")
        self.assertEqual(res.gantt[0], (0, 2, "IDLE"))

    def test_shell_bad_cmd(self):
        sh = MiniOSShell()
        cont, out = sh.execute_line("unknown_cmd")
        self.assertTrue(cont)
        self.assertTrue(out.startswith("ERR "))

    def test_shell_spawn_kill(self):
        sh = MiniOSShell()
        _, o1 = sh.execute_line("spawn P9 0 4 1")
        self.assertEqual(o1, "SPAWNED PID=1")
        _, o2 = sh.execute_line("kill 1")
        self.assertEqual(o2, "KILLED PID=1")

    def test_bankers_safe(self):
        b = BankerEngine()
        out = b.load_and_check("workloads/bankers.txt")
        self.assertIn("SAFE:", out)

    def test_bankers_exceeds_need(self):
        b = BankerEngine()
        b.load_file("workloads/bankers.txt")
        self.assertEqual(b.handle_request(0, [9, 0, 0]), "DENIED (exceeds need)")

    def test_bankers_insufficient_avail(self):
        b = BankerEngine()
        b.load_file("workloads/bankers.txt")
        self.assertEqual(b.handle_request(0, [0, 4, 0]), "DENIED (insufficient available)")

    def test_bankers_invalid_pid(self):
        b = BankerEngine()
        b.load_file("workloads/bankers.txt")
        with self.assertRaises(ValueError):
            b.handle_request(99, [0, 0, 0])

    def test_paging_valid(self):
        m = MemoryManager()
        m.set_pagesize(4096)
        m.set_pagetable(1, [5, 2, 7, 1])
        self.assertEqual(m.translate(1, 9000), "PAGE=2 OFFSET=808 FRAME=7 PHYSICAL=29480")

    def test_paging_invalid(self):
        m = MemoryManager()
        m.set_pagesize(4096)
        m.set_pagetable(1, [5, 2, 7, 1])
        self.assertEqual(m.translate(1, 16400), "INVALID: page beyond page table")

    def test_mem_fragmentation_and_coalesce(self):
        m = MemoryManager()
        m.init_memory(100)
        m.malloc(1, 30, "first")
        m.malloc(2, 20, "first")
        m.malloc(3, 10, "first")
        m.free_pid(2)
        out = m.status_map()
        self.assertIn("EXTERNAL_FRAG=60KB", out)
        self.assertIn("LARGEST_HOLE=40KB", out)
        m.free_pid(1)
        m.free_pid(3)
        self.assertIn("EXTERNAL_FRAG=100KB", m.status_map())

    def test_sync_race_and_philosophers(self):
        sh = MiniOSShell()
        _, r_out = sh.execute_line("sync race")
        self.assertIn("locked=2000000 expected=2000000", r_out)
        _, p_out = sh.execute_line("sync philosophers 5 0.15")
        self.assertIn("all_ate=True", p_out)


if __name__ == "__main__":
    unittest.main()