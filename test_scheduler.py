import random
import unittest

from scheduler import Job, run, trace


class SchedulerTests(unittest.TestCase):
    def test_wait_for_contiguous_capacity(self):
        jobs = [Job(0, 3, 10), Job(0, 3, 4), Job(1, 2, 2)]
        result = run([4, 4], jobs)
        self.assertEqual(result["starts"], [0, 0, 4])
        self.assertEqual(result["fragmented_seconds"], 3)

    def test_backfill_avoids_idle_slot(self):
        jobs = [Job(0, 3, 10), Job(1, 4, 5), Job(2, 1, 1)]
        self.assertEqual(run([4], jobs)["starts"], [0, 10, 15])
        self.assertEqual(run([4], jobs, backfill=True)["starts"], [0, 10, 2])

    def test_placement_changes_queue_time(self):
        jobs = [Job(0, 2, 10), Job(0, 2, 10), Job(1, 4, 1)]
        self.assertEqual(run([4, 4], jobs, policy="pack")["starts"][-1], 1)
        self.assertEqual(run([4, 4], jobs, policy="spread")["starts"][-1], 10)

    def test_bad_inputs(self):
        for job in [Job(0, 5, 1), Job(0, 1, 0), Job(-1, 1, 1), Job(0, 0, 2)]:
            self.assertRaises(ValueError, run, [4], [job])
        self.assertRaises(ValueError, run, [], [])
        self.assertRaises(ValueError, run, [2], [], "weird")

    def test_resource_conservation(self):
        for seed in range(10):
            jobs = trace(seed, 60)
            result = run([4, 4], jobs, random.Random(seed).choice(["pack", "spread"]), True)
            usage = {}
            for job, start, host in zip(jobs, result["starts"], result["hosts"], strict=True):
                self.assertGreaterEqual(start, job.arrival)
                for tick in range(start, start + job.duration):
                    k = host, tick
                    usage[k] = usage.get(k, 0) + job.gpus
                    self.assertLessEqual(usage[k], 4)
            self.assertEqual(sum(usage.values()), sum(j.duration * j.gpus for j in jobs))
            self.assertLessEqual(result["utilization"], 1)
