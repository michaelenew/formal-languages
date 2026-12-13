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

N = 5
CELLS = [(r, c) for r in range(N) for c in range(N)]


def forward(sym):
    """Layered forward DFA. Returns layers: list of dict state -> {letter: next_state}."""
    start = ((), frozenset())
    layers = [{start: {}}]
    for k, (r, c) in enumerate(CELLS):
        nxt = {}
        for st in layers[-1]:
            regions, forbid = st
            regs = [set(R) for R in regions]

            def find(cell):
                for i, R in enumerate(regs):
                    if cell in R:
                        return i
                return None
            up = find((r - 1, c)) if r > 0 else None
            left = find((r, c - 1)) if c > 0 else None
            for u in ((0, 1) if r > 0 else (0,)):
                for l in ((0, 1) if c > 0 else (0,)):
                    R = [set(x) for x in regs]
                    F = set(forbid)
                    ok = True
                    if u and l:
                        if up != left:
                            if frozenset((up, left)) in F:
                                ok = False
                            else:   # merge left into up; reindex forbid pairs
                                R[up] |= R[left]
                                F = {frozenset(up if i == left else i for i in p) for p in F}
                                if any(len(p) == 1 for p in F):
                                    ok = False
                                R[left] = set()
                        R[up].add((r, c)); me = up
                    elif u:
                        if up == left: ok = False
                        R[up].add((r, c)); me = up
                    elif l:
                        if up == left: ok = False
                        R[left].add((r, c)); me = left
                    else:
                        if up is not None and up == left: ok = False
                        R.append({(r, c)}); me = len(R) - 1
                    if not ok:
                        continue
                    for nb, bit in ((up, u), (left, l)):
                        if nb is not None and not bit and nb != me:
                            F.add(frozenset((nb, me)))
                    # frontier after this cell: (r-1, c+1..N-1) and (r, 0..c)
                    front = {(r - 1, j) for j in range(c + 1, N)} | {(r, j) for j in range(c + 1)}
                    last = k == len(CELLS) - 1
                    keep, dead = [], False
                    for i, S in enumerate(R):
                        if not S:
                            continue
                        if not last and S & front:
                            keep.append(i)
                        elif sym and not symmetries(S):
                            dead = True; break
                    if dead:
                        continue
                    idx = {i: j for j, i in enumerate(sorted(keep, key=lambda i: min(R[i])))}
                    # K1 needs only the frontier cells of each region; K2 needs the whole shape
                    shape = (lambda S: S) if sym else (lambda S: S & front)
                    regions2 = tuple(tuple(sorted(shape(R[i]))) for i in sorted(keep, key=lambda i: min(R[i])))
                    forbid2 = frozenset(frozenset(idx[i] for i in p) for p in F if all(i in idx for i in p))
                    ns = (regions2, forbid2)
                    layers[-1][st][2 * u + l] = ns
                    nxt.setdefault(ns, {})
        layers.append(nxt)
        print(f'    layer {k+1:>2}: {len(nxt):,} forward states', flush=True)
    return layers


def minimise(layers):
    """Backward minimisation of a layered DFA. Returns per-layer widths and word count."""
    cls = {st: 0 for st in layers[-1]}          # all final states accept
    count = {0: 1}
    widths = [len(set(cls.values()))]
    for L in range(len(layers) - 2, -1, -1):
        sig_of, new, cnt = {}, {}, {}
        for st, tr in layers[L].items():
            sig = tuple(sorted((a, cls[t]) for a, t in tr.items() if t in cls))
            if not sig:
                continue                         # dead state: no completion
            if sig not in sig_of:
                sig_of[sig] = len(sig_of)
                cnt[sig_of[sig]] = sum(count[t] for _, t in sig)
            new[st] = sig_of[sig]
        cls, count = new, cnt
        widths.append(len(sig_of))
    widths.reverse()
    return widths, count.get(0, 0)


def words(layers):
    """All accepted words of a layered forward DFA (live paths only)."""
    live = [set(layers[-1])]
    for L in range(len(layers) - 2, -1, -1):
        live.append({s for s, tr in layers[L].items() if any(t in live[-1] for t in tr.values())})
    live.reverse()
    out = []
    def go(L, st, w):
        if L == len(layers) - 1:
            out.append(tuple(w)); return
        for a, t in layers[L][st].items():
            if t in live[L + 1]:
                w.append(a); go(L + 1, t, w); w.pop()
    go(0, next(iter(layers[0])), [])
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
