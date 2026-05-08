from __future__ import annotations

from pydantic import BaseModel


class AnnualDebtSchedule(BaseModel):
    annual_principal_wan: list[float]
    annual_interest_wan: list[float]
    annual_payment_wan: list[float]


def annuity_debt_schedule(
    loan_amount_wan: float,
    annual_interest_rate: float,
    loan_years: int,
    *,
    total_years: int = 25,
) -> AnnualDebtSchedule:
    if loan_amount_wan <= 0 or annual_interest_rate < 0 or loan_years <= 0:
        zeros = [0.0] * total_years
        return AnnualDebtSchedule(
            annual_principal_wan=zeros,
            annual_interest_wan=zeros,
            annual_payment_wan=zeros,
        )

    monthly_rate = annual_interest_rate / 12.0
    periods = loan_years * 12
    if monthly_rate == 0:
        monthly_payment = loan_amount_wan / periods
    else:
        monthly_payment = (
            loan_amount_wan
            * monthly_rate
            * ((1 + monthly_rate) ** periods)
            / (((1 + monthly_rate) ** periods) - 1)
        )

    remaining = loan_amount_wan
    principal_schedule: list[float] = []
    interest_schedule: list[float] = []
    payment_schedule: list[float] = []

    for _ in range(loan_years):
        annual_principal = 0.0
        annual_interest = 0.0
        annual_payment = 0.0
        for _ in range(12):
            interest = remaining * monthly_rate
            principal = monthly_payment - interest if monthly_rate else monthly_payment
            remaining = max(remaining - principal, 0.0)
            annual_principal += principal
            annual_interest += interest
            annual_payment += principal + interest
        principal_schedule.append(round(annual_principal, 12))
        interest_schedule.append(round(annual_interest, 12))
        payment_schedule.append(round(annual_payment, 12))

    if total_years > loan_years:
        zeros = [0.0] * (total_years - loan_years)
        principal_schedule.extend(zeros)
        interest_schedule.extend(zeros)
        payment_schedule.extend(zeros)

    return AnnualDebtSchedule(
        annual_principal_wan=principal_schedule[:total_years],
        annual_interest_wan=interest_schedule[:total_years],
        annual_payment_wan=payment_schedule[:total_years],
    )
