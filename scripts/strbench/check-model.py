#!/usr/bin/env python3
"""Check reference predictions against existing smoke or pilot CSVs after prediction."""
from pathlib import Path
import argparse
import csv
from model import predict
from reference import VARIANTS

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("name", choices=["smoke", "pilot"])
    args = parser.parse_args()
    run = args.run
    pilot = args.name == "pilot"
    cases = run / f"cases-{args.name}.csv"
    for variant in VARIANTS if pilot else ["Forward"]:
        expected = {}
        for impl in (["rt", "pico2", "word", "four"] if pilot else ["pico2"]):
            rows, _ = predict(run/"strbench.elf", cases, 128 if pilot else 16, impl, variant)
            for r in rows:
                expected[impl, r["case_id"]] = {k:str(v) for k,v in r.items()}
        count = len(expected)
        with (run/f"{variant}.csv").open() as stream:
            for row in csv.DictReader(stream):
                key = row["impl"], row["case_id"]
                want = expected.pop(key)
                if want != row:
                    raise ValueError((variant, key, want, row))
        if expected:
            raise ValueError(f"missing cases: {list(expected)[:3]}")
        print(args.name, variant, count, "matched")

if __name__ == "__main__":
    main()
