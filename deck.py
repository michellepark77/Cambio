"""
deck.py -- the set cards of Supremum Cambio.

Each card describes one subset S of the real line (or of Q).  For the game to
judge bids *rigorously* (not by sampling a few points) every card carries:

    sup        the exact supremum of S in R (a Num)
    has_max    whether sup S belongs to S
    terms(n)   a sequence s_1, s_2, s_3, ... of elements of S whose supremum is
               sup S.  This is what lets the game produce a COUNTEREXAMPLE:
               if a bid b < sup S, then some s_n > b (that is literally the
               definition of sup), and the game finds that n.
    sup_proof  a short proof that `sup` really is the least upper bound
    max_text   a short proof of whether the maximum exists

The game never decides "is b an upper bound?" by looking at finitely many
points.  It decides it by the exact comparison  b >= sup S , which is
equivalent to "b is an upper bound" -- see MATH.md for why.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Callable, Optional

from exact import Num, rational_between

F = Fraction
R = Num.rat


def _sqrt2_below(n: int) -> Num:
    """A rational number < sqrt(2), within 1/n of it:  floor(n*sqrt 2)/n."""
    return R(F(math.isqrt(2 * n * n), n))


@dataclass
class Card:
    key: str
    title: str
    set_text: str                 # how the set is printed on the card
    listing: str                  # first few elements, for intuition
    chapter: int                  # 1: sup = max, 2: sup but no max, 3: how many upper bounds
    sup: Num                      # supremum in R
    has_max: bool
    terms: Callable[[int], Num]   # elements s_n of S, n = 1, 2, 3, ...
    sup_proof: str
    max_text: str
    hint: str
    universe: str = "ℝ"           # "ℝ" or "ℚ"
    allow_sqrt: bool = True       # may players bid sqrt(k)?
    max_index: Optional[int] = None   # n with terms(n) == max, when has_max
    interval: Optional[tuple] = None  # (lo, hi, lo_closed, hi_closed) as floats, for drawing
    dense_rationals_only: bool = False
    n_draw: int = 40              # how many terms to draw as dots
    ladder_start: Num = field(default_factory=lambda: R(5))
    geometric_terms: bool = False # terms approach sup like 1/2^n (don't use huge n for drawing)

    def draw_indices(self):
        """Which n to plot as dots.  Includes some very large n so that zooming in
        near sup S still shows elements piling up there."""
        if self.n_draw == 0:
            return []
        idx = list(range(1, self.n_draw + 1))
        if self.n_draw >= 40:
            if self.geometric_terms:
                idx += list(range(self.n_draw + 1, 120))
            else:
                idx += sorted({int(1.3 ** k) for k in range(15, 90)})
        return idx

    # -- the rules of the game, made exact -----------------------------------
    @property
    def sup_in_universe(self) -> bool:
        """Does S have a least upper bound *inside its universe*?"""
        return self.universe == "ℝ" or self.sup.is_rational

    def is_upper_bound(self, b: Num) -> bool:
        """b is an upper bound of S  <=>  b >= sup S."""
        return b >= self.sup

    def witness(self, b: Num, max_doublings: int = 700):
        """
        If b is NOT an upper bound, return (n, s_n) with s_n in S and s_n > b.
        Searches n = 1..64, then n = 128, 256, 512, ...  The search is
        guaranteed to succeed in principle (because sup of the s_n is sup S);
        the cap only matters for absurdly precise bids.
        Returns None if b is an upper bound.
        """
        if self.is_upper_bound(b):
            return None
        for n in range(1, 65):
            s = self.terms(n)
            if s > b:
                return n, s
        for k in range(7, max_doublings):
            n = 2**k
            s = self.terms(n)
            if s > b:
                # Tidy up: binary search for a smaller index that also works.
                # Invariant: terms(hi) > b, so whatever we return is a genuine witness.
                lo, hi = n // 2, n
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    if self.terms(mid) > b:
                        hi = mid
                    else:
                        lo = mid
                return hi, self.terms(hi)
        return ("too far", None)

    def smaller_upper_bound(self, b: Num) -> Optional[Num]:
        """
        Given a valid upper bound b > sup S, produce a SMALLER upper bound
        (always rational).  Returns None when b == sup S -- nothing smaller works.
        """
        if not self.is_upper_bound(b) or b == self.sup:
            return None
        s = self.sup
        if not s.is_rational and b.is_rational and b.q > 0:
            # Newton / Babylonian step for sqrt(k):  b' = (b + k/b)/2.
            # By AM-GM, b' > sqrt(k); and b' < b because b^2 > k.
            k = s.rad
            return R((b.q + k / b.q) / 2)
        return rational_between(s, b)

    def sample_points(self):
        pts = []
        for n in range(1, self.n_draw + 1):
            try:
                pts.append(float(self.terms(n)))
            except Exception:
                break
        return pts


# ---------------------------------------------------------------------------
# Chapter 1 -- the supremum IS a maximum
# ---------------------------------------------------------------------------
_finite = [R(2), R(F(7, 2)), R(3), R(1), R(-4)]

FINITE_HAND = Card(
    key="finite",
    title="A Finite Hand",
    set_text="S = { 2,  7/2,  3,  1,  −4 }",
    listing="Five numbers. That's all.",
    chapter=1,
    sup=R(F(7, 2)), has_max=True, max_index=2,
    terms=lambda n: _finite[min(n, len(_finite)) - 1],
    sup_proof=("Every element is ≤ 7/2, so 7/2 is an upper bound. If b < 7/2, then the "
               "element 7/2 itself is bigger than b, so b is not an upper bound. "
               "Hence 7/2 is the LEAST upper bound."),
    max_text=("Yes: 7/2 ∈ S, so max S = 7/2. Every non-empty FINITE set has a maximum, "
              "and its maximum equals its supremum."),
    hint="For a finite set, just look for the biggest element.",
    n_draw=5, ladder_start=R(6),
)

RECIPROCALS = Card(
    key="reciprocals",
    title="Reciprocals",
    set_text="S = { 1/n : n ∈ ℕ }",
    listing="1,  1/2,  1/3,  1/4,  1/5,  …",
    chapter=1,
    sup=R(1), has_max=True, max_index=1,
    terms=lambda n: R(F(1, n)),
    sup_proof=("For every n ≥ 1 we have 1/n ≤ 1, so 1 is an upper bound. "
               "1 = 1/1 is itself in S, so no b < 1 can be an upper bound."),
    max_text=("Yes: max S = 1 (take n = 1). Infinite sets can have a maximum too! "
              "(The interesting end of this set is the BOTTOM: inf S = 0 is never reached.)"),
    hint="Where does the sequence 1/n START?",
    ladder_start=R(4),
)

CLOSED_INTERVAL = Card(
    key="closed",
    title="Closed Interval",
    set_text="S = [0, 1] = { x ∈ ℝ : 0 ≤ x ≤ 1 }",
    listing="every real number from 0 to 1, endpoints included",
    chapter=1,
    sup=R(1), has_max=True, max_index=1,
    terms=lambda n: R(1) if n == 1 else R(1 - F(1, n)),
    sup_proof="x ≤ 1 for every x ∈ S, and 1 ∈ S, so nothing smaller than 1 bounds S.",
    max_text="Yes: the square bracket means 1 ∈ S, so max S = sup S = 1.",
    hint="Square bracket ] or round bracket ) ?",
    interval=(0.0, 1.0, True, True), n_draw=0, ladder_start=R(3),
)

ZIGZAG = Card(
    key="zigzag",
    title="Zig-Zag",
    set_text="S = { (−1)ⁿ / n : n ∈ ℕ }",
    listing="−1,  1/2,  −1/3,  1/4,  −1/5,  1/6,  …",
    chapter=1,
    sup=R(F(1, 2)), has_max=True, max_index=2,
    terms=lambda n: R(F((-1) ** n, n)),
    sup_proof=("Odd n give negative numbers; even n give 1/n ≤ 1/2. So 1/2 is an upper "
               "bound, and it is attained at n = 2, so it is the least one."),
    max_text="Yes: max S = 1/2 (n = 2). The 'tail' of a sequence is not always where the top is!",
    hint="Write out the first six terms and compare the positive ones.",
    ladder_start=R(3),
)

CLOSED_ROOT = Card(
    key="closed_root",
    title="Closed Root",
    set_text="S = { x ∈ ℝ : x² ≤ 2 }",
    listing="all reals between −√2 and √2, endpoints included",
    chapter=1,
    sup=Num.sqrt(2), has_max=True, max_index=1,
    terms=lambda n: Num.sqrt(2) if n == 1 else _sqrt2_below(n),
    sup_proof=("If x² ≤ 2 then x ≤ √2, so √2 is an upper bound; and (√2)² = 2 ≤ 2 means "
               "√2 ∈ S, so nothing smaller is an upper bound."),
    max_text="Yes: √2 ∈ S because the inequality is '≤'. max S = sup S = √2. (Bid it as sqrt(2).)",
    hint="You may bid square roots: type sqrt(2).",
    interval=(-math.sqrt(2), math.sqrt(2), True, True), n_draw=0, ladder_start=R(4),
)

# ---------------------------------------------------------------------------
# Chapter 2 -- a supremum that is NOT a maximum
# ---------------------------------------------------------------------------
CREEPING = Card(
    key="creeping",
    title="Creeping Up",
    set_text="S = { 1 − 1/n : n ∈ ℕ }",
    listing="0,  1/2,  2/3,  3/4,  4/5,  …",
    chapter=2,
    sup=R(1), has_max=False,
    terms=lambda n: R(1 - F(1, n)),
    sup_proof=("1 − 1/n < 1 for all n, so 1 is an upper bound. If b < 1, choose n > 1/(1 − b) "
               "(Archimedean property); then 1 − 1/n > b. So no b < 1 is an upper bound."),
    max_text=("No maximum: 1 ∉ S since 1 − 1/n = 1 would need 1/n = 0. Every element is beaten "
              "by the next one, yet the supremum 1 still exists."),
    hint="Try bidding 0.999. What does the game answer?",
    ladder_start=R(4),
)

OPEN_INTERVAL = Card(
    key="open",
    title="Open Interval",
    set_text="S = (0, 1) = { x ∈ ℝ : 0 < x < 1 }",
    listing="every real strictly between 0 and 1",
    chapter=2,
    sup=R(1), has_max=False,
    terms=lambda n: R(1 - F(1, n + 1)),
    sup_proof=("x < 1 for all x ∈ S, so 1 is an upper bound. If 0 < b < 1, then (b + 1)/2 is in S "
               "and bigger than b."),
    max_text="No maximum: for any x ∈ S, the number (x + 1)/2 is in S and bigger than x.",
    hint="Round bracket ) means the endpoint is left out.",
    interval=(0.0, 1.0, False, False), n_draw=0, ladder_start=R(3),
)

HALFWAY = Card(
    key="halfway",
    title="Halfway Home",
    set_text="S = { 1/2 + 1/4 + … + 1/2ⁿ : n ∈ ℕ }",
    listing="1/2,  3/4,  7/8,  15/16,  …   (partial sums of a series)",
    chapter=2,
    sup=R(1), has_max=False,
    terms=lambda n: R(1 - F(1, 2**n)),
    sup_proof=("The n-th partial sum is 1 − 1/2ⁿ < 1. For b < 1 pick n with 1/2ⁿ < 1 − b; "
               "then that partial sum exceeds b."),
    max_text=("No maximum. The SERIES sums to 1, but no finite partial sum equals 1: "
              "the sum of a series is a supremum of partial sums, not one of them."),
    hint="Each step covers half the remaining distance to …?",
    ladder_start=R(3), geometric_terms=True,
)

ZIGZAG2 = Card(
    key="zigzag2",
    title="Zig-Zag II",
    set_text="S = { (−1)ⁿ (1 − 1/n) : n ∈ ℕ }",
    listing="0,  1/2,  −2/3,  3/4,  −4/5,  5/6,  …",
    chapter=2,
    sup=R(1), has_max=False,
    terms=lambda n: R((-1) ** n * (1 - F(1, n))),
    sup_proof=("Every element has absolute value < 1, so 1 is an upper bound. The even terms "
               "1 − 1/n creep up to 1, so any b < 1 is beaten by some even term."),
    max_text="No maximum: the even terms increase forever and never reach 1.",
    hint="Ignore the negative terms; what do the even ones do?",
    ladder_start=R(3),
)

OPEN_ROOT = Card(
    key="open_root",
    title="Open Root",
    set_text="S = { x ∈ ℝ : x² < 2 }",
    listing="all reals strictly between −√2 and √2",
    chapter=2,
    sup=Num.sqrt(2), has_max=False,
    terms=_sqrt2_below,
    sup_proof=("If x² < 2 then x < √2, so √2 is an upper bound. If b < √2, there is a rational "
               "r with b < r < √2 (density of ℚ); r² < 2, so r ∈ S beats b."),
    max_text="No maximum: √2 ∉ S because (√2)² = 2 is not < 2. Compare with 'Closed Root'.",
    hint="Same as Closed Root, but '<' instead of '≤'.",
    interval=(-math.sqrt(2), math.sqrt(2), False, False), n_draw=0, ladder_start=R(4),
)

# ---------------------------------------------------------------------------
# Chapter 3 -- how many upper bounds are there?  (played as the Bound Ladder)
# ---------------------------------------------------------------------------
LONELY = Card(
    key="lonely",
    title="Lonely Point",
    set_text="S = { 0 }",
    listing="just the number 0",
    chapter=3,
    sup=R(0), has_max=True, max_index=1,
    terms=lambda n: R(0),
    sup_proof="Every b ≥ 0 is an upper bound; 0 itself is the least of them.",
    max_text="Yes: max S = 0. Even a one-point set has infinitely many upper bounds: all of [0, ∞).",
    hint="How many numbers are ≥ 0?",
    n_draw=1, ladder_start=R(4),
)

ALMOST_THREE = Card(
    key="almost_three",
    title="Almost Three",
    set_text="S = { 3 − 1/n² : n ∈ ℕ }",
    listing="2,  11/4,  26/9,  47/16,  …",
    chapter=3,
    sup=R(3), has_max=False,
    terms=lambda n: R(3 - F(1, n * n)),
    sup_proof="3 − 1/n² < 3, and for b < 3 pick n with 1/n² < 3 − b.",
    max_text="No maximum. The upper bounds are exactly [3, ∞): infinitely many, with a least one.",
    hint="Every number ≥ 3 is an upper bound. Can you go lower than the last bid and stay ≥ 3?",
    ladder_start=R(6),
)

RATIONAL_HOLE = Card(
    key="rational_hole",
    title="The Rational Hole",
    set_text="S = { x ∈ ℚ : x > 0 and x² < 2 }",
    listing="1,  7/5,  141/100,  1414/1000,  …   — rationals only, no √ allowed",
    chapter=3,
    universe="ℚ", allow_sqrt=False,
    sup=Num.sqrt(2), has_max=False,
    terms=_sqrt2_below,
    sup_proof=("In ℝ, sup S = √2. But √2 is irrational, so inside ℚ the set S has NO least "
               "upper bound: for any rational upper bound b, the Newton step (b + 2/b)/2 is a "
               "smaller rational upper bound."),
    max_text=("No maximum, and — inside ℚ — no supremum either. This is why we need ℝ: the "
              "Least-Upper-Bound property says every non-empty set of reals that is bounded "
              "above has a supremum IN ℝ. ℚ fails this property."),
    hint="Rational bids only. Can anyone ever name the LEAST rational upper bound?",
    interval=(0.0, math.sqrt(2), False, False), n_draw=0, dense_rationals_only=True,
    ladder_start=R(3),
)

ALL_CARDS = [
    FINITE_HAND, RECIPROCALS, CLOSED_INTERVAL, ZIGZAG, CLOSED_ROOT,
    CREEPING, OPEN_INTERVAL, HALFWAY, ZIGZAG2, OPEN_ROOT,
    LONELY, ALMOST_THREE, RATIONAL_HOLE,
]

CHAPTERS = {
    1: {
        "name": "Chapter 1 — Peaks You Can Stand On",
        "goal": "The supremum exists AND belongs to the set, so it is also the maximum.",
        "mode": "auction",
        "cards": [FINITE_HAND, RECIPROCALS, ZIGZAG, CLOSED_INTERVAL, CLOSED_ROOT],
    },
    2: {
        "name": "Chapter 2 — Peaks You Can't Reach",
        "goal": "The supremum exists but is NOT in the set, so there is no maximum.",
        "mode": "auction",
        "cards": [CREEPING, OPEN_INTERVAL, HALFWAY, ZIGZAG2, OPEN_ROOT],
    },
    3: {
        "name": "Chapter 3 — How Many Upper Bounds?",
        "goal": ("A bounded set has infinitely many upper bounds; the supremum is the least "
                 "of them. In ℚ, a least one may not exist."),
        "mode": "ladder",
        "cards": [LONELY, ALMOST_THREE, CLOSED_ROOT, RATIONAL_HOLE],
    },
}
