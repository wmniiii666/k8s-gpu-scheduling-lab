import csv
import sys

from scheduler import run, trace

if __name__ == "__main__":
    output = csv.writer(sys.stdout, lineterminator="\n")
    fields = ["makespan", "utilization", "p95_wait", "max_wait", "fragmented_seconds"]
    output.writerow(["seed", "policy", "backfill", *fields])
    for seed in range(20):
        jobs = trace(seed, 300)
        for policy in ("pack", "spread"):
            for backfill in (False, True):
                result = run([4] * 4, jobs, policy, backfill)
                output.writerow([seed, policy, backfill, *(result[k] for k in fields)])
