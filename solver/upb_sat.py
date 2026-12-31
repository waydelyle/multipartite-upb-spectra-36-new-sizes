#!/usr/bin/env python3
"""SAT + lazy cuts search for UPBs over finite exact integer ray alphabets.

Usage:
  python3 solver/upb_sat.py k seconds maxabs seed d1 d2 ...
Note: d=2 parties use ceil(k/2) generic orthogonal pairs. UNSAT is a no-go only inside the stated alphabet.
"""
import sys
sys.dont_write_bytecode = True

import itertools
import math
import os
import random
import time
from math import gcd, lcm

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VERIF_DIR = os.path.join(_ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

from _io_guard import dump_strict_json, require, require_exact_int


def _require_int_vec(v, label="vector"):
    require(isinstance(v, (list, tuple)) and len(v) >= 1, f"{label}: must be non-empty sequence")
    for idx, x in enumerate(v):
        require_exact_int(x, f"{label}[{idx}]")
    return v


def norm(v):
    """Normalize a nonzero exact integer vector to a primitive ray with positive first nonzero."""
    _require_int_vec(v, label="norm")
    g = 0
    for x in v:
        g = gcd(g, abs(x))
    if g == 0:
        return None
    s = next(1 if x > 0 else -1 for x in v if x)
    return tuple(s * x // g for x in v)


def det(M):
    """Exact integer matrix determinant."""
    require(isinstance(M, (list, tuple)) and len(M) >= 1, "det: matrix must be non-empty")
    n = len(M)
    for r_idx, row in enumerate(M):
        require(isinstance(row, (list, tuple)) and len(row) == n, f"det: row {r_idx} length mismatch")
        for c_idx, x in enumerate(row):
            require_exact_int(x, f"det[{r_idx}][{c_idx}]")
    if n == 1:
        return M[0][0]
    return sum((-1) ** c * M[0][c] * det([r[:c] + r[c + 1:] for r in M[1:]]) for c in range(n) if M[0][c])


def cross(rows):
    """Exact integer generalized cross product of (D - 1) rows in Z^D."""
    require(isinstance(rows, (list, tuple)) and len(rows) >= 1, "cross: rows must be non-empty")
    D = len(rows) + 1
    for r_idx, row in enumerate(rows):
        _require_int_vec(row, label=f"cross[{r_idx}]")
        require(len(row) == D, f"cross: row {r_idx} must have length {D}")
    return norm([(-1) ** c * det([list(r[:c] + r[c + 1:]) for r in rows]) for c in range(D)])


def dot(a, b):
    """Exact integer inner product."""
    _require_int_vec(a, label="dot a")
    _require_int_vec(b, label="dot b")
    require(len(a) == len(b), "dot: vector lengths differ")
    return sum(x * y for x, y in zip(a, b))


def alphabet(D, k, maxabs):
    """Build exact integer ray alphabet for dimension D."""
    require_exact_int(D, "D", min_value=2)
    require_exact_int(k, "k", min_value=2)
    require_exact_int(maxabs, "maxabs", min_value=1)
    if D == 2:
        out = []
        for t in range((k + 1) // 2):
            out += [(1, t), (-t, 1)] if t else [(1, 0), (0, 1)]
        return [norm(v) for v in out]
    return sorted(
        {norm(v) for v in itertools.product(range(-maxabs, maxabs + 1), repeat=D) if any(v)},
        key=lambda v: (sum(map(abs, v)), v),
    )


def run_sat(k, time_limit, maxabs, seed, dims):
    """Run SAT + lazy cuts search over exact integer ray alphabets."""
    require_exact_int(k, "k", min_value=2)
    require(isinstance(time_limit, (int, float)) and type(time_limit) is not bool and math.isfinite(time_limit) and time_limit > 0.0, "seconds must be positive finite number")
    require_exact_int(maxabs, "maxabs", min_value=1)
    require_exact_int(seed, "seed")
    require(isinstance(dims, (list, tuple)) and len(dims) >= 2, "dims must have at least 2 parties")
    dims_list = [require_exact_int(d, f"dims[{idx}]", min_value=2) for idx, d in enumerate(dims)]

    from pysat.solvers import Solver

    random.seed(seed)
    t0 = time.time()
    al = [alphabet(D, k, maxabs) for D in dims_list]
    n = len(dims_list)
    cnt = itertools.count(1)
    X = [[[next(cnt) for _ in al[m]] for _ in range(k)] for m in range(n)]
    S = Solver("cadical153")
    for m in range(n):
        for i in range(k):
            S.add_clause(X[m][i])
            for a, b in itertools.combinations(X[m][i], 2):
                S.add_clause([-a, -b])

    perp = [[[b for b in range(len(al[m])) if dot(al[m][a], al[m][b]) == 0] for a in range(len(al[m]))] for m in range(n)]
    for i, j in itertools.combinations(range(k), 2):
        o = [next(cnt) for _ in range(n)]
        S.add_clause(o)
        for m in range(n):
            for a in range(len(al[m])):
                S.add_clause([-o[m], -X[m][i][a]] + [X[m][j][b] for b in perp[m][a]])
                S.add_clause([-o[m], -X[m][j][a]] + [X[m][i][b] for b in perp[m][a]])

    for i in range(k - 1 if seed <= 1 else 0):
        for a in range(len(al[0])):
            for b in range(a):
                S.add_clause([-X[0][i][a], -X[0][i + 1][b]])
    for m in range(n):
        if dims_list[m] == 2 and seed <= 1 and m:
            S.add_clause([X[m][0][0]])

    if seed > 1:
        def order(f, x):
            y = f(x)
            c = 1
            while y != x:
                y = f(y)
                c += 1
            return c

        idx = [{v: q for q, v in enumerate(al[m])} for m in range(n)]
        while True:
            pi = list(range(n))
            for D in set(dims_list):
                g = [m for m in range(n) if dims_list[m] == D]
                h = g[:]
                if random.random() < 0.7:
                    random.shuffle(h)
                for p, q in zip(g, h):
                    pi[p] = q
            loc = []
            for m in range(n):
                D = dims_list[m]
                if D == 2:
                    sw = random.random() < 0.4
                    loc.append((lambda q: q ^ 1) if sw else (lambda q: q))
                else:
                    P = list(range(D))
                    sg = [1] * D
                    if random.random() < 0.7:
                        random.shuffle(P)
                    if random.random() < 0.5:
                        sg = [random.choice([1, -1]) for _ in range(D)]
                    T = [idx[m][norm([sg[c] * v[P[c]] for c in range(D)])] for v in al[m]]
                    loc.append(lambda q, T=T: T[q])

            def act(pt):
                m, q = pt
                return pi[m], loc[pi[m]](q)

            r = 1
            for m in range(n):
                for q in range(len(al[m])):
                    r = lcm(r, order(act, (m, q)))
            if not 2 <= r <= 6:
                continue
            divs = [c for c in range(1, r + 1) if r % c == 0]
            cyc = []
            left = k
            while left:
                c = random.choice([x for x in divs if x <= left] + [r] * 3 * (r <= left))
                cyc.append(c)
                left -= c
            if max(cyc) > 1 and len(cyc) < k - 1:
                break
        s = [0] * k
        p = 0
        for c in cyc:
            for q in range(c):
                s[p + q] = p + (q + 1) % c
            p += c
        for m in range(n):
            for i in range(k):
                for q in range(len(al[m])):
                    m2, q2 = act((m, q))
                    S.add_clause([-X[m][i][q], X[m2][s[i]][q2]])
        print("SYM pi", pi, "order", r, "cycles", cyc, flush=True)

    nz = {}

    def nonzero(m, i, h):
        if (m, i, h) not in nz:
            y = nz[m, i, h] = next(cnt)
            S.add_clause([-y] + [X[m][i][a] for a in range(len(al[m])) if dot(al[m][a], h)])
        return nz[m, i, h]

    cut = set()

    def addcut(H):
        if H in cut:
            return
        cut.add(H)
        cl = []
        for i in range(k):
            w = next(cnt)
            cl.append(w)
            for m in range(n):
                S.add_clause([-w, nonzero(m, i, H[m])])
        S.add_clause(cl)

    def extensions(st):
        F = []
        for m in range(n):
            d = {}
            vs = sorted({s[m] for s in st})
            for c in itertools.combinations(vs, dims_list[m] - 1):
                h = cross(c)
                if h:
                    d[h] = frozenset(i for i in range(k) if dot(h, st[i][m]) == 0)
            if not d:
                U = [tuple(int(a == b) for a in range(dims_list[m])) for b in range(dims_list[m])]
                for r in range(1, dims_list[m]):
                    for c in itertools.combinations(vs, dims_list[m] - 1 - r) if len(vs) >= dims_list[m] - 1 - r else []:
                        for u in itertools.combinations(U, r):
                            h = cross(c + u)
                            if h:
                                d[h] = frozenset(i for i in range(k) if dot(h, st[i][m]) == 0)
                    if any(len(z) == k for z in d.values()):
                        break
            its = list(d.items())
            F.append([(h, z) for h, z in its if not any(z < z2 for _, z2 in its)])
        out = []

        def rec(m, cv, H):
            if len(out) > 400:
                return
            if m == n:
                if len(cv) == k:
                    out.append(tuple(H))
                return
            for h, z in F[m]:
                rec(m + 1, cv | z, H + [h])

        rec(0, frozenset(), [])
        return out

    it = 0
    while time.time() - t0 < time_limit:
        if not S.solve():
            print(f"UNSAT_IN_ALPHABET k={k} dims={dims_list} maxabs={maxabs} cuts={len(cut)} it={it} t={time.time() - t0:.1f}")
            return 0
        M = set(x for x in S.get_model() if x > 0)
        st = [tuple(al[m][next(a for a in range(len(al[m])) if X[m][i][a] in M)] for m in range(n)) for i in range(k)]
        it += 1
        ex = extensions(st)
        if not ex:
            print("FOUND " + dump_strict_json({"dims": dims_list, "k": k, "vectors": st}))
            print(f"it={it} cuts={len(cut)} t={time.time() - t0:.1f}")
            return 0
        random.shuffle(ex)
        for H in ex[:40]:
            addcut(H)

    print(f"TIMEOUT k={k} dims={dims_list} it={it} cuts={len(cut)}")
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) < 6:
        print("usage: upb_sat.py k seconds maxabs seed d1 d2 ...", file=sys.stderr)
        return 2
    try:
        k = int(args[0])
        tl = float(args[1])
        maxabs = int(args[2])
        seed = int(args[3])
        dims = [int(x) for x in args[4:]]
        return run_sat(k, tl, maxabs, seed, dims)
    except ValueError as exc:
        print(f"FAIL upb_sat: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
