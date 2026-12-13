"""The clue end of the 5x5 canonical-DFA curve.

K2 (every region symmetric) has 2.6 billion words: too many to filter one by
one.  So the curve is traced from the other end: with the first j clues (in
reading order) kept and the rest erased, list every valid grid with CP-SAT,
check each one against the plain rules (states_rules.check), convert each
to its word, and measure the exact minimal-DFA width of that word set.
j counts down from all clues until the list passes a cap.
"""
import sys, time
sys.path.insert(0, __import__('os').path.dirname(__file__))
from ortools.sat.python import cp_model
from states_solver import build, parse, EXAMPLE
from states_rules import check
import canonical_dfa_5x5 as D

CAP = 20000


def all_grids(clues):
    m, v = build(clues)
    n = v['n']
    words, grids = set(), {}

    class CB(cp_model.CpSolverSolutionCallback):
        def __init__(self):
            super().__init__()
            self.over = False

        def on_solution_callback(self):
            lab = [[self.Value(v['lab'][r * n + c]) for c in range(n)] for r in range(n)]
            w = tuple(2 * (r > 0 and lab[r][c] == lab[r - 1][c]) + (c > 0 and lab[r][c] == lab[r][c - 1])
                      for r in range(n) for c in range(n))
            if w not in words:
                words.add(w); grids[w] = lab
                if len(words) > CAP:
                    self.over = True; self.StopSearch()

    # the model has auxiliary choices (which symmetry witnesses a region,
    # tightness flags...), so one grid can recur; dedupe by word.  Fix the
    # auxiliary freedom only by enumerating over the visible variables.
    s = cp_model.CpSolver()
    s.parameters.enumerate_all_solutions = True
    s.parameters.num_workers = 1
    cb = CB()
    m.ClearHints()
    s.Solve(m, cb)
    return words, grids, cb.over


if __name__ == '__main__':
    clues = parse(EXAMPLE)
    N = len(clues)
    cl = [(r, c, x) for r in range(N) for c in range(N) if (x := clues[r][c]) is not None]
    print(f"{'clues kept':>10} {'grids':>7} {'peak width':>11}   width per layer")
    for j in range(len(cl), -1, -1):
        part = [[None] * N for _ in range(N)]
        for r, c, x in cl[:j]:
            part[r][c] = x
        t0 = time.time()
        W, G, over = all_grids(part)
        if over:
            print(f'{j:>10} >{CAP:,} grids: stop ({time.time()-t0:.0f}s)')
            break
        bad = [w for w in W if check(G[w], part)]
        assert not bad, f'{len(bad)} solver grids fail the plain rules'
        ws = D.widths_of(W)
        print(f'{j:>10} {len(W):>7,} {max(ws):>11,}   {D.fmt(ws)}   ({time.time()-t0:.0f}s)', flush=True)
