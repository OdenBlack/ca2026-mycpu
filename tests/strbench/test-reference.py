#!/usr/bin/env python3
"""Regression tests for short inputs and paired analysis."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "scripts/strbench"
sys.path.insert(0, str(TOOLS))
from analyze import compare


class References(unittest.TestCase):
    def test_short(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([sys.executable, TOOLS/"gen-cases.py", "--set", "short",
                            "--out", folder], check=True)
            with (Path(folder)/"cases-short.csv").open() as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 33)
        expected = {(n,n,0,0) for n in range(17)} | {(n,0,127,128) for n in range(1,17)}
        self.assertEqual({tuple(int(r[k]) for k in ("n","k","b1","b2")) for r in rows}, expected)
        self.assertTrue(all(r["a1"] == r["a2"] == "0" for r in rows))

    def test_analysis(self):
        a = dict(set="pilot", case_id="a", variant="Forward", i_wait_cfg="0",
                 d_wait_cfg="0", calls="128", impl="pico2", n="1", a1="0", a2="0",
                 k="1", b1="0", b2="0", cycles="20")
        b = dict(a, impl="four")
        self.assertEqual(compare([a,b],"pico2","four")[0][-1], 1)
        for bad in ([a], [b], [a,b,b], [a,dict(b,n="2")]):
            with self.assertRaises(ValueError):
                compare(bad,"pico2","four")


if __name__ == "__main__":
    unittest.main()
