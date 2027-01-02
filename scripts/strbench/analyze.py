#!/usr/bin/env python3
"""Compare two implementations from one collected run using matched cases."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import geometric_mean

KEY = "set case_id variant i_wait_cfg d_wait_cfg calls".split()
INPUT = "n a1 a2 k b1 b2".split()


def compare(rows, baseline, child):
    if "null" in (baseline, child):
        raise ValueError("null measures overhead only")
    seen = {}
    groups = defaultdict(list)
    for row in rows:
        key = tuple(row[k] for k in KEY)
        role = row["impl"]
        by_impl = seen.setdefault(key, {})
        if role in by_impl:
            raise ValueError(f"duplicate {key} {role}")
        by_impl[role] = row
    if not seen:
        raise ValueError("empty run")
    for key, pair in seen.items():
        if baseline not in pair or child not in pair:
            raise ValueError(f"missing comparison for {key}")
        a, b = pair[baseline], pair[child]
        if any(a[k] != b[k] for k in INPUT):
            raise ValueError(f"case mismatch for {key}")
        x, y = int(a["cycles"]), int(b["cycles"])
        if min(x, y) <= 0:
            raise ValueError(f"invalid cycles for {key}")
        groups[key[:1]+key[2:]].append(x/y)
    return [(key,len(vals),geometric_mean(vals)) for key,vals in sorted(groups.items())]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("baseline")
    p.add_argument("child")
    args = p.parse_args()
    try:
        with args.run.open() as stream:
            result = compare(csv.DictReader(stream), args.baseline, args.child)
        print("set,variant,i_wait_cfg,d_wait_cfg,calls,baseline,child,pairs,geomean_speedup")
        for key,count,ratio in result:
            print(*key,args.baseline,args.child,count,f"{ratio:.8f}",sep=",")
    except (ValueError, KeyError) as err:
        p.error(str(err))
