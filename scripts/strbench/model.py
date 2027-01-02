#!/usr/bin/env python3
"""Zero-wait models for six linked memcmp references."""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
import subprocess
from reference import SYMBOL, VARIANTS, disassemble, harness, walk
import sys


@dataclass(frozen=True)
class Piece:
    name: str
    pc: int
    instret: int
    taken: int = 0
    load_use: int = 0
    other: int = 0

    def counts(self, repeats=1):
        flush = 2 * self.taken
        cycles = self.instret + self.load_use + flush + self.other
        return dict(cycles=cycles * repeats, instret=self.instret * repeats,
                    divider=0, taken=self.taken * repeats, trap=0,
                    load_use=self.load_use * repeats, flush=flush * repeats,
                    i_wait=0, d_wait=0, other=self.other * repeats)


def function(n, a1, a2, k, base):
    """Return path and per-call pieces. k == n means equal."""
    if not (0 <= k <= n and 0 <= a1 < 32 and 0 <= a2 < 32):
        raise ValueError("invalid mismatch index or pointer offset")
    words, tail = divmod(n, 4)
    equal = k == n
    pieces = []

    def add(name, offset, instret, taken=0, stalls=0):
        pieces.append(Piece(name, base + offset, instret, taken, stalls))

    # Offsets below are relative to the checked symbol in the linked ELF.
    if n < 4:
        add("entry", 0, 2, 1)
        add("tail_check", 96, 1, int(n != 0))
        if n == 0:
            add("return_zero", 100, 2, 1)
            return "zero", pieces
        path = "short_equal" if equal else "short_mismatch"
        same_bytes = k
    elif (a1 | a2) & 3:
        add("entry", 0, 5)
        path = "unaligned_equal" if equal else "unaligned_mismatch"
        same_bytes = k
    else:
        add("entry", 0, 5, 1)
        # Each second lw feeds the immediately following bne.
        if k < 4 * words:
            q, same_bytes = divmod(k, 4)
            if q:
                add("equal_words", 68, 7*q, q, q)
            add("different_word", 68, 3, 1, 1)
            path = "word_mismatch"
        else:
            add("equal_words", 68, 7*words, words-1, words)
            add("tail_check", 96, 1, int(tail != 0))
            if not tail:
                add("return_zero", 100, 2, 1)
                return "word_equal", pieces
            path = "tail_equal" if equal else "tail_mismatch"
            same_bytes = k - 4*words

    # Two pointer increments separate lbu from beq. Only equality takes
    # the final end-pointer branch. A mismatch falls through to sub/ret.
    add("byte_setup", 20, 4, 1)
    if same_bytes:
        add("equal_bytes", 40, 6*same_bytes, same_bytes + int(equal))
    if equal:
        add("return_zero", 100, 2, 1)
    else:
        add("different_byte", 40, 5)
        add("return_difference", 60, 2, 1)
    return path, pieces


def predict(elf, cases, calls, impl="pico2", variant="Forward"):
    if calls < 1:
        raise ValueError("calls must be positive")
    symbols, code = disassemble(elf)
    base = symbols[SYMBOL[impl]]
    fixed = harness(symbols, code, calls, variant)
    rows, details, seen = [], [], set()
    with cases.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != "case_id n a1 a2 k b1 b2".split():
            raise ValueError("expected a case table, not measured counters")
        for case in reader:
            cid = case["case_id"]
            if not cid or cid in seen:
                raise ValueError("missing or duplicate case_id")
            seen.add(cid)
            body = walk(code, base, variant, case)
            path = "equal" if case["k"] == case["n"] else "mismatch"
            if impl == "null":
                path = "empty"
            if impl == "pico2":
                path, pieces = function(*(int(case[f]) for f in ("n","a1","a2","k")), base)
                if variant == "Forward":
                    for key in ("instret","taken","load_use","cycles"):
                        predicted = sum(c.counts(1)[key] for c in body.values())
                        if predicted != sum(p.counts()[key] for p in pieces):
                            raise ValueError(f"{cid}: formula mismatch in {key}")
            info = dict(set=cases.stem.removeprefix("cases-"), **case, impl=impl,
                        variant=variant, i_wait_cfg=0, d_wait_cfg=0, calls=calls)
            total = {}
            for scope, parts, times in (("region", fixed, 1), ("function", body, calls)):
                for (name, pc), part in parts.items():
                    counts = part.counts(times)
                    causes = "|".join(
                        f"{src:#x}:{op}:{reg}:{distance}:{gap}:{hits*times}"
                        for (src,op,reg,distance,gap),hits in part.dependencies.items())
                    details.append(dict(**info, path=path, scope=scope, piece=name,
                                        pc=hex(pc), op=code[pc].op, causes=causes, **counts))
                    for key, val in counts.items():
                        total[key] = total.get(key, 0) + val
            rows.append(dict(**info, **total))
    if not rows:
        raise ValueError("empty case table")
    return rows, details


def write_rows(stream, rows):
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("impl", choices=SYMBOL)
    parser.add_argument("variant", choices=VARIANTS)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--calls", type=int, required=True)
    parser.add_argument("--components", type=Path,
                        default=Path("results/strbench/model-components.csv"))
    args = parser.parse_args()
    try:
        rows, details = predict(args.elf, args.cases, args.calls, args.impl, args.variant)
        args.components.parent.mkdir(parents=True, exist_ok=True)
        with args.components.open("w", newline="") as out:
            write_rows(out, details)
        write_rows(sys.stdout, rows)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
