"""Opt-in test so CPU-only CI can run the scheduling suite."""

import os
import unittest


@unittest.skipUnless(os.getenv("RUN_CUDA") == "1", "requires CUDA 12 and CuPy")
class VectorTest(unittest.TestCase):
    def test_partial_last_block(self):
        from cuda_probe import measure

        for n in (1, 255, 256, 257, 65539):
            for block in (64, 256):
                row = measure(n, block, 2)
                self.assertEqual(row["max_error"], 0)
