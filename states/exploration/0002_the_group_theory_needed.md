# 0002 — The group theory needed to write the solver yourself

Everything here is checked in `output/states_rules.py`, run directly.
That file is the rules written straight from their definitions. It
checks a proposed solution and is the reference the CP-SAT model is
tested against.

## 1. A group is a set of undoable moves that compose

Take the moves that put a square back onto itself: 4 rotations (0°,
90°, 180°, 270°) and 4 mirrors (horizontal line, vertical line, two
diagonals). This set of 8 is **D4**, the dihedral group of the square.
It is a *group* because:

- doing one move then another is again one of the 8 (closure);
- "do nothing" is one of them (identity);
- every move can be undone by one of them (inverse).

Order matters: rotating then mirroring differs from mirroring then
rotating. Each move is a 2×2 integer matrix M acting on (row, col), and
composition is matrix multiplication. Checked: closed, invertible,
non-commuting.

## 2. Moving a shape: M x + t

On the grid, a rotation or mirror happens about some centre. Write it as
`x ↦ M x + t`: apply the matrix, then translate. The centre is never
needed explicitly:

> S is symmetric under M **iff M(S) is a translate of S.**

The translation t is then forced (send the smallest cell of M(S) to the
smallest cell of S). The cells the symmetry fixes are those with
`M x + t = x`. This avoids half-integer centres entirely.

## 3. The stabiliser is a subgroup

The moves that map S to itself form the **stabiliser** H of S. It is
itself a group: two symmetries composed is a symmetry, and so is the
undo of one. So H is one of D4's **10 subgroups** (enumerated):

| size | subgroups |
|---|---|
| 1 | {identity}: S not symmetric, so not a legal state |
| 2 | one mirror (×4 choices), or the 180° turn alone |
| 4 | the turns {90°, 180°, 270°}; the two straight mirrors + 180°; the two diagonal mirrors + 180° |
| 8 | all of D4 |

"S is a legal state" means exactly: H is not the trivial subgroup.

## 4. Orbits, and the one counting law

H *acts* on the cells of S, meaning each move sends cells of S to cells
of S. The **orbit** of a cell is everywhere H can send it. Orbits cut S
into disjoint pieces. The **orbit–stabiliser theorem** says

    (size of a cell's orbit) × (number of moves in H that fix that cell) = |H|.

## 5. The capitol rule in this language

"Every nontrivial symmetry fixes exactly one cell" says H acts **freely**
on S minus one cell p: every other cell is fixed only by the identity,
so by §4 its orbit has full size |H|. Consequences:

- **Counting law:** `|S| ≡ 1 (mod |H|)`. Checked on every polyomino up
  to size 9 that has a capitol. Example: the regions of sizes 7, 3 and 11
  each have one mirror, |H| = 2, so the sizes are odd.
- **One capitol, shared.** If |H| = 2 there is one move, so one fixed
  cell. If |H| ≥ 4, H contains the 180° turn (every row of the §3 table
  does). Every symmetry fixes the centre of mass c, so the turn is about
  c and fixes only c. Every mirror in H passes through c and so fixes c
  too. "Exactly one each" then makes c the shared fixed cell.
- **Capitol ≠ centre of mass.** The L-tromino's centre of mass is
  (5/3, 8/3), not a cell, yet it has a capitol: its one mirror line
  meets it in a single cell. Every symmetry fixes the centre of mass,
  but for a lone mirror that only puts the centre of mass *on the line*.
  (0001 §1 stated otherwise; corrected there.)

## 6. Which groups can actually have a capitol (with connectivity)

Measured up to size 9: only |H| = 2 (312 shapes) and the 1×1 square
(|H| = 8). The reason is connectivity, not counting:

- **Any group with both straight mirrors** (the size-4 straight pair, or
  D4): the capitol's 4 neighbours lie on the two mirror lines. A
  connected S with ≥ 2 cells contains one of them, which a mirror then
  fixes. So **no capitol beyond the 1×1 square, ever.**
- **The turns, or the diagonal pair:** one neighbour of p forces all
  four, so S contains the plus. The first examples with these groups and a
  capitol have size 13 (checked: a pinwheel, and a diagonal-symmetric
  13-cell shape). Whether 13 is the minimum has not been checked
  exhaustively.

So in practice a capitol state is the 1×1 square, or has a single mirror
or a lone 180° turn, or is big (≥ 13 in the examples found).

## 7. What to write, in order

1. The 8 matrices. Check them against §1.
2. `symmetries(S)`: for each non-identity M, test "M(S) is a translate
   of S" (§2).
3. `capitol(S)`: every symmetry has exactly one fixed cell (§5).
4. Dijkstra from all capitols at once, with step weight = min of the two
   region sizes.
5. A search over partitions. This is the hard part, and it is where the
   solver (CP-SAT) or the counting law and §6 (pruning) come in.
