"""Optional GPU sanity check. Only kernel events are timed."""

import json
import os
from pathlib import Path
from statistics import median

os.environ.setdefault("CUPY_CACHE_IN_MEMORY", "1")
import cupy as cp
import numpy as np

KERNEL = cp.RawKernel(Path(__file__).with_name("vector_add.cu").read_text(encoding="utf-8"), "add")


def measure(n, block, trials):
    rng = np.random.default_rng(17)
    a = rng.standard_normal(n, dtype=np.float32)
    b = rng.standard_normal(n, dtype=np.float32)
    x, y, out = (cp.asarray(v) for v in (a, b, np.full(n, np.nan, dtype=np.float32)))

    def launch():
        KERNEL(((n + block - 1) // block,), (block,), (x, y, out, np.int32(n)))

    for _ in range(5):
        launch()
    cp.cuda.Stream.null.synchronize()
    start, stop = cp.cuda.Event(), cp.cuda.Event()
    times = []
    for _ in range(trials):
        start.record()
        launch()
        stop.record()
        stop.synchronize()
        times.append(cp.cuda.get_elapsed_time(start, stop))
    error = float(np.max(np.abs(out.get() - (a + b))))
    if error != 0:
        raise ValueError(f"max error {error}")
    return {
        "n": n,
        "block": block,
        "max_error": error,
        "median_ms": median(times),
        "effective_GB_s": n * 12 / (median(times) * 1e6),
        "times_ms": times,
    }


if __name__ == "__main__":
    report = {
        "gpu": cp.cuda.runtime.getDeviceProperties(0)["name"].decode(),
        "runtime": cp.cuda.runtime.runtimeGetVersion(),
        "cupy": cp.__version__,
        "measurements": [measure(4194307, block, 31) for block in [32, 128, 256, 512]],
    }
    print(json.dumps(report, indent=2))
