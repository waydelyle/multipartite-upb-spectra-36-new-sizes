// Independent (no SAT, no shared code) exhaustive nonexistence check for k=7 UPBs with qubit parties plus one party of dimension D.
// Enumerates every labelled qubit orthogonality structure (parallel classes, paired by orthogonality, class size <=2 since the
// excess over the Alon-Lovasz bound is 1). The last party must supply every uncovered pair: graph H (required edges only).
// Usage: nogo_enumerate q D    (q qubit parties)    prints number of labelled survivors (party 0 fixed up to relabelling).
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <set>
#include <vector>

using namespace std;
typedef unsigned u;
const int K = 7;
const u FULL = 127;

struct St {
  u e;
  vector<u> cls;
  vector<int> type;
};

vector<St> all;
int id[7][7];
vector<array<u, 2>> cur;

void gen(u left) {
  if (!left) {
    St s;
    s.e = 0;
    for (auto &c : cur) {
      s.cls.push_back(c[0]);
      if (c[1]) s.cls.push_back(c[1]);
      int a = __builtin_popcount(c[0]), b = __builtin_popcount(c[1]);
      s.type.push_back(10 * max(a, b) + min(a, b));
      for (int i = 0; i < K; i++)
        for (int j = 0; j < K; j++)
          if ((c[0] >> i & 1) && (c[1] >> j & 1)) s.e |= 1u << id[i][j];
    }
    sort(s.type.begin(), s.type.end());
    all.push_back(s);
    return;
  }
  u low = left & -left;  // class A contains the lowest element
  for (u A = left; A; A = (A - 1) & left) {
    if (!(A & low) || __builtin_popcount(A) > 2) continue;
    u r = left & ~A;
    for (u B = r;; B = (B - 1) & r) {
      if (__builtin_popcount(B) <= 2) {
        cur.push_back({A, B});
        gen(r & ~B);
        cur.pop_back();
      }
      if (!B) break;
    }
  }
}

int main(int c, char **v) {
  if (c < 3) {
    puts("usage: nogo_enumerate q D");
    return 1;
  }
  int q = atoi(v[1]), D = atoi(v[2]);
  int t = 0;
  for (int i = 0; i < K; i++)
    for (int j = i + 1; j < K; j++) id[i][j] = id[j][i] = t++;
  gen(FULL);
  if (q + (D - 1) != 5) {
    puts("k=7 must equal Alon-Lovasz bound + 1");
    return 1;
  }
  vector<St> rep;
  set<vector<int>> seen;
  for (auto &s : all)
    if (seen.insert(s.type).second) rep.push_back(s);
  printf("labelled structures %zu, types %zu\n", all.size(), rep.size());
  long long tested = 0, surv = 0;
  set<vector<int>> degs;
  auto test = [&](vector<const St *> P) {
    tested++;
    u E = 0;
    for (auto p : P) E |= p->e;
    u n[7] = {};
    int mx = 0;
    for (int i = 0; i < K; i++) {
      for (int j = 0; j < K; j++)
        if (i != j && !(E >> id[i][j] & 1)) n[i] |= 1u << j;
      mx = max(mx, __builtin_popcount(n[i]));
    }
    if (mx > D) return;  // |N(i)| <= D-1+1
    vector<u> cov = {0};
    for (auto p : P) {
      vector<u> x;
      for (u a : cov)
        for (u b : p->cls) x.push_back(a | b);
      cov = x;
    }
    for (u a : cov) {
      if (__builtin_popcount(a) >= K - (D - 1)) return;
      for (int i = 0; i < K; i++)
        if ((a | n[i]) == FULL) return;
    }
    if (D == 3) {
      // C4 rule in C^3: i,j with two common neighbours a,b => i||j or a||b.
      // Any parallel pair {x,y} makes {x,y,z} rank <= 2.
      for (int i = 0; i < K; i++)
        for (int j = i + 1; j < K; j++) {
          u w = n[i] & n[j];
          if (__builtin_popcount(w) < 2) continue;
          for (int a = 0; a < K; a++)
            for (int b = a + 1; b < K; b++)
              if ((w >> a & 1) && (w >> b & 1)) {
                auto dead = [&](int x, int y) {
                  if (n[x] >> y & 1) return true;
                  u m[7];
                  for (int z = 0; z < K; z++) m[z] = n[z];
                  m[x] = m[y] = n[x] | n[y];
                  for (int z = 0; z < K; z++)
                    if ((n[x] | n[y]) >> z & 1) m[z] |= (1u << x) | (1u << y);
                  for (int z = 0; z < K; z++)
                    if (__builtin_popcount(m[z]) > D) return true;
                  for (u z : cov) {
                    if (__builtin_popcount(FULL & ~(z | (1u << x) | (1u << y))) <= 1) return true;
                    for (int u_idx = 0; u_idx < K; u_idx++)
                      if ((z | m[u_idx]) == FULL) return true;
                  }
                  return false;
                };
                if (dead(i, j) && dead(a, b)) return;
              }
        }
      // K4 is impossible in C^3
      for (int a = 0; a < K; a++)
        for (int b = a + 1; b < K; b++)
          if (n[a] >> b & 1)
            for (int d = b + 1; d < K; d++)
              if (((n[a] & n[b]) >> d & 1) && (n[a] & n[b] & n[d])) return;
    }
    surv++;
    vector<int> dg;
    for (int i = 0; i < K; i++) dg.push_back(__builtin_popcount(n[i]));
    sort(dg.begin(), dg.end());
    degs.insert(dg);
    if (surv <= 2) {
      printf(" survivor H:");
      for (int i = 0; i < K; i++)
        for (int j = i + 1; j < K; j++)
          if (n[i] >> j & 1) printf(" %d%d", i, j);
      puts("");
    }
  };
  for (auto &r : rep)
    for (size_t a = 0; a < all.size(); a++) {
      if (q == 2)
        test({&r, &all[a]});
      else
        for (size_t b = a; b < all.size(); b++) test({&r, &all[a], &all[b]});
    }
  printf("q=%d D=%d k=7 tested=%lld survivors=%lld degree_sequences=%zu\n", q, D, tested, surv, degs.size());
  return 0;
}
