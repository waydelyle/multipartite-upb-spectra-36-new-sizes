#!/usr/bin/env python3
"""Explicit Feng direct-sum closure (Feng 2006; Lemma 2 of arXiv:2608.01438).

Builds exact integer witnesses for all sizes reachable from witnesses/base/*.json.
By default runs in dry-run reporting mode; pass --write to regenerate witnesses/derived/*.json
and data/spectrum_status.json.
"""
import argparse
import glob
import itertools
import json
import os
from functools import lru_cache
from math import prod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_base(base_dir):
    base = {}
    for f in sorted(glob.glob(os.path.join(base_dir, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            w = json.load(fh)
        base.setdefault(tuple(w["dims"]), {})[w["k"]] = w["vectors"]
    return base


def full(d):
    return [
        [[int(a == b) for a in range(D)] for b, D in zip(t, d)]
        for t in itertools.product(*map(range, d))
    ]


r = lambda a, b: set(range(a, b + 1))
TABLE = {
    (2, 2, 2): {4},
    (2, 2, 3): r(6, 8),
    (2, 2, 4): {6} | r(8, 12),
    (2, 2, 5): r(8, 16),
    (2, 2, 6): {8} | r(10, 20),
    (2, 3, 3): {6} | r(9, 14),
    (2, 3, 4): r(12, 20),
    (2, 3, 5): {8} | r(15, 26),
    (2, 3, 6): r(18, 32),
    (2, 4, 4): {8} | r(16, 28),
    (2, 4, 5): r(18, 36),
    (2, 4, 6): {10} | r(24, 44),
    (3, 3, 3): {7} | r(13, 23),
    (3, 3, 4): {8} | r(17, 32),
    (3, 3, 5): {9} | r(22, 41),
    (2, 2, 2, 3): {6} | r(11, 20),
    (2, 2, 3, 3): r(16, 32),
    (2, 3, 3, 3): {8} | r(25, 50),
}


def compute_closure(base):
    @lru_cache(None)
    def sizes(d):
        out = {k: (v, "base") for k, v in base.get(d, {}).items()}
        out[prod(d)] = (full(d), "full")
        for m in range(len(d)):
            if m and d[m] == d[m - 1]:
                continue
            for a in range(1, d[m] // 2 + 1):
                b = d[m] - a
                L = [part(d, m, a), part(d, m, b)]
                for x, (vx, _) in L[0].items():
                    for y, (vy, _) in L[1].items():
                        if x + y not in out:
                            g = lambda vs, pre, post: [
                                [[0] * pre + list(s[q]) + [0] * post if q == m else s[q] for q in range(len(d))]
                                for s in vs
                            ]
                            out[x + y] = (
                                g(vx, 0, b) + g(vy, a, 0),
                                f"split party {m} of {d} as {a}+{b}, sizes {x}+{y}",
                            )
        return out

    def part(d, m, a):
        e = list(d)
        e[m] = a
        idx = [i for i in range(len(d)) if e[i] > 1]
        if not idx:
            return {1: ([[[1]] * len(d)], "full")}
        o = sorted(idx, key=lambda i: e[i])
        sub = sizes(tuple(e[i] for i in o))
        res = {}
        for k, (v, h) in sub.items():
            res[k] = (
                [[s[o.index(i)] if i in o else [1] for i in range(len(d))] for s in v],
                h,
            )
        return res

    return sizes


def main():
    parser = argparse.ArgumentParser(description="Compute Feng direct-sum UPB closure")
    parser.add_argument("--write", action="store_true", help="Write derived witnesses and spectrum_status.json")
    args = parser.parse_args()

    base = load_base(os.path.join(ROOT, "witnesses", "base"))
    sizes = compute_closure(base)
    derived_dir = os.path.join(ROOT, "witnesses", "derived")
    if args.write:
        os.makedirs(derived_dir, exist_ok=True)

    rep = {}
    for d, T in TABLE.items():
        S = sizes(d)
        evens = sum(x % 2 == 0 for x in d)
        mn = 1 + sum(x - 1 for x in d) + (evens > 0 and evens % 2 == 0)
        mx = prod(d) - 4
        if set(d) == {2}:
            mn = 4
        miss = [k for k in range(mn, mx + 1) if k not in T]
        got = [k for k in miss if k in S]
        left = [k for k in miss if k not in S]
        direct = [k for k in got if S[k][1] == "base"]
        derived = [k for k in got if k not in direct]
        key = "x".join(map(str, d))
        rep[key] = dict(min=mn, max=mx, table=sorted(T), holes=miss, direct=direct, derived=derived, open=left)
        if args.write:
            for k in got:
                if S[k][1] != "base":
                    out_p = os.path.join(derived_dir, f"upb_{key}_k{k}.json")
                    with open(out_p, "w", encoding="utf-8") as fh:
                        json.dump(dict(dims=list(d), k=k, vectors=S[k][0], how=S[k][1]), fh)
        print(key, "min", mn, "max", mx, "holes", miss, "| direct", direct, "| derived", derived, "| STILL OPEN", left)

    if args.write:
        with open(os.path.join(ROOT, "data", "spectrum_status.json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1)


if __name__ == "__main__":
    main()
