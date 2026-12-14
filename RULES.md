# Supremum Cambio — Complete Rules

## Vocabulary

Let S be a non-empty set of real numbers (or of rational numbers, when the card says the universe is ℚ).

* **Upper bound.** A number b is an upper bound of S if s ≤ b for every s in S.
* **Supremum (least upper bound), sup S.** An upper bound u of S such that no number smaller than u is an upper bound. Equivalently:
  (i) s ≤ u for all s ∈ S, and (ii) for every b < u there is some s ∈ S with s > b.
* **Maximum, max S.** An element m that is in S and is an upper bound of S. If S has a maximum, then max S = sup S.

## Components

* **Set cards.** Each card describes one set S: a formula, its first few elements, and its universe (ℝ or ℚ).
* **Players.** 1–4 human players (pass-and-play on one computer), plus optional bots:
  * *Sharp Sofia*: usually bids the exact supremum, but sometimes gambles just below it.
  * *Cautious Carl*: always bids a safe upper bound a little above the supremum.
* **Bids.** A bid is an exact number: an integer (`2`), fraction (`7/2`), terminating decimal (`0.999`, `1e-3`) or square root (`sqrt(2)` or `√2`). Square-root bids are not allowed on ℚ cards. Decimals are read exactly, so `0.999` means 999/1000 and not a rounded float.

## Mode 1: The Auction (Chapters 1 and 2, Free Play)

Each card is one round.

1. **Reveal the card.** Everyone may study the set, the first few elements and the number line. Any player may press *hint*.
2. **Secret bids.** Each human player, in turn and without the others watching, enters
   a. a bid b, their claimed upper bound for S, and
   b. a **maximum call**: YES ("S has a maximum") or NO ("S has no maximum").
   Bots bid after the humans.
3. **Reveal and judge.** All bids are revealed together. For each bid the game decides exactly whether b is an upper bound of S:
   * **Valid** if b ≥ sup S.
   * **Invalid** if b < sup S. The game then shows a **counterexample**: a specific element sₙ ∈ S with sₙ > b.
4. **Score.**

   | Event | Points |
   |---|---|
   | Your bid is not an upper bound | −1 |
   | Your bid is the lowest valid bid (ties share the full reward) | +3 |
   | Your lowest valid bid is exactly sup S | +2 more |
   | Your maximum call (YES/NO) is correct | +1 |

   An exact-supremum bid with a correct call therefore earns 3 + 2 + 1 = 6 points.
5. **Debrief.** The game reveals sup S, shades the ray of all upper bounds [sup S, ∞), and says whether sup S is in S. For every valid bid above sup S it shows a smaller upper bound that would also have worked. The zoom buttons (×10, ×1,000, ×1,000,000) magnify the number line around sup S.

## Mode 2: The Bound Ladder (Chapter 3)

Each card is one ladder.

1. The **ceiling** starts at a number that is certainly an upper bound (for example 4).
2. Players take turns in seating order. On your turn you either
   * **step down**: name a number b strictly less than the current ceiling, or
   * **step off** (fold): leave this ladder with no penalty.
3. A step-down bid that is not lower than the ceiling is rejected, and you try again (no penalty).
4. If b is lower than the ceiling:
   * **b is an upper bound:** b becomes the new ceiling. +1 point.
   * **b is exactly sup S:** +1 point, +3 bonus, and **the ladder ends immediately**, since no smaller upper bound exists.
   * **b is not an upper bound:** you fall off the ladder (−2 points) and the game shows a counterexample sₙ > b.
5. The ladder also ends when every player has fallen off or stepped off, or after **10 valid steps**.
6. **Debrief.** The game lists every upper bound named, shows the ray [sup S, ∞), and, if the ladder stopped above sup S, gives an even smaller upper bound to show the ladder could have gone on.

## Chapters

| Chapter | Mode | Cards | Lesson |
|---|---|---|---|
| 1. Peaks You Can Stand On | Auction | Finite Hand, Reciprocals, Zig-Zag, Closed Interval, Closed Root | The supremum exists **and is a maximum** |
| 2. Peaks You Can't Reach | Auction | Creeping Up, Open Interval, Halfway Home, Zig-Zag II, Open Root | The supremum exists but is **not** a maximum |
| 3. How Many Upper Bounds? | Ladder | Lonely Point, Almost Three, Closed Root, The Rational Hole | There are **infinitely many** upper bounds; sup is the least one; ℚ can lack one |

**Free Play** deals 6 random cards from all 13 in Auction mode. Scores carry over between chapters until you return to the menu with different players.

## Winning

Whoever has the most points at the end of a chapter wins it. Over a full game (Chapters 1, 2 and 3 in a row), the highest total wins.
