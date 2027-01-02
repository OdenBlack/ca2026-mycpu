#!/usr/bin/env python3
"""Generate the C table, input manifest and platform-independent oracle output."""
import argparse
import csv
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--set', choices=['pilot', 'smoke', 'tuning', 'short'], required=True)
ap.add_argument('--seed', type=int, default=0)
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--impls', default='null rt word four')
ap.add_argument('--calls', type=int)
args = ap.parse_args()
calls = args.calls or (128 if args.set == 'pilot' else 16)
source = Path(__file__).resolve().parents[2]/'software/benchmarks/strbench/pilot/cases.csv'
with source.open() as f:
    reader = csv.DictReader(f)
    rows = list(reader)
if args.set == 'smoke':
    rows = [r for r in rows if r['case_id'] == 'equal256']
elif args.set in ('tuning','short'):
    pilot_last = next(r for r in rows if r['case_id']=='last_diff256')
    rows = []
    short = args.set == 'short'
    lengths = range(17) if short else [*range(41),256,1024,4095]
    offsets = [(0,0)] if short else [(0,0),(1,1),(0,1),(0,2),(0,3),(1,0),(3,1)]
    for n in lengths:
        for a1,a2 in offsets:
            for k in (dict.fromkeys([n,0]) if short else dict.fromkeys([0,n//2,n])):
                rows.append(dict(case_id=f'n{n}_{a1}_{a2}_{k}', n=n, a1=a1, a2=a2, k=k,
                                 b1=127 if k<n else 0, b2=128 if k<n else 0))
    if not short:
        rows.append(pilot_last)
    assert len(rows)==(33 if short else 904)
impls = args.impls.split()
if not impls or len(set(impls)) != len(impls):
    ap.error('empty or duplicate implementation')
symbols = dict(null='empty', rt='rt', word='words', four='four',
               pico2='pico2_memcmp', picos='picos_memcmp')
header = [f'/* seed {args.seed} */', f'#define CASE_SET "{args.set}"',
          'static const struct input inputs[] = {']
expected = []
for row in rows:
    key = row['case_id']
    n, a1, a2, k, b1, b2 = [int(row[x]) for x in ('n','a1','a2','k','b1','b2')]
    assert 0 <= k <= n <= 4096 and 0 <= min(a1,a2) <= max(a1,a2) < 32
    x = bytearray(97+i%23 for i in range(n))
    y = x.copy()
    if k < n:
        x[k], y[k] = b1, b2
        if k+1 < n:
            x[k+1], y[k+1] = b2, b1
    sign = next((1 if u > v else -1 for u,v in zip(x,y) if u != v),0)
    header.append(f'    {{"{key}", {n}, {a1}, {a2}, {k}, {b1}, {b2}, {sign}}},')
    for impl in impls:
        result = 0 if impl == 'null' else sign*calls
        expected.extend([f'case {args.set} {key} {impl}', f'result {result} {calls}'])
header.extend(['};','static const struct method methods[] = {'])
for impl in impls:
    header.append(f'    {{"{impl}", {symbols[impl]}}},')
header.append('};')
args.out.mkdir(parents=True,exist_ok=True)
with (args.out/f'cases-{args.set}.csv').open('w') as f:
    w = csv.DictWriter(f, fieldnames=reader.fieldnames, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
(args.out/f'expected-{args.set}.txt').write_text('\n'.join(expected)+'\n')
(args.out/f'cases-{args.set}.h').write_text('\n'.join(header)+'\n')
