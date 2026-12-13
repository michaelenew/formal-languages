# 0003 — The canonical DFA of the 5×5 example, measured

Question (from the user): the canonical-DFA approach needs no guess and
check. Build the canonical DFA once and every per-cell question is a
containment check. How wide does that DFA get on this puzzle?
Code: `output/canonical_dfa_5x5.py`, `output/clue_curve_5x5.py`.

## Encoding

One letter per cell, row-major: (u, l) = "same state as the cell
above?", "same state as the cell to the left?". Each partition of the
grid into connected states is exactly one word. The minimal DFA of a
fixed-length language is layered. Its width after k letters is the
number of Myhill–Nerode classes of length-k prefixes: prefixes that
differ in which completions are valid.

Built rule by rule:

- **K1**: a consistent partition into connected states.
- **K2**: K1, and every state symmetric.
- **K3**: K2, plus capitols and distances, plus the clues. This is the
  puzzle, with exactly one word.

K1 and K2 are built forward (exact frontier state; for K2 the whole
shape of every unfinished state), then minimised backward. **Verified:**
at 3×3 and 4×4, word counts and every layer's width equal a brute-force
Nerode count over all words.

## Results

| stage | words | widest layer | width per layer (cells 0..25) |
|---|---|---|---|
| K1 connected | 19,719,299,768 | **147** | 1 1 2 4 8 16 24 36 58 105 83 119 128 144 143 94 133 147 144 143 94 133 35 9 3 1 |
| K2 + symmetric | 2,642,384,080 | **73,653** | 1 1 2 4 8 16 32 88 240 656 1626 2784 6598 15467 33110 52581 64223 73653 60478 40531 26963 19513 2808 213 13 1 |
| K3 puzzle | 1 | **1** | a single path |

Adding symmetry divides the language by 7.5 and multiplies the peak
width by 500. The same happens at 4×4: peak 34 becomes 1,358.

## The clue end (K3 with only the first j clues, reading order)

| clues kept | valid grids | widest layer |
|---|---|---|
| 10 (all) | 1 | 1 |
| 9, 8, 7, 6 | 1 | 1 |
| 5 | 4 | 4 |
| 4 | not finished | listing ran out of time (about 1.6 h) |

Measured by listing every valid grid with CP-SAT (solve, forbid that
cutting, repeat). Each listed grid was re-checked against
`states_rules.check`, then measured exactly. The last four clues of the
example are redundant: the first six already force the answer.

## What this says about the approach

- The **end product** is as small as the user expected: one path. Every
  per-cell question is then a lookup.
- The cost sits in **K2**, the intermediate where symmetry is known and
  the clues are not. Its canonical DFA is 73,653 wide at 5×5, against
  147 without symmetry. This is the palindrome effect of 0001 §3,
  measured on the real language rather than on one fixed symmetry.
- Distance clues have **no local form**. A clue's value depends on
  state sizes and capitols anywhere on the grid, so K3 cannot be built
  by intersecting small automata cell by cell in this encoding.
- Order matters and was not optimised. Intersecting clues before
  symmetry, or a different reading order, could change the peak. Not
  measured.

## Construction notes

- Exact dead-state pruning keeps the forward build in memory. A state
  that is not finished can end only within its own cells, the unread
  cells, and the other unfinished states it may still merge with. If
  no move maps it inside that room, it can never become symmetric. A
  first version forgot the merge case and lost 5,408 valid 4×4 words.
  The brute-force self-test caught it, and the numbers it produced
  (2,609,872,580 words, width 52,851) are withdrawn.
- A second bug, a new cell wrongly rejected when its upper and left
  neighbours share a state, was also caught by the self-test.
