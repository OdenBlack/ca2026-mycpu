#!/usr/bin/env python3
"""Compare four against pico2 in the sixteen-call tuning layout."""
import argparse
import csv
from functools import lru_cache
from pathlib import Path

from reference import SYMBOL, VARIANTS, disassemble, harness, require, walk

OFFSETS = [(0,0),(1,1),(0,1),(0,2),(0,3),(1,0),(3,1)]


def series(elf):
    symbols, code = disassemble(elf)
    for variant in VARIANTS:
        overhead = sum(p.counts(1)["cycles"] for p in harness(symbols,code,16,variant).values())

        @lru_cache(None)
        def exact(impl, n, a, b, mode):
            case = dict(n=n, a1=a, a2=b, k=n if mode=="equal" else 0, b1=127, b2=128)
            parts = walk(code, symbols[SYMBOL[impl]], variant, case)
            return overhead + sum(p.counts(16)["cycles"] for p in parts.values())

        for a,b in OFFSETS:
            group = "aligned" if a==b==0 else "same" if a==b else f"shift{(b-a)%4}"
            for mode in ("equal","first"):
                def cost(impl,n):
                    # Beyond two 16-byte blocks, another 16 adds one four
                    # iteration, four word iterations, or 16 byte iterations.
                    # The first mismatch never reaches the added block.
                    if n < 64:
                        return exact(impl,n,a,b,mode)
                    blocks,r = divmod(n-32,16)
                    low = exact(impl,32+r,a,b,mode)
                    step = exact(impl,48+r,a,b,mode)-low
                    return low+blocks*step

                for impl in ("four","pico2"):
                    for n in [*range(64,96),256,1024,4095,4096]:
                        require(cost(impl,n)==exact(impl,n,a,b,mode), "loop period mismatch")
                values = []
                for n in range(4097):
                    child, parent = cost("four",n), cost("pico2",n)
                    delta = child-parent
                    state = "win" if delta<0 else "loss" if delta>0 else "tie"
                    values.append((n,child,parent,delta,state))
                first = next((n for n,*_,s in values if s=="win"),"none")
                last = next((n for n,*_,s in reversed(values) if s=="loss"),-1)
                suffix = "none" if last==4096 else last+1
                prev = None
                for n,child,parent,delta,state in values:
                    transition = f"{prev}->{state}" if prev and prev!=state else ""
                    yield dict(variant=variant,a1=a,a2=b,alignment=group,mode=mode,
                               n=n,k=n if mode=="equal" else 0,four=child,pico2=parent,
                               delta=delta,state=state,transition=transition,
                               first_win=first,non_losing_suffix=suffix)
                    prev = state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf",type=Path)
    parser.add_argument("--out",type=Path,default=Path("results/strbench"))
    args = parser.parse_args()
    measured = {}
    with (args.out/"tuning.csv").open() as f:
        for r in csv.DictReader(f):
            if r["impl"] in ("four","pico2") and r["k"] in ("0",r["n"]):
                key = (r["variant"],int(r["a1"]),int(r["a2"]),int(r["n"]),int(r["k"]))
                measured.setdefault(key,{})[r["impl"]] = int(r["cycles"])
    checked = set()
    with (args.out/"crossovers.csv").open("w",newline="") as f:
        for i,row in enumerate(series(args.elf)):
            key = tuple(row[k] for k in ("variant","a1","a2","n","k"))
            row["grid_checked"] = int(key in measured)
            if key in measured:
                require(all(row[m]==measured[key][m] for m in ("four","pico2")),str(key))
                checked.add(key)
            if i==0:
                writer = csv.DictWriter(f,fieldnames=list(row),lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
    require(len(checked)==len(measured)==1827,"incomplete tuning grid")
    print(i+1,"rows,",len(checked),"distinct grid points checked")


if __name__=="__main__":
    main()
