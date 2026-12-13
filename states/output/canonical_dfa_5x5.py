"""The canonical (minimal) DFA of the 5x5 example, built rule by rule, with its width measured.

Word: one letter per cell, row-major.  Letter = (u, l): u = "same state as the
cell above", l = "same state as the cell to the left".  A partition of the
grid into connected regions gives exactly one word, so the language of valid
grids has a canonical minimal DFA (Myhill-Nerode), and it is layered: the
states after k letters are the classes of length-k prefixes with the same
set of valid completions.  Width(k) = number of those classes.

Construction: a forward DFA whose state after k cells is exact for the
rules in force (frontier regions as absolute cell sets, plus "may never
merge" pairs from cut edges), then backward minimisation layer by layer.
Rules are added in stages:

  K1  regions are a consistent partition (connected; a cut edge never
      separates two cells of one region)
  K2  K1 + every region symmetric                 (states_rules.symmetries)
  K3  K2 + the capitol and distance rules + every clue (states_rules.check)

K1 and K2 are measured from the forward construction directly.  K3 is
measured by enumerating the words of K2 and filtering with the plain rules:
distance clues depend on the whole grid, so they have no local form.  The
clues are added one at a time in reading order, giving the curve from K2's
width down to the final single path.
"""
import sys, time
from collections import defaultdict
sys.path.insert(0, __import__('os').path.dirname(__file__))
from states_rules import symmetries, check, answer
from states_solver import parse, EXAMPLE

N = int(__import__('os').environ.get('STATES_N', 5))
CELLS = [(r, c) for r in range(N) for c in range(N)]


from functools import lru_cache
import struct
import numpy as np


def enc(regions, forbid):
    return struct.pack(f'<B{len(regions)}IB{2*len(forbid)}B', len(regions), *regions, len(forbid), *[i for p in forbid for i in p])


def dec(b):
    n = b[0]
    regions = struct.unpack_from(f'<{n}I', b, 1)
    k = b[1 + 4 * n]
    flat = b[2 + 4 * n:]
    return regions, tuple((flat[2 * i], flat[2 * i + 1]) for i in range(k))


@lru_cache(maxsize=None)
def sym_ok(mask):
    return bool(symmetries({CELLS[i] for i in range(N * N) if mask >> i & 1}))


MATS = [((0, 1), (-1, 0)), ((-1, 0), (0, -1)), ((0, -1), (1, 0)), ((-1, 0), (0, 1)),
        ((1, 0), (0, -1)), ((0, 1), (1, 0)), ((0, -1), (-1, 0))]


@lru_cache(maxsize=1 << 22)
def can_become_symmetric(mask, room):
    """Dead-state pruning, exact: a region R that ends as T, where T lies
    within R, the unread cells, and the other open regions (which it may
    still merge with), and g(T) + t = T, needs g(R) + t inside that room.  If no (g, t) passes, every
    completion is rejected later anyway, so dropping the state now changes no
    language and no minimal width."""
    cells = [CELLS[i] for i in range(N * N) if mask >> i & 1]
    room |= mask
    for M in MATS:
        img = [(M[0][0] * r + M[0][1] * c, M[1][0] * r + M[1][1] * c) for r, c in cells]
        r0 = min(r for r, _ in img); c0 = min(c for _, c in img)
        r1 = max(r for r, _ in img); c1 = max(c for _, c in img)
        for tr in range(-r0, N - r1):
            for tc in range(-c0, N - c1):
                if all(room >> ((r + tr) * N + c + tc) & 1 for r, c in img):
                    return True
    return False


def forward(sym):
    """Layered forward DFA, exact for the rules in force.

    State after k cells: the open regions (those touching the reading
    frontier) as bitmasks -- whole shapes for K2, frontier cells only for K1
    -- plus the pairs of open regions that a cut edge forbids from merging.
    Returns trans: per layer, an int32 array [state, letter] -> next state id (-1 none).
    """
    low = lambda m: (m & -m).bit_length()
    cur = {enc((), ()): 0}
    trans = []
    for k, (r, c) in enumerate(CELLS):
        bit = 1 << k
        front = 0
        for j in range(c + 1, N):
            if r > 0: front |= 1 << ((r - 1) * N + j)
        for j in range(c + 1):
            front |= 1 << (r * N + j)
        last = k == N * N - 1
        unread = ((1 << (N * N)) - 1) & ~((1 << (k + 1)) - 1)
        nxt = {}
        tr = np.full((len(cur), 4), -1, dtype=np.int32)
        for key, sid in cur.items():
            regions, forbid = dec(key)
            ub = 1 << (k - N) if r > 0 else 0
            lb = 1 << (k - 1) if c > 0 else 0
            up = next((i for i, m in enumerate(regions) if m & ub), None) if ub else None
            left = next((i for i, m in enumerate(regions) if m & lb), None) if lb else None
            for u in ((0, 1) if r > 0 else (0,)):
                for l in ((0, 1) if c > 0 else (0,)):
                    R = list(regions); F = set(forbid)
                    if u and l:
                        if up != left:
                            R[up] |= R[left]; R[left] = 0
                            F2, bad = set(), False
                            for x, y in F:
                                x = up if x == left else x
                                y = up if y == left else y
                                if x == y:
                                    bad = True; break   # a cut edge inside one region
                                F2.add((min(x, y), max(x, y)))
                            if bad:
                                continue
                            F = F2
                        R[up] |= bit; me = up
                    elif u:
                        if up == left: continue
                        R[up] |= bit; me = up
                    elif l:
                        if up == left: continue
                        R[left] |= bit; me = left
                    else:   # a new region; legal even when up and left share one
                        R.append(bit); me = len(R) - 1
                    for nb, b_ in ((up, u), (left, l)):
                        if nb is not None and not b_ and nb != me:
                            F.add((min(nb, me), max(nb, me)))
                    keep, dead = [], False
                    # a region can still absorb unread cells AND any other open
                    # region (they may merge later through unread cells)
                    opens = 0
                    for m in R:
                        if m & front:
                            opens |= m
                    for i, m in enumerate(R):
                        if not m:
                            continue
                        if not last and m & front:
                            if sym and not can_become_symmetric(m, unread | opens):
                                dead = True; break
                            keep.append(i)
                        elif sym and not sym_ok(m):
                            dead = True; break
                    if dead:
                        continue
                    keep.sort(key=lambda i: low(R[i]))
                    idx = {i: j for j, i in enumerate(keep)}
                    regions2 = tuple(R[i] if sym else R[i] & front for i in keep)
                    forbid2 = tuple(sorted((idx[x], idx[y]) for x, y in F if x in idx and y in idx))
                    ns = enc(regions2, forbid2)
                    t = nxt.get(ns)
                    if t is None:
                        t = nxt[ns] = len(nxt)
                    tr[sid, 2 * u + l] = t
        trans.append(tr)
        cur = nxt
        print(f'    layer {k+1:>2}: {len(nxt):,} forward states', flush=True)
    trans.append(np.full((len(cur), 4), -1, dtype=np.int32))   # final layer: all accepting
    return trans


def minimise(trans):
    """Backward minimisation of a layered DFA. Returns per-layer widths and word count."""
    cls = np.zeros(len(trans[-1]), dtype=np.int64)   # all final states accept: one class
    count = np.ones(1, dtype=np.int64)
    widths = [1]
    for L in range(len(trans) - 2, -1, -1):
        T = trans[L]
        sig = np.where(T >= 0, cls[np.maximum(T, 0)], -1)    # class of each target, -1 none/dead
        live = (sig >= 0).any(axis=1)
        uniq, inv = np.unique(sig[live], axis=0, return_inverse=True)
        inv = inv.ravel()
        new = np.full(len(T), -1, dtype=np.int64)
        new[live] = inv
        cnt = np.where(uniq >= 0, count[np.maximum(uniq, 0)], 0).sum(axis=1)
        cls, count = new, cnt
        widths.append(len(uniq))
    widths.reverse()
    return widths, int(count[0]) if len(count) else 0


def words(trans):
    """All accepted words (live paths only)."""
    live = [np.ones(len(trans[-1]), dtype=bool)]
    for L in range(len(trans) - 2, -1, -1):
        T = trans[L]
        live.append(((T >= 0) & live[-1][np.maximum(T, 0)]).any(axis=1))
    live.reverse()
    out, w = [], []
    def go(L, sid):
        if L == len(trans) - 1:
            out.append(tuple(w)); return
        for a in range(4):
            t = int(trans[L][sid, a])
            if t >= 0 and live[L + 1][t]:
                w.append(a); go(L + 1, t); w.pop()
    go(0, 0)
    return out


def word_to_labels(w):
    lab = [[None] * N for _ in range(N)]
    parent = {}
    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for (r, c), a in zip(CELLS, w):
        parent[(r, c)] = (r, c)
        if a >> 1: parent[f((r, c))] = f((r - 1, c))
        if a & 1: parent[f((r, c))] = f((r, c - 1))
    return [[f((r, c)) for c in range(N)] for r in range(N)]


def widths_of(wordset):
    """Exact minimal-DFA widths of a finite fixed-length language given as a set of words."""
    out = []
    for k in range(N * N + 1):
        res = defaultdict(set)
        for w in wordset:
            res[w[:k]].add(w[k:])
        out.append(len({frozenset(v) for v in res.values()}))
    return out


def fmt(ws):
    return ' '.join(str(x) for x in ws)


def brute(sym):
    """Every word, judged directly: decode it, require that each bit tells the
    truth about 'same region', and (for K2) that every region is symmetric."""
    from itertools import product
    choices = [[(u, l) for u in ((0, 1) if r else (0,)) for l in ((0, 1) if c else (0,))] for r, c in CELLS]
    good = []
    for combo in product(*choices):
        w = tuple(2 * u + l for u, l in combo)
        lab = word_to_labels(w)
        if any(((lab[r][c] == lab[r - 1][c]) != bool(a >> 1)) if r else False for (r, c), a in zip(CELLS, w)):
            continue
        if any(((lab[r][c] == lab[r][c - 1]) != bool(a & 1)) if c else False for (r, c), a in zip(CELLS, w)):
            continue
        if sym:
            regs = defaultdict(set)
            for r in range(N):
                for c in range(N):
                    regs[lab[r][c]].add((r, c))
            if not all(symmetries(S) for S in regs.values()):
                continue
        good.append(w)
    return good


if __name__ == '__main__' and sys.argv[1:] == ['selftest']:
    for sym in (False, True):
        tr = forward(sym)
        w, n = minimise(tr)
        B = brute(sym)
        assert n == len(B) and widths_of(B) == w and set(words(tr)) == set(B), (sym, n, len(B))
        print(f'N={N} sym={sym}: {n:,} words; automaton, minimiser and brute force agree; widths {fmt(w)}')
    sys.exit()

if __name__ == '__main__':
    t0 = time.time()
    clues = parse(EXAMPLE)
    for name, sym in (('K2 + symmetric', True), ('K1 partition', False)):
        layers = forward(sym)
        w, n = minimise(layers)
        print(f'{name}: words {n:,}; forward-DFA states peak {max(map(len, layers)):,}; '
              f'minimal width peak {max(w):,}  ({time.time()-t0:.0f}s)')
        print('  width per layer:', fmt(w))
        if sym:
            K2layers, K2w, K2n = layers, w, n
    layers, w, n = K2layers, K2w, K2n
    if n > 3_000_000:
        print(f'K2 has {n:,} words: too many to enumerate for the clue stage here.')
        sys.exit()
    # sanity: forward DFA words are exactly the right words, on K2
    W = words(layers)
    assert len(W) == n
    assert widths_of(W) == w, 'minimiser disagrees with brute-force Nerode count'
    print(f'K2 check: {len(W):,} words enumerated; brute-force Nerode widths match the minimiser')
    # K3: add capitol + distance rules, then clues one at a time in reading order
    grids = {w: word_to_labels(w) for w in W}
    cluelist = [(r, c, v) for r in range(N) for c in range(N) if (v := clues[r][c]) is not None]
    print('\nK3: K2 + capitols/distances, clues added in reading order')
    print(f"{'clues':>6} {'words':>9} {'peak width':>11}   width per layer")
    for j in range(len(cluelist) + 1):
        partial = [[None] * N for _ in range(N)]
        for r, c, v in cluelist[:j]:
            partial[r][c] = v
        keep = {w for w, lab in grids.items() if not check(lab, partial)}
        ws = widths_of(keep) if keep else [0]
        print(f'{j:>6} {len(keep):>9,} {max(ws):>11,}   {fmt(ws)}')
        if j == len(cluelist):
            (sol,) = keep
            print('final word -> answer', answer(grids[sol]))
    print(f'total {time.time()-t0:.0f}s')
