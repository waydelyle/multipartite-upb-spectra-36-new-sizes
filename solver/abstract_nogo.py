#!/usr/bin/env python3
"""Complete combinatorial SAT relaxation for nonexistence of size-k UPBs over C (hence R).

Facts per party m on slots: e_ij local orthogonality, p_ij local parallelism.
Every clause is a NECESSARY condition for a genuine UPB, so UNSAT over all cubes
is a nonexistence certificate over C. SAT proves nothing.

Usage:
  python3 solver/abstract_nogo.py k cube_index|count d1(=2) d2 ...
  cubes = isomorphism types of party 0 (qubit) structure.
"""
import sys
sys.dont_write_bytecode = True

import itertools
import os
import random
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VERIF_DIR = os.path.join(_ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

from _io_guard import require, require_exact_int


def types(left, last, excess):
    """Multisets of (a, b): b states on the ray orthogonal to that of a states."""
    require_exact_int(left, "left", min_value=0)
    require_exact_int(excess, "excess", min_value=0)
    require(
        isinstance(last, tuple) and len(last) == 2,
        "last must be a 2-tuple of exact ints",
    )
    require_exact_int(last[0], "last[0]", min_value=0)
    require_exact_int(last[1], "last[1]", min_value=0)
    if left == 0:
        yield []
        return
    for a in range(min(left, 1 + excess), 0, -1):
        for b in range(min(a, left - a), -1, -1):
            if (a, b) <= last:
                for r in types(left - a - b, (a, b), excess):
                    yield [(a, b)] + r


def run_nogo(k, cube_arg, dims):
    """Run the SAT relaxation for exact integer k and dims (with dims[0] == 2)."""
    require_exact_int(k, "k", min_value=2)
    require(isinstance(dims, (list, tuple)) and len(dims) >= 2, "dims must have at least 2 parties")
    dims_list = [require_exact_int(d, f"dims[{idx}]", min_value=2) for idx, d in enumerate(dims)]
    require(dims_list[0] == 2, "party 0 must be a qubit (dims[0] == 2)")

    n = len(dims_list)
    random.seed(5)
    t0 = time.time()
    s = k - 1 - sum(d - 1 for d in dims_list)
    require(s >= 0, "k is below the Alon-Lovasz bound")

    cubes = list(types(k, (99, 99), s))
    if cube_arg == "count":
        print(len(cubes))
        return 0

    cube_idx = require_exact_int(cube_arg, "cube_index", min_value=0, max_value=len(cubes) - 1)
    cube = cubes[cube_idx]

    from pysat.solvers import Solver

    ct = itertools.count(1)
    E = [{} for _ in dims_list]
    Pm = [{} for _ in dims_list]
    for m in range(n):
        for i, j in itertools.combinations(range(k), 2):
            E[m][i, j] = E[m][j, i] = next(ct)
            Pm[m][i, j] = Pm[m][j, i] = next(ct)

    S = Solver("cadical153")
    add = S.add_clause
    V = range(k)
    for i, j in itertools.combinations(V, 2):
        add([E[m][i, j] for m in range(n)])
    for m, D in enumerate(dims_list):
        e, p = E[m], Pm[m]
        for i, j in itertools.combinations(V, 2):
            add([-e[i, j], -p[i, j]])
        for i, j, l in itertools.permutations(V, 3):
            add([-p[i, j], -p[j, l], p[i, l]])
            add([-p[i, j], -e[j, l], e[i, l]])
        if D == 2:
            for i, j, a in itertools.permutations(V, 3):
                add([-e[i, a], -e[j, a], p[i, j]])
        if D == 3:
            for i, j in itertools.combinations(V, 2):
                for a, b in itertools.combinations([x for x in V if x not in (i, j)], 2):
                    add([-e[i, a], -e[i, b], -e[j, a], -e[j, b], p[i, j], p[a, b]])
        if D + 1 <= k:
            for c in itertools.combinations(V, D + 1):
                add([-e[x] for x in itertools.combinations(c, 2)])
        if 3 <= D <= 5:
            for c in itertools.combinations(V, D - 1):
                for a, b in itertools.combinations([x for x in V if x not in c], 2):
                    add([-e[x] for x in itertools.combinations(c, 2)] + [-e[x, y] for x in c for y in (a, b)] + [p[a, b]])
        for i in V:
            o = [x for x in V if x != i]
            B = D - 1 + s
            if B < len(o):
                for c in itertools.combinations(o, B + 1):
                    add([-e[i, x] for x in c])

    q = 0
    cl = {}
    for t, (a, b) in enumerate(cube):
        for _ in range(a):
            cl[q] = (t, 0)
            q += 1
        for _ in range(b):
            cl[q] = (t, 1)
            q += 1
    for i, j in itertools.combinations(V, 2):
        (t, x), (u, y) = cl[i], cl[j]
        add([Pm[0][i, j] if cl[i] == cl[j] else -Pm[0][i, j]])
        add([E[0][i, j] if t == u and x != y else -E[0][i, j]])

    full = frozenset(V)
    cuts = set()
    it = 0

    def lits(why, g):
        r = []
        for kind, m, i, j in why:
            v = (E if kind != "p" and kind != "np" else Pm)[m][g[i], g[j]]
            r.append(v if kind == "np" else -v)
        return r

    while S.solve():
        M = set(x for x in S.get_model() if x > 0)
        it += 1
        fam = []
        for m, D in enumerate(dims_list):
            ad = lambda i: {x for x in V if x != i and E[m][i, x] in M}
            pc = lambda i: {x for x in V if x == i or Pm[m][i, x] in M}
            cc = [{x: [("p", m, i, x)] if x != i else [] for x in pc(i)} for i in V]
            F = [({x: [("e", m, i, x)] for x in ad(i)}, []) for i in V]

            def un(c):
                w = {}
                for i in c:
                    for x, y in cc[i].items():
                        if x not in w or not y:
                            w[x] = y
                return w

            F += [(un(c), []) for c in itertools.combinations(V, D - 1)]
            if D >= 4:
                for i, j in itertools.combinations(V, 2):
                    if Pm[m][i, j] in M:
                        continue
                    c0 = {x: [("e", m, i, x), ("e", m, j, x)] for x in ad(i) & ad(j)}
                    if len(c0) <= D - 2:
                        continue
                    for l in V:
                        w = dict(cc[l])
                        w.update({x: y for x, y in c0.items() if x not in w or w[x]})
                        F.append((w, [("np", m, i, j)]))
            best = {}
            for w, b in F:
                f = frozenset(w)
                if f not in best:
                    best[f] = (w, b)
            fam.append([(f, best[f]) for f in best if not any(f < g for g in best)])
        found = []

        def rec(o, cv, why):
            if cv == full:
                found.append(why)
                return True
            if o == n:
                return False
            for f, (w, b) in sorted(fam[o], key=lambda z: -len(z[0] - cv)):
                new = f - cv
                if rec(o + 1, cv | f, why + b + [r for x in new for r in w[x]]) and len(found) >= 6:
                    return True
            return bool(found) and len(found) >= 6

        rec(0, frozenset(), [])
        if not found:
            print(f"SAT_RELAXATION cube={cube} it={it} t={time.time() - t0:.1f}")
            for m in range(n):
                print(
                    " party", m, "d", dims_list[m],
                    "edges", [(i, j) for i, j in itertools.combinations(V, 2) if E[m][i, j] in M],
                    "par", [(i, j) for i, j in itertools.combinations(V, 2) if Pm[m][i, j] in M],
                )
            return 0
        for why in found:
            for r in range(60):
                g = list(V)
                if r:
                    random.shuffle(g)
                c = tuple(sorted(set(lits(why, g))))
                if c not in cuts:
                    cuts.add(c)
                    add(c)

    print(f"UNSAT cube={cube} it={it} cuts={len(cuts)} t={time.time() - t0:.1f}")
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) < 4:
        print("usage: abstract_nogo.py k cube_index|count d1(=2) d2 ...", file=sys.stderr)
        return 2
    try:
        k = int(args[0])
        cube_arg = "count" if args[1] == "count" else int(args[1])
        dims = [int(x) for x in args[2:]]
        return run_nogo(k, cube_arg, dims)
    except ValueError as exc:
        print(f"FAIL abstract_nogo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
