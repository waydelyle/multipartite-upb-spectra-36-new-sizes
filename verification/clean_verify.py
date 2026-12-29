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
    state |w_1> x ... x |w_p> and assert exact orthogonality to every input state.
  - By Steinitz exchange and invariance of linear rank under Q -> C, a finite set of
    integer product states is unextendible over all of C^{d_1} x ... x C^{d_p} iff
    no such maximal hyperplane cover exists.

Usage:
  python3 verification/clean_verify.py [--repo-root PATH] [--write-json OUT.json]
"""
import argparse
import copy
import itertools
import json
import os
import sys
import time
from fractions import Fraction
from math import gcd, prod


def vec_gcd(v):
    g = 0
    for x in v:
        g = gcd(g, abs(x))
    return g


def primitive_int_vec(v):
    """Normalize a nonzero Fraction or int vector to a primitive integer tuple with first nonzero > 0."""
    denoms = [x.denominator if isinstance(x, Fraction) else 1 for x in v]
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
    mat = [[Fraction(x) for x in r] for r in rows]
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
    return sum(a * b for a, b in zip(u, v))


def are_collinear(u, v):
    """Exact check whether two nonzero integer vectors u, v are scalar multiples."""
    return primitive_int_vec(u) == primitive_int_vec(v)


def maximal_hyperplane_masks(vecs, d):
    """Return list of (bitmask, normal_vec) for all inclusion-maximal subsets of vecs
    lying in a proper subspace of C^d (orthogonal to some nonzero normal_vec in Z^d).
    """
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

    masks_sorted = sorted(mask_to_normal.keys(), key=lambda m: -bin(m).count("1"))
    maximal = []
    for m in masks_sorted:
        if any((m & M) == m for M, _ in maximal):
            continue
        maximal.append((m, mask_to_normal[m]))
    return maximal


def find_hyperplane_cover(dims, vectors):
    """Exact check for extendibility via maximal hyperplane cover across all parties.
    Returns None if unextendible, or an explicit exact integer product state [w_1, ..., w_p]
    if extendible (with an assertion confirming orthogonality to all k states).
    """
    k = len(vectors)
    p = len(dims)
    full_mask = (1 << k) - 1

    party_max_masks = []
    for m in range(p):
        loc_vecs = [vectors[i][m] for i in range(k)]
        party_max_masks.append(maximal_hyperplane_masks(loc_vecs, dims[m]))

    order = sorted(range(p), key=lambda m: len(party_max_masks[m]))
    ordered_masks = [party_max_masks[m] for m in order]

    max_single = [max(bin(mask).count("1") for mask, _ in mm) for mm in ordered_masks]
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
        uncovered_count = bin(full_mask ^ covered).count("1")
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
            assert len(chosen[m]) == dims[m] and any(x != 0 for x in chosen[m])
        for i in range(k):
            prod_ip = 1
            for m in range(p):
                prod_ip *= exact_dot(chosen[m], vectors[i][m])
            assert prod_ip == 0, f"Internal check failed: extension not orthogonal to state {i}"
        return chosen
    return None


def verify_witness_dict(data, check_hyperplane=True):
    """Full exact verification of a witness dict {"dims": [...], "k": int, "vectors": [...]}.
    Returns (is_valid_upb, details_dict).
    """
    t0 = time.time()
    dims = data.get("dims")
    k = data.get("k")
    vectors = data.get("vectors")
    details = {"dims": dims, "k": k}

    if not isinstance(dims, list) or len(dims) < 2 or any(type(d) is not int or d < 2 for d in dims):
        return False, {**details, "error": "Invalid dims"}
    if type(k) is not int or k < 1:
        return False, {**details, "error": "Invalid k"}
    if not isinstance(vectors, list) or len(vectors) != k:
        return False, {**details, "error": f"Vector count {len(vectors) if isinstance(vectors, list) else None} != k={k}"}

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
                    return False, {**details, "error": f"State {i} party {m} non-int entry {x!r}"}
                if abs(x) > max_abs:
                    max_abs = abs(x)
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


def main():
    default_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Independent exact-arithmetic UPB verifier")
    parser.add_argument("--repo-root", default=default_root, help="Repository root directory")
    parser.add_argument("--write-json", default=None, help="Optional path to write verification summary JSON")
    args = parser.parse_args()

    root = os.path.abspath(args.repo_root)
    novelty_path = os.path.join(root, "data", "novelty_table.json")
    base_dir = os.path.join(root, "witnesses", "base")
    derived_dir = os.path.join(root, "witnesses", "derived")
    ctrl_dir = os.path.join(root, "controls")

    with open(novelty_path, encoding="utf-8") as fh:
        novelty = json.load(fh)

    claimed = []
    for sys_name, info in novelty.items():
        for k in info["new"]:
            wpath = os.path.join(base_dir, f"upb_{sys_name}_k{k}.json")
            dpath = os.path.join(derived_dir, f"upb_{sys_name}_k{k}.json")
            if os.path.exists(wpath):
                claimed.append((sys_name, k, "base", wpath))
            elif os.path.exists(dpath):
                claimed.append((sys_name, k, "derived", dpath))
            else:
                claimed.append((sys_name, k, "MISSING", None))

    print(f"Total claimed NEW UPB witnesses in data/novelty_table.json: {len(claimed)}")
    passed = 0
    failed = 0
    results_out = []
    for idx, (sys_name, k, src, path) in enumerate(claimed, 1):
        if path is None:
            print(f"[{idx:02d}] FAIL {sys_name} k={k}: FILE MISSING")
            failed += 1
            continue
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        ok, det = verify_witness_dict(data)
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1
        rel_path = os.path.relpath(path, root)
        max_abs = det.get("max_abs_entry", 0)
        digits = len(str(max_abs))
        max_str = str(max_abs) if digits <= 12 else f"{digits}-digit int"
        print(
            f"[{idx:02d}] {status} {sys_name:8s} k={k:2d} "
            f"(D={det.get('D'):2d}, comp={det.get('complement_dim'):2d}, max|x|={max_str}, "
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
    claimed_paths = {p for _, _, _, p in claimed if p}
    for sub_label, sdir in (("base", base_dir), ("derived", derived_dir)):
        for fn in sorted(os.listdir(sdir)):
            if not fn.endswith(".json"):
                continue
            fp = os.path.join(sdir, fn)
            if fp in claimed_paths:
                continue
            all_other.append((sub_label, fp))

    other_pass = 0
    other_fail = 0
    for _, fp in all_other:
        with open(fp, encoding="utf-8") as fh:
            data = json.load(fh)
        ok, det = verify_witness_dict(data)
        if ok:
            other_pass += 1
        else:
            other_fail += 1
            print(f"  FAIL {os.path.relpath(fp, root)}: {det}")
    print(f"Other staged witnesses: {other_pass}/{len(all_other)} PASSED, {other_fail} FAILED")
    print(f"Total staged witnesses: {passed + other_pass}/{len(claimed) + len(all_other)} PASSED")

    print("\n=== NEGATIVE CONTROLS (SYNTHETIC + ARCHIVED) ===")
    with open(os.path.join(base_dir, "upb_3x3x3_k8.json"), encoding="utf-8") as fh:
        sample_333_8 = json.load(fh)
    with open(os.path.join(base_dir, "upb_2x2x2x3_k8.json"), encoding="utf-8") as fh:
        sample_2223_8 = json.load(fh)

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
            with open(os.path.join(ctrl_dir, fn), encoding="utf-8") as fh:
                controls.append((f"Archived control: {fn}", json.load(fh), "ANY_FAIL"))

    ctrl_ok = True
    for name, cdata, expect in controls:
        ok, det = verify_witness_dict(cdata)
        err = det.get("error", "")
        rejected = (not ok) and (expect == "ANY_FAIL" or expect in err)
        ctrl_ok &= rejected
        extra = (
            f" | orthogonal state={det['orthogonal_product_state']}"
            if "orthogonal_product_state" in det
            else ""
        )
        print(f"  [{'REJECTED OK' if rejected else 'UNEXPECTED PASS!'}] {name} -> {err}{extra}")

    if args.write_json:
        summary = {
            "claimed_36": results_out,
            "claimed_passed": passed,
            "claimed_failed": failed,
            "other_passed": other_pass,
            "other_failed": other_fail,
            "total_passed": passed + other_pass,
            "controls_total": len(controls),
            "controls_all_rejected": ctrl_ok,
        }
        with open(args.write_json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    sys.exit(0 if (failed == 0 and other_fail == 0 and ctrl_ok) else 1)


if __name__ == "__main__":
    main()
