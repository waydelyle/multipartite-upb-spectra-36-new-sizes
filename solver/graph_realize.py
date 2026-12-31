#!/usr/bin/env python3
"""Graph-first constructive search: SAT solutions of the necessary-condition relaxation -> exact integer
realisation by nullspace sampling along elimination orders -> exact unextendibility test (integer Gauss).

Usage:
  python3 solver/graph_realize.py k seed seconds outdir d1 d2 ...
Note: uses heuristic blocking, so exhaustion here is not a nonexistence proof.
"""
import sys
sys.dont_write_bytecode = True

import itertools
import math
import os
import random
import secrets
import time
from fractions import Fraction
from math import gcd

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VERIF_DIR = os.path.join(_ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

from _io_guard import (
    dump_strict_json,
    require,
    require_exact_int,
    resolve_safe_path,
)


def _require_scalar(x, label="entry"):
    t = type(x)
    if t is not int and t is not Fraction:
        raise ValueError(f"{label}: expected exact int or Fraction, got {t.__name__}")
    return x


def null(rows, D):
    """Exact rational nullspace basis."""
    require_exact_int(D, "D", min_value=1)
    require(isinstance(rows, (list, tuple)), "rows must be sequence")
    M = []
    for r_idx, r in enumerate(rows):
        require(isinstance(r, (list, tuple)) and len(r) == D, f"row {r_idx}: length mismatch")
        M.append([Fraction(_require_scalar(x, f"rows[{r_idx}][{c_idx}]")) for c_idx, x in enumerate(r)])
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
    """Normalize a rational/integer vector to a primitive integer list."""
    require(isinstance(v, (list, tuple)) and len(v) >= 1, "prim input must be non-empty sequence")
    fracs = [Fraction(_require_scalar(x, f"prim[{idx}]")) for idx, x in enumerate(v)]
    l = 1
    for x in fracs:
        l = l * x.denominator // gcd(l, x.denominator)
    w = [int(x * l) for x in fracs]
    g = 0
    for x in w:
        g = gcd(g, abs(x))
    return [x // g for x in w] if g else None


def realise(D, edges, cls, num_vertices):
    """Sample an exact integer orthogonal representation of a local party graph."""
    require_exact_int(D, "D", min_value=2)
    require_exact_int(num_vertices, "num_vertices", min_value=1)
    require(isinstance(cls, dict) and len(cls) == num_vertices, "cls must map every vertex 0..num_vertices-1")
    clean_cls = {}
    for k, val in cls.items():
        vk = require_exact_int(k, "cls vertex key", min_value=0, max_value=num_vertices - 1)
        cv = require_exact_int(val, f"cls[{vk}] class id")
        clean_cls[vk] = cv
    require(len(clean_cls) == num_vertices, "cls must cover all vertices 0..num_vertices-1")
    require(isinstance(edges, (list, tuple, set, frozenset)), "edges must be a collection of vertex pairs")
    clean_edges = []
    for e_idx, edge in enumerate(edges):
        require(isinstance(edge, (list, tuple)) and len(edge) == 2, f"edges[{e_idx}] must be a 2-tuple")
        u = require_exact_int(edge[0], f"edges[{e_idx}][0]", min_value=0, max_value=num_vertices - 1)
        v = require_exact_int(edge[1], f"edges[{e_idx}][1]", min_value=0, max_value=num_vertices - 1)
        clean_edges.append((u, v))
    V = range(num_vertices)
    C = sorted(set(clean_cls.values()))
    nb = {c: set() for c in C}
    for i, j in clean_edges:
        nb[clean_cls[i]].add(clean_cls[j])
        nb[clean_cls[j]].add(clean_cls[i])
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
    return [vec[clean_cls[i]] for i in V]


def unext(dims, st):
    """Exact integer Gaussian elimination check for unextendibility."""
    require(isinstance(dims, (list, tuple)) and len(dims) >= 2, "dims must have at least 2 parties")
    dims_list = [require_exact_int(d, f"dims[{idx}]", min_value=2) for idx, d in enumerate(dims)]
    require(isinstance(st, (list, tuple)) and len(st) >= 1, "st must be non-empty")
    k = len(st)
    n = len(dims_list)
    for i, state in enumerate(st):
        require(isinstance(state, (list, tuple)) and len(state) == n, f"st[{i}]: party count mismatch")
        for m, vec in enumerate(state):
            require(isinstance(vec, (list, tuple)) and len(vec) == dims_list[m], f"st[{i}][{m}]: length mismatch")
            for idx, x in enumerate(vec):
                require_exact_int(x, f"st[{i}][{m}][{idx}]")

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
            if len(q) < dims_list[m] and not go(i + 1, b[:m] + (q,) + b[m + 1:]):
                return False
        return True

    return go(0, tuple(() for _ in dims_list))


def _atomic_write_witness(out_dir, filename, payload_obj):
    safe_dir = resolve_safe_path(out_dir, expect="dir")
    dir_flags = (
        os.O_RDONLY
        | os.O_DIRECTORY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    stage_flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    data = dump_strict_json(payload_obj).encode("utf-8")
    dir_fd = os.open(safe_dir, dir_flags)
    try:
        tmp_name = f".{filename}.{os.getpid()}.{secrets.token_hex(8)}.tmp"
        fd = os.open(tmp_name, stage_flags, 0o644, dir_fd=dir_fd)
        try:
            view = memoryview(data)
            written = 0
            while written < len(view):
                w = os.write(fd, view[written:])
                require(w > 0, "Short write staging witness")
                written += w
            os.fsync(fd)
        except Exception:
            os.close(fd)
            try:
                os.unlink(tmp_name, dir_fd=dir_fd)
            except OSError:
                pass
            raise
        os.close(fd)
        os.replace(tmp_name, filename, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
    finally:
        os.close(dir_fd)


def run_search(k, seed, time_limit, out_dir, dims):
    """Run graph-first constructive search for a size-k UPB in dims."""
    require_exact_int(k, "k", min_value=2)
    require_exact_int(seed, "seed")
    require(isinstance(time_limit, (int, float)) and type(time_limit) is not bool and math.isfinite(time_limit) and time_limit > 0.0, "seconds must be positive finite number")
    safe_out = resolve_safe_path(out_dir, expect="dir")
    require(isinstance(dims, (list, tuple)) and len(dims) >= 2, "dims must have at least 2 parties")
    dims_list = [require_exact_int(d, f"dims[{idx}]", min_value=2) for idx, d in enumerate(dims)]

    from pysat.solvers import Solver

    n = len(dims_list)
    random.seed(seed)
    t0 = time.time()
    s = k - 1 - sum(d - 1 for d in dims_list)
    require(s >= 0, "k is below the Alon-Lovasz bound")

    ct = itertools.count(1)
    E = [{} for _ in dims_list]
    Pm = [{} for _ in dims_list]
    for m in range(n):
        for i, j in itertools.combinations(range(k), 2):
            E[m][i, j] = E[m][j, i] = next(ct)
            Pm[m][i, j] = Pm[m][j, i] = next(ct)

    S = Solver("glucose4")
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
    perm_count = int(os.environ.get("PERM", "60"))
    require_exact_int(perm_count, "PERM", min_value=1)

    while time.time() - t0 < time_limit and S.solve():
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
            nm += 1
            ed = [[(i, j) for i, j in itertools.combinations(V, 2) if E[m][i, j] in M] for m in range(n)]
            for q in itertools.combinations(V, 2):
                ow = [m for m in range(n) if q in ed[m]]
                for m in ow:
                    if dims_list[m] > 2 and len(ow) > 1:
                        ed[m].remove(q)
                        ow.remove(m)
            cls = [{i: min([i] + [j for j in V if j != i and Pm[m][i, j] in M]) for i in V} for m in range(n)]
            for t in range(25):
                R = [realise(dims_list[m], ed[m], cls[m], k) for m in range(n)]
                if any(r is None for r in R):
                    if t > 5:
                        break
                    continue
                st = [[R[m][i] for m in range(n)] for i in V]
                if (
                    all(
                        any(sum(x * y for x, y in zip(st[i][m], st[j][m])) == 0 for m in range(n))
                        for i, j in itertools.combinations(V, 2)
                    )
                    and unext(dims_list, st)
                ):
                    fname = f"upb_{'x'.join(map(str, dims_list))}_k{k}.json"
                    _atomic_write_witness(safe_out, fname, {"dims": dims_list, "k": k, "vectors": st})
                    print(f"FOUND dims={dims_list} k={k} seed={seed} solutions={nm} it={it} t={time.time() - t0:.1f}")
                    return 0
            for r in range(40):
                g = list(V)
                if r:
                    random.shuffle(g)
                add([-E[m][g[i], g[j]] for m in range(n) for i, j in ed[m]])
            continue
        for why in found:
            for r in range(perm_count):
                g = list(V)
                if r:
                    random.shuffle(g)
                c = tuple(sorted(set(lits(why, g))))
                if c not in cuts:
                    cuts.add(c)
                    add(c)

    print(f"END dims={dims_list} k={k} seed={seed} solutions_tried={nm} it={it} cuts={len(cuts)} t={time.time() - t0:.1f}")
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) < 6:
        print("usage: graph_realize.py k seed seconds outdir d1 d2 ...", file=sys.stderr)
        return 2
    try:
        k = int(args[0])
        seed = int(args[1])
        tl = float(args[2])
        out_dir = args[3]
        dims = [int(x) for x in args[4:]]
        return run_search(k, seed, tl, out_dir, dims)
    except (OSError, ValueError) as exc:
        print(f"FAIL graph_realize: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
