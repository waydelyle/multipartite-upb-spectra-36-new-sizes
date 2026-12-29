#!/usr/bin/env python3
"""Graph-first constructive search: SAT models of the necessary-condition relaxation -> exact integer
realisation by nullspace sampling along elimination orders -> exact unextendibility test (integer Gauss).

Usage:
  python3 solver/graph_realize.py k seed seconds outdir d1 d2 ...
Note: uses heuristic blocking, so exhaustion here is not a nonexistence proof.
"""
import itertools
import json
import os
import random
import sys
import time
from fractions import Fraction
from math import gcd
from pysat.solvers import Solver

k = int(sys.argv[1])
seed = int(sys.argv[2])
TL = float(sys.argv[3])
out = sys.argv[4]
dims = list(map(int, sys.argv[5:]))
n = len(dims)
random.seed(seed)
t0 = time.time()
s = k - 1 - sum(d - 1 for d in dims)

ct = itertools.count(1)
E = [{} for _ in dims]
Pm = [{} for _ in dims]
for m in range(n):
    for i, j in itertools.combinations(range(k), 2):
        E[m][i, j] = E[m][j, i] = next(ct)
        Pm[m][i, j] = Pm[m][j, i] = next(ct)

S = Solver("glucose4")
add = S.add_clause
V = range(k)
for i, j in itertools.combinations(V, 2):
    add([E[m][i, j] for m in range(n)])
for m, D in enumerate(dims):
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


def null(rows, D):
    """Exact rational nullspace basis."""
    M = [[Fraction(x) for x in r] for r in rows]
    piv = []
    r = 0
    for c in range(D):
        z = next((i for i in range(r, len(M)) if M[i][c]), None)
        if z is None:
            continue
        M[r], M[z] = M[z], M[r]
        q = M[r][c]
        M[r] = [x / q for x in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c]:
                q = M[i][c]
                M[i] = [x - q * y for x, y in zip(M[i], M[r])]
        piv.append(c)
        r += 1
    B = []
    for f in range(D):
        if f in piv:
            continue
        v = [Fraction(0)] * D
        v[f] = Fraction(1)
        for i, c in enumerate(piv):
            v[c] = -M[i][f]
        B.append(v)
    return B


def prim(v):
    l = 1
    for x in v:
        l = l * x.denominator // gcd(l, x.denominator)
    w = [int(x * l) for x in v]
    g = 0
    for x in w:
        g = gcd(g, abs(x))
    return [x // g for x in w] if g else None


def realise(D, edges, cls):
    C = sorted(set(cls.values()))
    nb = {c: set() for c in C}
    for i, j in edges:
        nb[cls[i]].add(cls[j])
        nb[cls[j]].add(cls[i])
    rem = set(C)
    order = []
    while rem:
        dg = {c: len(nb[c] & rem) for c in rem}
        lo = min(dg.values())
        c = random.choice([c for c in rem if dg[c] == lo])
        order.append(c)
        rem.discard(c)
    vec = {}
    for c in reversed(order):
        B = null([vec[x] for x in nb[c] if x in vec], D)
        if not B:
            return None
        for _ in range(8):
            co = [random.randint(-3, 3) for _ in B]
            w = prim([sum(q * b[z] for q, b in zip(co, B)) for z in range(D)]) if any(co) else None
            if w:
                break
        else:
            return None
        vec[c] = w
    return [vec[cls[i]] for i in V]


def unext(st):
    def red(bs, v):
        v = list(v)
        for p, r in bs:
            if v[p]:
                a, b = r[p], v[p]
                v = [a * x - b * y for x, y in zip(v, r)]
                g = 0
                for x in v:
                    g = gcd(g, abs(x))
                if g > 1:
                    v = [x // g for x in v]
        p = next((i for i, x in enumerate(v) if x), None)
        return bs if p is None else bs + ((p, tuple(v)),)

    seen = set()

    def go(i, b):
        if i == k:
            return False
        if (i, b) in seen:
            return True
        seen.add((i, b))
        for m in range(n):
            q = red(b[m], st[i][m])
            if len(q) < dims[m] and not go(i + 1, b[:m] + (q,) + b[m + 1:]):
                return False
        return True

    return go(0, tuple(() for _ in dims))


S.set_phases([random.choice([1, -1]) * x for x in range(1, 2 * n * k * (k - 1) // 2 + 1)])
full = frozenset(V)
cuts = set()
it = 0


def lits(why, g):
    r = []
    for kind, m, i, j in why:
        v = (E if kind != "p" and kind != "np" else Pm)[m][g[i], g[j]]
        r.append(v if kind == "np" else -v)
    return r


nm = 0
while time.time() - t0 < TL and S.solve():
    M = set(x for x in S.get_model() if x > 0)
    it += 1
    fam = []
    for m, D in enumerate(dims):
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
        nm += 1
        ed = [[(i, j) for i, j in itertools.combinations(V, 2) if E[m][i, j] in M] for m in range(n)]
        for q in itertools.combinations(V, 2):
            ow = [m for m in range(n) if q in ed[m]]
            for m in ow:
                if dims[m] > 2 and len(ow) > 1:
                    ed[m].remove(q)
                    ow.remove(m)
        cls = [{i: min([i] + [j for j in V if j != i and Pm[m][i, j] in M]) for i in V} for m in range(n)]
        for t in range(25):
            R = [realise(dims[m], ed[m], cls[m]) for m in range(n)]
            if any(r is None for r in R):
                if t > 5:
                    break
                continue
            st = [[R[m][i] for m in range(n)] for i in V]
            if all(any(sum(x * y for x, y in zip(st[i][m], st[j][m])) == 0 for m in range(n)) for i, j in itertools.combinations(V, 2)) and unext(st):
                f = os.path.join(out, f"upb_{'x'.join(map(str, dims))}_k{k}.json")
                with open(f + f".{seed}", "w", encoding="utf-8") as fh:
                    json.dump({"dims": dims, "k": k, "vectors": st}, fh)
                os.replace(f + f".{seed}", f)
                print(f"FOUND dims={dims} k={k} seed={seed} models={nm} it={it} t={time.time() - t0:.1f}")
                sys.exit()
        for r in range(40):
            g = list(V)
            if r:
                random.shuffle(g)
            add([-E[m][g[i], g[j]] for m in range(n) for i, j in ed[m]])
        continue
    for why in found:
        for r in range(int(os.environ.get("PERM", "60"))):
            g = list(V)
            if r:
                random.shuffle(g)
            c = tuple(sorted(set(lits(why, g))))
            if c not in cuts:
                cuts.add(c)
                add(c)

print(f"END dims={dims} k={k} seed={seed} models_tried={nm} it={it} cuts={len(cuts)} t={time.time() - t0:.1f}")
