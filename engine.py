"""
engine.py -- the rules of Supremum Cambio, independent of any user interface.

Two game modes:

  AUCTION  (Chapters 1 and 2, Free Play)
      Every player secretly bids an upper bound b for the set S and calls
      "S has a maximum: YES / NO".  Then all bids are revealed and scored.

  BOUND LADDER  (Chapter 3)
      Players take turns naming upper bounds, each STRICTLY LOWER than the
      last valid one.  Name a non-upper-bound and you fall off the ladder.
      Name the supremum itself and nobody can ever go lower.

Both GUI (gui.py) and text (cli.py) front-ends call into this module.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional

from deck import Card
from exact import Num, _floor_multiple, rational_between

# ---- scoring constants (also documented in RULES.md) ----------------------
INVALID_BID = -1        # auction: your bid is not an upper bound
LOWEST_VALID = 3        # auction: lowest valid bid (shared on ties)
EXACT_SUP = 2           # auction: your bid IS the supremum (on top of LOWEST_VALID)
MAX_CALL = 1            # auction: correct YES/NO call on "does S have a maximum?"

LADDER_STEP = 1         # ladder: a valid, strictly lower upper bound
LADDER_LUB = 3          # ladder: you named the supremum (ladder ends)
LADDER_FALL = -2        # ladder: you named something that is not an upper bound
LADDER_MAX_STEPS = 10   # ladder ends after this many valid steps


@dataclass
class Player:
    name: str
    is_bot: bool = False
    style: str = "human"     # "human", "cautious", "sharp"
    score: int = 0


# ===========================================================================
# AUCTION
# ===========================================================================
@dataclass
class BidOutcome:
    player: Player
    bid: Num
    claims_max: bool
    valid: bool
    witness: Optional[tuple] = None          # (n, s_n) proving the bid is too low
    lowest: bool = False
    exact_sup: bool = False
    max_correct: bool = False
    smaller_bound: Optional[Num] = None      # a valid bound below this one, if any
    points: int = 0
    notes: list = field(default_factory=list)


@dataclass
class AuctionResult:
    card: Card
    outcomes: list
    lowest_valid: Optional[Num]


def resolve_auction(card: Card, bids: list) -> AuctionResult:
    """
    bids: list of (Player, Num bid, bool claims_max).
    Scores are added to the Player objects.
    """
    outcomes = []
    for player, bid, claims_max in bids:
        valid = card.is_upper_bound(bid)
        o = BidOutcome(player=player, bid=bid, claims_max=claims_max, valid=valid)
        if not valid:
            o.witness = card.witness(bid)
            o.points += INVALID_BID
            o.notes.append(f"{INVALID_BID} not an upper bound")
        else:
            o.exact_sup = (bid == card.sup)
            o.smaller_bound = card.smaller_upper_bound(bid)
        o.max_correct = (claims_max == card.has_max)
        if o.max_correct:
            o.points += MAX_CALL
            o.notes.append(f"+{MAX_CALL} correct max call")
        outcomes.append(o)

    valid_bids = [o.bid for o in outcomes if o.valid]
    lowest = min(valid_bids) if valid_bids else None
    for o in outcomes:
        if o.valid and o.bid == lowest:
            o.lowest = True
            o.points += LOWEST_VALID
            o.notes.append(f"+{LOWEST_VALID} lowest valid bound")
            if o.exact_sup:
                o.points += EXACT_SUP
                o.notes.append(f"+{EXACT_SUP} exact supremum")
        o.player.score += o.points
    return AuctionResult(card=card, outcomes=outcomes, lowest_valid=lowest)


def describe_witness(card: Card, bid: Num, witness) -> str:
    if witness is None:
        return ""
    if witness[0] == "too far":
        return (f"{bid} < sup S, so some element of S exceeds it — but that element is too far "
                f"along the sequence for the computer to display. (It exists by the "
                f"Archimedean property; see MATH.md, Limitations.)")
    n, s = witness
    if card.key in ("finite",):
        return f"Counterexample: {s} ∈ S and {s} > {bid}."
    return f"Counterexample: the element s_{n} = {s} is in S and {s} > {bid}."


# ===========================================================================
# BOUND LADDER
# ===========================================================================
@dataclass
class LadderEvent:
    player: Player
    bid: Optional[Num]
    kind: str             # "step", "lub", "fall", "fold", "rejected"
    message: str
    points: int = 0


class Ladder:
    def __init__(self, card: Card, players: list, max_steps: int = LADDER_MAX_STEPS):
        self.card = card
        self.players = players
        self.active = list(players)
        self.ceiling: Num = card.ladder_start           # current lowest valid upper bound
        self.bounds_named = [card.ladder_start]         # every valid upper bound seen
        self.history: list[LadderEvent] = []
        self.turn = 0
        self.steps = 0
        self.max_steps = max_steps
        self.finished = False
        self.end_reason = ""

    @property
    def current(self) -> Optional[Player]:
        if self.finished or not self.active:
            return None
        return self.active[self.turn % len(self.active)]

    def _advance(self, removed: bool = False):
        if not self.active:
            return
        if not removed:
            self.turn = (self.turn + 1) % len(self.active)
        else:
            self.turn = self.turn % len(self.active)

    def submit(self, bid: Num) -> LadderEvent:
        p = self.current
        assert p is not None, "ladder is over"
        card = self.card
        if not bid < self.ceiling:
            ev = LadderEvent(p, bid, "rejected",
                             f"{bid} is not lower than the current ceiling {self.ceiling}. "
                             f"Ladder bids must go strictly DOWN. Try again.")
            return ev   # turn not used
        if not card.is_upper_bound(bid):
            w = card.witness(bid)
            p.score += LADDER_FALL
            self.active.remove(p)
            ev = LadderEvent(p, bid, "fall",
                             f"{p.name} bid {bid} and FELL OFF the ladder. "
                             + describe_witness(card, bid, w), LADDER_FALL)
            self.history.append(ev)
            self._advance(removed=True)
            self._check_end()
            return ev
        # valid and lower
        self.ceiling = bid
        self.bounds_named.append(bid)
        self.steps += 1
        p.score += LADDER_STEP
        if bid == card.sup:
            p.score += LADDER_LUB
            ev = LadderEvent(p, bid, "lub",
                             f"{p.name} named {bid} = sup S! Any lower number has an element of S "
                             f"above it, so NOBODY can go lower. Ladder over.",
                             LADDER_STEP + LADDER_LUB)
            self.history.append(ev)
            self.finished = True
            self.end_reason = "lub"
            return ev
        ev = LadderEvent(p, bid, "step",
                         f"{p.name} stepped down to {bid}. Still an upper bound.", LADDER_STEP)
        self.history.append(ev)
        self._advance()
        self._check_end()
        return ev

    def fold(self) -> LadderEvent:
        p = self.current
        assert p is not None
        self.active.remove(p)
        ev = LadderEvent(p, None, "fold", f"{p.name} steps off the ladder (no penalty).")
        self.history.append(ev)
        self._advance(removed=True)
        self._check_end()
        return ev

    def _check_end(self):
        if self.finished:
            return
        if not self.active:
            self.finished, self.end_reason = True, "empty"
        elif self.steps >= self.max_steps:
            self.finished, self.end_reason = True, "steps"

    def summary(self) -> str:
        c = self.card
        k = len(self.bounds_named)
        lines = [f"Upper bounds named on this ladder: {k}  —  " +
                 ", ".join(str(b) for b in self.bounds_named[:12]) + (" …" if k > 12 else "")]
        if self.end_reason == "lub":
            lines.append(f"The ladder hit sup S = {c.sup}, the LEAST upper bound. The set of all upper "
                         f"bounds is [{c.sup}, ∞): infinitely many, but with a smallest element.")
        else:
            gap = c.smaller_upper_bound(self.ceiling)
            if c.sup_in_universe:
                lines.append(f"The ladder stopped at {self.ceiling}, but it could have kept going: "
                             f"{gap} is a smaller upper bound, and so on forever — until you hit "
                             f"sup S = {c.sup}. Upper bounds of S: [{c.sup}, ∞).")
            else:
                lines.append(f"The ladder stopped at {self.ceiling}. In ℚ it can NEVER end with a winner: "
                             f"{gap} is a smaller rational upper bound (Newton step), and there is "
                             f"always another. The rational upper bounds have no least element — ℚ "
                             f"lacks the Least-Upper-Bound property. In ℝ the answer is √2.")
        return "\n".join(lines)


# ===========================================================================
# BOTS
# ===========================================================================
def _below_sup(card: Card) -> Num:
    """A rational number slightly below sup S (a tempting but invalid bid)."""
    s = card.sup
    if s.is_rational:
        return Num.rat(s.q - Fraction(1, 100))
    return Num.rat(_floor_multiple(s, Fraction(1, 100)))


def bot_auction_bid(card: Card, player: Player, rng: random.Random):
    s = card.sup
    if player.style == "sharp":
        r = rng.random()
        if r < 0.55 and (card.allow_sqrt or s.is_rational):
            bid = s
        elif r < 0.75:
            bid = _below_sup(card)              # gambles and gets punished
        else:
            bid = rational_between(s, Num.rat(_floor_multiple(s, Fraction(1)) + 1))
        claim = card.has_max if rng.random() < 0.8 else not card.has_max
    else:  # cautious: always safe, rarely sharp
        bid = Num.rat(_floor_multiple(s, Fraction(1, 2)) + Fraction(1, 2))
        if bid == s:
            bid = Num.rat(bid.q + Fraction(1, 2))
        claim = card.has_max if rng.random() < 0.65 else not card.has_max
    return bid, claim


def bot_ladder_move(ladder: Ladder, player: Player, rng: random.Random):
    """Return a Num to bid, or None to fold."""
    card, s, c = ladder.card, ladder.card.sup, ladder.ceiling
    if player.style == "sharp":
        r = rng.random()
        if r < 0.3 and (card.allow_sqrt or s.is_rational):
            return s
        if r < 0.42:
            b = _below_sup(card)
            return b if b < c else None
        return card.smaller_upper_bound(c)
    # cautious: small safe steps; folds when the gap gets tiny
    if float(c) - float(s) < 0.01:
        return None
    nb = card.smaller_upper_bound(c)          # between sup and ceiling
    if nb is None:
        return None
    # creep: go only a quarter of the way down when both ends are rational
    if c.is_rational and nb.is_rational:
        q = c.q - (c.q - nb.q) / 2
        cand = Num.rat(q)
        if card.is_upper_bound(cand) and cand < c:
            return cand
    return nb
