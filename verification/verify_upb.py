#!/usr/bin/env python3
"""Standalone exact UPB verifier (standard library only; shares no code with the search programs).

Method:
  1. Checks dimensions, nonzero exact integer vectors, no collinear duplicates, and pairwise
     orthogonality in exact integers.
  2. Checks unextendibility over C^{d_1} x ... x C^{d_p} by recursive state-to-party assignment.
     A product vector orthogonal to all k states exists iff the k states can be assigned to parties
     so that the states assigned to party m have local rank < d_m (Bennett et al. 1999, Lemma 1).
     Explores all assignments state by state, maintaining an exact Fraction echelon basis per party
     and pruning only when a party reaches full rank d_m.

Usage:
  python3 verification/verify_upb.py witness.json [...]
  python3 verification/verify_upb.py --selftest
Exit code is 0 iff every supplied witness is a valid proper UPB.
"""
import sys
sys.dont_write_bytecode = True

import math
import os
from fractions import Fraction as Q

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _io_guard import (
    load_strict_json,
    require,
    require_exact_int,
    validate_strict_text_str,
)


def _validate_int_vector(vec, expected_len=None, label="vector"):
    require(isinstance(vec, (list, tuple)) and len(vec) >= 1, f"{label}: must be non-empty sequence")
    if expected_len is not None:
        require(len(vec) == expected_len, f"{label}: length mismatch")
    for idx, x in enumerate(vec):
        require_exact_int(x, f"{label}[{idx}]")
    return vec


def _primitive_ray(vec):
    g = 0
    for x in vec:
        g = math.gcd(g, abs(x))
    if g == 0:
        return None
    iv = [x // g for x in vec]
    for x in iv:
        if x != 0:
            if x < 0:
                iv = [-y for y in iv]
            break
    return tuple(iv)


def insert(basis, vec):
    """Reduce exact integer vec against an echelon basis; return enlarged or unchanged basis."""
    _validate_int_vector(vec, label="vec")
    dim = len(vec)
    require(isinstance(basis, tuple), "basis must be a tuple of (pivot, row) pairs")
    w = [Q(x) for x in vec]
    for p, row in basis:
        require_exact_int(p, "basis pivot", min_value=0, max_value=dim - 1)
        require(isinstance(row, tuple) and len(row) == dim, "basis row shape mismatch")
        for idx_y, y in enumerate(row):
            require(
                type(y) is int or isinstance(y, Q),
                f"basis row[{idx_y}] must be exact int or Fraction, got {type(y).__name__}",
            )
        if w[p]:
            f = w[p]
            w = [x - f * y for x, y in zip(w, row)]
    for p, x in enumerate(w):
        if x:
            return basis + ((p, tuple(y / x for y in w)),)
    return basis


def _validate_dims_and_states(dims, S):
    require(isinstance(dims, (list, tuple)) and len(dims) >= 2, "dims must be sequence of length >= 2")
    for m, d in enumerate(dims):
        require_exact_int(d, f"dims[{m}]", min_value=2)
    require(isinstance(S, (list, tuple)) and len(S) >= 1, "S must be non-empty sequence of states")
    p = len(dims)
    for i, s in enumerate(S):
        require(isinstance(s, (list, tuple)) and len(s) == p, f"state {i}: party count mismatch")
        for m, v in enumerate(s):
            _validate_int_vector(v, expected_len=dims[m], label=f"state {i} party {m}")
            require(any(x != 0 for x in v), f"state {i} party {m}: zero local vector")


def extension(dims, S):
    """Return a state-to-party assignment witnessing extendibility, or None if unextendible."""
    _validate_dims_and_states(dims, S)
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
    """Strictly validate a witness dictionary as a proper exact-integer UPB."""
    if not isinstance(w, dict):
        return False, "witness must be a JSON object"
    keys = frozenset(w.keys())
    required = frozenset(("dims", "k", "vectors"))
    allowed = frozenset(("dims", "k", "vectors", "how"))
    if not (required <= keys and keys <= allowed):
        return False, "unexpected or missing witness keys"
    if "how" in w:
        try:
            validate_strict_text_str(w["how"], label="how")
        except ValueError as exc:
            return False, f"invalid how field: {exc}"

    dims = w["dims"]
    k = w["k"]
    S = w["vectors"]

    if not isinstance(dims, list) or len(dims) < 2 or any(type(d) is not int or d < 2 for d in dims):
        return False, "invalid dims"
    if type(k) is not int or k < 1:
        return False, "invalid k"
    if not isinstance(S, list) or len(S) != k:
        return False, "wrong count"

    for s in S:
        if not isinstance(s, list) or len(s) != len(dims):
            return False, "bad shape"
        for v, d in zip(s, dims):
            if not isinstance(v, list) or len(v) != d:
                return False, "bad shape"
            if any(type(x) is not int for x in v):
                return False, "non integer entry"
            if not any(v):
                return False, "zero local vector"

    rays = [tuple(_primitive_ray(v) for v in s) for s in S]
    seen_rays = {}
    for idx, ray_tuple in enumerate(rays):
        if ray_tuple in seen_rays:
            return False, f"states {seen_rays[ray_tuple]},{idx} are collinear/duplicate"
        seen_rays[ray_tuple] = idx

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


def _run_selftest():
    # Minimal 2x2x2 k=4 Shifts UPB
    shifts = {
        "dims": [2, 2, 2],
        "k": 4,
        "vectors": [
            [[1, 0], [1, 0], [1, 0]],
            [[0, 1], [1, 1], [1, -1]],
            [[1, 1], [1, -1], [0, 1]],
            [[1, -1], [0, 1], [1, 1]],
        ],
    }
    ok, msg = check(shifts)
    require(ok, f"selftest valid UPB failed: {msg}")

    # Boolean entry must be rejected in check() and direct extension() API
    bad_bool = {
        "dims": [2, 2, 2],
        "k": 4,
        "vectors": [
            [[True, 0], [1, 0], [1, 0]],
            [[0, 1], [1, 1], [1, -1]],
            [[1, 1], [1, -1], [0, 1]],
            [[1, -1], [0, 1], [1, 1]],
        ],
    }
    ok_b, _ = check(bad_bool)
    require(not ok_b, "selftest bool entry should fail check()")

    rejected_ext = False
    try:
        extension([2, 2, 2], bad_bool["vectors"])
    except ValueError:
        rejected_ext = True
    require(rejected_ext, "selftest bool entry should raise in extension()")

    rejected_ins = False
    try:
        insert((), [True, 0])
    except ValueError:
        rejected_ins = True
    require(rejected_ins, "selftest bool entry should raise in insert()")

    # Dropped state must be detected as extendible
    dropped = {
        "dims": [2, 2, 2],
        "k": 3,
        "vectors": shifts["vectors"][:-1],
    }
    ok_d, msg_d = check(dropped)
    require(not ok_d and "extendible" in msg_d, "selftest dropped state should be extendible")
    print("verify_upb selftest PASS")


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) == 1 and args[0] == "--selftest":
        _run_selftest()
        return 0
    if len(args) < 1:
        print("usage: verify_upb.py witness.json [...] | --selftest", file=sys.stderr)
        return 2

    ok = True
    for raw_path in args:
        try:
            w = load_strict_json(raw_path, require_trailing_lf=False, allow_floats=False)
        except (OSError, ValueError) as exc:
            ok = False
            print(f"FAIL load error: {exc}  [{raw_path}]")
            continue
        r, msg = check(w)
        ok = ok and r
        dims_str = (
            "x".join(map(str, w["dims"]))
            if isinstance(w, dict) and isinstance(w.get("dims"), list) and all(type(d) is int for d in w["dims"])
            else "?"
        )
        k_val = w.get("k") if isinstance(w, dict) and type(w.get("k")) is int else "?"
        print(f"{'PASS' if r else 'FAIL'} dims={dims_str} k={k_val} {msg}  [{raw_path}]")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
