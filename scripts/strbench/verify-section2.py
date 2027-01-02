#!/usr/bin/env python3
"""Recheck reference counts and assemble the 16-call component table."""
import argparse
import csv
from pathlib import Path
from model import predict
from reference import SYMBOL, VARIANTS, require


def key(row):
    return row["variant"], row["impl"], row["case_id"]


def read(path):
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


def verify(folder, cases, results, m, out):
    measured = list(read(results/("trace-2.csv" if m == 2 else "tuning.csv")))
    actual = {key(row): row for row in measured}
    require(len(actual) == len(measured) == 16272, "missing or duplicate measurements")
    writer = None
    nrows = 0
    for v in VARIANTS:
        paths = {}
        if m == 2:
            for row in read(results/"paths"/(v+".csv")):
                k = key(row), int(row["call"])
                require(k not in paths, f"duplicate invocation {k}")
                paths[k] = row
        for impl in SYMBOL:
            predictions, parts = predict(folder/f"t{m}.elf", cases, m, impl, v)
            totals = {}
            for p in parts:
                waits = 0
                for cause in filter(None, p["causes"].split("|")):
                    _, _, _, distance, gap, count = cause.split(":")
                    waits += (int(gap)-int(distance))*int(count)
                require(waits == p["load_use"], f"stall attribution {key(p)}")
                if p["scope"] == "function":
                    row = totals.setdefault(key(p), [p["path"],0,0])
                    row[1] += p["instret"]
                    row[2] += p["taken"]
            for p in predictions:
                k = key(p)
                require(actual.pop(k) == {a:str(b) for a,b in p.items()}, f"counts {m} {k}")
                if m == 2:
                    path, instr, jumps = totals[k]
                    for j in (1,2):
                        rec = paths.pop((k,j))
                        require(rec["path"] == path and int(rec["instret"])*m == instr
                                and int(rec["taken"])*m == jumps
                                and int(rec["region_taken"]) == p["taken"]
                                and int(rec["region_instret"]) == p["instret"], f"path {k} {j}")
            if m == 16:
                if writer is None:
                    writer = csv.DictWriter(out, fieldnames=list(parts[0]),lineterminator="\n")
                    writer.writeheader()
                writer.writerows(parts)
                nrows += len(parts)
        require(not paths, "extra trace rows")
    require(not actual, "extra measurements")
    print(f"CALLS={m}: {len(measured)} regions matched, {nrows} component rows written")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("build/strbench/model-dev"))
    p.add_argument("--cases",type=Path,default=Path("build/strbench/cases-tuning.csv"))
    p.add_argument("--results",type=Path,default=Path("results/strbench"))
    args = p.parse_args()
    tmp = args.results/"model-components.csv.tmp"
    with tmp.open("w",newline="") as out:
        for m in (2,16):
            verify(args.folder,args.cases,args.results,m,out)
    tmp.replace(args.results/"model-components.csv")
