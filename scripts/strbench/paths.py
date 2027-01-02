#!/usr/bin/env python3
"""Verify the two-call tuning retire stream against linked reference paths."""
import argparse
import csv
import lzma
from pathlib import Path
import re
import subprocess
import sys

from model import function
from reference import SYMBOL, VARIANTS, disassemble, harness, require, walk


def taken(pc, inst, nxt):
    op = inst & 127
    if op in (0x6f, 0x67):
        return True
    if op != 0x63:
        return False
    delta = (((inst >> 31) * -4096) | ((inst >> 7 & 1) << 11) |
             ((inst >> 25 & 63) << 5) | ((inst >> 8 & 15) << 1))
    target = (pc + delta) & 0xffffffff
    require(nxt in (target, pc+4), f"invalid branch at {pc:#x}")
    return nxt == target


def regions(file, enable, disable):
    # Only retain one region, never the complete UART and setup trace.
    marker = f"pc={enable:08x} inst=32001073 ".encode()
    record = re.compile(rb"pc=(\w+) inst=(\w+) next=(\w+) ")
    active = False
    with (lzma.open if file.suffix == ".xz" else open)(file, "rb") as stream:
        for line in stream:
            if not active:
                if line.startswith(marker):
                    active, prev, rows = True, enable+4, []
                continue
            if line.startswith(b"idle "):
                continue
            match = record.match(line)
            require(match and b"trap=- " in line, f"unexpected retire record {line[:96]}")
            pc, inst, nxt = (int(x, 16) for x in match.groups())
            require(pc == prev, f"unexpected PC {pc:#x}, expected {prev:#x}")
            rows.append((pc, inst, nxt, taken(pc, inst, nxt)))
            prev = nxt
            if pc == disable:
                require(inst == 0x32079073, "invalid disable")
                active = False
                yield rows
    require(not active, "truncated region")


def check(args):
    v = args.variant or next((s for s in VARIANTS if s in args.log.name), None)
    require(v in VARIANTS, "supply --variant for nonstandard log names")
    symbols, code = disassemble(args.elf)
    sizes = {name:int(size,16) for _,size,_,name in
             (s.split() for s in subprocess.check_output(
                 ["riscv-none-elf-nm","-S",args.elf],text=True).splitlines()
              if len(s.split()) == 4)}
    fixed = harness(symbols, code, 2, v)
    enable = next(pc-4 for name,pc in fixed if name=="enable_return")
    disable = symbols["bench_mark_stop"]+4
    call = next(pc for name,pc in fixed if name=="indirect_call")
    with args.cases.open() as f:
        cases = list(csv.DictReader(f))
    require(cases, "empty table")
    expected = [(case,impl) for case in cases for impl in args.order]
    fields = "variant case_id impl path call instret taken region_instret region_taken".split()
    writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for (case,impl),rows in zip(expected, regions(args.log, enable, disable), strict=True):
        key = (v,case["case_id"],impl)
        base = symbols[SYMBOL[impl]]
        limit = base + sizes[SYMBOL[impl]]
        starts = [i for i,(pc,inst,nxt,_) in enumerate(rows) if pc==call
                  and inst & 127 == 0x67 and nxt==base]
        require(len(starts)==2, f"{key}: expected two calls")
        if args.impl not in ("all",impl):
            continue
        pcs = []
        parts = walk(code,base,v,case,trace=pcs)
        path = "equal" if case["k"]==case["n"] else "mismatch"
        if impl=="null":
            path = "empty"
        if impl=="pico2":
            path,_ = function(*(int(case[f]) for f in ("n","a1","a2","k")),base)
        require(sum(base<=r[0]<limit for r in rows)==2*len(pcs), f"{key}: function count")
        n_taken = sum(r[3] for r in rows)
        for j,start in enumerate(starts,1):
            body = rows[start+1:start+1+len(pcs)]
            for i,(pred,obs) in enumerate(zip(pcs,body,strict=True)):
                if pred != obs[0]:
                    raise ValueError(f"{key} call {j} #{i}: {pred:#x} vs {obs[0]:#x}")
            require(body[-1][1:3]==(0x8067,call+4), f"{key}: incomplete return")
            count = sum(r[3] for r in body)
            require(count==sum(p.taken for p in parts.values()), f"{key}: function taken")
            require(len(rows)==sum(p.instret for p in fixed.values())+2*len(pcs)
                    and n_taken==sum(p.taken for p in fixed.values())+2*count,
                    f"{key}: region count")
            writer.writerow(dict(zip(fields, (*key,path,j,len(body),count,len(rows),n_taken))))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("elf", type=Path)
    p.add_argument("impl", choices=["all",*SYMBOL])
    p.add_argument("--variant",choices=VARIANTS)
    p.add_argument("--cases",type=Path,default=Path("build/strbench/cases-tuning.csv"))
    p.add_argument("--order",nargs="+",choices=SYMBOL,default=list(SYMBOL))
    check(p.parse_args())
