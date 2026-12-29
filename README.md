# Multipartite Unextendible Product Basis Spectra: 36 New Sizes, 11 Completed Spectra, and Complex Nonexistence at 2x2x2x3 (k = 7)

This repository provides exact integer witnesses, independent arbitrary-precision verifiers, and computer-assisted and analytic nonexistence certificates for Unextendible Product Bases (UPBs) in small multipartite complex Hilbert spaces.

![Multipartite UPB Cardinality Spectra](figures/spectrum.png)

## Key Contributions

1. **36 Previously Open Multipartite UPB Sizes Settled (0/36 Overlap with Prior Art):**
   We construct exact integer product-basis witnesses for **36 previously open UPB cardinalities** across 12 multipartite systems:
   - **34 non-decomposable base UPB sizes** (in `witnesses/base/`):
     - `3x3x3`: `k = 8, 9, 10` (completing `[7, 23]`, with compact entries `max |x| = 2`)
     - `3x3x4`: `k = 9, 10, 11` (completing `[8, 32]`)
     - `3x3x5`: `k = 10, 11, 12` (completing `[9, 41]`)
     - `2x3x4`: `k = 9, 10, 11` (completing `[8, 20]`)
     - `2x3x5`: `k = 9, 10, 11` (completing `[8, 26]`)
     - `2x3x6`: `k = 11` (completing `[10, 32]`)
     - `2x4x4`: `k = 9, 10, 11, 13` (completing `[8, 28]`)
     - `2x4x5`: `k = 11, 12, 13`
     - `2x4x6`: `k = 11, 12, 13`
     - `2x2x2x3`: `k = 8, 9` (together with `k = 7` nonexistence, completing `{6} U [8, 20]`)
     - `2x2x3x3`: `k = 9, 10, 11` (completing `[8, 32]`)
     - `2x3x3x3`: `k = 9, 10, 12` (narrowing open sizes to `{11, 13}`)
   - **2 new Feng direct-sum corollaries** (in `witnesses/derived/`):
     - `2x4x5`, `k = 15`: direct sum `(2x2x4, k = 6) + (2x3x4, k = 9)` along party 2 (`5 = 2 + 3`), completing `[10, 36]`.
     - `2x4x6`, `k = 15`: direct sum `(2x2x4, k = 6) + (2x4x4, k = 9)` along party 2 (`6 = 2 + 4`), completing `[10, 44]`.
   - All 36 sizes have **0/36 overlap** with `arXiv:2608.01438` (*J. Phys. A*, Han-Zhang-Shi-Zhang, Aug 2026), its updated Zenodo archive (`10.5281/zenodo.23804141`, Oct 30, 2026), `arXiv:2609.05657v2` (Chenhao Wang, Oct 26, 2026, Open Question #3), and the full Feng direct-sum plus DiVincenzo tensor-product closure of all 2001-2026 published UPBs.
   - Combined with published minima, prior constructions, and the rank bound `k <= D - 4` (`arXiv:1301.2372`), this completes the full proper UPB cardinality spectra for **11 multipartite systems** and narrows `2x3x3x3` to `{11, 13}`.

2. **Complex-Hilbert-Space Nonexistence of `2x2x2x3` at `k = 7`:**
   We prove that `C^2 x C^2 x C^2 x C^3` admits **no UPB of size `k = 7`** over the complex numbers. Absent from all 2001-2026 literature, this establishes an isolated spectral gap immediately above the Alon-Lovasz minimum `f_m = 6` in a non-all-qubit system, fixing the exact spectrum of `2x2x2x3` as `{6} U [8, 20]`.
   This result is corroborated by **three independent implementations**:
   - Complete combinatorial SAT relaxation (`solver/abstract_nogo.py`): all 21 qubit-structure isomorphism cubes return UNSAT.
   - Exhaustive C++ enumeration (`verification/nogo_enumerate.cpp`): all `330,280,356` qubit-graph triples tested -> `0` survivors.
   - Independent clean-room C++ enumeration (`verification/clean_nogo_2223.cpp`): positive control `2x2x3` (`k = 6`) finds `6` survivors out of `16,592` triples, while `2x2x2x3` (`k = 7`) yields `0` survivors out of `330,280,356` triples.

3. **Elementary 6-Step Proof of Nonexistence in `C^2 x C^2 x C^d` at `k = d + 3` (Even `d >= 2`) (with Priority Caveat):**
   A self-contained 6-step linear-algebraic and graph-theoretic proof over `C` shows that for every even `d >= 2`, `C^2 x C^2 x C^d` has no UPB of size `k = d + 3`, settling `2x2x4` at `k = 7` and `2x2x6` at `k = 9`. See [paper/summary.md](paper/summary.md) for the complete proof.
   **Priority caveat:** The 6-step elementary proof is self-contained and airtight over `C`, and `arXiv:1810.08932` Proposition 5 only ruled out coarse-grained 4-qubit UPBs (not general UPBs in `C^2 x C^2 x C^4`). However, priority relative to Zhang, Shi, Zhang, Yang & Ge (2021), *Sci. Sin. Math.* 51(10), 1699-1714 (`doi:10.1360/SSM-2020-0303`) remains to be checked against the Chinese full text.

## Complete Spectrum Summary

| System | Dim `D` | New Base Sizes (34) | New Feng Corollaries (2) | Impossible (in `[f_m, D-4]`) | Complete Spectrum After This Work |
|---|---:|---|---|---|---|
| `3x3x3` | 27 | `8, 9, 10` | - | none | Complete: `[7, 23]` |
| `3x3x4` | 36 | `9, 10, 11` | - | none | Complete: `[8, 32]` |
| `3x3x5` | 45 | `10, 11, 12` | - | none | Complete: `[9, 41]` |
| `2x3x4` | 24 | `9, 10, 11` | - | none | Complete: `[8, 20]` |
| `2x3x5` | 30 | `9, 10, 11` | - | none | Complete: `[8, 26]` |
| `2x3x6` | 36 | `11` | - | none | Complete: `[10, 32]` |
| `2x4x4` | 32 | `9, 10, 11, 13` | - | none | Complete: `[8, 28]` |
| `2x4x5` | 40 | `11, 12, 13` | `15` | none | Complete: `[10, 36]` |
| `2x4x6` | 48 | `11, 12, 13` | `15` | none | Complete: `[10, 44]` |
| `2x2x2x3` | 24 | `8, 9` | - | `7` (new) | Complete: `{6} U [8, 20]` |
| `2x2x3x3` | 36 | `9, 10, 11` | - | none | Complete: `[8, 32]` |
| `2x3x3x3` | 54 | `9, 10, 12` | - | none known | Open only at `{11, 13}` in `[8, 50]` |
| `2x2x4` | 16 | - | - | `7` (`d+3` thm) | Complete: `{6} U [8, 12]` |
| `2x2x6` | 24 | - | - | `9` (`d+3` thm) | Complete: `{8} U [10, 20]` |

## Flagship Compact Three-Qutrit Witnesses (`3x3x3`, `k = 8, 9, 10`)

The three previously open sizes in `C^3 x C^3 x C^3` (`k = 8, 9, 10`) are realized by compact exact integer vectors with `max |x| = 2`, completing the full 3-qutrit proper UPB spectrum `[7, 23]`. For example, `witnesses/base/upb_3x3x3_k8.json` (whose orthogonal complement projector yields a rank-19 PPT entangled state):

```text
State 1: (2, -1, -1) x (1,  0, -1) x (1,  2, -1)
State 2: (2, -1,  1) x (1,  2,  1) x (1,  0, -1)
State 3: (2,  1,  1) x (1,  0,  1) x (1,  2,  1)
State 4: (2,  1, -1) x (1,  2, -1) x (1,  0,  1)
State 5: (1,  0, -2) x (0,  1, -1) x (1, -1, -1)
State 6: (1, -2,  0) x (1, -1,  1) x (0,  1, -1)
State 7: (1,  0,  2) x (0,  1,  1) x (1, -1,  1)
State 8: (1,  2,  0) x (1, -1, -1) x (0,  1,  1)
```

## Why Exact Arbitrary-Precision Arithmetic Is Essential

Constructing orthogonal realizations via iterated rational nullspace elimination produces exact integer witnesses whose entries can span hundreds of digits when local dimensions reach `d = 5` or `d = 6`. In this dataset:

- `witnesses/base/upb_2x4x6_k12.json` has maximum entry magnitude with **121 decimal digits**.
- `witnesses/base/upb_2x4x6_k13.json` has maximum entry magnitude with **187 decimal digits**.
- `witnesses/base/upb_2x3x6_k11.json` (69 digits), `upb_2x4x5_k12.json` (49 digits), and `upb_2x4x6_k11.json` (42 digits) also far exceed IEEE-754 double precision (`~15-17` digits).

Standard floating-point SVD or Gram-Schmidt checkers suffer catastrophic cancellation on these vectors, producing false non-orthogonality or false rank drops. Both verifiers in `verification/` use exact arbitrary-precision Python `int` and `fractions.Fraction` arithmetic exclusively, certifying orthogonality and unextendibility over `Q` and hence over all of `C^{d_1} x ... x C^{d_p}` by invariance of matrix rank under field extension `Q -> C`.

## Repository Layout

- `paper/summary.md`: Full mathematical report, complete 6-step proof of the `C^2 x C^2 x C^d` (`k = d + 3`) nonexistence theorem, priority caveat, and methodological notes.
- `witnesses/base/`: 74 exact integer base UPB witness JSON files (including all 34 new non-decomposable base UPBs and positive controls).
- `witnesses/derived/`: 55 exact integer Feng direct-sum UPB witness JSON files (including the 2 new corollaries `upb_2x4x5_k15.json` and `upb_2x4x6_k15.json`).
- `controls/`: 6 archived negative control JSON files (corrupted entries, dropped state, duplicate state, and a historical generator false positive at `2x2x6`, `k = 9`).
- `verification/`:
  - `verify_upb.py`: Standalone standard-library exact verifier using recursive state-to-party assignment with exact `Fraction` echelon bases.
  - `clean_verify.py`: Independent exact verifier using maximal hyperplane hitting-set covers over `Q` (reconstructing an explicit exact orthogonal product vector whenever a set is extendible), testing all 129 staged witnesses plus 11 negative controls (5 synthetic + 6 archived).
  - `nogo_enumerate.cpp` and `clean_nogo_2223.cpp`: Two independent zero-shared-code C++20 exhaustive enumerators for `2x2x2x3` (`k = 7`) nonexistence (with positive control `2x2x3`, `k = 6`).
- `solver/`: Constructive and analytic search scripts (`abstract_nogo.py`, `closure.py`, `graph_realize.py`, `upb_sat.py`, `case_224.py`).
- `data/`: `novelty_table.json` (prior vs. new vs. impossible vs. open), `spectrum_status.json` (direct-sum closure breakdown), and `dead_end_ledger.csv` (search ledger).
- `figures/`: `make_spectrum.py` and the generated `spectrum.png`.
- `SHA256SUMS`: SHA-256 manifest covering all tracked files in the repository.

## Quick Verification

All verification steps require only Python 3 (standard library) and a C++20 compiler (`clang++` or `g++`):

```bash
# 1. Verify all 36 new witnesses, all 129 staged witnesses, and all 11 negative controls (maximal hyperplane cover):
python3 verification/clean_verify.py

# 2. Cross-check all 74 base witnesses and the 2 new Feng corollaries (all 36 new UPB sizes) via recursive state-to-party assignment:
python3 verification/verify_upb.py witnesses/base/*.json witnesses/derived/upb_2x4x5_k15.json witnesses/derived/upb_2x4x6_k15.json

# 3. Compile and run both independent C++20 exhaustive nonexistence checkers for 2x2x2x3 (k = 7):
clang++ -std=c++20 -O3 -Wall -Wextra verification/clean_nogo_2223.cpp -o /tmp/clean_nogo_2223 && /tmp/clean_nogo_2223
clang++ -std=c++20 -O3 -Wall -Wextra verification/nogo_enumerate.cpp -o /tmp/nogo_enumerate && /tmp/nogo_enumerate 3 3

# 4. Verify cryptographic integrity of all files:
shasum -a 256 -c SHA256SUMS
```

## License

MIT License. See [LICENSE](LICENSE).
