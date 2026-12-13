# States puzzle (Jane Street, Nov 2026) — SUMMARY

**Goal.** Solve the 11×11 "states" puzzle and locate each of its rules in
the repo's automaton paradigm.

## State

- `output/states_solver.py`: a CP-SAT model of every rule. It reproduces
  the 5×5 example (8,045), and that answer is unique. 11×11: not solved. One hour of
  CP-SAT (8 workers, ~350k Boolean variables, ~220k conflicts) found no
  solution; the generic model is too weak at this size. (An earlier model could miss capitols of single-mirror
  shapes; fixed, see 0001 §4.)
- `output/symmetry_dfa_cost.py`: the exact minimal-DFA width of "the grid
  is symmetric under g" is 2^straddle. Row-major order at n = 11 costs
  2^5 to 2^60, depending on g. Ring order costs at most 2^20.
- `output/states_rules.py`: the rules written straight from the
  definitions (D4 as matrices, symmetry as "M(S) is a translate of S",
  capitol, Dijkstra). It is the independent check of every solver
  output, and it verifies the group facts of 0002.
- `exploration/0002_the_group_theory_needed.md`: D4, stabiliser
  subgroups, orbits; capitol = free action on S minus p, so
  |S| ≡ 1 mod |H|; capitol groups are in practice a single mirror, a
  lone 180° turn, the 1×1 square, or size ≥ 13 (two straight mirrors
  forbid a capitol outright, by connectivity).
- `exploration/0003_canonical_dfa_width_5x5.md`: the canonical DFA of the
  5×5 example, built rule by rule and verified by brute force at 3×3 and
  4×4. Peak width: 147 (connected states), 73,653 (+ symmetric), 1 (the
  puzzle, unique). The first 6 of 10 clues already force the answer.
  Distance clues have no local form in this encoding.
- `exploration/0001_...md`: the rules classified (local / counting /
  non-local pairing / group quantifier), the capitol rule as a free group
  action, and distances as a min-plus least fixpoint.
