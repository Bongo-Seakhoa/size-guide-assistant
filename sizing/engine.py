"""
Sizing recommendation engine.

Given a user's measurements and a target chart (either from the brand
registry or parsed from a product page), produce a ranked list of sizes
with confidence scores, plus conversions into every major sizing system.
"""

# Author: Bongo Seakhoa
# Email: Bongokosa@gmail.com

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import charts


def _round_half_away(x: float) -> int:
    """Round to nearest int, ties away from zero.

    Python's built-in ``round`` uses banker's rounding, so ``round(0.5)``
    is ``0``. That silently drops every half-step shoe bias (e.g. Shein
    shoes' baseline +0.5) because ``int(round(0.5)) == 0``. We need 0.5
    to push exactly one row, matching the "half a US size" semantics
    used in BRAND_FIT_BIAS.
    """
    if x > 0:
        return int(math.floor(x + 0.5))
    if x < 0:
        return -int(math.floor(-x + 0.5))
    return 0

# Measurements that matter most per category, with weights. Weights sum
# roughly to 1.0 so the resulting score is interpretable as 0–100%.
CATEGORY_WEIGHTS = {
    "tops": {
        "bust":       0.45,
        "shoulder":   0.20,
        "waist":      0.20,
        "arm_length": 0.15,
    },
    "dresses": {
        "bust":  0.40,
        "waist": 0.30,
        "hip":   0.30,
    },
    "outerwear": {
        "bust":       0.35,
        "shoulder":   0.25,
        "arm_length": 0.20,
        "waist":      0.20,
    },
    "bottoms": {
        "waist":  0.40,
        "hip":    0.35,
        "thigh":  0.15,
        "inseam": 0.10,
    },
    "underwear": {
        "waist": 0.45,
        "hip":   0.55,
    },
    # Men's charts use "chest" as the key instead of "bust". _score_size()
    # uses FIELD_ALIASES below so looking up "bust" on a men's chart
    # transparently falls through to "chest".
}

# When a scoring field isn't on the chart under its primary name, try
# these aliases. The map is symmetric so women's charts keyed by "bust"
# work for unisex items too.
FIELD_ALIASES = {
    "bust":  ["chest"],
    "chest": ["bust"],
}

# ---------------------------------------------------------------------------
# Per-(category, field) asymmetric fit penalties.
#
# Each entry is (loose_penalty, tight_penalty). The default is (0.6, 1.2),
# meaning "too tight" hurts a size's score about twice as much as "too
# loose". For *bottoms* this default is wrong: a slightly tight waist on
# men's pants is fixable with a belt or a 1cm waistband stretch, while a
# loose seat or a too-narrow thigh is not. We invert the asymmetry on
# the waist axis for bottoms specifically, and tighten the hip/thigh
# penalties so a baggy seat actually loses points.
#
#   * user's value BELOW the chart's lower bound -> garment is LARGER than
#                                                   the user -> "loose" ->
#                                                   loose_penalty applies
#   * user's value ABOVE the chart's upper bound -> garment is SMALLER than
#                                                   the user -> "tight" ->
#                                                   tight_penalty applies
# A higher penalty = score drops faster as you move further out of range.
# ---------------------------------------------------------------------------

DEFAULT_FIT_PENALTY = (0.6, 1.2)

FIT_PENALTIES: Dict[str, Dict[str, Tuple[float, float]]] = {
    "tops": {
        "bust":       (0.6, 1.3),    # tight bust hurts more than loose
        "shoulder":   (0.5, 1.5),    # narrow shoulder seam = pinching, very bad
        "waist":      (0.4, 0.8),    # most tops are forgiving on the waist
        "arm_length": (0.4, 0.9),    # short sleeves can be rolled up; long is fine
    },
    "dresses": {
        "bust":  (0.6, 1.4),         # tight bust on a dress is unwearable
        "waist": (0.5, 1.1),
        "hip":   (0.7, 1.5),         # tight hip on a dress = won't slide on
    },
    "outerwear": {
        "bust":       (0.5, 1.0),    # need room over base layers
        "shoulder":   (0.4, 1.5),    # tight shoulder on a coat ruins it
        "arm_length": (0.4, 1.0),
        "waist":      (0.4, 0.8),
    },
    "bottoms": {
        # ---- The big asymmetric one ----
        # Belt-friendly: a slightly loose waist is fixable, a slightly
        # tight waist on stretch pants is also fixable. Both penalties
        # are GENTLE compared to the default.
        "waist":  (0.45, 0.55),
        # Hip and thigh must actually fit the body: too small is
        # unwearable, too big is baggy and ugly. Penalize both halves
        # but tight much more than loose.
        "hip":    (0.85, 1.6),
        "thigh":  (0.7, 1.6),
        # Inseam: short = high-water (very visible), long = bunches at
        # the ankle (acceptable, easy to hem).
        "inseam": (0.3, 1.4),
    },
    "underwear": {
        "waist": (0.6, 1.4),
        "hip":   (0.6, 1.6),
    },
}


# ---------------------------------------------------------------------------
# Per-(category, field) measurement-source overrides.
#
# When the user has supplied a more specific body measurement for a given
# category, prefer it over the chart's nominal field. The classic case:
# bottoms should be scored against `low_waist` (the iliac-crest / jean
# waistband line) rather than the natural waist, because that's where the
# pants actually sit on the body. The natural waist is correct for tops
# and dresses, so this override is intentionally narrow.
# ---------------------------------------------------------------------------

CATEGORY_FIELD_SOURCES: Dict[str, Dict[str, str]] = {
    "bottoms": {"waist": "low_waist"},
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class Measurements:
    """A single person's body measurements in centimeters."""

    gender: str = "women"                  # "women" or "men"

    # Torso
    bust: Optional[float] = None           # women
    chest: Optional[float] = None          # men (also populated for women to allow unisex items)
    underbust: Optional[float] = None
    waist: Optional[float] = None          # natural waist (narrowest, just above the navel)
    low_waist: Optional[float] = None      # iliac-crest / jean-waistband line (optional)
    hip: Optional[float] = None
    shoulder: Optional[float] = None
    neck: Optional[float] = None
    arm_length: Optional[float] = None

    # Legs
    inseam: Optional[float] = None
    outseam: Optional[float] = None
    thigh: Optional[float] = None

    # Overall
    height: Optional[float] = None
    weight: Optional[float] = None         # kg

    # Feet
    foot_length: Optional[float] = None    # longest toe to heel
    foot_width: Optional[float] = None     # widest point of the ball of the foot

    def get(self, key: str) -> Optional[float]:
        # Let "bust" on a men's chart read from chest, and vice versa.
        if key == "bust" and self.bust is None and self.chest is not None:
            return self.chest
        if key == "chest" and self.chest is None and self.bust is not None:
            return self.bust
        return getattr(self, key, None)


@dataclass
class SizeMatch:
    size: str
    score: float                           # 0–1, where 1 is a perfect match
    raw_score: float                       # before brand bias
    fit_notes: List[str] = field(default_factory=list)

    def as_dict(self):
        return {
            "size": self.size,
            "score": round(self.score, 3),
            "raw_score": round(self.raw_score, 3),
            "fit_notes": self.fit_notes,
        }


@dataclass
class Recommendation:
    category: str
    brand: str
    best_size: str
    confidence: float
    fit_verdict: str                       # "true to size" / "runs small" / "runs large"
    all_matches: List[SizeMatch]
    conversions: Dict[str, str]
    explanation: List[str]

    def as_dict(self):
        return {
            "category": self.category,
            "brand": self.brand,
            "best_size": self.best_size,
            "confidence": round(self.confidence, 3),
            "fit_verdict": self.fit_verdict,
            "all_matches": [m.as_dict() for m in self.all_matches],
            "conversions": self.conversions,
            "explanation": self.explanation,
        }


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def _score_measurement(
    value: float,
    rng: Tuple[float, float],
    loose_penalty: float = 0.6,
    tight_penalty: float = 1.2,
) -> Tuple[float, str]:
    """Score one measurement against one (min, max) range.

    Returns (score, note). Scores above 1.0 are clamped. The penalties
    are passed in per-(category, field) so the engine can make different
    trade-offs for different garment types, e.g. a tight waist on jeans
    is belt-fixable, but a tight shoulder on a coat is not.

    ``loose_penalty`` applies when the user is *under* the lower bound
    (garment is bigger than them). ``tight_penalty`` applies when the
    user is *over* the upper bound (garment is smaller than them).
    """
    lo, hi = rng
    width = max(hi - lo, 0.01)

    if lo <= value <= hi:
        # Inside range: give full credit, mild preference for being
        # nearer the upper bound (more room across the shoulders/bust).
        position = (value - lo) / width              # 0 at lo, 1 at hi
        comfort = 1.0 - abs(position - 0.55) * 0.10  # tiny bonus for 55%
        return comfort, "fits"

    if value < lo:
        # Garment too large.
        slack = lo - value
        score = max(0.0, 1.0 - (slack / width) * loose_penalty)
        if slack < width * 0.4:
            return score, "slightly loose"
        return score, "loose"

    # value > hi: garment too small / tight
    overflow = value - hi
    score = max(0.0, 1.0 - (overflow / width) * tight_penalty)
    if overflow < width * 0.3:
        return score, "slightly tight"
    if overflow < width * 0.7:
        return score, "tight"
    return score, "too small"


def _score_size(
    size_name: str,
    size_rules: Dict[str, Tuple[float, float]],
    m: Measurements,
    category: str,
) -> SizeMatch:
    weights = CATEGORY_WEIGHTS.get(category, CATEGORY_WEIGHTS["tops"])
    penalties = FIT_PENALTIES.get(category, {})
    sources = CATEGORY_FIELD_SOURCES.get(category, {})
    total_weight = 0.0
    weighted_score = 0.0
    notes: List[str] = []

    for field_name, weight in weights.items():
        # Look up the range on the chart, falling back through aliases
        # so e.g. "bust" reads from a men's chart's "chest" key.
        rng = size_rules.get(field_name)
        if rng is None:
            for alt in FIELD_ALIASES.get(field_name, []):
                rng = size_rules.get(alt)
                if rng is not None:
                    break

        # Per-category measurement-source override. For bottoms,
        # CATEGORY_FIELD_SOURCES says "score waist against the user's
        # low_waist instead of natural waist". If the override field is
        # missing on the user, fall back to the nominal field so we
        # never silently lose a measurement.
        source_field = sources.get(field_name)
        used_source: Optional[str] = None
        if source_field is not None:
            override_val = m.get(source_field)
            if override_val is not None:
                user_val = override_val
                used_source = source_field
            else:
                user_val = m.get(field_name)
        else:
            user_val = m.get(field_name)

        if rng is None or user_val is None:
            continue

        loose_p, tight_p = penalties.get(field_name, DEFAULT_FIT_PENALTY)
        s, note = _score_measurement(user_val, rng, loose_p, tight_p)
        weighted_score += s * weight
        total_weight += weight
        if note != "fits":
            label = field_name
            if used_source:
                label = f"{field_name} (using your {used_source.replace('_', ' ')})"
            notes.append(f"{label}: {note}")

    if total_weight == 0:
        return SizeMatch(size=size_name, score=0.0, raw_score=0.0,
                         fit_notes=["no relevant measurements provided"])

    raw = weighted_score / total_weight
    return SizeMatch(size=size_name, score=raw, raw_score=raw, fit_notes=notes)


# ---------------------------------------------------------------------------
# Bias application
# ---------------------------------------------------------------------------


def _apply_bias(matches: List[SizeMatch], size_order: List[str], bias_steps: float) -> List[SizeMatch]:
    """Shift scores so a biased brand ends up recommending a different size.

    Each size's score lands at float-position ``i + bias_steps`` and is
    split linearly between the two neighbouring integer indices. A bias
    of ``+0.8`` means "80% of the score moves one size up, 20% stays
    where it is"; a bias of ``-0.5`` means "50% moves one size down,
    50% stays". Off-the-edge mass is pinned to the nearest edge size;
    we explicitly do NOT double-count it the way a naive
    ``min(i+1, len-1)`` would (which used to inflate XXL on charts that
    lacked a 3XL row, breaking the bottoms recommendation), and for
    negative bias we clamp to index 0 rather than letting ``int(-0.5)``
    truncate toward zero (which silently turned a "runs large"
    adjustment into a no-op).
    """
    if not bias_steps:
        return matches

    score_map = {m.size: m.score for m in matches}
    shifted = {s: 0.0 for s in size_order}
    last = len(size_order) - 1

    for i, size in enumerate(size_order):
        base_score = score_map.get(size, 0.0)
        dest = i + bias_steps
        if dest <= 0:
            shifted[size_order[0]] += base_score
            continue
        if dest >= last:
            shifted[size_order[last]] += base_score
            continue
        lower = int(dest)                    # floor, since dest > 0 here
        upper = lower + 1
        frac = dest - lower                  # in [0, 1)
        shifted[size_order[lower]] += base_score * (1 - frac)
        shifted[size_order[upper]] += base_score * frac

    result = []
    for m in matches:
        m.score = min(1.0, shifted.get(m.size, m.score))
        result.append(m)
    return result


# ---------------------------------------------------------------------------
# Conversions
# ---------------------------------------------------------------------------


def _build_conversion(gender: str, letter_size: str, category: str) -> Dict[str, str]:
    """Look up the US/UK/EU/etc. equivalents of a letter size.

    Routes to a category-specific table so bottoms get waist-inch labels
    (e.g. "W34") and tops get chest/bust-inch labels (e.g. 42" chest),
    rather than the old single-table approach which accidentally used
    the men's chest-inch column for bottoms and underwear.
    """
    family = charts.CATEGORY_FAMILY.get(category, "tops")
    key = (gender, family)
    entry = charts.CONVERSION_TABLES.get(key)
    if not entry:
        # Fallback for any unexpected (gender, family) combo: use tops.
        entry = charts.CONVERSION_TABLES.get((gender, "tops"))
    if not entry:
        return {"letter": letter_size}

    table, headers = entry
    for row in table:
        if row[0] == letter_size:
            return dict(zip(headers, row))

    return {"letter": letter_size}


# ---------------------------------------------------------------------------
# Main recommend API
# ---------------------------------------------------------------------------


def recommend(
    measurements: Measurements,
    category: str,
    brand: str = "generic",
    custom_chart: Optional[Dict[str, Dict[str, Tuple[float, float]]]] = None,
    extra_bias: float = 0.0,
) -> Recommendation:
    """Produce a full recommendation for one clothing category.

    ``extra_bias`` is a product-level adjustment in "size steps" derived
    from fit notes on the product page ("runs small", "oversized", etc.).
    Positive values push the recommendation toward a larger size, negative
    toward a smaller size. When a product-specific ``custom_chart`` is
    given we skip the brand-level bias (the chart is already product-true)
    but the text-derived ``extra_bias`` is still applied.
    """

    chart = custom_chart or charts.get_chart(brand, measurements.gender, category)
    if not chart:
        return Recommendation(
            category=category, brand=brand, best_size="unknown",
            confidence=0.0, fit_verdict="unknown",
            all_matches=[], conversions={},
            explanation=[f"No chart available for {brand}/{measurements.gender}/{category}."],
        )

    # --- Finding #7: reject when no relevant measurement is available ---
    weights = CATEGORY_WEIGHTS.get(category, CATEGORY_WEIGHTS["tops"])
    relevant_keys = set(weights.keys())
    for key in list(relevant_keys):
        for alt in FIELD_ALIASES.get(key, []):
            relevant_keys.add(alt)
    # Category-specific source overrides count as relevant inputs too.
    # Bottoms, for example, scores against low_waist when it is present,
    # so a user who fills in ONLY low_waist should still qualify.
    for source_field in CATEGORY_FIELD_SOURCES.get(category, {}).values():
        relevant_keys.add(source_field)
    if not any(measurements.get(k) is not None for k in relevant_keys):
        return Recommendation(
            category=category, brand=brand, best_size="insufficient_data",
            confidence=0.0, fit_verdict="insufficient data",
            all_matches=[], conversions={},
            explanation=[
                f"Cannot score {category} without at least one of: "
                + ", ".join(sorted(weights.keys())) + ".",
                "Please fill in your measurements on the Profile tab.",
            ],
        )

    size_order = list(chart.keys())
    raw_matches = [_score_size(s, chart[s], measurements, category) for s in size_order]

    # Build up the total bias that will be applied to the scores:
    #   * brand bias only when using a brand-level chart (never on a
    #     product-specific chart, which already reflects garment reality)
    #   * product text bias ("runs small", etc.) is always applied
    brand_bias = charts.get_bias(brand, category) if custom_chart is None else 0.0

    # If the user supplied a more specific measurement source for this
    # category (e.g. low_waist for bottoms), the user input and the chart
    # are now aligned at the same anatomical landmark, so the empirical
    # "users undermeasure on natural waist" component of the brand bias
    # is no longer needed. Halve the brand bias in that case.
    sources = CATEGORY_FIELD_SOURCES.get(category, {})
    override_in_use = any(
        source_field and measurements.get(source_field) is not None
        for source_field in sources.values()
    )
    if override_in_use and brand_bias:
        brand_bias *= 0.5

    total_bias = brand_bias + extra_bias

    if total_bias:
        biased = _apply_bias(list(raw_matches), size_order, total_bias)
    else:
        biased = raw_matches

    # Rank and pick the winner.
    ranked = sorted(biased, key=lambda x: x.score, reverse=True)
    best = ranked[0]

    # Apply BMI-based tiebreaker if the top two sizes are very close AND
    # we have height+weight. See _tiebreak_by_bmi() for rationale.
    ranked = _tiebreak_by_bmi(ranked, size_order, measurements)
    best = ranked[0]

    # Fit verdict: compare best-after-bias index against best-before-bias
    # index. Sort by raw_score (frozen before bias) rather than .score,
    # since _apply_bias mutates .score in place on the same objects.
    pre_ranked = sorted(raw_matches, key=lambda x: x.raw_score, reverse=True)
    pre_best_name = pre_ranked[0].size if pre_ranked else best.size
    pre_idx = size_order.index(pre_best_name) if pre_best_name in size_order else 0
    post_idx = size_order.index(best.size) if best.size in size_order else 0

    if post_idx > pre_idx:
        verdict = "runs small, we sized you up"
    elif post_idx < pre_idx:
        verdict = "runs large, we sized you down"
    else:
        # No size change, but if the total bias is non-zero we can still
        # report the directional advisory the inputs demanded.
        if extra_bias >= 0.5:
            verdict = "runs small, fit notes advise sizing up"
        elif extra_bias <= -0.5:
            verdict = "runs large, fit notes advise sizing down"
        else:
            verdict = "true to size"

    # Explanation trail, in human language.
    explanation = []
    explanation.append(
        f"Matched {len(chart)} sizes in the {brand} {measurements.gender} {category} chart."
    )
    if custom_chart is not None:
        explanation.append(
            "Used the product's own size chart, so no brand-level bias was applied."
        )
    if brand_bias:
        explanation.append(
            f"Applied a brand fit bias of +{brand_bias:.1f} size steps for {brand} {category} "
            f"(these items typically run small)."
        )
    if extra_bias:
        sign = "+" if extra_bias > 0 else ""
        explanation.append(
            f"Applied a product-text fit bias of {sign}{extra_bias:.1f} size steps "
            "(from notes like 'runs small' or 'oversized' in the product description)."
        )
    explanation.append(
        f"Best match: {best.size} at {best.score * 100:.0f}% confidence."
    )
    if best.fit_notes:
        explanation.append("Notes on this size: " + "; ".join(best.fit_notes))

    # Height-based length advisory for dresses and outerwear.
    length_advisory = _length_advisory(measurements, category)
    if length_advisory:
        explanation.append(length_advisory)

    conversions = _build_conversion(measurements.gender, best.size, category)

    return Recommendation(
        category=category,
        brand=brand,
        best_size=best.size,
        confidence=best.score,
        fit_verdict=verdict,
        all_matches=ranked,
        conversions=conversions,
        explanation=explanation,
    )


# ---------------------------------------------------------------------------
# Tiebreaker + advisory helpers (Finding #6)
# ---------------------------------------------------------------------------


def _tiebreak_by_bmi(
    ranked: List[SizeMatch],
    size_order: List[str],
    m: Measurements,
) -> List[SizeMatch]:
    """When the top two sizes are within 0.03 confidence, use BMI to nudge.

    Weight and height alone don't pin down a specific size, but when the
    chart itself can't decide between, say, M and L, a BMI reading can
    break the tie in a defensible way:

      BMI >= 24 → lean toward the larger candidate
      BMI <= 19 → lean toward the smaller candidate

    Outside those bounds we leave the ranking alone. This is exposed to
    the user via an explanation line so the tiebreaker is transparent.
    """
    if len(ranked) < 2:
        return ranked
    top, second = ranked[0], ranked[1]
    if abs(top.score - second.score) > 0.03:
        return ranked
    if not (m.height and m.weight):
        return ranked

    bmi = m.weight / ((m.height / 100.0) ** 2)
    try:
        top_idx = size_order.index(top.size)
        second_idx = size_order.index(second.size)
    except ValueError:
        return ranked

    swap = False
    direction = ""
    if bmi >= 24 and second_idx > top_idx:
        swap = True
        direction = "up"
    elif bmi <= 19 and second_idx < top_idx:
        swap = True
        direction = "down"

    if swap:
        # The note must attach to the NEW winner (second), not top;
        # after the swap below, top is the demoted size and we don't
        # want the "why we chose this" line surfacing on the loser.
        second.fit_notes.append(
            f"tiebreaker: BMI {bmi:.1f} nudged recommendation "
            f"{direction} from {top.size} to {second.size}"
        )
        ranked = [second, top] + ranked[2:]
    return ranked


def _length_advisory(m: Measurements, category: str) -> Optional[str]:
    """Height-based advisory for length-sensitive categories."""
    if not m.height:
        return None
    if category not in ("dresses", "outerwear"):
        return None
    if m.height < 155:
        return (
            f"Length note: at {m.height:.0f} cm you're on the petite side; "
            "dresses and long coats that fit a 165 cm model will read ~10 cm longer on you. "
            "Prefer 'petite' or 'mini' labels where offered."
        )
    if m.height > 175:
        return (
            f"Length note: at {m.height:.0f} cm you're taller than most Asian-size "
            "pattern blocks (typically drafted for ~160–165 cm). Midi dresses may read as "
            "mini on you, and sleeve/trouser lengths can run short. Prefer 'tall' or 'long' labels."
        )
    return None


# ---------------------------------------------------------------------------
# Shoes: separate engine, because foot length is a direct lookup
# ---------------------------------------------------------------------------


def _classify_width(foot_width: float, gender: str) -> Optional[str]:
    table = charts.WOMEN_FOOT_WIDTH if gender == "women" else charts.MEN_FOOT_WIDTH
    for label, (lo, hi) in table.items():
        if lo <= foot_width < hi:
            return label
    return None


def recommend_shoes(
    measurements: Measurements,
    brand: str = "generic",
    custom_chart: Optional[Dict[str, Dict[str, Tuple[float, float]]]] = None,
    extra_bias: float = 0.0,
) -> Dict:
    """Produce a shoe recommendation across all major sizing systems.

    When a product-specific chart is provided, we use that chart's own
    foot-length ranges and skip the brand-level bias (the chart already
    reflects the specific product's actual sizing).
    """

    foot = measurements.foot_length
    if foot is None:
        return {
            "error": "foot_length is required for shoe recommendations",
        }

    # ---------- product-specific path ----------
    if custom_chart:
        # custom_chart is {size: {"foot_length": (lo, hi)}}. Find the
        # smallest chart size whose upper bound >= user's foot length.
        rows = []
        for size_name, fields in custom_chart.items():
            rng = fields.get("foot_length")
            if rng:
                rows.append((size_name, rng))
        # Sort by the midpoint of the range.
        rows.sort(key=lambda r: (r[1][0] + r[1][1]) / 2)

        chosen = None
        for size_name, (lo, hi) in rows:
            if hi + 0.1 >= foot:
                chosen = (size_name, (lo, hi))
                break
        if chosen is None and rows:
            chosen = rows[-1]

        if chosen is None:
            return {"error": "The product chart has no foot-length entries."}

        # Apply extra_bias (from detected product text like "runs small").
        push = 0
        if extra_bias:
            idx = [r[0] for r in rows].index(chosen[0])
            push = _round_half_away(extra_bias)
            idx = max(0, min(len(rows) - 1, idx + push))
            chosen = rows[idx]

        size_name, (lo, hi) = chosen
        mid = (lo + hi) / 2
        # Look up the corresponding row in the built-in table for the
        # US/UK/EU/Asia labels, so the user still sees full conversions.
        table = (
            charts.WOMEN_SHOE_SIZES
            if measurements.gender == "women"
            else charts.MEN_SHOE_SIZES
        )
        nearest = min(table, key=lambda r: abs(r[0] - mid))
        rec = {
            "foot_cm": round(mid, 1),
            "size": size_name,
            "us": nearest[1],
            "uk": nearest[2],
            "eu": nearest[3],
            "asia_cn": nearest[4],
        }

        notes = [
            f"Your foot length is {foot} cm. The product's own chart maps "
            f"that range to size {size_name} (foot range {lo:.1f}–{hi:.1f} cm)."
        ]
        if extra_bias:
            if push:
                notes.append(
                    f"Product fit note detected: adjusted by {push} size step(s)."
                )
            else:
                notes.append(
                    "Product fit note detected, but it did not change the final chart row."
                )
        if measurements.foot_width:
            width_bucket = _classify_width(measurements.foot_width, measurements.gender)
            if width_bucket in ("wide", "xwide"):
                notes.append(
                    "Your foot width reads as wide; many Asian-retailer shoes are built on "
                    "narrow lasts, so you may still want to size up half a size."
                )
            elif width_bucket == "narrow":
                notes.append(
                    "Your foot width reads as narrow; lace-ups and ankle-strap styles will give the best hold."
                )
        return {
            "brand": brand,
            "foot_length_cm": foot,
            "foot_width_cm": measurements.foot_width,
            "recommended": rec,
            "fit_notes": notes,
            "source": "product_chart",
        }

    # ---------- brand-level path ----------
    table = (
        charts.WOMEN_SHOE_SIZES
        if measurements.gender == "women"
        else charts.MEN_SHOE_SIZES
    )

    # Find the smallest chart row whose foot_cm >= user's foot length.
    # Then add the brand bias (runs small → size up).
    bias = charts.get_bias(brand, "shoes") + extra_bias

    chosen_index = None
    for i, row in enumerate(table):
        if row[0] >= foot:
            chosen_index = i
            break
    if chosen_index is None:
        chosen_index = len(table) - 1

    # Bias push in whole table rows. Rounded away from zero so a
    # half-step bias (e.g. Shein's +0.5) still shifts by one row.
    push = _round_half_away(bias)
    target = max(0, min(chosen_index + push, len(table) - 1))
    chosen_row = table[target]

    headers = ["foot_cm", "us", "uk", "eu", "asia_cn"]
    rec = dict(zip(headers, chosen_row))

    # Width commentary.
    width_bucket = _classify_width(measurements.foot_width, measurements.gender) \
        if measurements.foot_width else None

    notes = []
    notes.append(
        f"Your foot length is {foot} cm. Base chart match was size {table[chosen_index][1]} (US)."
    )
    if push > 0:
        reason = []
        if charts.get_bias(brand, "shoes") > 0:
            reason.append(f"{brand.title()} shoes typically run small")
        if extra_bias > 0:
            reason.append("product fit notes say runs small")
        notes.append(
            (" and ".join(reason) or "bias").capitalize()
            + f"; recommended size bumped up by {push}."
        )
    elif push < 0:
        notes.append(
            f"Product fit notes say runs large; recommended size bumped down by {abs(push)}."
        )
    if width_bucket == "wide" or width_bucket == "xwide":
        notes.append(
            "Your foot width reads as wide; many Asian-retailer shoes are built on "
            "narrow lasts, so prefer open-toe or strappy styles where possible, or size up half a size extra."
        )
    elif width_bucket == "narrow":
        notes.append(
            "Your foot width reads as narrow; lace-ups and ankle-strap styles will give the best hold."
        )

    return {
        "brand": brand,
        "foot_length_cm": foot,
        "foot_width_cm": measurements.foot_width,
        "width_category": width_bucket,
        "recommended": rec,
        "fit_notes": notes,
        "source": "brand_chart",
    }


# ---------------------------------------------------------------------------
# Bra sizing: done from underbust + bust
# ---------------------------------------------------------------------------


# Band conversion from US to EU (cm) and UK. EU bands are reported in
# actual underbust cm, so 32 US → 70 EU (underbust ~68–72 cm). UK bands
# match US numerically for most of the common range.
BRA_BAND_CONVERSIONS = {
    # us_band -> (eu_band, uk_band, au_band, fr_band, it_band, jp_band)
    "30": ("65", "30", "8",  "80",  "0", "65"),
    "32": ("70", "32", "10", "85",  "1", "70"),
    "34": ("75", "34", "12", "90",  "2", "75"),
    "36": ("80", "36", "14", "95",  "3", "80"),
    "38": ("85", "38", "16", "100", "4", "85"),
    "40": ("90", "40", "18", "105", "5", "90"),
    "42": ("95", "42", "20", "110", "6", "95"),
    "44": ("100","44", "22", "115", "7", "100"),
}

# Cup letter conversion. Up to D the letters match across US/EU/UK. Above
# D the European system drops the doubled letters.
# US       AA  A  B  C  D  DD  E  F  G
# EU/UK    AA  A  B  C  D  E   F  G  H
US_TO_EU_CUP = {
    "AA": "AA", "A": "A", "B": "B", "C": "C", "D": "D",
    "DD": "E", "E": "F", "F": "G", "G": "H",
}


def recommend_bra(measurements: Measurements) -> Dict:
    if measurements.underbust is None or measurements.bust is None:
        return {"error": "Both bust and underbust measurements are required."}

    band = None
    for label, (lo, hi) in charts.BRA_BAND_SIZES_CM.items():
        if lo <= measurements.underbust < hi:
            band = label
            break

    cup_diff = measurements.bust - measurements.underbust
    cup = None
    for label, (lo, hi) in charts.BRA_CUP_SIZES_CM.items():
        if lo <= cup_diff < hi:
            cup = label
            break

    if not band or not cup:
        return {
            "error": "Measurements outside the supported bra chart.",
            "band_cm": measurements.underbust,
            "cup_cm_difference": round(cup_diff, 1),
        }

    conv = BRA_BAND_CONVERSIONS.get(band)
    eu_cup = US_TO_EU_CUP.get(cup, cup)

    if not conv:
        return {
            "band": band, "cup": cup,
            "us_size": f"{band}{cup}",
            "note": "No conversion table entry for this band.",
        }

    eu_band, uk_band, au_band, fr_band, it_band, jp_band = conv

    return {
        "band": band,
        "cup": cup,
        "us_size": f"{band}{cup}",
        "uk_size": f"{uk_band}{cup}",
        "eu_size": f"{eu_band}{eu_cup}",
        "au_size": f"{au_band}{cup}",
        "fr_size": f"{fr_band}{eu_cup}",
        "it_size": f"{it_band}{eu_cup}",
        "jp_size": f"{jp_band}{eu_cup}",
        "underbust_cm": measurements.underbust,
        "bust_cm": measurements.bust,
        "cup_difference_cm": round(cup_diff, 1),
        "note": (
            "Shein/Temu often sell bras by S/M/L rather than band+cup. "
            "As a rule of thumb, S~32-34, M~34-36, L~36-38, XL~38-40. "
            "Check the specific product chart where available."
        ),
    }
