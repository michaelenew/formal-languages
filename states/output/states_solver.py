"""Solver for the 'states' puzzle (Jane Street, Nov 2026), as a CP-SAT model.

Every rule of the puzzle is one family of constraints:

  partition    each cell carries the index of its region's root (the
               region's smallest cell index); a non-root cell has a
               same-region neighbour of smaller depth -> regions connected.
  symmetric    each region names one witness symmetry g (7 nontrivial
               elements of D4) and a centre (A, B) in doubled coordinates;
               every cell's image under g is in the same region.  Any
               symmetry of a finite shape fixes its centroid, so (A, B) is
               *the* centre, shared by every symmetry the region has.
  capitol      region has one iff some cell p of the region is a centre of a
               symmetry and no reflection about p that preserves the region
               has a second region cell on its mirror line (0002 section 5).
               A single-mirror witness only pins the centre across the line,
               so the centre is forced onto the line's region cell when the
               line meets the region.
               "Some cell has property P" is a region-wide existential;
               it is encoded by a descent gadget (see `exists_in_region`).
  distances    Bellman equations: d = 0 on capitols, otherwise
               d(c) = min over neighbours n of d(n) + min(size c, size n).
               With positive weights this has exactly one solution, the
               true shortest-path distance.

Run directly: solves the 5x5 example (expect 8045), then the 11x11 grid,
then re-solves with the found answer forbidden to test uniqueness.
"""
import sys
from ortools.sat.python import cp_model

EXAMPLE = """\
12 . . . 17
8 . 6 3 .
. . . . .
. 7 6 . 10
25 . . . 0"""

PUZZLE = """\
. 8 4 . . 11 . . . 5 .
. . . . . . . 11 . . .
. . 7 . . 1 . . . . 14
28 . . 51 . . 1 . 6 . .
. 22 . . . . . . 4 . 1
. . . 15 . 10 . 0 . . .
11 . 11 . . . . . . 9 .
. . 17 . 14 . . 10 . . 13
30 . . . . 6 . . 45 . .
. . . 10 . . . . . . .
. 26 . . . 0 . . 77 61 ."""

# D4 acting on doubled offsets (u, v) = (2r - A, 2c - B).
G = {
    'flip_rows': lambda u, v: (-u, v),
    'flip_cols': lambda u, v: (u, -v),
    'diag':      lambda u, v: (v, u),
    'anti':      lambda u, v: (-v, -u),
    'rot180':    lambda u, v: (-u, -v),
    'rot90':     lambda u, v: (v, -u),
    'rot270':    lambda u, v: (-v, u),
}
REFLECTIONS = ['flip_rows', 'flip_cols', 'diag', 'anti']
GNAMES = list(G)


def parse(text):
    return [[None if t == '.' else int(t) for t in line.split()] for line in text.splitlines()]


def build(clues, forbid_answers=()):
    n = len(clues)
    N = n * n
    m = cp_model.CpModel()
    cells = [(r, c) for r in range(n) for c in range(n)]
    idx = lambda r, c: r * n + c
    nbrs = {i: [idx(r + dr, c + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= r + dr < n and 0 <= c + dc < n] for i, (r, c) in enumerate(cells)}
    edges = [(i, j) for i in range(N) for j in nbrs[i] if i < j]

    # ---- partition ------------------------------------------------------
    x = {(d, L): m.NewBoolVar(f'x{d}_{L}') for d in range(N) for L in range(d + 1)}
    for d in range(N):
        m.AddExactlyOne(x[d, L] for L in range(d + 1))
    lab = [m.NewIntVar(0, d, f'lab{d}') for d in range(N)]
    for d in range(N):
        m.Add(lab[d] == sum(L * x[d, L] for L in range(d + 1)))
    root = [x[d, d] for d in range(N)]
    s = {}
    for i, j in edges:
        b = m.NewBoolVar(f's{i}_{j}')
        m.Add(lab[i] == lab[j]).OnlyEnforceIf(b)
        m.Add(lab[i] != lab[j]).OnlyEnforceIf(b.Not())
        s[i, j] = s[j, i] = b
    depth = [m.NewIntVar(0, N, f'dep{d}') for d in range(N)]

    def descent(flag, target, pd):
        """flag & not target(c) -> a same-region neighbour with smaller pd."""
        for c in range(N):
            opts = []
            for nb in nbrs[c]:
                o = m.NewBoolVar('')
                m.AddImplication(o, s[c, nb])
                m.Add(pd[nb] < pd[c]).OnlyEnforceIf(o)
                opts.append(o)
            lits = [o for o in opts]
            m.AddBoolOr(lits + [flag[c].Not(), target[c]])

    m.Add(depth[0] == 0)
    for d in range(N):
        m.Add(depth[d] == 0).OnlyEnforceIf(root[d])
    one = [m.NewConstant(1) for _ in range(N)]
    descent(one, root, depth)

    def region_const(v):
        for i, j in edges:
            m.Add(v[i] == v[j]).OnlyEnforceIf(s[i, j])

    # ---- sizes ----------------------------------------------------------
    size = [m.NewIntVar(0, N, f'size{L}') for L in range(N)]
    for L in range(N):
        m.Add(size[L] == sum(x[d, L] for d in range(L, N)))
    sz = [m.NewIntVar(1, N, f'sz{d}') for d in range(N)]
    for (d, L), b in x.items():
        m.Add(sz[d] == size[L]).OnlyEnforceIf(b)

    # ---- symmetry witness ----------------------------------------------
    A = [m.NewIntVar(0, 2 * (n - 1), f'A{d}') for d in range(N)]
    B = [m.NewIntVar(0, 2 * (n - 1), f'B{d}') for d in range(N)]
    gsel = [m.NewIntVar(0, len(GNAMES) - 1, f'g{d}') for d in range(N)]
    region_const(A); region_const(B); region_const(gsel)
    # halves: A = 2*ha + pa etc., and (A-B), (A+B) halves for diagonal maps
    ha, pa, hb, pb, hd, pd_, hs, ps = ([], [], [], [], [], [], [], [])
    for d in range(N):
        for (h, p, expr) in ((ha, pa, A[d]), (hb, pb, B[d]), (hd, pd_, A[d] - B[d]), (hs, ps, A[d] + B[d])):
            hv = m.NewIntVar(-2 * n, 2 * n, ''); pv = m.NewBoolVar('')
            m.Add(expr == 2 * hv + pv); h.append(hv); p.append(pv)

    def image(d, g):
        """(r', c') of cell d under g about the region centre, plus 'cells map to cells'."""
        r, c = cells[d]
        if g == 'flip_rows': return A[d] - r, c, []
        if g == 'flip_cols': return r, B[d] - c, []
        if g == 'rot180':    return A[d] - r, B[d] - c, []
        if g == 'diag':      return hd[d] + c, -hd[d] + r, [pd_[d].Not()]
        if g == 'anti':      return hs[d] - c, hs[d] - r, [ps[d].Not()]
        if g == 'rot90':     return hd[d] + c, hs[d] - r, [pd_[d].Not()]
        if g == 'rot270':    return hs[d] - c, -hd[d] + r, [pd_[d].Not()]

    def maps_into_region(d, g):
        """Bool m <-> image of d under g is a cell, on the grid, in d's region."""
        rr, cc, par = image(d, g)
        ok = [m.NewBoolVar('') for _ in range(4)]
        for b, (e, lo) in zip(ok, ((rr, True), (rr, False), (cc, True), (cc, False))):
            if lo:
                m.Add(e >= 0).OnlyEnforceIf(b); m.Add(e < 0).OnlyEnforceIf(b.Not())
            else:
                m.Add(e <= n - 1).OnlyEnforceIf(b); m.Add(e > n - 1).OnlyEnforceIf(b.Not())
        valid = m.NewBoolVar('')
        m.AddBoolAnd(ok + par).OnlyEnforceIf(valid)
        m.AddBoolOr([b.Not() for b in ok + par]).OnlyEnforceIf(valid.Not())
        ix = m.NewIntVar(0, N - 1, '')
        m.Add(ix == n * rr + cc).OnlyEnforceIf(valid)
        li = m.NewIntVar(0, N - 1, '')
        m.AddElement(ix, lab, li)
        eq = m.NewBoolVar('')
        m.Add(li == lab[d]).OnlyEnforceIf(eq); m.Add(li != lab[d]).OnlyEnforceIf(eq.Not())
        mm = m.NewBoolVar('')
        m.AddBoolAnd([valid, eq]).OnlyEnforceIf(mm)
        m.AddBoolOr([valid.Not(), eq.Not()]).OnlyEnforceIf(mm.Not())
        return mm

    for d in range(N):
        for gi, g in enumerate(GNAMES):
            sel = m.NewBoolVar('')
            m.Add(gsel[d] == gi).OnlyEnforceIf(sel); m.Add(gsel[d] != gi).OnlyEnforceIf(sel.Not())
            m.AddImplication(sel, maps_into_region(d, g))

    # ---- capitol --------------------------------------------------------
    def exists_in_region(P):
        """E (region-constant) <-> some cell of the region satisfies P."""
        E = [m.NewBoolVar('') for _ in range(N)]
        region_const(E)
        for d in range(N):
            m.AddImplication(P[d], E[d])
        pd = [m.NewIntVar(0, N, '') for _ in range(N)]
        descent(E, P, pd)
        return E

    at_centre = []
    for d in range(N):
        r, c = cells[d]
        b = m.NewBoolVar('')
        m.Add(A[d] == 2 * r).OnlyEnforceIf(b)  # via two reified eqs
        b1 = m.NewBoolVar(''); b2 = m.NewBoolVar('')
        m.Add(A[d] == 2 * r).OnlyEnforceIf(b1); m.Add(A[d] != 2 * r).OnlyEnforceIf(b1.Not())
        m.Add(B[d] == 2 * c).OnlyEnforceIf(b2); m.Add(B[d] != 2 * c).OnlyEnforceIf(b2.Not())
        m.AddBoolAnd([b1, b2]).OnlyEnforceIf(b); m.AddBoolOr([b1.Not(), b2.Not()]).OnlyEnforceIf(b.Not())
        at_centre.append(b)
    has_centre_cell = exists_in_region(at_centre)  # centre is a cell of the region

    # A single-mirror witness pins the centre only across the mirror line; it
    # can slide along it.  The capitol of such a shape is the one region cell
    # on the line, so: if the line meets the region, the centre must sit on
    # a region cell.  (Without this the model could miss a true capitol.)
    for gi, g in enumerate(GNAMES):
        if g not in REFLECTIONS:
            continue
        online = []
        for d in range(N):
            r, c = cells[d]
            u = 2 * r - A[d]; v = 2 * c - B[d]
            expr = {'flip_rows': u, 'flip_cols': v, 'diag': u - v, 'anti': u + v}[g]
            e = m.NewBoolVar('')
            m.Add(expr == 0).OnlyEnforceIf(e); m.Add(expr != 0).OnlyEnforceIf(e.Not())
            online.append(e)
        meets = exists_in_region(online)
        for d in range(N):
            sel = m.NewBoolVar('')
            m.Add(gsel[d] == gi).OnlyEnforceIf(sel); m.Add(gsel[d] != gi).OnlyEnforceIf(sel.Not())
            m.AddBoolOr([sel.Not(), meets[d].Not(), has_centre_cell[d]])

    bad = []  # per reflection: region invariant under it AND a 2nd region cell on its axis
    for g in REFLECTIONS:
        notmap = [maps_into_region(d, g).Not() for d in range(N)]
        broken = exists_in_region(notmap)          # some cell maps outside -> not invariant
        onaxis = []
        for d in range(N):
            r, c = cells[d]
            u = 2 * r - A[d]; v = 2 * c - B[d]
            expr = {'flip_rows': u, 'flip_cols': v, 'diag': u - v, 'anti': u + v}[g]
            b = m.NewBoolVar(''); e = m.NewBoolVar('')
            m.Add(expr == 0).OnlyEnforceIf(e); m.Add(expr != 0).OnlyEnforceIf(e.Not())
            m.AddBoolAnd([e, at_centre[d].Not()]).OnlyEnforceIf(b)
            m.AddBoolOr([e.Not(), at_centre[d]]).OnlyEnforceIf(b.Not())
            onaxis.append(b)
        second = exists_in_region(onaxis)
        bg = [m.NewBoolVar('') for _ in range(N)]
        for d in range(N):
            m.AddBoolAnd([broken[d].Not(), second[d]]).OnlyEnforceIf(bg[d])
            m.AddBoolOr([broken[d], second[d].Not()]).OnlyEnforceIf(bg[d].Not())
        bad.append(bg)

    cap = []
    for d in range(N):
        b = m.NewBoolVar('')
        conds = [pa[d].Not(), pb[d].Not(), has_centre_cell[d]] + [bg[d].Not() for bg in bad]
        m.AddBoolAnd(conds).OnlyEnforceIf(b)
        m.AddBoolOr([l.Not() for l in conds]).OnlyEnforceIf(b.Not())
        cc = m.NewBoolVar('')  # this cell is its region's capitol
        m.AddBoolAnd([b, at_centre[d]]).OnlyEnforceIf(cc)
        m.AddBoolOr([b.Not(), at_centre[d].Not()]).OnlyEnforceIf(cc.Not())
        cap.append(cc)

    # ---- distances (Bellman) -------------------------------------------
    DMAX = 20 * N
    dist = [m.NewIntVar(0, DMAX, f'dist{d}') for d in range(N)]
    w = {}
    for i, j in edges:
        wv = m.NewIntVar(1, N, '')
        m.AddMinEquality(wv, [sz[i], sz[j]])
        w[i, j] = w[j, i] = wv
    for d in range(N):
        m.Add(dist[d] == 0).OnlyEnforceIf(cap[d])
        m.Add(dist[d] >= 1).OnlyEnforceIf(cap[d].Not())
        tight = []
        for nb in nbrs[d]:
            m.Add(dist[d] <= dist[nb] + w[d, nb])
            t = m.NewBoolVar('')
            m.Add(dist[d] == dist[nb] + w[d, nb]).OnlyEnforceIf(t)
            tight.append(t)
        m.AddBoolOr(tight + [cap[d]])
        r, c = cells[d]
        if clues[r][c] is not None:
            m.Add(dist[d] == clues[r][c])

    # ---- answer ---------------------------------------------------------
    rowsum = [m.NewIntVar(0, N * n, '') for _ in range(n)]
    for r in range(n):
        m.Add(rowsum[r] == sum(sz[idx(r, c)] for c in range(n)))
    sq = [m.NewIntVar(0, (N * n) ** 2, '') for _ in range(n)]
    for r in range(n):
        m.AddMultiplicationEquality(sq[r], [rowsum[r], rowsum[r]])
    ans = m.NewIntVar(0, n * (N * n) ** 2, 'ans')
    m.Add(ans == sum(sq))
    for a in forbid_answers:
        m.Add(ans != a)
    return m, dict(lab=lab, sz=sz, cap=cap, dist=dist, ans=ans, n=n, same=s, edges=edges)


def solve(clues, forbid=(), seconds=3600):
    m, v = build(clues, forbid)
    sol = cp_model.CpSolver()
    sol.parameters.max_time_in_seconds = seconds
    sol.parameters.num_workers = 8
    sol.parameters.log_search_progress = bool(int(__import__("os").environ.get("CPLOG", "0")))
    st = sol.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return sol.StatusName(st), None
    n = v['n']
    out = dict(
        lab=[[sol.Value(v['lab'][r * n + c]) for c in range(n)] for r in range(n)],
        sz=[[sol.Value(v['sz'][r * n + c]) for c in range(n)] for r in range(n)],
        cap=[[sol.Value(v['cap'][r * n + c]) for c in range(n)] for r in range(n)],
        dist=[[sol.Value(v['dist'][r * n + c]) for c in range(n)] for r in range(n)],
        ans=sol.Value(v['ans']))
    return sol.StatusName(st), out


def show(out):
    n = len(out['sz'])
    for r in range(n):
        print('  ' + ' '.join(f"{out['sz'][r][c]:>3}{'*' if out['cap'][r][c] else ' '}" for c in range(n)))
    print('  answer =', out['ans'])


if __name__ == '__main__':
    which = sys.argv[1:] or ['example', 'puzzle']
    for name in which:
        clues = parse(EXAMPLE if name == 'example' else PUZZLE)
        st, out = solve(clues)
        print(name, st)
        if out is None:
            print(name, 'no solution found within the time limit')
            continue
        show(out)
        from states_rules import check
        print(name, 'independent rule check, violations:', check(out['lab'], clues))
        st2, out2 = solve(clues, forbid=[out['ans']])
        print(name, 'with that answer forbidden:', st2, '' if out2 is None else out2['ans'])
