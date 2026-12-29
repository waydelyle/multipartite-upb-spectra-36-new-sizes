#!/usr/bin/env python3
"""SAT + lazy cuts search for UPBs over finite exact integer ray alphabets.

Usage:
  python3 solver/upb_sat.py k seconds maxabs seed d1 d2 ...
Note: d=2 parties use ceil(k/2) generic orthogonal pairs. UNSAT is a no-go only inside the stated alphabet.
"""
import itertools
import json
import random
import sys
import time
from math import gcd, lcm
from pysat.solvers import Solver

k = int(sys.argv[1])
TL = float(sys.argv[2])
A = int(sys.argv[3])
seed = int(sys.argv[4])
dims = list(map(int, sys.argv[5:]))
random.seed(seed)
t0 = time.time()


def norm(v):
    g = 0
    for x in v:
        g = gcd(g, abs(x))
    if g == 0:
        return None
    s = next(1 if x > 0 else -1 for x in v if x)
    return tuple(s * x // g for x in v)


def det(M):
    if len(M) == 1:
        return M[0][0]
    return sum((-1) ** c * M[0][c] * det([r[:c] + r[c + 1:] for r in M[1:]]) for c in range(len(M)) if M[0][c])


def cross(rows):
    D = len(rows) + 1
    return norm([(-1) ** c * det([list(r[:c] + r[c + 1:]) for r in rows]) for c in range(D)])


dot = lambda a, b: sum(x * y for x, y in zip(a, b))


def alphabet(D):
    if D == 2:
        out = []
        for t in range((k + 1) // 2):
            out += [(1, t), (-t, 1)] if t else [(1, 0), (0, 1)]
        return [norm(v) for v in out]
    return sorted(
        {norm(v) for v in itertools.product(range(-A, A + 1), repeat=D) if any(v)},
        key=lambda v: (sum(map(abs, v)), v),
    )


al = [alphabet(D) for D in dims]
n = len(dims)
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
    if dims[m] == 2 and seed <= 1 and m:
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
        for D in set(dims):
            g = [m for m in range(n) if dims[m] == D]
            h = g[:]
            if random.random() < 0.7:
                random.shuffle(h)
            for p, q in zip(g, h):
                pi[p] = q
        loc = []
        for m in range(n):
            D = dims[m]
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
        for c in itertools.combinations(vs, dims[m] - 1):
            h = cross(c)
            if h:
                d[h] = frozenset(i for i in range(k) if dot(h, st[i][m]) == 0)
        if not d:
            U = [tuple(int(a == b) for a in range(dims[m])) for b in range(dims[m])]
            for r in range(1, dims[m]):
                for c in itertools.combinations(vs, dims[m] - 1 - r) if len(vs) >= dims[m] - 1 - r else []:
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
while time.time() - t0 < TL:
    if not S.solve():
        print(f"UNSAT_IN_ALPHABET k={k} dims={dims} maxabs={A} cuts={len(cut)} it={it} t={time.time() - t0:.1f}")
        sys.exit()
    M = set(x for x in S.get_model() if x > 0)
    st = [tuple(al[m][next(a for a in range(len(al[m])) if X[m][i][a] in M)] for m in range(n)) for i in range(k)]
    it += 1
    ex = extensions(st)
    if not ex:
        print("FOUND " + json.dumps({"dims": dims, "k": k, "vectors": st}))
        print(f"it={it} cuts={len(cut)} t={time.time() - t0:.1f}")
        sys.exit()
    random.shuffle(ex)
    for H in ex[:40]:
        addcut(H)

print(f"TIMEOUT k={k} dims={dims} it={it} cuts={len(cut)}")
