from __future__ import annotations

from pydantic import BaseModel

from app.domain.models.schemas import ProjectInput


MAX_REPORT_YEARS = 20


class RevenueYear(BaseModel):
    year: int
    discharge_kwh: float
    revenue_wan: float
    cash_revenue_wan: float
    revenue_no_tax_wan: float
    output_vat_wan: float
    customer_revenue_wan: float


class RevenueResult(BaseModel):
    yearly: list[RevenueYear]
    total_revenue_wan: float
    total_discharge_kwh: float


def _capacity_factors(project_years: int) -> list[float]:
    factors = [1.0]
    if project_years <= 0:
        return factors
    factors.append(0.95)
    while len(factors) <= project_years:
        factors.append(max(factors[-1] - 0.025, 0.0))
    return factors


def calculate_revenue(project_input: ProjectInput) -> RevenueResult:
    factors = _capacity_factors(project_input.project_years)
    yearly: list[RevenueYear] = []
    total_revenue_wan = 0.0
    total_discharge = 0.0

    for year in range(1, MAX_REPORT_YEARS + 1):
        if year > project_input.project_years:
            discharge_kwh = 0.0
        else:
            average_capacity_factor = (factors[year - 1] + factors[year]) / 2
            discharge_kwh = (
                average_capacity_factor
                * project_input.capacity_kwh
                * project_input.daily_cycles
                * project_input.annual_run_days
                * project_input.depth_of_discharge
                * project_input.discharge_efficiency
            )

        gross_cash_revenue_wan = (
            (
                discharge_kwh * project_input.weighted_discharge_price
                - (
                    discharge_kwh
                    / project_input.discharge_efficiency
                    / project_input.charge_efficiency
                    * project_input.weighted_charge_price
                )
            )
            / 10000
            if discharge_kwh
            else 0.0
        )
        customer_revenue_wan = gross_cash_revenue_wan * project_input.revenue_share_ratio
        investor_cash_revenue_wan = gross_cash_revenue_wan - customer_revenue_wan
        investor_revenue_no_tax_wan = investor_cash_revenue_wan / (1 + project_input.spread_income_tax_rate)
        output_vat_wan = investor_cash_revenue_wan - investor_revenue_no_tax_wan

        yearly.append(
            RevenueYear(
                year=year,
                discharge_kwh=round(discharge_kwh, 6),
                revenue_wan=round(investor_cash_revenue_wan, 12),
                cash_revenue_wan=round(investor_cash_revenue_wan, 12),
                revenue_no_tax_wan=round(investor_revenue_no_tax_wan, 12),
                output_vat_wan=round(output_vat_wan, 12),
                customer_revenue_wan=round(customer_revenue_wan, 12),
            )
        )
        total_revenue_wan += investor_cash_revenue_wan
        total_discharge += discharge_kwh

    return RevenueResult(
        yearly=yearly,
        total_revenue_wan=round(total_revenue_wan, 12),
        total_discharge_kwh=round(total_discharge, 6),
    )
