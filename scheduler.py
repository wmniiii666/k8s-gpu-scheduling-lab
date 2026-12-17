"""Single-host gang placement on a discrete event clock."""

import argparse
import heapq
import json
import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    arrival: int
    gpus: int
    duration: int


def trace(seed, count):
    rng = random.Random(seed)
    now = 0
    jobs = []
    for _ in range(count):
        now += rng.randint(0, 4)
        jobs.append(Job(now, rng.choice([1, 1, 1, 2, 2, 4]), rng.randint(3, 25)))
    return jobs


def run(capacities, jobs, policy="pack", backfill=False, max_skip_wait=None):
    """Return placements in input order. Backfill may delay a wide job."""
    if max_skip_wait is not None and (type(max_skip_wait) is not int or max_skip_wait < 0):
        raise ValueError("max_skip_wait must be a nonnegative integer")
    if policy not in {"pack", "spread"} or not capacities or not jobs:
        raise ValueError("policy, capacities and at least one job required")
    if any(type(c) is not int or c < 1 for c in capacities):
        raise ValueError("capacity must be a positive integer")
    for job in jobs:
        if (
            any(type(v) is not int for v in (job.arrival, job.duration, job.gpus))
            or job.arrival < 0
            or job.duration <= 0
            or not 1 <= job.gpus <= max(capacities)
        ):
            raise ValueError("unschedulable or invalid job")

    free = list(capacities)
    order = sorted(range(len(jobs)), key=lambda i: jobs[i].arrival)
    starts, hosts = [-1] * len(jobs), [-1] * len(jobs)
    queue, running = [], []
    first = now = jobs[order[0]].arrival
    cursor = fragmented = 0
    while True:
        while running and running[0][0] <= now:
            _, host, gpus = heapq.heappop(running)
            free[host] += gpus
        while cursor < len(order) and jobs[order[cursor]].arrival <= now:
            queue.append(order[cursor])
            cursor += 1

        waiting = []
        for pos, i in enumerate(queue):
            job = jobs[i]
            feasible = [k for k, space in enumerate(free) if space >= job.gpus]
            if not feasible:
                # Once a blocked job ages out, do not let younger jobs pass it.
                aged = max_skip_wait is not None and now - job.arrival >= max_skip_wait
                if not backfill or aged:
                    waiting.extend(queue[pos:])
                    break
                waiting.append(i)
                continue
            choose = min if policy == "pack" else max
            k = choose(feasible, key=lambda h: free[h])
            free[k] -= job.gpus
            hosts[i], starts[i] = k, now
            heapq.heappush(running, (now + job.duration, k, job.gpus))
        queue = waiting
        if not running and cursor == len(order):
            break
        release = running[0][0] if running else math.inf
        arrival = jobs[order[cursor]].arrival if cursor < len(order) else math.inf
        following = min(release, arrival)
        if queue and max(free) < jobs[queue[0]].gpus <= sum(free):
            fragmented += following - now
        now = following

    waits = sorted(t - job.arrival for t, job in zip(starts, jobs))
    work = sum(j.gpus * j.duration for j in jobs)
    return {
        "makespan": now - first,
        "utilization": work / ((now - first) * sum(capacities)),
        "p95_wait": waits[math.ceil(0.95 * len(waits)) - 1],
        "max_wait": waits[-1],
        "fragmented_seconds": fragmented,
        "starts": starts,
        "hosts": hosts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", choices=["pack", "spread"], default="pack")
    parser.add_argument("--backfill", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--jobs", type=int, default=300)
    parser.add_argument("--placements", action="store_true")
    parser.add_argument("--max-skip-wait", type=int, help="stop bypassing aged jobs (seconds)")
    args = parser.parse_args()
    result = run([4] * 4, trace(args.seed, args.jobs), args.policy, args.backfill, args.max_skip_wait)
    if not args.placements:
        del result["starts"], result["hosts"]
    print(json.dumps(result, indent=2))
