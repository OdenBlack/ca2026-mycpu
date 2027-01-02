#!/usr/bin/env python3
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

here=Path(__file__).resolve().parent
tool=here.parents[2]/'scripts/strbench/collect.py'
with TemporaryDirectory() as d:
    for line in (here/'expectations.txt').read_text().splitlines():
        test,reason=line.split(':')
        r=subprocess.run([sys.executable,tool,here/(test+'.txt'),'--cases',here/'cases-pilot.csv',
            '--impls','rt','--variant','Forward','--i-wait','0','--d-wait','0',
            '--out',Path(d)/'check.csv'],capture_output=True,text=True)
        if reason:
            assert r.returncode and reason in r.stderr,(test,r.stderr)
        else:
            assert not r.returncode,r.stderr
        print('PASS', test)
