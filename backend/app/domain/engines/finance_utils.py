from __future__ import annotations


def annual_interest_schedule(
    loan_amount_wan: float,
    annual_interest_rate: float,
    loan_years: int,
    *,
    total_years: int = 20,
) -> list[float]:
    if loan_amount_wan <= 0 or annual_interest_rate < 0 or loan_years <= 0:
        return [0.0] * total_years

    monthly_rate = annual_interest_rate / 12
    periods = loan_years * 12
    if monthly_rate == 0:
        monthly_payment = loan_amount_wan / periods
    else:
        monthly_payment = monthly_rate * loan_amount_wan / (1 - (1 + monthly_rate) ** (-periods))

    remaining = loan_amount_wan
    annual_interest: list[float] = []
    for _ in range(loan_years):
        current_year_interest = 0.0
        for _ in range(12):
            interest = remaining * monthly_rate
            principal = monthly_payment - interest
            remaining = max(remaining - principal, 0.0)
            current_year_interest += interest
        annual_interest.append(round(current_year_interest, 12))

    if total_years > loan_years:
        annual_interest.extend([0.0] * (total_years - loan_years))
    return annual_interest[:total_years]
