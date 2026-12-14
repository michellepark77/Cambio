"""
exact.py -- exact real numbers for Supremum Cambio.

Every number the game compares is either
    * a rational number q            (stored as fractions.Fraction), or
    * a square root  sqrt(k)         (k a positive rational that is NOT a perfect square).

All comparisons are done EXACTLY (no floating point).  Floats are only used to
draw pictures on the number line.

Why bother?  The whole game is about the difference between "<" and "<=".
A floating-point comparison would happily tell you that 0.1 + 0.2 > 0.3 or
that 1 - 1e-20 == 1, which is exactly the kind of mistake real analysis is
designed to prevent.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction
from functools import total_ordering


def _is_square_int(n: int) -> bool:
    if n < 0:
        return False
    r = math.isqrt(n)
    return r * r == n


def _rational_sqrt(k: Fraction):
    """Return sqrt(k) as a Fraction if it is rational, else None."""
    k = Fraction(k)
    if k < 0:
        return None
    if _is_square_int(k.numerator) and _is_square_int(k.denominator):
        return Fraction(math.isqrt(k.numerator), math.isqrt(k.denominator))
    return None


@total_ordering
class Num:
    """An exact number: rational, or sqrt(k) for a positive rational k."""

    __slots__ = ("q", "rad")

    def __init__(self, q=None, rad=None):
        # Exactly one of q / rad is set.
        self.q = None if q is None else Fraction(q)
        self.rad = None if rad is None else Fraction(rad)

    # ---- constructors -------------------------------------------------
    @staticmethod
    def rat(x) -> "Num":
        return Num(q=Fraction(x))

    @staticmethod
    def sqrt(k) -> "Num":
        k = Fraction(k)
        if k < 0:
            raise ValueError("sqrt of a negative number is not a real number")
        r = _rational_sqrt(k)
        if r is not None:          # sqrt(9/4) is just the rational 3/2
            return Num(q=r)
        return Num(rad=k)

    # ---- properties -----------------------------------------------------
    @property
    def is_rational(self) -> bool:
        return self.q is not None

    # ---- exact comparison -------------------------------------------------
    def _cmp(self, other: "Num") -> int:
        other = as_num(other)
        a, b = self, other
        if a.is_rational and b.is_rational:
            return (a.q > b.q) - (a.q < b.q)
        if a.is_rational and not b.is_rational:
            return -b._cmp(a)
        if not a.is_rational and b.is_rational:
            # compare sqrt(k) with q, k > 0 and not a square, so never equal
            q = b.q
            if q < 0:
                return 1
            return 1 if a.rad > q * q else -1
        # both square roots
        return (a.rad > b.rad) - (a.rad < b.rad)

    def __eq__(self, other):
        try:
            return self._cmp(other) == 0
        except TypeError:
            return NotImplemented

    def __lt__(self, other):
        return self._cmp(other) < 0

    def __hash__(self):
        return hash(("q", self.q)) if self.is_rational else hash(("r", self.rad))

    # ---- conversions ---------------------------------------------------
    def __float__(self):
        if self.is_rational:
            return float(self.q)
        return math.sqrt(float(self.rad))

    def __str__(self):
        if self.is_rational:
            return fmt_fraction(self.q)
        return f"√{fmt_fraction(self.rad)}" if self.rad.denominator == 1 else f"√({fmt_fraction(self.rad)})"

    def __repr__(self):
        return f"Num({self})"


def as_num(x) -> Num:
    if isinstance(x, Num):
        return x
    if isinstance(x, (int, Fraction)):
        return Num.rat(x)
    raise TypeError(f"cannot compare Num with {type(x).__name__}")


def fmt_fraction(f: Fraction, max_len: int = 40) -> str:
    """Pretty-print a Fraction, abbreviating giant numerators/denominators."""
    f = Fraction(f)
    s = str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"
    if len(s) <= max_len:
        return s
    # Too long to read: show a decimal approximation, clearly marked.
    return f"≈{float(f):.12g} (exact fraction with {len(str(f.denominator))}-digit denominator)"


# ---------------------------------------------------------------------------
# Parsing what a player types
# ---------------------------------------------------------------------------
_SQRT_RE = re.compile(r"^(?:sqrt|√)\s*\(?\s*([^()]+?)\s*\)?$", re.IGNORECASE)


class BidError(ValueError):
    pass


def parse_bid(text: str, allow_sqrt: bool = True) -> Num:
    """
    Accepts:  7/2   3.5   -2   1e-3   0.999999   sqrt(2)   √2   sqrt(9/4)
    Rejects:  anything else (inf, nan, expressions, blanks).
    """
    t = (text or "").strip().replace(" ", "")
    if not t:
        raise BidError("Type a number, e.g. 3/2, 0.75 or sqrt(2).")
    m = _SQRT_RE.match(t)
    if m:
        if not allow_sqrt:
            raise BidError("This card lives in Q (the rationals): √ bids are not allowed. "
                           "Use a fraction or decimal.")
        inner = _parse_rational(m.group(1))
        if inner < 0:
            raise BidError("√ of a negative number is not real.")
        return Num.sqrt(inner)
    return Num.rat(_parse_rational(t))


def _parse_rational(t: str) -> Fraction:
    low = t.lower()
    if any(w in low for w in ("inf", "nan")):
        raise BidError("Infinity is not a real number, so it cannot be an upper bound.")
    try:
        if "/" in t:
            a, b = t.split("/", 1)
            val = Fraction(Fraction(a), Fraction(b))
        else:
            val = Fraction(t)
    except (ValueError, ZeroDivisionError):
        raise BidError(f"'{t}' is not a number I understand. Try 3/2, 0.75 or sqrt(2).")
    if abs(val.numerator) > 10**60 or val.denominator > 10**60:
        raise BidError("That number is too big to be useful. Keep it under 60 digits.")
    return val


# ---------------------------------------------------------------------------
# Small helpers used by the game
# ---------------------------------------------------------------------------
def midpoint(a: Num, b: Num) -> Num | None:
    """Midpoint of two rationals (None if either is irrational)."""
    if a.is_rational and b.is_rational:
        return Num.rat((a.q + b.q) / 2)
    return None


def rational_between(lo: Num, hi: Num) -> Num:
    """
    Return a RATIONAL r with lo < r < hi (requires lo < hi).
    This is the density of Q in R, done constructively: shrink the step
    1/2^k until some multiple of it fits strictly between lo and hi.
    """
    if not lo < hi:
        raise ValueError("need lo < hi")
    m = midpoint(lo, hi)
    if m is not None:
        return m
    k = 1
    while True:
        step = Fraction(1, 2**k)
        # floor(lo/step)*step <= lo < floor(lo/step)*step + step
        r = _floor_multiple(lo, step) + step
        if not Num.rat(r) > lo:          # lo itself was a multiple of step
            r += step
        if Num.rat(r) < hi:
            return Num.rat(r)
        k += 1


def _floor_multiple(x: Num, step: Fraction) -> Fraction:
    """Exact floor(x/step)*step for x rational or sqrt."""
    if x.is_rational:
        return Fraction(math.floor(x.q / step)) * step
    # x = sqrt(k): floor(sqrt(k)/step) = isqrt(floor(k/step^2)) (k/step^2 may be fractional)
    n = math.isqrt(math.floor(x.rad / (step * step)))
    return Fraction(n) * step
