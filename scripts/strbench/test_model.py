"""Run beside model.py with python3 test_model.py [cases-tuning.csv]."""
import csv
import sys
from collections import Counter
from model import function


def check(n, a1, a2, k):
    path, parts = function(n, a1, a2, k, 0)
    w, t = divmod(n, 4)
    q, r = divmod(k, 4)
    d = k - 4*w
    # Independent closed forms from the handwritten derivation.
    if not n:
        expected = ("zero", 9)
    elif n <= 3:
        expected = ("short_equal", 8*n+19) if k == n else ("short_mismatch", 8*k+22)
    elif a1 % 4 or a2 % 4:
        expected = ("unaligned_equal", 8*n+17) if k == n else ("unaligned_mismatch", 8*k+20)
    elif k == n:
        expected = ("tail_equal", 10*w+8*t+20) if t else ("word_equal", 10*w+10)
    elif q < w:
        expected = ("word_mismatch", 10*q+8*r+28)
    else:
        expected = ("tail_mismatch", 10*w+8*d+23)
    actual = path, sum(p.counts()["cycles"] for p in parts)
    if actual != expected:
        raise AssertionError((n, a1, a2, k, actual, expected))
    return path


if __name__ == "__main__":
    paths = Counter(check(n, a, b, k) for n in range(33)
                    for a in range(4) for b in range(4) for k in range(n+1))
    print("Small cases:", sum(paths.values()), paths)
    if len(sys.argv) > 1:
        with open(sys.argv[1], newline="") as stream:
            cases = list(csv.DictReader(stream))
        paths = Counter(check(*(int(c[f]) for f in ("n","a1","a2","k"))) for c in cases)
        print("Case table:", len(cases), paths)
