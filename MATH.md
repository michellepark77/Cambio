# The Mathematics Behind Supremum Cambio

## 1. The concepts

For a non-empty set S ⊆ ℝ:

* b is an **upper bound** of S  ⇔  ∀ s ∈ S, s ≤ b.
* u = **sup S** (least upper bound)  ⇔  (i) u is an upper bound, and (ii) ∀ b < u, ∃ s ∈ S with s > b.
* m = **max S**  ⇔  m ∈ S and m is an upper bound.

**Least-Upper-Bound (Completeness) Property of ℝ.** Every non-empty subset of ℝ that is bounded above has a supremum in ℝ.

Two facts the game is built around:

* **Fact A.** If max S exists, then max S = sup S. *Proof.* m is an upper bound. If b < m, then m ∈ S and m > b, so b is not an upper bound. So m is the least upper bound.
* **Fact B.** S has a maximum ⇔ sup S ∈ S. (⇒ is Fact A; ⇐: if sup S ∈ S, it is an element that is also an upper bound.)

## 2. What successful play teaches

The game's three lessons follow the three chapters.

### Lesson 1: a supremum that is also a maximum (Chapter 1)

Winning an Auction means bidding the lowest valid upper bound, and the best possible bid is sup S itself. In Chapter 1 every set contains its supremum. A strong player learns the two-step proof pattern from Fact A:

> "7/2 is an upper bound (check every element), and 7/2 ∈ S (so nothing lower can work). So sup S = max S = 7/2."

The cards are chosen to break naive heuristics:

* *Reciprocals* {1/n}: the maximum is at the **start** (n = 1), not at "the end" of the sequence.
* *Zig-Zag* {(−1)ⁿ/n}: the maximum is the second term, 1/2. Players who bid the limit 0 are wrong.
* *Closed Root* {x : x² ≤ 2}: an irrational maximum, √2. Players learn that sup and max do not have to be rational.

### Lesson 2: a supremum that is not a maximum (Chapter 2)

Here the winning bid (sup S) is **not** in S, so the correct maximum call is NO. The typical mistake is a bid like 0.999 on *Creeping Up* {1 − 1/n}. The game answers with a concrete counterexample, "s₁₀₀₁ = 1000/1001 > 0.999", which is exactly condition (ii) of the definition of supremum. After a few rounds players stop trying to find "the last element" and start reasoning:

> "Every element is < 1, and for any b < 1 I can find an element above it (Archimedean property), so sup S = 1. But 1 ∉ S, so there is no maximum."

*Closed Root* (Chapter 1) and *Open Root* (Chapter 2) differ only in ≤ versus <, and the same contrast appears between [0,1] and (0,1). These pairs isolate Fact B: same supremum, but the maximum exists only when the supremum belongs to the set.

*Halfway Home* connects to series: Σ 1/2ᵏ = 1 is the **supremum of the partial sums**, which is never equal to any one of them.

### Lesson 3: how many upper bounds? (Chapter 3)

The Bound Ladder makes players produce upper bounds one after another, each smaller than the last. Three things become concrete:

1. **There are infinitely many upper bounds.** If b > sup S is an upper bound, then (b + sup S)/2 is a smaller one. The ladder could always continue, and the debrief shows the next rung. The set of upper bounds is the whole ray U(S) = [sup S, ∞).
2. **sup S is the least element of that ray.** It is the only rung with nothing below it. Naming it ends the ladder, because every b < sup S is answered by a counterexample. This is the meaning of "least upper bound".
3. **The Least-Upper-Bound property is special to ℝ.** On *The Rational Hole*, S = {x ∈ ℚ : x > 0, x² < 2}, players may only bid rationals. For every rational upper bound b, the Newton step

   b′ = (b + 2/b)/2

   is a smaller rational upper bound. (b′ < b because b² > 2, and b′² − 2 = (b² − 2)²/(4b²) > 0.) The ladder can never end with a winner, because inside ℚ the set has upper bounds but **no least one**. The sup exists only in ℝ, where it equals √2. Players feel the "hole" in ℚ that completeness fills.

## 3. Why the rules reflect the definitions

| Rule | Definition it encodes |
|---|---|
| A bid is valid iff b ≥ sup S | b is an upper bound ⇔ b ≥ sup S. (⇐ because s ≤ sup S ≤ b; ⇒ because if b < sup S, then by (ii) some s > b.) |
| An invalid bid is answered with an element sₙ > b | The negation of "b is an upper bound" is ∃ s ∈ S, s > b. The counterexample is that s. |
| The lowest valid bid wins | sup S is the **least** upper bound, so the ideal bid is the minimum of the set of upper bounds |
| A bonus for exactly sup S; nothing lower can ever win | Condition (ii): any b < sup S fails |
| The separate YES/NO maximum call | Fact B: the maximum question is "is sup S ∈ S?", which is independent of the value of sup S |
| Ladder: strictly lower bids, ending only at sup S | U(S) = [sup S, ∞) has no "next smaller" element but does have a least element |
| Exact arithmetic: 0.999 means 999/1000 | Analysis distinguishes < from ≤, which floating point cannot do reliably |

The game is an ∃/∀ argument between player and referee. Claiming "b is an upper bound" is a ∀-statement. The referee (the game) can refute it with one ∃-witness. This is the same structure as an ε–δ game.

## 4. How the computer judges rigorously

A computer cannot check s ≤ b for **infinitely many** s. The game avoids this in three ways:

1. **Each card stores its supremum exactly** (as a fraction or as √k). The infinite check "∀ s ∈ S, s ≤ b" is replaced by the single equivalent comparison b ≥ sup S. The correctness of each card's stored supremum is a mathematical proof, printed on the card's debrief, not a computation.
2. **All arithmetic is exact.** Numbers are Python `Fraction`s or square roots √k. Comparing q with √k is done by comparing q² with k (for q ≥ 0), so there is never any rounding.
3. **Counterexamples are searched, then verified.** Each card lists S as a sequence s₁, s₂, … whose supremum is sup S. For an invalid bid, the game checks n = 1…64, then n = 128, 256, 512, …, and then narrows down. Whatever it returns has been verified exactly to satisfy sₙ > b. The unit tests also confirm, for every card, that the terms never exceed the stated supremum and that the maximum (if any) is attained.

## 5. Limitations: finitely many examples and computer approximations

* **Finite pictures of infinite sets.** The number line shows at most about 120 dots, and the intervals are drawn as thick bars. A picture of {1 − 1/n} looks as if it "touches" 1, and a picture of (0,1) looks the same as [0,1] apart from the hollow endpoint. **The pictures cannot prove anything.** Only the exact comparison and the written proofs do.
* **Pixels and floats.** Drawing uses floating-point numbers. At high zoom, two points closer than one pixel (or closer than about 10⁻¹⁶) merge. Zoom ×1,000,000 still shows dots piling up below 1, but no finite zoom can show that *infinitely many* are there.
* **Finite play cannot prove a ∀ statement.** Seeing many bids rejected suggests the supremum but does not prove it. A finite list of checks never establishes "for every b < sup S…". The game relies on a proof for that (Archimedean property, density of ℚ), and the debrief prints it.
* **Bid size.** Bids are limited to about 60 digits, so counterexamples are always found in practice. For an extremely precise bid, the witness index n could in principle be too large to display. The game then says the witness exists (by the Archimedean property) without showing it. This is an instance of "exists" without "computed".
* **The supremum is supplied by the designers, not discovered by the computer.** Computing sup S for an arbitrary set is not possible in general. (For a computable increasing sequence of rationals, the supremum need not even be a computable real; see Specker sequences.) The game only works because each card's supremum was proved by hand.
* **Only rationals and square roots.** Players cannot bid π, e, or ³√2. This is enough for these cards, but it is a restriction of the program, not of ℝ. On the ℚ card the restriction is deliberate: it is what makes the Least-Upper-Bound property fail.
* **The ladder's 10-step cap** ends some ladders artificially. The debrief always shows the next valid step, as a reminder that the real ladder of upper bounds is infinite.

## 6. Ideas for the video

1. Play *Creeping Up*: someone bids 0.999, the game answers "s₁₀₀₁ = 1000/1001 > 0.999". Zoom ×1,000 to show the dots piling up.
2. Compare *Closed Root* and *Open Root*: the same √2, and only the maximum call changes.
3. Play the *Rational Hole* ladder: 3 → 2 → 3/2 → 17/12 → 577/408 → …, then explain why it never ends, and why ℝ is needed.
