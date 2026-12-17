import unittest
from scheduler import Job, run


class Fairness(unittest.TestCase):
    def test_bounded(self):
        jobs = [Job(0, 1, 5),Job(1, 2, 2),Job(2, 1, 5)]
        plain = run([2], jobs, backfill=True)
        guarded = run([2], jobs, backfill=True, max_skip_wait=1)
        self.assertLess(guarded["starts"][1], plain["starts"][1])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            run([2], [Job(0,1,1)], max_skip_wait=-1)
