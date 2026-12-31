"""Joint discrete wind weighting for the v0.7 synthetic comfort checks."""

import json
import math
from dataclasses import dataclass
from fractions import Fraction

from audit import ROOT

SPEC = json.loads((ROOT / "experiments/protocol_07.json").read_text())
THRESHOLD = SPEC["threshold_m_s"]
EDGES = tuple(Fraction(v) / 100 for v in SPEC["grade_edges_percent"])


@dataclass(frozen=True)
class Bin:
    direction: float | None
    speed: float
    hours: int


@dataclass(frozen=True)
class Counts:
    total: int
    calm: int
    unresolved: int
    exceed: int

    @property
    def resolved_wind(self):
        return self.total - self.calm - self.unresolved

    @property
    def bounds(self):
        return (
            Fraction(self.exceed, self.total),
            Fraction(self.exceed + self.unresolved, self.total),
        )

    @property
    def probability(self):
        return None if self.unresolved else self.bounds[0]

    @property
    def fixture_grade(self):
        p = self.probability
        if p is None:
            return None
        # The last boundary is inclusive in D.
        return "E" if p > EDGES[-1] else "ABCD"[sum(p >= edge for edge in EDGES[:-1])]


def nonnegative(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def heading(d):
    return nonnegative(d) and d < 360


def evaluate(bins, gains):
    """Count all hours, retaining unresolved non-calm sectors in both bounds."""
    for d, k in gains.items():
        if not heading(d) or not nonnegative(k):
            raise ValueError("Invalid directional response")
    total = calm = unresolved = exceed = 0
    for b in bins:
        if type(b.hours) is not int or b.hours < 0 or not nonnegative(b.speed):
            raise ValueError("Invalid hours or reference speed")
        total += b.hours
        if b.speed == 0:
            if b.direction is not None:
                raise ValueError("Calms must be directionless")
            calm += b.hours
        elif not heading(b.direction):
            raise ValueError("Wind needs a heading in [0, 360)")
        elif b.direction not in gains:
            unresolved += b.hours
        elif gains[b.direction] * b.speed > THRESHOLD:
            exceed += b.hours
    if not total:
        raise ValueError("Empty climate")
    return Counts(total, calm, unresolved, exceed)


def fixture(fast_first):
    """Vary the association of speed with direction while fixing both marginals."""
    s = SPEC
    first, second = s["paired_angles_deg"]
    fast = {first: fast_first, second: s["fast_hours_total"] - fast_first}
    bins = [Bin(None, 0, s["calm_hours"])]
    gains = {}
    for i in range(s["sector_count"]):
        d = 360 * i / s["sector_count"]
        gains[d] = s["first_sector_gain"] if d == first else s["other_gain"]
        if d in fast:
            bins.append(Bin(d, s["slow_m_s"], s["hours_per_paired_sector"] - fast[d]))
            bins.append(Bin(d, s["fast_m_s"], fast[d]))
        else:
            bins.append(Bin(d, s["slow_m_s"], s["other_sector_hours"]))
    return bins, gains
