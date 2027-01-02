#!/usr/bin/env python3
"""Validate complete case/HPM/result triples before writing a CSV."""
import argparse
import csv
import re
from pathlib import Path

fields = 'set case_id n a1 a2 k b1 b2 impl variant i_wait_cfg d_wait_cfg calls cycles instret divider taken trap load_use flush i_wait d_wait other'.split()
hpm = re.compile(r'perf: hpm cycles=([0-9]+) instret=([0-9]+) events=([0-9]+(?:,[0-9]+){7})')

def collect(args):
    with args.cases.open() as f:
        cases = list(csv.DictReader(f))
    table = {r['case_id']:r for r in cases}
    name = args.cases.stem.removeprefix('cases-')
    calls = args.calls if args.calls is not None else (128 if name=='pilot' else 16)
    impls = args.impls.split()
    if not cases or len(table)!=len(cases) or not impls or len(set(impls))!=len(impls):
        raise ValueError('invalid manifest')
    expected = {(cid,impl) for cid in table for impl in impls}
    rows = []
    state = 'case'
    with args.log.open() as stream:
        for lineno, line in enumerate(stream,1):
            line = line.strip()
            if not line.startswith(('case','perf: hpm','result')):
                continue
            prefix = f'line {lineno}: '
            if state == 'case':
                parts = line.split()
                if len(parts)!=4 or parts[:2]!=['case',name]:
                    raise ValueError(prefix+'expected case')
                cid,impl = parts[2:]
                if (cid,impl) not in expected:
                    raise ValueError(prefix+'duplicate or unknown key')
                expected.remove((cid,impl))
                row = table[cid]
                state = 'hpm'
            elif state == 'hpm':
                m = hpm.fullmatch(line)
                if not m:
                    raise ValueError(prefix+'invalid hpm')
                cycles,instret = map(int,m.group(1,2))
                events = list(map(int,m[3].split(',')))
                div,taken,trap,load,flush,iw,dw,other = events
                if trap:
                    raise ValueError(prefix+'trap')
                if args.i_wait == args.d_wait == '0' and (iw or dw):
                    raise ValueError(prefix+'unexpected wait')
                if cycles-instret != div+load+flush+iw+dw+other:
                    raise ValueError(prefix+'partition')
                state = 'result'
            else:
                m = re.fullmatch(r'result (-?[0-9]+) ([0-9]+)',line)
                if not m:
                    raise ValueError(prefix+'expected result')
                if int(m[2]) != calls:
                    raise ValueError(prefix+'call count')
                delta = int(row['b1'])-int(row['b2'])
                sign = 0 if impl=='null' or row['k']==row['n'] else (delta>0)-(delta<0)
                if int(m[1]) != sign*calls:
                    raise ValueError(prefix+'wrong sign')
                rows.append([name,*[row[k] for k in fields[1:8]],impl,args.variant,
                             args.i_wait,args.d_wait,calls,cycles,instret,*events])
                state = 'case'
    if state!='case':
        raise ValueError('incomplete region')
    if expected:
        raise ValueError(f'missing key {min(expected)}')
    with args.out.open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(rows)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('log',type=Path)
    for opt in ('cases','out'):
        p.add_argument('--'+opt,type=Path,required=True)
    for opt in ('impls','variant','i-wait','d-wait'):
        p.add_argument('--'+opt,required=True)
    p.add_argument('--calls',type=int)
    try:
        collect(p.parse_args())
    except ValueError as err:
        p.error(str(err))
