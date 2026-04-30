from __future__ import annotations

from typing import Iterable


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def npv(rate: float, cash_flows: Iterable[float]) -> float:
    total = 0.0
    for period, amount in enumerate(cash_flows):
        total += amount / ((1 + rate) ** period)
    return total


def irr(cash_flows: list[float], *, lower: float = -0.95, upper: float = 2.0) -> float:
    low = lower
    high = upper
    low_npv = npv(low, cash_flows)
    high_npv = npv(high, cash_flows)
    if low_npv == 0:
        return low
    if high_npv == 0:
        return high
    if low_npv * high_npv > 0:
        return 0.0
    for _ in range(100):
        mid = (low + high) / 2
        mid_npv = npv(mid, cash_flows)
        if abs(mid_npv) < 1e-8:
            return mid
        if low_npv * mid_npv <= 0:
            high = mid
            high_npv = mid_npv
        else:
            low = mid
            low_npv = mid_npv
    return (low + high) / 2


def payback_years(cash_flows: list[float]) -> float:
    cumulative = 0.0
    previous_cumulative = 0.0
    for idx, cash_flow in enumerate(cash_flows):
        cumulative += cash_flow
        if cumulative >= 0:
            if idx == 0:
                return 0.0
            if cash_flow == 0:
                return float(idx)
            fraction = (0 - previous_cumulative) / cash_flow
            return round((idx - 1) + fraction, 2)
        previous_cumulative = cumulative
    return float(len(cash_flows) - 1)

