#!/usr/bin/env python3
"""Standalone exact UPB verifier (standard library only; shares no code with the search programs).

Method:
  1. Checks dimensions, nonzero exact integer vectors, and pairwise orthogonality in exact integers.
  2. Checks unextendibility over C^{d_1} x ... x C^{d_p} by recursive state-to-party assignment.
     A product vector orthogonal to all k states exists iff the k states can be assigned to parties
     so that the states assigned to party m have local rank < d_m (Bennett et al. 1999, Lemma 1).
     Explores all assignments state by state, maintaining an exact Fraction echelon basis per party
     and pruning only when a party reaches full rank d_m.

Usage:
  python3 verification/verify_upb.py witnesses/base/*.json witnesses/derived/*.json
Exit code is 0 iff every supplied witness is a valid proper UPB.
"""
import json
import sys
from fractions import Fraction as Q


def insert(basis, vec):
    """Reduce vec against an echelon basis (tuple of (pivot, row)); return enlarged or unchanged basis."""
    w = [Q(x) for x in vec]
    for p, row in basis:
        if w[p]:
            f = w[p]
            w = [x - f * y for x, y in zip(w, row)]
    for p, x in enumerate(w):
        if x:
            return basis + ((p, tuple(y / x for y in w)),)
    return basis


def extension(dims, S):
    """Return a state-to-party assignment witnessing extendibility, or None if unextendible."""
    seen = set()

    def go(i, bases, who):
        if i == len(S):
            return who
        key = (i, bases)
        if key in seen:
            return None
        seen.add(key)
        for m, d in enumerate(dims):
            nb = insert(bases[m], S[i][m])
            if len(nb) < d:
                r = go(i + 1, bases[:m] + (nb,) + bases[m + 1:], who + [m])
                if r is not None:
                    return r
        return None

    return go(0, tuple(() for _ in dims), [])


def check(w):
    dims, S = w["dims"], w["vectors"]
    if len(S) != w["k"]:
        return False, "wrong count"
    for s in S:
        if len(s) != len(dims) or any(len(v) != d for v, d in zip(s, dims)):
            return False, "bad shape"
        if any(type(x) is not int for v in s for x in v):
            return False, "non integer entry"
        if any(not any(v) for v in s):
            return False, "zero local vector"
    for i in range(len(S)):
        for j in range(i):
            p = 1
            for a, b in zip(S[i], S[j]):
                p *= sum(x * y for x, y in zip(a, b))
            if p != 0:
                return False, f"states {j},{i} not orthogonal"
    D = 1
    for d in dims:
        D *= d
    if len(S) >= D:
        return False, "complete basis, not a proper UPB"
    e = extension(dims, S)
    if e is not None:
        return False, f"extendible, party assignment {e}"
    return True, "valid UPB"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: verify_upb.py witness.json [...]", file=sys.stderr)
        sys.exit(2)
    ok = True
    for f in sys.argv[1:]:
        with open(f, encoding="utf-8") as fh:
            w = json.load(fh)
        r, msg = check(w)
        ok &= r
        print(f"{'PASS' if r else 'FAIL'} dims={'x'.join(map(str, w['dims']))} k={w['k']} {msg}  [{f}]")
    sys.exit(0 if ok else 1)
