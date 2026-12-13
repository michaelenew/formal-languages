# 0001 — The "states" puzzle, and where each of its rules lives

Jane Street, November 2026. An 11×11 grid is cut into connected,
symmetric "states"; some have a capitol; numbered cells give the cheapest
travel cost to any capitol, where a step costs the size of the state it
stays in (the smaller size when it crosses a border). Code:
`output/states_solver.py` (solves it), `output/symmetry_dfa_cost.py`
(the cost table in §3).

## 1. The four rules, stated exactly

| rule | exact statement | kind |
|---|---|---|
| partition | each cell has one region label; each region is connected | local (neighbour pairs) |
| size | `size(S) = |S|`, and the step weight is `min(size, size')` | counting |
| symmetry | some nontrivial g in D4, centred at the centroid of S, has `g(S) = S` | pairs far-apart cells |
| capitol | the stabiliser `G_S` is nontrivial and every nontrivial g in `G_S` fixes exactly one cell of S, the same cell p for all | a "for every g" over a group |
| distance | `d = 0` on capitols, `d(c) = min_n d(n) + w(c,n)` | local fixpoint |

**Group form of the capitol rule.** The symmetries of S form a subgroup
`G_S` of D4 (the 8 rotations and reflections of the square, all about
the centroid, since every symmetry of a finite shape fixes its centroid).
The rule says `G_S` *acts freely* on `S \ {p}`. Note that p need not be
the centroid: for a lone mirror it is the one cell on the mirror line
(0002 §5): every orbit except `{p}`
has exactly `|G_S|` cells. Rotations about a cell centre always do this.
A reflection fails exactly when its mirror line runs through a second cell
of S. That is why a 1×3 bar has no capitol: the reflection along its
length fixes all three cells. The plus-shaped X pentomino fails for the
same reason.

**Distance form.** The per-cell rule is the Bellman equation (shortest
paths written cell by cell). With every weight ≥ 1 it has exactly one
solution, the true shortest-path distance. In the repo's language it is
a least fixpoint, reached by iteration, like 0006's stabilising series.
The series runs over the min-plus ("tropical") semiring instead of over
(XOR, AND). The repo's convexity machinery is built on (XOR, AND), so
this transfer is a different algebra, not a reuse.

## 2. Where each rule lives in the automaton paradigm

Picture an automaton reading the grid cell by cell and keeping a state.

- **Local rules** (partition, the Bellman inequality on each edge) need
  only a bounded window. Scanned row by row, the state is the last row
  read. This is the standard frontier (transfer-matrix) automaton. Its
  state count is exponential in the *width* n, not in the area n².
- **Counting rules** (sizes) are not regular for unbounded size. They
  belong to the repo's counted tier: deterministic Parikh automata,
  `arithmetic/output/level_crossing.py` `CountedAutomaton`, and
  arithmetic 0034–0035.
- **Symmetry** compares cell i with cell g(i), which can be far apart in
  reading order. The automaton must carry every bit it has read whose
  partner it has not yet read. This is the palindrome obstruction:
  palindromes, the 1-D case, are the textbook non-regular language.
- **Capitol** quantifies over the group (for every g in `G_S`). In the
  repo's composition calculus (arithmetic 0008) a "for every" is a
  flip-hide-flip, so it costs one complementation per group element on
  top of the symmetry automaton.

So the shape information you said Dijkstra misses is exactly the
non-local part. It is a group action on cell positions, and its price in
automaton states is measured next.

## 3. The price of symmetry, exactly

For "the n×n bit pattern equals itself under g", the minimal DFA after k
letters has `2^straddle(k)` live states. `straddle(k)` counts the cells
read whose partner is unread. The count is exact (Myhill–Nerode), and the
script checks it against brute force at n = 3 and n = 4. Widest layer at
n = 11, as a power of 2:

```
symmetry     row-major   centre-out rings
flip_rows        55            19
flip_cols         5             5
diag             30            10
anti             35            11
rot180           60            20
rot90            30            10
```

The cost is not a property of the symmetry alone. It is a property of
the symmetry *relative to the reading order*. A mirror line along the
reading direction is cheap (5). One across it is ruinous (55). Reading in
rings about the centre, which every element of D4 maps to themselves,
cuts every row of the table, but the result stays exponential.

**Caveat.** The puzzle's states have their own centres, not the grid's
centre. No single reading order is ring-ordered about every possible
centre, so the right-hand column is a best case for one centre only.

## 4. What actually solved it

CP-SAT, a SAT solver extended with integer arithmetic. This is not the
repo's canonical-automaton layer. Each rule in §1 is one constraint
family. Two encoding devices are worth reusing:

1. **Witness symmetry.** Each region names one symmetry and one centre.
   A rotation pins the centre; a lone mirror pins it only across its
   line. So when the line meets the region, the centre is forced onto a
   region cell. Without that, the model could miss a true capitol, a
   bug that was caught and fixed. The capitol test then checks all four
   mirrors about that centre.
2. **A descent gadget for "some cell of the region has P"**, a statement
   about the whole region. The flag E is the same on every cell of the
   region, P forces E, and a cell with E but not P must have a neighbour
   in the region with a strictly smaller integer "potential". The chain
   of decreasing potentials must end at a P cell. Connectivity uses the
   same gadget, with "is the root" as P.

Validation: the 5×5 example gives 8,045, and forbidding 8,045 makes the
model infeasible (unique). The 11×11 result is in SUMMARY.md.

## 5. Open threads

- A frontier automaton with Parikh counters for sizes, plus
  symmetry checked per region rather than per grid, could sit in the
  counted tier. Unmeasured: how wide the frontier gets once candidate
  regions carry their centres.
- Is there an ordering bound, i.e. for every reading order of the n×n
  grid, does some element of D4 have straddle ≥ c·n? Plausible from the
  table, not proved.
