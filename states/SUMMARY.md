# States puzzle (Jane Street, Nov 2026) — SUMMARY

**Goal.** Solve the 11×11 "states" puzzle and locate each of its rules in
the repo's automaton paradigm.

## State

- `output/states_solver.py`: a CP-SAT model of every rule. It reproduces
  the 5×5 example (8,045), and that answer is unique. 11×11: solve in
  progress.
- `output/symmetry_dfa_cost.py`: the exact minimal-DFA width of "the grid
  is symmetric under g" is 2^straddle. Row-major order at n = 11 costs
  2^5 to 2^60, depending on g. Ring order costs at most 2^20.
- `exploration/0001_...md`: the rules classified (local / counting /
  non-local pairing / group quantifier), the capitol rule as a free group
  action, and distances as a min-plus least fixpoint.
