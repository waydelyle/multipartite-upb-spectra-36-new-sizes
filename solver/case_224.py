#!/usr/bin/env python3
"""2x2x4, k=7: abstract_nogo leaves only qubit structure K_{2,1} + 2K_2 for party 0 and, by symmetry, party 1.

Enumerates all 315 labelled party 1 structures; H = K_7 - E_0 - E_1 must be orthogonally represented in C^4.
"""
import sys
sys.dont_write_bytecode = True

import itertools
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VERIF_DIR = os.path.join(_ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

from _io_guard import require_exact_int

V = range(7)


def structs(num_vertices=7):
    """Yield all labelled K_{2,1} + 2K_2 qubit structures on num_vertices == 7 vertices."""
    n_v = require_exact_int(num_vertices, "num_vertices", min_value=7, max_value=7)
    verts = range(n_v)
    for c in verts:
        for a, b in itertools.combinations([x for x in verts if x != c], 2):
            r = [x for x in verts if x not in (a, b, c)]
            for x in r[1:]:
                o = [y for y in r[1:] if y != x]
                yield (a, b), c, frozenset(map(frozenset, [(a, c), (b, c), (r[0], x), tuple(o)]))


def main():
    import networkx as nx

    S = list(structs())
    p0, c0, E0 = next(s for s in S if s[0] == (0, 1) and s[1] == 2)
    print("labelled", len(S))
    reps = []
    cnt = []
    for p1, c1, E1 in S:
        H = nx.Graph()
        H.add_nodes_from(V)
        for i, j in itertools.combinations(V, 2):
            if frozenset((i, j)) not in E0 | E1:
                H.add_edge(i, j)
        Q0 = [{0, 1}] + [{x} for x in V if x > 1]
        Q1 = [set(p1)] + [{x} for x in V if x not in p1]
        F = [set(H[i]) for i in V] + [set(c) for c in itertools.combinations(V, 3)]
        if any(len(a | b | f) == 7 for a in Q0 for b in Q1 for f in F):
            continue
        G = nx.Graph()
        for i, j in itertools.combinations(V, 2):
            e = frozenset((i, j))
            G.add_edge(i, j, c=tuple(sorted([e in E0, e in E1])), h=H.has_edge(i, j))
        for q, (R, _, _) in enumerate(reps):
            if nx.is_isomorphic(G, R, edge_match=lambda a, b: a == b):
                cnt[q] += 1
                break
        else:
            reps.append((G, H, (p1, sorted(map(sorted, E1)))))
            cnt.append(1)

    for (G, H, x), c in zip(reps, cnt):
        print(
            "survivor x", c,
            "p1", x,
            "H edges", sorted(map(tuple, map(sorted, H.edges))),
            "deg", [H.degree(i) for i in V],
            "K4", [q for q in nx.find_cliques(H) if len(q) >= 4],
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
