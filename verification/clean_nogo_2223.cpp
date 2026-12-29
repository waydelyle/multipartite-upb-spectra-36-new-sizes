// Independent clean-room exhaustive nonexistence checker for s=1 qubit^q x C^3 UPBs.
// Verifies BOTH:
//   (1) Positive control: 2x2x3 at k=6 (q=2, D=3, s=1) -> must find survivors (UPB exists).
//   (2) Target claim:     2x2x2x3 at k=7 (q=3, D=3, s=1) -> verifies 0 survivors over all of C.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <set>
#include <vector>

struct QubitPartition {
    uint32_t edge_mask;          // bit (u,v) set iff orthogonal in this qubit party
    uint8_t num_classes;
    uint8_t classes[7];          // bitmask of each parallel ray class (size 1 or 2)
    std::vector<int> sig;        // isomorphism signature (sorted pair sizes)
};

static int edge_idx[8][8];

static void gen_partitions(int k, uint32_t remaining,
                           std::vector<std::pair<uint8_t, uint8_t>> &pairs,
                           std::vector<QubitPartition> &out) {
    if (remaining == 0) {
        QubitPartition qp{};
        qp.edge_mask = 0;
        qp.num_classes = 0;
        for (auto [a, b] : pairs) {
            qp.classes[qp.num_classes++] = a;
            if (b) qp.classes[qp.num_classes++] = b;
            int ca = __builtin_popcount(a);
            int cb = __builtin_popcount(b);
            qp.sig.push_back(std::max(ca, cb) * 8 + std::min(ca, cb));
            for (int i = 0; i < k; ++i) {
                if (!((a >> i) & 1)) continue;
                for (int j = 0; j < k; ++j) {
                    if ((b >> j) & 1) {
                        qp.edge_mask |= (1u << edge_idx[i][j]);
                    }
                }
            }
        }
        std::sort(qp.sig.begin(), qp.sig.end());
        out.push_back(std::move(qp));
        return;
    }
    int first = __builtin_ctz(remaining);
    uint32_t first_bit = 1u << first;
    uint32_t rest_after_first = remaining ^ first_bit;
    std::vector<uint8_t> cand_A;
    cand_A.push_back(static_cast<uint8_t>(first_bit));
    for (int j = first + 1; j < k; ++j) {
        if ((rest_after_first >> j) & 1) {
            cand_A.push_back(static_cast<uint8_t>(first_bit | (1u << j)));
        }
    }
    for (uint8_t A : cand_A) {
        uint32_t rem2 = remaining ^ A;
        pairs.push_back({A, 0});
        gen_partitions(k, rem2, pairs, out);
        pairs.pop_back();
        int bits[7], nb = 0;
        for (int j = 0; j < k; ++j) if ((rem2 >> j) & 1) bits[nb++] = j;
        for (int x = 0; x < nb; ++x) {
            uint8_t B1 = static_cast<uint8_t>(1u << bits[x]);
            pairs.push_back({A, B1});
            gen_partitions(k, rem2 ^ B1, pairs, out);
            pairs.pop_back();
            for (int y = x + 1; y < nb; ++y) {
                uint8_t B2 = static_cast<uint8_t>(B1 | (1u << bits[y]));
                pairs.push_back({A, B2});
                gen_partitions(k, rem2 ^ B2, pairs, out);
                pairs.pop_back();
            }
        }
    }
}

static void run_case(int k, int q) {
    const int D = 3;
    if (k != q + D + 1) {
        std::printf("Invalid parameters: need k = q + D + 1\n");
        std::exit(1);
    }
    int eid = 0;
    for (int i = 0; i < k; ++i)
        for (int j = i + 1; j < k; ++j)
            edge_idx[i][j] = edge_idx[j][i] = eid++;

    const uint8_t FULL = static_cast<uint8_t>((1u << k) - 1u);
    std::vector<QubitPartition> all;
    std::vector<std::pair<uint8_t, uint8_t>> tmp;
    gen_partitions(k, FULL, tmp, all);

    std::vector<QubitPartition> reps;
    std::set<std::vector<int>> seen_sigs;
    for (const auto &qp : all) {
        if (seen_sigs.insert(qp.sig).second) reps.push_back(qp);
    }
    std::printf("=== Clean-room check: 2^%d x 3, k=%d (s=1) ===\n", q, k);
    std::printf("  All labelled qubit partitions: %zu | Isomorphism classes: %zu\n", all.size(), reps.size());

    long long tested = 0;
    long long survivors = 0;

    auto check_tuple = [&](const QubitPartition *const *P) {
        tested++;
        uint32_t E = 0;
        for (int m = 0; m < q; ++m) E |= P[m]->edge_mask;

        uint8_t adj[7] = {0};
        for (int i = 0; i < k; ++i) {
            for (int j = i + 1; j < k; ++j) {
                if (!((E >> edge_idx[i][j]) & 1u)) {
                    adj[i] |= (1u << j);
                    adj[j] |= (1u << i);
                }
            }
        }

        // Rule 1: degree in H <= D (=3), since N_H(i) lies in 2D plane v_i^perp.
        for (int i = 0; i < k; ++i) {
            if (__builtin_popcount(adj[i]) > D) return;
        }

        // Rule 2: No K4 in H (impossible in C^3).
        for (int a = 0; a < k; ++a) {
            uint8_t na = adj[a];
            for (int b = a + 1; b < k; ++b) {
                if (!((na >> b) & 1)) continue;
                uint8_t nab = na & adj[b];
                if (__builtin_popcount(nab) < 2) continue;
                for (int c = b + 1; c < k; ++c) {
                    if (!((nab >> c) & 1)) continue;
                    if (nab & adj[c]) return;
                }
            }
        }

        // Build all qubit-party ray-class union masks (max 7^3 = 343 entries).
        uint8_t cov[343];
        int ncov = 1;
        cov[0] = 0;
        for (int m = 0; m < q; ++m) {
            uint8_t next_cov[343];
            int nnext = 0;
            for (int ci = 0; ci < ncov; ++ci) {
                for (int r = 0; r < P[m]->num_classes; ++r) {
                    next_cov[nnext++] = cov[ci] | P[m]->classes[r];
                }
            }
            ncov = nnext;
            for (int ci = 0; ci < ncov; ++ci) cov[ci] = next_cov[ci];
        }

        // Rule 3: Unextendibility against 2-element qutrit subspaces and v_i^perp planes.
        for (int ci = 0; ci < ncov; ++ci) {
            uint8_t c = cov[ci];
            if (__builtin_popcount(c) >= k - 2) return;
            for (int i = 0; i < k; ++i) {
                if ((c | adj[i]) == FULL) return;
            }
        }

        // Rule 4: C4 dichotomy in C^3: if (i,j) share >=2 common neighbors (a,b),
        // then either v_i || v_j or v_a || v_b.
        auto parallel_impossible = [&](int x, int y) -> bool {
            if ((adj[x] >> y) & 1) return true;
            uint8_t padj[7];
            for (int t = 0; t < k; ++t) padj[t] = adj[t];
            uint8_t merged = adj[x] | adj[y];
            padj[x] = padj[y] = merged;
            uint8_t xy_mask = static_cast<uint8_t>((1u << x) | (1u << y));
            for (int t = 0; t < k; ++t) {
                if ((merged >> t) & 1) padj[t] |= xy_mask;
            }
            for (int t = 0; t < k; ++t) {
                if (__builtin_popcount(padj[t]) > D) return true;
            }
            for (int ci = 0; ci < ncov; ++ci) {
                uint8_t c = cov[ci];
                if (__builtin_popcount(FULL & ~(c | xy_mask)) <= 1) return true;
                for (int t = 0; t < k; ++t) {
                    if ((c | padj[t]) == FULL) return true;
                }
            }
            return false;
        };

        for (int i = 0; i < k; ++i) {
            for (int j = i + 1; j < k; ++j) {
                uint8_t common = adj[i] & adj[j];
                if (__builtin_popcount(common) < 2) continue;
                for (int a = 0; a < k; ++a) {
                    if (!((common >> a) & 1)) continue;
                    for (int b = a + 1; b < k; ++b) {
                        if (!((common >> b) & 1)) continue;
                        if (parallel_impossible(i, j) && parallel_impossible(a, b)) return;
                    }
                }
            }
        }

        survivors++;
    };

    if (q == 2) {
        for (const auto &r : reps) {
            for (size_t a = 0; a < all.size(); ++a) {
                const QubitPartition *P[2] = {&r, &all[a]};
                check_tuple(P);
            }
        }
    } else if (q == 3) {
        for (const auto &r : reps) {
            for (size_t a = 0; a < all.size(); ++a) {
                for (size_t b = a; b < all.size(); ++b) {
                    const QubitPartition *P[3] = {&r, &all[a], &all[b]};
                    check_tuple(P);
                }
            }
        }
    }
    std::printf("  Tested=%lld | Survivors=%lld\n", tested, survivors);
}

int main() {
    run_case(6, 2);  // Positive control: 2x2x3 k=6 (UPB exists -> must have survivors > 0)
    run_case(7, 3);  // Target claim: 2x2x2x3 k=7 (nonexistence -> 0 survivors)
    return 0;
}
