#!/usr/bin/env python3
"""Independent exact-arithmetic UPB verifier using maximal hyperplane hitting-set cover.

Method (independent of recursive state-to-party assignment in verify_upb.py):
  - For each party m with local dimension d_m, every proper subspace V_m < C^{d_m}
    containing a subset of local integer vectors is contained either in the full set
    (when global local rank < d_m) or in a unique hyperplane spanned by (d_m - 1)
    linearly independent local rays.
  - Using exact arbitrary-precision int/Fraction RREF to compute the exact primitive
    integer normal n_H in Z^{d_m} of every linearly independent (d_m - 1)-subset of
    distinct local rays, we build the exact bitmask of all states orthogonal to n_H,
    retain inclusion-maximal bitmasks M_m per party, and exhaustively search for a
    tuple (m_1, ..., m_p) in M_1 x ... x M_p whose union covers {0, ..., k - 1}.
  - Whenever a cover exists, we reconstruct an explicit nonzero exact integer product
    state |w_1> x ... x |w_p> and verify exact orthogonality to every input state.
  - By Steinitz exchange and invariance of linear rank under Q -> C, a finite set of
    integer product states is unextendible over all of C^{d_1} x ... x C^{d_p} iff
    no such maximal hyperplane cover exists.

Usage:
  python3 verification/clean_verify.py [--repo-root PATH] [--write-json OUT.json] [--selftest]
"""
import sys
sys.dont_write_bytecode = True

import argparse
import copy
import itertools
import os
import re
import time
from fractions import Fraction
from math import gcd, prod

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _io_guard import (
    dump_strict_json,
    format_int_summary,
    load_strict_json,
    plan_and_bind_output_dir,
    read_regular_bytes,
    require,
    require_exact_int,
    resolve_safe_path,
    validate_dead_end_ledger,
    validate_novelty_table,
    validate_release_integrity,
    validate_spectrum_status,
    validate_strict_text_str,
)

_WITNESS_FILE_RE = re.compile(r"^upb_([2-9](?:x[2-9])+)_k([1-9][0-9]*)\.json$", re.ASCII)


def _require_int_sequence(v, label="vector"):
    require(isinstance(v, (list, tuple)) and len(v) >= 1, f"{label}: must be non-empty sequence")
    for idx, x in enumerate(v):
        require_exact_int(x, f"{label}[{idx}]")
    return v


def _require_exact_scalar(x, label="entry"):
    t = type(x)
    if t is not int and t is not Fraction:
        raise ValueError(f"{label}: expected exact int or Fraction, got {t.__name__}")
    return x


def vec_gcd(v):
    """Exact greatest common divisor of an exact integer vector."""
    _require_int_sequence(v, label="vec_gcd input")
    g = 0
    for x in v:
        g = gcd(g, abs(x))
    return g


def primitive_int_vec(v):
    """Normalize a nonzero Fraction or int vector to a primitive integer tuple with first nonzero > 0."""
    require(isinstance(v, (list, tuple)) and len(v) >= 1, "primitive_int_vec: must be non-empty sequence")
    for idx, x in enumerate(v):
        _require_exact_scalar(x, f"primitive_int_vec[{idx}]")
    denoms = [x.denominator if type(x) is Fraction else 1 for x in v]
    lcm_d = 1
    for d in denoms:
        lcm_d = lcm_d * d // gcd(lcm_d, d)
    iv = [int(x * lcm_d) for x in v]
    g = vec_gcd(iv)
    if g == 0:
        return None
    iv = [x // g for x in iv]
    for x in iv:
        if x != 0:
            if x < 0:
                iv = [-y for y in iv]
            break
    return tuple(iv)


def exact_rref_and_nullspace(rows, ncols):
    """Exact RREF over Q using fractions.Fraction.
    Returns (rank, pivot_cols, nullspace_basis_as_primitive_int_tuples).
    """
    require_exact_int(ncols, "ncols", min_value=1)
    require(isinstance(rows, (list, tuple)), "rows must be a sequence")
    mat = []
    for r_idx, row in enumerate(rows):
        require(isinstance(row, (list, tuple)) and len(row) == ncols, f"row {r_idx}: length mismatch")
        frac_row = []
        for c_idx, x in enumerate(row):
            _require_exact_scalar(x, f"rows[{r_idx}][{c_idx}]")
            frac_row.append(Fraction(x))
        mat.append(frac_row)

    nrows = len(mat)
    pivots = []
    r = 0
    for c in range(ncols):
        piv = None
        for i in range(r, nrows):
            if mat[i][c] != 0:
                piv = i
                break
        if piv is None:
            continue
        mat[r], mat[piv] = mat[piv], mat[r]
        scale = mat[r][c]
        mat[r] = [x / scale for x in mat[r]]
        for i in range(nrows):
            if i != r and mat[i][c] != 0:
                factor = mat[i][c]
                mat[i] = [mat[i][j] - factor * mat[r][j] for j in range(ncols)]
        pivots.append(c)
        r += 1
        if r == ncols:
            break
    pivot_set = set(pivots)
    free_cols = [c for c in range(ncols) if c not in pivot_set]
    null_basis = []
    for fc in free_cols:
        vec = [Fraction(0)] * ncols
        vec[fc] = Fraction(1)
        for row_idx, pc in enumerate(pivots):
            vec[pc] = -mat[row_idx][fc]
        null_basis.append(primitive_int_vec(vec))
    return len(pivots), pivots, null_basis


def exact_dot(u, v):
    """Exact integer inner product rejecting booleans and mismatched lengths."""
    _require_int_sequence(u, label="exact_dot u")
    _require_int_sequence(v, label="exact_dot v")
    require(len(u) == len(v), "exact_dot: vector lengths differ")
    return sum(a * b for a, b in zip(u, v))


def are_collinear(u, v):
    """Exact check whether two nonzero exact integer vectors u, v are scalar multiples."""
    _require_int_sequence(u, label="are_collinear u")
    _require_int_sequence(v, label="are_collinear v")
    require(len(u) == len(v), "are_collinear: vector lengths differ")
    pu = primitive_int_vec(u)
    pv = primitive_int_vec(v)
    require(pu is not None and pv is not None, "are_collinear: zero vector rejected")
    return pu == pv


def maximal_hyperplane_masks(vecs, d):
    """Return list of (bitmask, normal_vec) for all inclusion-maximal subsets of vecs
    lying in a proper subspace of C^d (orthogonal to some nonzero normal_vec in Z^d).
    """
    require_exact_int(d, "local dimension d", min_value=2)
    require(isinstance(vecs, (list, tuple)) and len(vecs) >= 1, "vecs must be non-empty sequence")
    for idx, v in enumerate(vecs):
        _require_int_sequence(v, label=f"vecs[{idx}]")
        require(len(v) == d, f"vecs[{idx}]: length mismatch")
        require(any(x != 0 for x in v), f"vecs[{idx}]: zero vector rejected")

    k = len(vecs)
    full_mask = (1 << k) - 1

    rk_all, _, ns_all = exact_rref_and_nullspace(vecs, d)
    if rk_all < d:
        return [(full_mask, ns_all[0])]

    ray_to_indices = {}
    for idx, v in enumerate(vecs):
        pv = primitive_int_vec(v)
        ray_to_indices.setdefault(pv, []).append(idx)
    unique_rays = list(ray_to_indices.keys())
    ray_masks = [sum(1 << i for i in ray_to_indices[r]) for r in unique_rays]
    n_rays = len(unique_rays)

    seen_normals = {}
    if d == 2:
        for ray in unique_rays:
            normal = primitive_int_vec((-ray[1], ray[0]))
            if normal not in seen_normals:
                mask = 0
                for j, r2 in enumerate(unique_rays):
                    if exact_dot(normal, r2) == 0:
                        mask |= ray_masks[j]
                seen_normals[normal] = mask
    else:
        for comb in itertools.combinations(range(n_rays), d - 1):
            sub_rows = [unique_rays[i] for i in comb]
            rk, _, ns = exact_rref_and_nullspace(sub_rows, d)
            if rk != d - 1:
                continue
            normal = ns[0]
            if normal in seen_normals:
                continue
            mask = 0
            for j, r2 in enumerate(unique_rays):
                if exact_dot(normal, r2) == 0:
                    mask |= ray_masks[j]
            seen_normals[normal] = mask

    mask_to_normal = {}
    for normal, mask in seen_normals.items():
        if mask not in mask_to_normal:
            mask_to_normal[mask] = normal

    masks_sorted = sorted(mask_to_normal.keys(), key=lambda m: -m.bit_count())
    maximal = []
    for m in masks_sorted:
        if any((m & M) == m for M, _ in maximal):
            continue
        maximal.append((m, mask_to_normal[m]))
    return maximal


def find_hyperplane_cover(dims, vectors):
    """Exact check for extendibility via maximal hyperplane cover across all parties.
    Returns None if unextendible, or an explicit exact integer product state [w_1, ..., w_p]
    if extendible (verified orthogonal to all k states).
    """
    require(isinstance(dims, (list, tuple)) and len(dims) >= 2, "dims must be sequence of length >= 2")
    for m, d in enumerate(dims):
        require_exact_int(d, f"dims[{m}]", min_value=2)
    require(isinstance(vectors, (list, tuple)) and len(vectors) >= 1, "vectors must be non-empty sequence")

    p = len(dims)
    k = len(vectors)
    for i, state in enumerate(vectors):
        require(isinstance(state, (list, tuple)) and len(state) == p, f"state {i}: party count mismatch")
        for m, vec in enumerate(state):
            _require_int_sequence(vec, label=f"state {i} party {m}")
            require(len(vec) == dims[m], f"state {i} party {m}: dimension mismatch")
            require(any(x != 0 for x in vec), f"state {i} party {m}: zero vector rejected")

    full_mask = (1 << k) - 1
    party_max_masks = []
    for m in range(p):
        loc_vecs = [vectors[i][m] for i in range(k)]
        party_max_masks.append(maximal_hyperplane_masks(loc_vecs, dims[m]))

    order = sorted(range(p), key=lambda m: len(party_max_masks[m]))
    ordered_masks = [party_max_masks[m] for m in order]

    max_single = [max(mask.bit_count() for mask, _ in mm) for mm in ordered_masks]
    suffix_max = [0] * (p + 1)
    for idx in range(p - 1, -1, -1):
        suffix_max[idx] = suffix_max[idx + 1] + max_single[idx]

    chosen = [None] * p

    def dfs(depth, covered):
        if covered == full_mask:
            for d_rem in range(depth, p):
                chosen[order[d_rem]] = ordered_masks[d_rem][0][1]
            return True
        if depth == p:
            return False
        uncovered_count = (full_mask ^ covered).bit_count()
        if uncovered_count > suffix_max[depth]:
            return False
        orig_m = order[depth]
        for mask, normal in ordered_masks[depth]:
            new_cov = covered | mask
            if new_cov == covered:
                continue
            chosen[orig_m] = normal
            if dfs(depth + 1, new_cov):
                return True
        return False

    if dfs(0, 0):
        for m in range(p):
            require(
                chosen[m] is not None and len(chosen[m]) == dims[m] and any(x != 0 for x in chosen[m]),
                f"Reconstructed extension vector invalid on party {m}",
            )
        for i in range(k):
            prod_ip = 1
            for m in range(p):
                prod_ip *= exact_dot(chosen[m], vectors[i][m])
            require(prod_ip == 0, f"Verification check failed: extension not orthogonal to state {i}")
        return chosen
    return None


def verify_witness_dict(data, check_hyperplane=True):
    """Full exact verification of a witness dict {"dims": [...], "k": int, "vectors": [...]}.
    Returns (is_valid_upb, details_dict).
    """
    t0 = time.time()
    if type(check_hyperplane) is not bool:
        return False, {"error": "check_hyperplane must be bool"}
    if not isinstance(data, dict):
        return False, {"error": "Witness must be a JSON object"}

    keys = frozenset(data.keys())
    required_keys = frozenset(("dims", "k", "vectors"))
    allowed_keys = frozenset(("dims", "k", "vectors", "how"))
    if not (required_keys <= keys and keys <= allowed_keys):
        return False, {"error": "Unexpected or missing witness keys"}
    if "how" in data:
        try:
            validate_strict_text_str(data["how"], label="how")
        except ValueError as exc:
            return False, {"error": f"Invalid how field: {exc}"}

    dims = data["dims"]
    k = data["k"]
    vectors = data["vectors"]
    details = {"dims": dims, "k": k}

    if not isinstance(dims, list) or len(dims) < 2 or any(type(d) is not int or d < 2 for d in dims):
        return False, {**details, "error": "Invalid dims"}
    if type(k) is not int or k < 1:
        return False, {**details, "error": "Invalid k"}
    if not isinstance(vectors, list) or len(vectors) != k:
        vec_len = len(vectors) if isinstance(vectors, list) else None
        return False, {**details, "error": f"Vector count {vec_len} != k={k}"}

    p = len(dims)
    D = prod(dims)
    details["D"] = D
    details["complement_dim"] = D - k

    max_abs = 0
    for i, state in enumerate(vectors):
        if not isinstance(state, list) or len(state) != p:
            return False, {**details, "error": f"State {i} party count mismatch"}
        for m, vec in enumerate(state):
            if not isinstance(vec, list) or len(vec) != dims[m]:
                return False, {**details, "error": f"State {i} party {m} dimension mismatch"}
            for x in vec:
                if type(x) is not int:
                    return False, {
                        **details,
                        "error": f"State {i} party {m} non-int entry of type {type(x).__name__}",
                    }
                ax = abs(x)
                if ax > max_abs:
                    max_abs = ax
            if all(x == 0 for x in vec):
                return False, {**details, "error": f"State {i} party {m} is zero vector"}
    details["max_abs_entry"] = max_abs

    for i in range(k):
        for j in range(i + 1, k):
            if all(are_collinear(vectors[i][m], vectors[j][m]) for m in range(p)):
                return False, {**details, "error": f"States {i} and {j} are collinear/duplicate"}

    for i in range(k):
        for j in range(i + 1, k):
            orth_parties = [m for m in range(p) if exact_dot(vectors[i][m], vectors[j][m]) == 0]
            if not orth_parties:
                return False, {**details, "error": f"States {i} and {j} NOT orthogonal on any party"}

    if k >= D:
        return False, {**details, "error": f"Not a proper UPB: k={k} >= D={D}"}

    if check_hyperplane:
        ext = find_hyperplane_cover(dims, vectors)
        if ext is not None:
            return False, {
                **details,
                "error": "EXTENDIBLE",
                "orthogonal_product_state": ext,
                "elapsed_s": round(time.time() - t0, 4),
            }

    details["elapsed_s"] = round(time.time() - t0, 4)
    return True, details


def _check_witness_filename_match(filename, data, expected_source):
    m = _WITNESS_FILE_RE.fullmatch(filename)
    require(m is not None, f"Unexpected witness filename format: {filename!r}")
    sys_name = m.group(1)
    k_val = int(m.group(2))
    expected_dims = [int(x) for x in sys_name.split("x")]
    require(data.get("dims") == expected_dims, f"{filename}: dims disagree with filename")
    require(data.get("k") == k_val, f"{filename}: k disagrees with filename")
    if expected_source == "base":
        require(frozenset(data.keys()) == frozenset(("dims", "k", "vectors")), f"{filename}: base witness key mismatch")
    elif expected_source == "derived":
        require(
            frozenset(data.keys()) == frozenset(("dims", "k", "vectors", "how")),
            f"{filename}: derived witness key mismatch",
        )
        require(isinstance(data["how"], str) and bool(data["how"].strip()), f"{filename}: empty how field")


def _run_selftest():
    # Valid 2x2x2 k=4 Shifts UPB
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
    ok, det = verify_witness_dict(shifts)
    require(ok, f"selftest valid UPB failed: {det}")

    # Direct API boolean rejection tests
    for fn, args in (
        (vec_gcd, ([True, 2],)),
        (primitive_int_vec, ([True, 0],)),
        (exact_dot, ([True, 0], [1, 0])),
        (are_collinear, ([True, 0], [1, 0])),
        (exact_rref_and_nullspace, ([[True, 0]], 2)),
        (maximal_hyperplane_masks, ([[True, 0], [0, 1]], 2)),
        (find_hyperplane_cover, ([True, 2], shifts["vectors"])),
        (find_hyperplane_cover, ([2, 2, 2], [[[True, 0], [1, 0], [1, 0]]])),
    ):
        raised = False
        try:
            fn(*args)
        except ValueError:
            raised = True
        require(raised, f"selftest bool rejection failed for {fn.__name__}")

    bad_bool_witness = copy.deepcopy(shifts)
    bad_bool_witness["vectors"][0][0][0] = True
    ok_b, _ = verify_witness_dict(bad_bool_witness)
    require(not ok_b, "selftest bool witness entry must fail")

    # Extendible control must return explicit orthogonal product state
    dropped = {"dims": [2, 2, 2], "k": 3, "vectors": shifts["vectors"][:-1]}
    ok_d, det_d = verify_witness_dict(dropped)
    require(not ok_d and det_d.get("error") == "EXTENDIBLE", "selftest dropped state must be extendible")
    require("orthogonal_product_state" in det_d, "selftest must reconstruct orthogonal state")

    # Huge integer summary must not trigger eager decimal formatting failure
    huge = 10 ** 5000
    summary = format_int_summary(huge)
    require("digit" in summary or "bit" in summary, "selftest huge int summary failed")
    print("clean_verify selftest PASS")


def main(argv=None):
    default_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Independent exact-arithmetic UPB verifier")
    parser.add_argument("--repo-root", default=default_root, help="Repository root directory")
    parser.add_argument("--write-json", default=None, help="Optional path to write verification summary JSON")
    parser.add_argument("--selftest", action="store_true", help="Run self-tests and exit")
    args = parser.parse_args(argv)

    if args.selftest:
        _run_selftest()
        return 0

    try:
        root = resolve_safe_path(args.repo_root, expect="dir")
    except (OSError, ValueError) as exc:
        print(f"FAIL invalid --repo-root: {exc}", file=sys.stderr)
        return 1

    # Optional --write-json preflight bind (never writes inside repo or .git)
    out_plan = None
    if args.write_json is not None:
        raw_json_out = args.write_json
        try:
            require(isinstance(raw_json_out, str) and raw_json_out != "", "Empty --write-json path")
            require(not raw_json_out.endswith("/"), "--write-json must be a file path, not directory")
            parent_raw = os.path.dirname(raw_json_out) or "."
            fname = os.path.basename(raw_json_out)
            require(fname not in ("", ".", ".."), "Invalid --write-json filename")
            out_plan = plan_and_bind_output_dir(
                parent_raw,
                repo_root=root,
                canonical_rel_dir="__disallowed_in_repo__",
                target_filename=fname,
            )
        except (OSError, ValueError) as exc:
            print(f"FAIL invalid --write-json path: {exc}", file=sys.stderr)
            return 1

    bytes_cache = {}

    try:
        # PHASE 1: Mathematical and semantic verification FIRST (single-read via bytes_cache)
        novelty_rel = "data/novelty_table.json"
        novelty = load_strict_json(
            os.path.join(root, novelty_rel),
            require_trailing_lf=False,
            allow_floats=False,
            bytes_cache=bytes_cache,
            cache_key=novelty_rel,
        )
        validate_novelty_table(novelty)

        status_rel = "data/spectrum_status.json"
        spectrum_status = load_strict_json(
            os.path.join(root, status_rel),
            require_trailing_lf=False,
            allow_floats=False,
            bytes_cache=bytes_cache,
            cache_key=status_rel,
        )
        validate_spectrum_status(spectrum_status)

        ledger_rel = "data/dead_end_ledger.csv"
        ledger_raw = read_regular_bytes(
            os.path.join(root, ledger_rel),
            bytes_cache=bytes_cache,
            cache_key=ledger_rel,
        )
        ledger_rows = validate_dead_end_ledger(ledger_raw)

        base_dir = os.path.join(root, "witnesses", "base")
        derived_dir = os.path.join(root, "witnesses", "derived")
        ctrl_dir = os.path.join(root, "controls")

        claimed = []
        for sys_name, info in novelty.items():
            for k in info["new"]:
                fname = f"upb_{sys_name}_k{k}.json"
                base_rel = f"witnesses/base/{fname}"
                derived_rel = f"witnesses/derived/{fname}"
                wpath = os.path.join(root, base_rel)
                dpath = os.path.join(root, derived_rel)
                if os.path.lexists(wpath):
                    claimed.append((sys_name, k, "base", base_rel, wpath))
                elif os.path.lexists(dpath):
                    claimed.append((sys_name, k, "derived", derived_rel, dpath))
                else:
                    claimed.append((sys_name, k, "MISSING", None, None))

        print(f"Total claimed NEW UPB witnesses in data/novelty_table.json: {len(claimed)}")
        passed = 0
        failed = 0
        results_out = []
        for idx, (sys_name, k, src, rel_path, path) in enumerate(claimed, 1):
            if path is None:
                print(f"[{idx:02d}] FAIL {sys_name} k={k}: FILE MISSING")
                failed += 1
                continue
            try:
                data = load_strict_json(
                    path,
                    require_trailing_lf=False,
                    allow_floats=False,
                    bytes_cache=bytes_cache,
                    cache_key=rel_path,
                )
                _check_witness_filename_match(os.path.basename(path), data, src)
                ok, det = verify_witness_dict(data)
            except (OSError, ValueError) as exc:
                ok, det = False, {"error": str(exc)}
            status = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            else:
                failed += 1
            max_abs = det.get("max_abs_entry", 0)
            max_str = format_int_summary(max_abs) if type(max_abs) is int else "?"
            print(
                f"[{idx:02d}] {status} {sys_name:8s} k={k:2d} "
                f"(D={det.get('D')}, comp={det.get('complement_dim')}, max|x|={max_str}, "
                f"src={src:7s}, t={det.get('elapsed_s')}s) {det.get('error', '')}"
            )
            results_out.append({
                "system": sys_name,
                "k": k,
                "source": src,
                "path": rel_path,
                "pass": ok,
                "details": det,
            })

        print(f"\n=== CLAIMED 36 SUMMARY: {passed}/{len(claimed)} PASSED, {failed} FAILED ===")

        print("\n=== VERIFYING ALL OTHER STAGED WITNESSES (BASE + DERIVED) ===")
        all_other = []
        claimed_rels = {rel for _, _, _, rel, _ in claimed if rel is not None}
        for sub_label, sdir in (("base", base_dir), ("derived", derived_dir)):
            for fn in sorted(os.listdir(sdir)):
                if not fn.endswith(".json"):
                    continue
                rel = f"witnesses/{sub_label}/{fn}"
                if rel in claimed_rels:
                    continue
                all_other.append((sub_label, rel, os.path.join(sdir, fn)))

        other_pass = 0
        other_fail = 0
        for sub_label, rel, fp in all_other:
            try:
                data = load_strict_json(
                    fp,
                    require_trailing_lf=False,
                    allow_floats=False,
                    bytes_cache=bytes_cache,
                    cache_key=rel,
                )
                _check_witness_filename_match(os.path.basename(fp), data, sub_label)
                ok, det = verify_witness_dict(data)
            except (OSError, ValueError) as exc:
                ok, det = False, {"error": str(exc)}
            if ok:
                other_pass += 1
            else:
                other_fail += 1
                print(f"  FAIL {rel}: {det}")
        print(f"Other staged witnesses: {other_pass}/{len(all_other)} PASSED, {other_fail} FAILED")
        print(f"Total staged witnesses: {passed + other_pass}/{len(claimed) + len(all_other)} PASSED")
        print(f"Data tables validated: novelty_table(18), spectrum_status(18), dead_end_ledger({ledger_rows} rows)")

        print("\n=== NEGATIVE CONTROLS (SYNTHETIC + ARCHIVED) ===")
        sample_333_8 = load_strict_json(
            os.path.join(base_dir, "upb_3x3x3_k8.json"),
            require_trailing_lf=False,
            allow_floats=False,
            bytes_cache=bytes_cache,
            cache_key="witnesses/base/upb_3x3x3_k8.json",
        )
        sample_2223_8 = load_strict_json(
            os.path.join(base_dir, "upb_2x2x2x3_k8.json"),
            require_trailing_lf=False,
            allow_floats=False,
            bytes_cache=bytes_cache,
            cache_key="witnesses/base/upb_2x2x2x3_k8.json",
        )

        controls = []
        c1 = {"dims": sample_333_8["dims"], "k": 7, "vectors": sample_333_8["vectors"][:-1]}
        controls.append(("Synthetic C1: Drop 1 state from 3x3x3 k=8", c1, "EXTENDIBLE"))

        c2 = {"dims": sample_2223_8["dims"], "k": 7, "vectors": sample_2223_8["vectors"][:-1]}
        controls.append(("Synthetic C2: Drop 1 state from 2x2x2x3 k=8", c2, "EXTENDIBLE"))

        c3 = copy.deepcopy(sample_333_8)
        c3["vectors"][0][0][0] += 1
        controls.append(("Synthetic C3: Perturb 1 coordinate in 3x3x3 k=8", c3, "NOT orthogonal"))

        c4 = copy.deepcopy(sample_333_8)
        c4["vectors"][-1] = [[2 * x for x in v] for v in c4["vectors"][0]]
        controls.append(("Synthetic C4: Scaled duplicate state in 3x3x3 k=8", c4, "collinear"))

        c5_vecs = [
            [
                [1 if a == i else 0 for a in range(2)],
                [1 if b == j else 0 for b in range(2)],
                [1 if c == l else 0 for c in range(2)],
            ]
            for i in range(2)
            for j in range(2)
            for l in range(2)
        ]
        c5 = {"dims": [2, 2, 2], "k": 8, "vectors": c5_vecs}
        controls.append(("Synthetic C5: Complete basis 2x2x2 k=8", c5, "Not a proper UPB"))

        for fn in sorted(os.listdir(ctrl_dir)):
            if fn.endswith(".json"):
                rel = f"controls/{fn}"
                cdata = load_strict_json(
                    os.path.join(ctrl_dir, fn),
                    require_trailing_lf=False,
                    allow_floats=False,
                    bytes_cache=bytes_cache,
                    cache_key=rel,
                )
                controls.append((f"Archived control: {fn}", cdata, "ANY_FAIL"))

        ctrl_ok = True
        for name, cdata, expect in controls:
            ok, det = verify_witness_dict(cdata)
            err = det.get("error", "")
            rejected = (not ok) and (expect == "ANY_FAIL" or expect in err)
            ctrl_ok = ctrl_ok and rejected
            extra = (
                f" | orthogonal state={det['orthogonal_product_state']}"
                if "orthogonal_product_state" in det
                else ""
            )
            print(f"  [{'REJECTED OK' if rejected else 'UNEXPECTED PASS!'}] {name} -> {err}{extra}")

        math_ok = (failed == 0 and other_fail == 0 and ctrl_ok and passed == 36 and other_pass == 93)

        # PHASE 2: Post-semantic release integrity (reusing bytes_cache for TOCTOU immunity)
        print("\n=== POST-SEMANTIC RELEASE INTEGRITY ===")
        integrity_ok = False
        integrity_summary = None
        try:
            integrity_summary = validate_release_integrity(
                root,
                bytes_cache=bytes_cache,
                allow_missing_canonical_png=False,
                require_pillow_for_png=False,
            )
            integrity_ok = True
            png_info = integrity_summary["png_info"]
            print(
                f"Release integrity PASS: manifest={integrity_summary['manifest_count']} files, "
                f"pinned_immutable={integrity_summary['immutable_count']} files, "
                f"spectrum.png={png_info['width']}x{png_info['height']} ({png_info['bytes']} bytes), "
                f"cached_reads={len(bytes_cache)}"
            )
        except (OSError, ValueError) as exc:
            print(f"Release integrity FAIL: {exc}", file=sys.stderr)

        all_ok = math_ok and integrity_ok

        if out_plan is not None and all_ok:
            summary = {
                "claimed_36": results_out,
                "claimed_passed": passed,
                "claimed_failed": failed,
                "other_passed": other_pass,
                "other_failed": other_fail,
                "total_passed": passed + other_pass,
                "controls_total": len(controls),
                "controls_all_rejected": ctrl_ok,
                "release_integrity_pass": integrity_ok,
                "release_integrity": integrity_summary,
            }
            payload = (dump_strict_json(summary, indent=2) + "\n").encode("utf-8")
            out_plan.publish_bytes_atomic(payload)

        return 0 if all_ok else 1
    except (OSError, ValueError) as exc:
        print(f"FAIL verification error: {exc}", file=sys.stderr)
        return 1
    finally:
        if out_plan is not None:
            out_plan.close()


if __name__ == "__main__":
    sys.exit(main())
