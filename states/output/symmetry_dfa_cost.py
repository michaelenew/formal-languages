"""Exact minimal-DFA cost of 'this n x n bit pattern is invariant under g'.

A DFA reads the n*n cells one at a time in some order.  The language
L_g = {w : w = w o g} is a fixed-length language, so its minimal DFA is
layered: the states after k letters are the Myhill-Nerode classes of
length-k prefixes.  A prefix either already violates a pair (dead state)
or is alive, and an alive prefix's future is fixed exactly by the bits it
read whose partner g(i) is still unread.  So

    width(k) = 2^straddle(k) (+1 dead),  straddle(k) = #{i read : g(i) unread}

and the minimal DFA has sum_k width(k) states.  This is exact (not a
bound): distinct straddle-bit values demand distinct suffixes.  We
cross-check the formula by brute-force Nerode classes at n = 3, 4.
"""
from itertools import product

def maps(n):
    m = n - 1
    return {
        'flip_rows': lambda r, c: (m - r, c),
        'flip_cols': lambda r, c: (r, m - c),
        'diag':      lambda r, c: (c, r),
        'anti':      lambda r, c: (m - c, m - r),
        'rot180':    lambda r, c: (m - r, m - c),
        'rot90':     lambda r, c: (c, m - r),
    }

def orders(n):
    rm = [(r, c) for r in range(n) for c in range(n)]
    ctr = (n - 1) / 2
    ring = sorted(rm, key=lambda p: (max(abs(p[0] - ctr), abs(p[1] - ctr)), p))
    return {'row-major': rm, 'centre-out rings': ring}

def straddle_profile(n, g, order):
    pos = {p: k for k, p in enumerate(order)}
    prof = []
    for k in range(len(order) + 1):
        prof.append(sum(1 for p in order[:k] if pos[g(*p)] >= k))
    return prof

def brute_width(n, g, order):
    """Count Nerode classes per layer directly (alive classes only)."""
    pos = {p: k for k, p in enumerate(order)}
    L = len(order)
    words = [w for w in product((0, 1), repeat=L)
             if all(w[pos[p]] == w[pos[g(*p)]] for p in order)]
    out = []
    for k in range(L + 1):
        res = {}
        for w in words:
            res.setdefault(w[:k], set()).add(w[k:])
        out.append(len({frozenset(v) for v in res.values()}))
    return out

if __name__ == '__main__':
    for n in (3, 4):
        for gname, g in maps(n).items():
            for oname, o in orders(n).items():
                assert brute_width(n, g, o) == [2 ** s for s in straddle_profile(n, g, o)], (n, gname, oname)
    print('formula = brute-force Nerode count at n = 3, 4 for every g and order: OK\n')
    n = 11
    print(f'n = {n}: widest layer of the minimal DFA, as 2^k (k shown)')
    print(f"{'symmetry':<11}" + ''.join(f'{o:>18}' for o in orders(n)))
    for gname, g in maps(n).items():
        print(f'{gname:<11}' + ''.join(f'{max(straddle_profile(n, g, o)):>18}' for o in orders(n).values()))
