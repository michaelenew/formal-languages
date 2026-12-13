"""The puzzle's rules, written straight from their definitions -- no solver.

Given a partition of the grid into regions, decide:
  - is each region symmetric?  (some non-identity element of D4 maps it to itself)
  - which regions have a capitol, and where?
  - the cheapest travel cost from every cell to a capitol (Dijkstra)
and check them against the clues.  This is the reference the CP-SAT model
is tested against, and the worked form of exploration/0002.

Key device: an isometry of the grid is x -> M x + t, with M one of the 8
matrices of D4 and t a translation.  A shape S is symmetric under M iff
M(S) is a translate of S; the translation t is then forced, and the cells
the symmetry fixes are the solutions of M x + t = x.
"""
import heapq

# The 8 elements of D4 as integer matrices acting on (row, col).
D4 = {
    'identity':  ((1, 0), (0, 1)),
    'rot90':     ((0, 1), (-1, 0)),
    'rot180':    ((-1, 0), (0, -1)),
    'rot270':    ((0, -1), (1, 0)),
    'flip_rows': ((-1, 0), (0, 1)),   # mirror line horizontal
    'flip_cols': ((1, 0), (0, -1)),   # mirror line vertical
    'diag':      ((0, 1), (1, 0)),    # mirror line r = c
    'anti':      ((0, -1), (-1, 0)),  # mirror line r = -c
}


def apply(M, x):
    return (M[0][0] * x[0] + M[0][1] * x[1], M[1][0] * x[0] + M[1][1] * x[1])


def matmul(M, N):
    return tuple(tuple(sum(M[i][k] * N[k][j] for k in range(2)) for j in range(2)) for i in range(2))


def symmetries(S):
    """Stabiliser of S: list of (name, M, t) with M(S) + t == S, M != identity."""
    S = set(S)
    out = []
    for name, M in D4.items():
        if name == 'identity':
            continue
        MS = [apply(M, x) for x in S]
        # the only candidate t sends min(MS) to min(S) (lexicographic min is translation-equivariant)
        a, b = min(MS), min(S)
        t = (b[0] - a[0], b[1] - a[1])
        if {(y[0] + t[0], y[1] + t[1]) for y in MS} == S:
            out.append((name, M, t))
    return out


def fixed_cells(S, M, t):
    return {x for x in S if (lambda y: (y[0] + t[0], y[1] + t[1]))(apply(M, x)) == x}


def capitol(S):
    """The capitol cell of S, or None.  Rule: every nontrivial symmetry fixes exactly one cell."""
    syms = symmetries(S)
    if not syms:
        return None
    fixed = [fixed_cells(S, M, t) for _, M, t in syms]
    if all(len(f) == 1 for f in fixed):
        (p,) = set.union(*fixed)      # all symmetries share one fixed cell (see 0002 section 5)
        return p
    return None


def regions_of(labels):
    n = len(labels)
    regs = {}
    for r in range(n):
        for c in range(n):
            regs.setdefault(labels[r][c], set()).add((r, c))
    return regs


def connected(S):
    S = set(S); start = next(iter(S)); seen = {start}; stack = [start]
    while stack:
        r, c = stack.pop()
        for y in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if y in S and y not in seen:
                seen.add(y); stack.append(y)
    return seen == S


def distances(labels):
    n = len(labels)
    regs = regions_of(labels)
    size = {k: len(v) for k, v in regs.items()}
    caps = [p for S in regs.values() if (p := capitol(S)) is not None]
    INF = float('inf')
    d = {(r, c): INF for r in range(n) for c in range(n)}
    heap = [(0, p) for p in caps]
    for p in caps:
        d[p] = 0
    while heap:
        du, (r, c) = heapq.heappop(heap)
        if du > d[(r, c)]:
            continue
        for y in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if y in d:
                w = min(size[labels[r][c]], size[labels[y[0]][y[1]]])
                if du + w < d[y]:
                    d[y] = du + w; heapq.heappush(heap, (du + w, y))
    return d, caps


def check(labels, clues):
    """Return a list of rule violations (empty list = valid solution)."""
    bad = []
    for k, S in regions_of(labels).items():
        if not connected(S):
            bad.append(f'region {k} not connected')
        if not symmetries(S):
            bad.append(f'region {k} not symmetric')
    d, _ = distances(labels)
    for r, row in enumerate(clues):
        for c, v in enumerate(row):
            if v is not None and d[(r, c)] != v:
                bad.append(f'clue at {(r, c)}: wants {v}, distance is {d[(r, c)]}')
    return bad


def answer(labels):
    regs = regions_of(labels)
    return sum(sum(len(regs[k]) for k in row) ** 2 for row in labels)


if __name__ == '__main__':
    # Group facts used in 0002, checked.
    names = list(D4)
    for a in names:
        for b in names:
            assert matmul(D4[a], D4[b]) in D4.values()          # closed under composition
    for a in names:
        assert any(matmul(D4[a], D4[b]) == D4['identity'] for b in names)  # inverses
    print('D4: 8 matrices, closed under composition, every element invertible: OK')
    assert matmul(D4['rot90'], D4['flip_rows']) != matmul(D4['flip_rows'], D4['rot90'])
    print('order matters: rot90 after flip_rows != flip_rows after rot90: OK')
    from itertools import combinations
    els = [D4[k] for k in names]
    subgroups = set()
    for k in range(1, 9):
        for sub in combinations(els, k):
            if D4['identity'] in sub and all(matmul(a, b) in sub for a in sub for b in sub):
                subgroups.add(frozenset(sub))
    inv = {v: k for k, v in D4.items()}
    by_size = {}
    for sub in subgroups:
        by_size.setdefault(len(sub), []).append(sorted(inv[m] for m in sub if m != D4['identity']))
    print(f'D4 has {len(subgroups)} subgroups:')
    for k in sorted(by_size):
        print(f'  size {k}: {sorted(by_size[k])}')

    # Example shapes from the puzzle statement.
    bar = {(0, 0), (0, 1), (0, 2)}
    X = {(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)}
    L = {(1, 3), (2, 2), (2, 3)}
    sq = {(0, 1), (0, 2), (1, 1), (1, 2)}
    for nm, S in (('1x3 bar', bar), ('X pentomino', X), ('L tromino', L), ('2x2 square', sq)):
        print(f'{nm:12} symmetries {[s[0] for s in symmetries(S)]}  capitol {capitol(S)}')

    # Orbit counting: if S has a capitol, S minus the capitol splits into
    # orbits of size |H|, so |S| = 1 (mod |H|).  Checked on every polyomino
    # up to size 9 that has a capitol.
    def polys(k):
        cur = {frozenset({(0, 0)})}
        for _ in range(k - 1):
            nxt = set()
            for P in cur:
                for (r, c) in P:
                    for y in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                        if y not in P:
                            Q = P | {y}
                            mr = min(a for a, _ in Q); mc = min(b for _, b in Q)
                            nxt.add(frozenset((a - mr, b - mc) for a, b in Q))
            cur = nxt
        return cur
    tally = {}
    for k in range(1, 10):
        for P in polys(k):
            p = capitol(P)
            if p is not None:
                h = len(symmetries(P)) + 1
                assert (k - 1) % h == 0
                tally[h] = tally.get(h, 0) + 1
    print('|S| = 1 mod |H| for every capitol polyomino up to size 9; count by |H|:', tally)

    # The 5x5 example, partition read off the statement's coloured picture.
    from states_solver import parse, EXAMPLE
    ex = ["PBBRR",
          "PBBGR",
          "PPGGR",
          "RPPPR",
          "RRRRR"]
    lab = [list(row) for row in ex]
    print('example violations:', check(lab, parse(EXAMPLE)), ' answer:', answer(lab))
