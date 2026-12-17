"""Smart Candidate Match Score (0 to 100) and the budget rescaling used when hiring."""
from decimal import ROUND_HALF_UP, Decimal

SKILL_WEIGHT, RELIABILITY_WEIGHT, BID_WEIGHT = Decimal("0.5"), Decimal("0.3"), Decimal("0.2")
CENT = Decimal("0.01")


def skill_score(required: list[str], skills: list[str]) -> Decimal:
    wanted = {s.lower() for s in required}
    have = {s.lower() for s in skills}
    return Decimal(len(wanted & have)) * 100 / len(wanted) if wanted else Decimal(0)


def bid_score(bid: Decimal, budget: Decimal) -> Decimal:
    """100 if the bid is within budget; otherwise 2 points off for every 1% above it."""
    if bid <= budget:
        return Decimal(100)
    return max(Decimal(0), 100 - 2 * (bid / budget - 1) * 100)


def match_score(required: list[str], skills: list[str], on_time_rate: Decimal,
                bid: Decimal, budget: Decimal) -> int:
    score = (SKILL_WEIGHT * skill_score(required, skills) + RELIABILITY_WEIGHT * Decimal(on_time_rate)
             + BID_WEIGHT * bid_score(bid, budget))
    return int(score.quantize(Decimal(1), ROUND_HALF_UP))


def rescale(amounts: list[Decimal], new_total: Decimal) -> list[Decimal]:
    """Scale step amounts to a new total. The last step absorbs rounding, so the sum is exact."""
    old_total = sum(amounts)
    if old_total == new_total:
        return list(amounts)
    scaled = [(a * new_total / old_total).quantize(CENT, ROUND_HALF_UP) for a in amounts[:-1]]
    return scaled + [new_total - sum(scaled)]
