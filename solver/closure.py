#!/usr/bin/env python3
"""Explicit Feng direct-sum closure (Feng 2006; Lemma 2 of arXiv:2608.01438).

Builds exact integer witnesses for all sizes reachable from witnesses/base/*.json.
By default runs in dry-run reporting mode; pass --write to regenerate witnesses/derived/*.json
and data/spectrum_status.json.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import itertools
import os
import secrets
from functools import lru_cache
from math import prod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VERIF_DIR = os.path.join(ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

from _io_guard import (
    dump_strict_json,
    load_strict_json,
    require,
    require_exact_int,
    resolve_safe_path,
)


def _validate_dims_tuple(d):
    require(isinstance(d, (list, tuple)) and len(d) >= 1, "dims must be non-empty sequence")
    return tuple(require_exact_int(x, f"dims[{idx}]", min_value=1) for idx, x in enumerate(d))


def _validate_vectors(dims, k, vectors):
    require_exact_int(k, "k", min_value=1)
    require(isinstance(vectors, list) and len(vectors) == k, "vectors count mismatch")
    for i, state in enumerate(vectors):
        require(isinstance(state, list) and len(state) == len(dims), f"state {i}: party count mismatch")
        for m, vec in enumerate(state):
            require(isinstance(vec, list) and len(vec) == dims[m], f"state {i} party {m}: length mismatch")
            for idx, x in enumerate(vec):
                require_exact_int(x, f"state {i} party {m}[{idx}]")
            require(any(x != 0 for x in vec), f"state {i} party {m}: zero vector")


def load_base(base_dir):
    """Load all exact integer base witnesses from base_dir via strict non-blocking JSON I/O."""
    safe_dir = resolve_safe_path(base_dir, expect="dir")
    base = {}
    for fn in sorted(os.listdir(safe_dir)):
        if not fn.endswith(".json"):
            continue
        fp = os.path.join(safe_dir, fn)
        w = load_strict_json(fp, require_trailing_lf=False, allow_floats=False)
        require(isinstance(w, dict), f"{fn}: expected JSON object")
        dims = _validate_dims_tuple(w.get("dims"))
        require(len(dims) >= 2 and all(x >= 2 for x in dims), f"{fn}: invalid dims")
        k = require_exact_int(w.get("k"), f"{fn}.k", min_value=1)
        vectors = w.get("vectors")
        _validate_vectors(dims, k, vectors)
        base.setdefault(dims, {})[k] = vectors
    return base


def full(d):
    """Construct the standard computational product basis for exact integer dimensions d."""
    dims = _validate_dims_tuple(d)
    return [
        [[int(a == b) for a in range(D)] for b, D in zip(t, dims)]
        for t in itertools.product(*map(range, dims))
    ]


def _int_range(a, b):
    return set(range(a, b + 1))


TABLE = {
    (2, 2, 2): {4},
    (2, 2, 3): _int_range(6, 8),
    (2, 2, 4): {6} | _int_range(8, 12),
    (2, 2, 5): _int_range(8, 16),
    (2, 2, 6): {8} | _int_range(10, 20),
    (2, 3, 3): {6} | _int_range(9, 14),
    (2, 3, 4): _int_range(12, 20),
    (2, 3, 5): {8} | _int_range(15, 26),
    (2, 3, 6): _int_range(18, 32),
    (2, 4, 4): {8} | _int_range(16, 28),
    (2, 4, 5): _int_range(18, 36),
    (2, 4, 6): {10} | _int_range(24, 44),
    (3, 3, 3): {7} | _int_range(13, 23),
    (3, 3, 4): {8} | _int_range(17, 32),
    (3, 3, 5): {9} | _int_range(22, 41),
    (2, 2, 2, 3): {6} | _int_range(11, 20),
    (2, 2, 3, 3): _int_range(16, 32),
    (2, 3, 3, 3): {8} | _int_range(25, 50),
}


def compute_closure(base):
    """Build exact-integer Feng direct-sum closure lookup from validated base witnesses."""
    require(isinstance(base, dict), "base must be dict")
    for dims, by_k in base.items():
        d_tup = _validate_dims_tuple(dims)
        require(isinstance(by_k, dict), "base entry must be dict")
        for k, vecs in by_k.items():
            _validate_vectors(d_tup, k, vecs)

    @lru_cache(None)
    def sizes(d):
        dims = _validate_dims_tuple(d)
        out = {k: (v, "base") for k, v in base.get(dims, {}).items()}
        out[prod(dims)] = (full(dims), "full")
        for m in range(len(dims)):
            if m and dims[m] == dims[m - 1]:
                continue
            for a in range(1, dims[m] // 2 + 1):
                b = dims[m] - a
                L = [part(dims, m, a), part(dims, m, b)]
                for x, (vx, _) in L[0].items():
                    for y, (vy, _) in L[1].items():
                        if x + y not in out:
                            g = lambda vs, pre, post: [
                                [[0] * pre + list(s[q]) + [0] * post if q == m else s[q] for q in range(len(dims))]
                                for s in vs
                            ]
                            out[x + y] = (
                                g(vx, 0, b) + g(vy, a, 0),
                                f"split party {m} of {dims} as {a}+{b}, sizes {x}+{y}",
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


def _atomic_write_json(target_dir, filename, obj, *, indent=None):
    safe_dir = resolve_safe_path(target_dir, expect="dir")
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
    payload = dump_strict_json(obj, indent=indent).encode("utf-8")
    dir_fd = os.open(safe_dir, dir_flags)
    try:
        tmp_name = f".{filename}.{os.getpid()}.{secrets.token_hex(8)}.tmp"
        fd = os.open(tmp_name, stage_flags, 0o644, dir_fd=dir_fd)
        try:
            view = memoryview(payload)
            written = 0
            while written < len(view):
                n = os.write(fd, view[written:])
                require(n > 0, "Short write staging JSON")
                written += n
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compute Feng direct-sum UPB closure")
    parser.add_argument("--write", action="store_true", help="Write derived witnesses and spectrum_status.json")
    args = parser.parse_args(argv)

    root = resolve_safe_path(ROOT, expect="dir")
    base = load_base(os.path.join(root, "witnesses", "base"))
    sizes = compute_closure(base)
    derived_dir = os.path.join(root, "witnesses", "derived")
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
                    _atomic_write_json(
                        derived_dir,
                        f"upb_{key}_k{k}.json",
                        dict(dims=list(d), k=k, vectors=S[k][0], how=S[k][1]),
                    )
        print(key, "min", mn, "max", mx, "holes", miss, "| direct", direct, "| derived", derived, "| STILL OPEN", left)

    if args.write:
        _atomic_write_json(os.path.join(root, "data"), "spectrum_status.json", rep, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
