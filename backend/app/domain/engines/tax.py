from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.cost import CostResult
from app.domain.engines.revenue import RevenueResult
from app.domain.models.schemas import NormalizedProjectInput


class TaxResult(BaseModel):
    annual_vat_wan: list[float]
    annual_surcharge_wan: list[float]
    annual_income_tax_wan: list[float]
    annual_total_tax_wan: list[float]
    total_vat_wan: float
    total_surcharge_wan: float
    total_income_tax_wan: float


def _income_tax_rate_for_year(project_input: NormalizedProjectInput, year: int) -> float:
    if year <= 3:
        return project_input.income_tax_rate_year_1_3
    if year <= 6:
        return project_input.income_tax_rate_year_4_6
    return project_input.income_tax_rate_year_7_25


def calculate_tax(
    project_input: NormalizedProjectInput,
    revenue: RevenueResult,
    cost: CostResult,
    annual_interest_wan: list[float],
    annual_depreciation_wan: list[float],
) -> TaxResult:
    annual_vat_wan: list[float] = []
    annual_surcharge_wan: list[float] = []
    annual_income_tax_wan: list[float] = []
    annual_total_tax_wan: list[float] = []

    carry_balance = 0.0
    opening_input_vat = 0.0
    for year_index, revenue_year in enumerate(revenue.yearly, start=1):
        output_vat = revenue_year.output_vat_wan
        input_vat = (
            cost.annual_opex_wan_by_year[year_index - 1]
            / 1.06
            * project_input.advanced.input_vat_credit_factor
        )
        if year_index == 1:
            input_vat += opening_input_vat
        vat_net = output_vat - input_vat
        carry_balance += vat_net
        vat_payable = max(carry_balance, 0.0)
        carry_balance = min(carry_balance, 0.0)

        surcharge_rate = (
            project_input.advanced.urban_maintenance_tax_rate
            + project_input.advanced.education_surcharge_rate
            + project_input.advanced.local_education_surcharge_rate
        )
        surcharge_wan = vat_payable * surcharge_rate
        total_profit_before_tax = (
            revenue_year.revenue_no_tax_wan
            - cost.annual_operating_cost_wan_by_year[year_index - 1]
            - annual_interest_wan[year_index - 1]
            - surcharge_wan
            - annual_depreciation_wan[year_index - 1]
        )
        income_tax_wan = total_profit_before_tax * _income_tax_rate_for_year(project_input, year_index)
        total_tax_wan = vat_payable + surcharge_wan + income_tax_wan

        annual_vat_wan.append(round(vat_payable, 12))
        annual_surcharge_wan.append(round(surcharge_wan, 12))
        annual_income_tax_wan.append(round(income_tax_wan, 12))
        annual_total_tax_wan.append(round(total_tax_wan, 12))

    return TaxResult(
        annual_vat_wan=annual_vat_wan,
        annual_surcharge_wan=annual_surcharge_wan,
        annual_income_tax_wan=annual_income_tax_wan,
        annual_total_tax_wan=annual_total_tax_wan,
        total_vat_wan=round(sum(annual_vat_wan), 12),
        total_surcharge_wan=round(sum(annual_surcharge_wan), 12),
        total_income_tax_wan=round(sum(annual_income_tax_wan), 12),
    )
