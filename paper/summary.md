# Multipartite Unextendible Product Basis Cardinality Spectra and Complex Nonexistence

## 1. Scope and Live Baseline

An Unextendible Product Basis (UPB) in a multipartite complex Hilbert space `H = C^{d_1} x ... x C^{d_p}` of total dimension `D = prod_m d_m` is a finite set `S = { |v_1^(i)> x ... x |v_p^(i)> : i = 1, ..., k }` of `k < D` mutually orthogonal nonzero product states whose orthogonal complement contains no nonzero product state. By the standard UPB construction of Bennett et al. (1999), the normalized projector `(I - Pi_S) / (D - k)` onto the orthogonal complement of any proper UPB is a bound entangled PPT state of rank `D - k`.

For any multipartite system `(d_1, ..., d_p)`, the admissible proper UPB cardinalities lie between:
- The Alon-Lovasz lower bound `f_m = 1 + sum_m (d_m - 1)` (with the parity refinement `+1` when the number of even local dimensions is positive and even, except for all-qubit cases where `f_m = 4` for `2x2x2`; minimum sizes settled in `arXiv:2609.05657v2`).
- The upper bound `k <= D - 4`, since PPT states of rank 2 or 3 are always separable (`arXiv:1301.2372`), ruling out `k = D - 3, D - 2, D - 1`.

Open Question #3 of Chenhao Wang (`arXiv:2609.05657v2`, Oct 26, 2026) asks which cardinalities `k` in `[f_m, D - 4]` actually occur. Novelty in this work is checked against:
- `arXiv:2608.01438` (*J. Phys. A*, Han, Zhang, Shi, Zhang, Aug 2026), Table 2.
- The updated live Zenodo provenance archive `10.5281/zenodo.23804141` (Oct 30, 2026).
- `arXiv:2609.05657v2` (Oct 26, 2026) for minimum sizes.
- `arXiv:2609.14788v1` (Sep 2026), which settled all-qubit systems (so all-qubit systems were not targeted).
- The complete Feng direct-sum (Feng 2006; Lemma 2 of `arXiv:2608.01438`) plus DiVincenzo tensor-product closure of all 2001-2026 published UPB sizes.

## 2. Thirty-Six New UPB Sizes and Eleven Completed Spectra

We establish **36 previously open UPB sizes** across 12 multipartite systems, with **0/36 overlap** with the baseline literature and its direct-sum/tensor-product closure. These split cleanly into:
- **34 non-decomposable base UPB sizes** (exact integer witnesses in `witnesses/base/`), constructed by SAT-guided orthogonality-graph search followed by exact rational nullspace realization (`solver/graph_realize.py`) and finite-alphabet SAT with lazy hyperplane cuts (`solver/upb_sat.py`).
- **2 new Feng direct-sum corollaries** (exact integer witnesses in `witnesses/derived/`):
  - `2x4x5` at `k = 15`: direct sum of `(2x2x4, k = 6)` and our new base witness `(2x3x4, k = 9)` along party 2 (`5 = 2 + 3`).
  - `2x4x6` at `k = 15`: direct sum of `(2x2x4, k = 6)` and our new base witness `(2x4x4, k = 9)` along party 2 (`6 = 2 + 4`).

| System | `D` | `[f_m, D-4]` | New Base Sizes (34) | New Feng Corollaries (2) | Impossible in `[f_m, D-4]` | Status After This Work |
|---|---:|---|---|---|---|---|
| `3x3x3` | 27 | `[7, 23]` | `8, 9, 10` | - | none | Complete: `[7, 23]` |
| `3x3x4` | 36 | `[8, 32]` | `9, 10, 11` | - | none | Complete: `[8, 32]` |
| `3x3x5` | 45 | `[9, 41]` | `10, 11, 12` | - | none | Complete: `[9, 41]` |
| `2x3x4` | 24 | `[8, 20]` | `9, 10, 11` | - | none | Complete: `[8, 20]` |
| `2x3x5` | 30 | `[8, 26]` | `9, 10, 11` | - | none | Complete: `[8, 26]` |
| `2x3x6` | 36 | `[10, 32]` | `11` | - | none | Complete: `[10, 32]` |
| `2x4x4` | 32 | `[8, 28]` | `9, 10, 11, 13` | - | none | Complete: `[8, 28]` |
| `2x4x5` | 40 | `[10, 36]` | `11, 12, 13` | `15` | none | Complete: `[10, 36]` |
| `2x4x6` | 48 | `[10, 44]` | `11, 12, 13` | `15` | none | Complete: `[10, 44]` |
| `2x2x2x3` | 24 | `[6, 20]` | `8, 9` | - | `7` (new) | Complete: `{6} U [8, 20]` |
| `2x2x3x3` | 36 | `[8, 32]` | `9, 10, 11` | - | none | Complete: `[8, 32]` |
| `2x3x3x3` | 54 | `[8, 50]` | `9, 10, 12` | - | none known | Open only at `{11, 13}` |

"Complete" combines our 36 new verified witnesses (and the nonexistence results below) with the published witnesses, minima, and rank bound cited in Section 1. Note that `2x3x3` at `k = 7, 8` were also constructed during this work, found to be already present in the Oct 30, 2026 Zenodo archive `10.5281/zenodo.23804141`, and therefore excluded from all novelty claims.

### 2.1 Flagship Compact Three-Qutrit Witnesses (`3x3x3`, `k = 8, 9, 10`)

The three missing cardinalities in `C^3 x C^3 x C^3` are realized by remarkably compact exact integer product states with maximum coordinate magnitude `max |x| = 2`:

- `witnesses/base/upb_3x3x3_k8.json` (complement rank 19, `max |x| = 2`, SHA-256 `cedaf813d46e1ed49c66663584bffff9a6cbab0ac4c715d38ca5b02d56805f1e`):

```text
(2, -1, -1) x (1,  0, -1) x (1,  2, -1)
(2, -1,  1) x (1,  2,  1) x (1,  0, -1)
(2,  1,  1) x (1,  0,  1) x (1,  2,  1)
(2,  1, -1) x (1,  2, -1) x (1,  0,  1)
(1,  0, -2) x (0,  1, -1) x (1, -1, -1)
(1, -2,  0) x (1, -1,  1) x (0,  1, -1)
(1,  0,  2) x (0,  1,  1) x (1, -1,  1)
(1,  2,  0) x (1, -1, -1) x (0,  1,  1)
```

- `witnesses/base/upb_3x3x3_k9.json` (complement rank 18, `max |x| = 2`, SHA-256 `1d59fec5077ec5e07d60ed8f37998f1db3fe40dc4fbf8d4e5c40d1295c28d3ac`).
- `witnesses/base/upb_3x3x3_k10.json` (complement rank 17, `max |x| = 2`, SHA-256 `3103c7ab1e3dbbd6a4817f44d51cb537a5564e504e3a763842e61eac44b0dac7`).

### 2.2 Necessity of Arbitrary-Precision Exact Arithmetic

For larger local dimensions (`d = 5, 6`), exact rational nullspace realization along an elimination order produces exact integer coordinates with large bit-lengths:
- `2x4x6`, `k = 12`: maximum integer entry has **121 digits**.
- `2x4x6`, `k = 13`: maximum integer entry has **187 digits**.
- `2x3x6`, `k = 11`: **69 digits**; `2x4x5`, `k = 12`: **49 digits**; `2x4x6`, `k = 11`: **42 digits**; `2x3x5`, `k = 10` and `3x3x5`, `k = 11`: **30 digits**.

Because IEEE-754 64-bit floating-point arithmetic retains only 53 bits (`~15.9` decimal digits) of significand, floating-point orthogonality and SVD rank checks fail on these witnesses. Both independent verifiers in `verification/` operate exclusively in Python arbitrary-precision `int` and `fractions.Fraction` arithmetic. Since linear rank over `Q` equals linear rank over `C` for rational matrices, exact unextendibility over `Q` proves unextendibility over all of `C^{d_1} x ... x C^{d_p}`.

## 3. Complex Nonexistence of `2x2x2x3` at `k = 7`

**Theorem (Computer-Assisted).** *There is no UPB of cardinality `k = 7` in `C^2 x C^2 x C^2 x C^3`.*

This establishes an isolated spectral gap immediately above the Alon-Lovasz minimum `f_m = 6` in a non-all-qubit multipartite space, completing the exact spectrum of `2x2x2x3` as `{6} U [8, 20]`.

**Combinatorial Reduction.** For `k = 7` in `2x2x2x3`, the excess over the Alon-Lovasz bound `f_m = 6` is `s = k - 1 - (1 + 1 + 1 + 2) = 1`. Consequently, every parallel ray class in each of the three qubit parties has size at most `1 + s = 2` (a 3-element qubit ray class leaves only 4 states, which can be absorbed by 1 state per remaining two qubits and 2 states in `C^3`, violating unextendibility). Each qubit party's orthogonality and parallelism structure is therefore a partition of `{0, ..., 6}` into orthogonal pairs of ray classes of sizes in `{1, 2}` (or unpaired ray classes of size 1 or 2). Fixing party 0 up to vertex relabeling yields 21 isomorphism classes (cubes), and there are `5,608` labelled qubit structures for each of parties 1 and 2, giving `21 * 5608 * 5609 / 2 = 330,280,356` unordered triples up to symmetry.

For any triple `(P_0, P_1, P_2)`, every pair `(i, j)` not orthogonal in any qubit party must be orthogonal in `C^3`, defining a required qutrit orthogonality graph `H`. Necessary conditions for a genuine complex UPB over `C^2 x C^2 x C^2 x C^3` include:
1. Every vertex degree in `H` is at most `3` (otherwise `|N_H(i)| >= 4` lies in the 2D hyperplane `v_i^perp`, and the remaining `<= 3` states are covered one per qubit).
2. `H` contains no `K_4` (impossible in `C^3`).
3. For every choice of one ray class per qubit party with union `C`, `|C| < 5` (leaving at least 3 states for `C^3`) and `C U N_H(i) != {0, ..., 6}` for all `i`.
4. `C_4` dichotomy in `C^3`: if `i, j` share two distinct common neighbors `a, b` in `H`, then either `v_i || v_j` or `v_a || v_b`. Merging a forced parallel pair `{x, y}` propagates shared orthogonalities (`N(x) U N(y)`), enforces `x` not orthogonal to `y`, preserves degree `<= 3`, and forbids any qubit cover `C` leaving at most 1 state outside `C U {x, y}` (since `{x, y, z}` has rank `<= 2` in `C^3`) or satisfying `C U N'(t) = {0, ..., 6}`.

**Three Independent Corroborations:**
1. **SAT relaxation (`solver/abstract_nogo.py`):** Encodes necessary orthogonality, parallelism, `C_4`, `K_4`, and lazy hyperplane-cover clauses in CaDiCaL. All 21 qubit-structure cubes return UNSAT.
2. **Standalone C++20 enumerator (`verification/nogo_enumerate.cpp`):** Zero SAT, zero shared code. Tests all `330,280,356` triples -> `0` survivors.
3. **Clean-room C++20 enumerator (`verification/clean_nogo_2223.cpp`):** Independently implemented with built-in positive control:
   - Positive control `2x2x3` (`k = 6`, `q = 2`, `D = 3`, `s = 1`, where a UPB exists): `16,592` pairs tested -> `6` survivors.
   - Target `2x2x2x3` (`k = 7`, `q = 3`, `D = 3`, `s = 1`): `330,280,356` triples tested -> `0` survivors.

## 4. Nonexistence of Size `d + 3` UPBs in `C^2 x C^2 x C^d` for Even `d >= 2`

**Theorem.** *For every even integer `d >= 2`, there is no UPB of cardinality `k = d + 3` in `C^2 x C^2 x C^d`.*

In particular, this settles `2x2x4` at `k = 7` (completing `{6} U [8, 12]`) and `2x2x6` at `k = 9` (completing `{8} U [10, 20]`).

### Proof (6 Steps over `C`)

Suppose for contradiction that `S = { |a_i> x |b_i> x |v_i> : i = 1, ..., k }` is a UPB of size `k = d + 3` (which is odd, since `d` is even) in `C^2 x C^2 x C^d`.

1. **Dual vectors in `C^3` via the Gram matrix.** The local vectors `v_1, ..., v_k in C^d` must span `C^d` (otherwise any nonzero vector orthogonal to `span{v_i}` extends `S`). Therefore their `k x k` Hermitian Gram matrix `G = (<v_i, v_j>)` is positive semidefinite of rank `d`, has strictly positive diagonal (`v_i != 0`), and has `dim(ker G) = k - d = 3`. Let `V` be the `d x k` matrix with columns `v_1, ..., v_k` (full row rank `d`), and let `K` be a `k x 3` matrix whose columns form a basis of `ker(V) = ker(G)`, so the `i`-th row of `K` is the coordinate functional `u_i in C^3` (`u_i(x) = x_i` for `x in ker G`). For any subset `R subseteq {1, ..., k}`, the remaining columns `V_{R^c}` have rank `< d` if and only if there exists a nonzero row vector `w in C^d` with `w V_{R^c} = 0`, meaning `w V` is a nonzero vector in `row(V) = (ker V)^perp` supported inside `R`. By orthogonality of `row(V)` and `col(K)`, such a nonzero vector supported on `R` exists if and only if there is a nontrivial linear relation `sum_{i in R} alpha_i u_i = 0`, i.e., `{u_i : i in R}` is linearly dependent in `C^3`. Since unextendibility requires `{v_i : i not in P U Q}` to span `C^d` for every ray class `P` of qubit party `A` and every ray class `Q` of qubit party `B`, unextendibility is equivalent to:
   > For every ray class `P` of party `A` and every ray class `Q` of party `B`, the vectors `{u_i : i in P U Q}` are linearly independent in `C^3`.

2. **Ray-class size and intersection constraints.** Taking `P` and `Q` to be singleton ray classes or doubled ray classes in Step 1 yields immediately:
   - Any two `u_i, u_j` (`i != j`) are linearly independent in `C^3` (otherwise a pair of ray classes containing `i` and `j` violates Step 1).
   - Every ray class of party `A` or party `B` has size at most `2` (if `|P| >= 3`, taking `Q` to be any ray class containing a state outside `P` gives `|P U Q| >= 4` vectors in `C^3`, which cannot be independent).
   - For any 2-element (doubled) ray class `P` and any state `z not in P`, the three vectors `{u_i : i in P U {z}}` are linearly independent in `C^3`.
   - Every doubled ray class `P` of party `A` and every doubled ray class `Q` of party `B` must intersect (otherwise `|P U Q| = 4`, contradicting linear independence in `C^3`).

3. **Every state has an orthogonal partner in both qubit parties.** Let `F` be the graph on `{1, ..., k}` whose edges are pairs orthogonal in party `A` or party `B`. Since every pair not in `F` must be orthogonal in party `C` (`<v_i, v_j> = 0`), the Gram matrix `G` is supported on `F` (i.e., `G_{ij} = 0` whenever `ij` is not an edge of `F`, except on the diagonal).
   Suppose some state `w` has no orthogonal partner in party `B`. Then every neighbor `x` of `w` in `F` must be orthogonal to `w` in party `A`, so all neighbors of `w` in `F` lie in the single ray class `P_w` of party `A` orthogonal to `a_w` (which has size `|P_w| <= 2` by Step 2). For every `x in ker G`, the `w`-th entry of `G x = 0` reads
   `G_{ww} u_w(x) + sum_{j in P_w} G_{wj} u_j(x) = 0`.
   Because `G_{ww} > 0`, this expresses `u_w` as a linear combination of `{u_j : j in P_w}` with `w not in P_w`, contradicting Step 2 (`{u_j : j in P_w U {w}}` is linearly independent). By symmetry between `A` and `B`, every state has an orthogonal partner in both party `A` and party `B`.

4. **Exact qubit structures and edge bound `|E(F)| <= k + 1`.** By Steps 2 and 3, each qubit party's orthogonality graph is a disjoint union of complete bipartite components `K_{1,1}`, `K_{1,2}`, and `K_{2,2}`. Since `k = d + 3` is odd and `K_{1,1}` (2 vertices) and `K_{2,2}` (4 vertices) have even order while `K_{1,2}` has odd order (3 vertices), each qubit party has an odd number of `K_{1,2}` components, hence at least one doubled ray class.
   Fix a doubled ray class `P` of party `A` (`|P| = 2`). By Step 2, `P` must intersect every doubled ray class of party `B`. Because distinct doubled ray classes of `B` are disjoint, party `B` has at most `2` doubled ray classes. If `B` had a `K_{2,2}` component, it would contain two disjoint doubled classes (accounting for all doubled classes of `B`), leaving zero `K_{1,2}` components, impossible since `k` is odd. If `B` had two `K_{1,2}` components, the number of `K_{1,2}` components would be even, also impossible since `k` is odd.
   Therefore party `B` (and symmetrically party `A`) has **exact structure `K_{1,2} + ((k - 3)/2) K_{1,1}`**. Each qubit party contributes `2 + (k - 3)/2 = (k + 1)/2` edges, so `|E(F)| <= 2 * (k + 1)/2 = k + 1`.

5. **The support graph `S` of `G` is connected and bridgeless.** Let `S subseteq F` be the graph of nonzero off-diagonal entries of `G`.
   - *Connected:* Each connected component `C` of `S` defines a principal submatrix `G_C >= 0` with `ker G = bigoplus_C ker G_C`. If `dim(ker G_C) <= 1` for some component `C`, then either `|C| = 1` (so `G_{ww} u_w = 0`, contradicting `u_w != 0`) or all `u_i` (`i in C`) are scalar multiples of a single functional, contradicting pairwise linear independence in Step 2. Hence every connected component has nullity at least `2`. Since `dim(ker G) = 3 < 2 + 2`, `S` must be connected.
   - *Bridgeless:* Suppose `xy` is a bridge of `S`, splitting `S - xy` into vertex sets `X` (containing `x`) and `Y` (containing `y`). Partition `G` into blocks `(G_X, B; B^*, G_Y)` where `B` has a single nonzero entry `G_{xy} != 0`. Let `(p, q) in ker G` be any kernel vector satisfying `p_x = 0`. Since `B^* p = 0` (as `p_x = 0`), the `Y`-block of `G (p, q) = 0` gives `G_Y q = 0`. Then
     `0 = (p^*, q^*) G (p, q) = p^* G_X p + 2 Re(p^* B q) + q^* G_Y q = p^* G_X p`.
     Because `G_X` is a principal submatrix of `G >= 0`, `G_X >= 0`, so `p^* G_X p = 0` implies `G_X p = 0`. The `X`-block of `G (p, q) = 0` then reduces to `B q = 0`, i.e., `G_{xy} q_y = 0`, forcing `q_y = 0`. Thus `u_x(z) = 0` implies `u_y(z) = 0` for every `z in ker G`, so `u_y` is parallel to `u_x`, contradicting Step 2.

6. **Classification of connected bridgeless graphs with at most `k + 1` edges.** A connected bridgeless graph `S` on `k` vertices has cyclomatic number `|E(S)| - k + 1 <= (k + 1) - k + 1 = 2`, and every vertex has degree at least `2`. There are only three topological possibilities:
   - *Case A (`S` is a cycle `C_k`):* Pick two adjacent vertices `x, y` on the cycle. Any kernel vector `z in ker G` with `z_x = z_y = 0` propagates around the cycle: the row of `G z = 0` at `y` has only one remaining nonzero off-diagonal neighbor, forcing it to vanish, and inductively `z = 0`. Thus the map `z -> (z_x, z_y)` is injective on `ker G`, giving `dim(ker G) <= 2 < 3`, a contradiction.
   - *Case B (`S` is a theta graph: two degree-3 branch vertices `a, b` joined by three internally disjoint paths `P_1, P_2, P_3`):* Take any `z in ker G` with `z_a = z_b = 0`, and let `z^(r)` denote the restriction of `z` to the set of internal vertices `I_r` of path `P_r` (`r = 1, 2, 3`). Because `z_a = z_b = 0`, there are no cross terms between distinct paths in `0 = z^* G z = sum_{r=1}^3 (z^(r))^* G_{I_r} z^(r)`. Since each principal submatrix `G_{I_r}` is positive semidefinite, `(z^(r))^* G_{I_r} z^(r) = 0` for each `r`. For each path `P_r` with nonempty internal vertices `I_r = {w_1, ..., w_m}` (with `w_1` adjacent to `a` and `w_m` adjacent to `b`), let `tilde{z}^(r)` be the vector on `I_r U {a, b}` equal to `z^(r)` on `I_r` and `0` at `a` and `b`. Then `(tilde{z}^(r))^* G_{I_r U {a, b}} tilde{z}^(r) = (z^(r))^* G_{I_r} z^(r) = 0`. Because `G_{I_r U {a, b}}` is a principal submatrix of `G >= 0`, it is positive semidefinite, and hence `G_{I_r U {a, b}} tilde{z}^(r) = 0`. Reading the row at vertex `a` gives `G_{a, w_1} z_{w_1} = 0`, forcing `z_{w_1} = 0` (as `G_{a, w_1} != 0` on edges of `S`). Propagating sequentially along `w_1, w_2, ..., w_m` forces `z^(r) = 0` for every `r = 1, 2, 3`, so `z = 0`. Thus `z -> (z_a, z_b)` is injective on `ker G`, giving `dim(ker G) <= 2 < 3`, a contradiction.
   - *Case C (`S` is two cycles sharing a single cut-vertex `c`, i.e., a figure-eight graph):* Here `c` has degree `4` in `S subseteq F`. Because each qubit party's graph is `K_{1,2} + ((k-3)/2) K_{1,1}`, every vertex has degree at most `2` in party `A` and at most `2` in party `B`. Achieving degree `4` in `F` requires `c` to have degree `2` in `A` and degree `2` in `B` with disjoint neighbor sets: the two `A`-neighbors of `c` form the doubled ray class of `A`, and the two `B`-neighbors of `c` form the doubled ray class of `B`, and they are disjoint, contradicting Step 2.

   All three cases yield a contradiction. Hence no UPB of size `d + 3` exists in `C^2 x C^2 x C^d` for even `d >= 2`. QED.

### Priority Caveat

The 6-step elementary proof above is self-contained and airtight over `C`. Note that `arXiv:1810.08932` Proposition 5 states nonexistence of size-7 UPBs in `2x2x4`, but its proof only rules out coarse-grainings of 4-qubit UPBs rather than general UPBs in `C^2 x C^2 x C^4`. However, Zhang, Shi, Zhang, Yang & Ge (2021), *Sci. Sin. Math.* 51(10), 1699-1714 (`doi:10.1360/SSM-2020-0303`), published in Chinese, reports an almost complete characterization of UPB cardinalities in `C^2 x C^2 x C^n`. Because the Chinese full text of that paper was not accessible during this work, priority of this theorem relative to Zhang et al. (2021) remains to be checked against the full text.

## 5. Verification, Controls, and Open Questions

- **Exact witness verification:** `verification/clean_verify.py` (maximal hyperplane hitting-set cover over `Q`) verifies all `129/129` staged witnesses (all 36 new UPB sizes plus 93 additional base and Feng-derived witnesses) in ~10 seconds with zero failures. Independently, `verification/verify_upb.py` (recursive state-to-party assignment with exact `Fraction` echelon bases) cross-checks all 74 base witnesses and both new Feng corollaries (`76/76`, covering all 36 new UPB sizes) in ~20 seconds and rejects all 6 archived negative controls.
- **Negative controls:** All 11 negative controls (5 synthetic controls generated by `clean_verify.py` plus 6 archived controls in `controls/`, including a historical search-program false positive at `2x2x6`, `k = 9`) are cleanly rejected, with explicit exact integer orthogonal product states reconstructed whenever a set is extendible.
- **Remaining open cases in these systems:** In `2x3x3x3` (`D = 54`), repeated constructive searches at `k = 11` and `k = 13` found no witnesses. This is inconclusive and is not evidence of nonexistence; `{11, 13}` remain open.
