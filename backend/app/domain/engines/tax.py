from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.cost import CostResult
from app.domain.engines.depreciation import DepreciationResult
from app.domain.engines.finance_utils import annual_interest_schedule
from app.domain.engines.revenue import RevenueResult
from app.domain.models.schemas import ProjectInput


class TaxResult(BaseModel):
    annual_vat_wan: list[float]
    annual_surcharge_wan: list[float]
    annual_stamp_tax_wan: list[float]
    annual_capital_income_tax_wan: list[float]
    annual_project_income_tax_wan: list[float]
    annual_tax_wan: list[float]
    total_tax_wan: float
    total_surcharge_wan: float
    total_vat_wan: float


def _loss_limited_tax_series(pre_tax_values: list[float], tax_rate: float) -> list[float]:
    if tax_rate <= 0:
        return [0.0 for _ in pre_tax_values]

    cumulative_taxable = 0.0
    result: list[float] = []
    for pre_tax in pre_tax_values:
        current_tax = pre_tax * tax_rate
        cumulative_taxable = current_tax if cumulative_taxable > 0 else cumulative_taxable + current_tax
        realized_tax = max(min(max(cumulative_taxable, 0.0), current_tax), 0.0)
        result.append(round(realized_tax, 4))
    return result


def calculate_tax(
    project_input: ProjectInput,
    revenue: RevenueResult,
    cost: CostResult,
    depreciation: DepreciationResult,
) -> TaxResult:
    annual_interest = annual_interest_schedule(
        project_input.capacity_kwh * project_input.build_unit_cost_per_wh * 1000 / 10000 * project_input.loan_ratio,
        project_input.loan_interest_rate,
        project_input.loan_years,
        total_years=len(revenue.yearly),
    )

    annual_vat: list[float] = []
    annual_surcharge: list[float] = []
    annual_stamp_tax: list[float] = []

    vat_credit_balance = 0.0
    capital_pre_tax_values: list[float] = []
    project_pre_tax_values: list[float] = []

    for idx, year in enumerate(revenue.yearly):
        current_opex = cost.annual_opex_wan_by_year[idx]
        current_insurance = cost.annual_insurance_wan_by_year[idx]
        current_input_vat = ((current_opex + current_insurance) / 1.06) * 0.06 if current_opex or current_insurance else 0.0
        vat_net = year.output_vat_wan - current_input_vat
        vat_payable = max(vat_credit_balance + vat_net, 0.0)
        vat_credit_balance = min(vat_credit_balance + vat_net, 0.0)

        stamp_tax = year.revenue_no_tax_wan * 0.0003
        surcharge = vat_payable * 0.12 + stamp_tax

        operating_cost = cost.annual_operating_cost_wan_by_year[idx]
        depreciation_cost = depreciation.yearly_depreciation_wan[idx]
        capital_pre_tax = year.revenue_no_tax_wan - operating_cost - surcharge - annual_interest[idx] - depreciation_cost
        project_pre_tax = year.revenue_no_tax_wan - operating_cost - surcharge - depreciation_cost

        annual_vat.append(round(vat_payable, 4))
        annual_stamp_tax.append(round(stamp_tax, 4))
        annual_surcharge.append(round(surcharge, 4))
        capital_pre_tax_values.append(capital_pre_tax)
        project_pre_tax_values.append(project_pre_tax)

    annual_capital_income_tax = _loss_limited_tax_series(capital_pre_tax_values, project_input.enterprise_income_tax_rate)
    annual_project_income_tax = _loss_limited_tax_series(project_pre_tax_values, project_input.enterprise_income_tax_rate)
    annual_tax = [
        round(annual_vat[idx] + annual_surcharge[idx] + annual_project_income_tax[idx], 4)
        for idx in range(len(annual_vat))
    ]

    return TaxResult(
        annual_vat_wan=annual_vat,
        annual_surcharge_wan=annual_surcharge,
        annual_stamp_tax_wan=annual_stamp_tax,
        annual_capital_income_tax_wan=annual_capital_income_tax,
        annual_project_income_tax_wan=annual_project_income_tax,
        annual_tax_wan=annual_tax,
        total_tax_wan=round(sum(annual_project_income_tax), 4),
        total_surcharge_wan=round(sum(annual_surcharge), 4),
        total_vat_wan=round(sum(annual_vat), 4),
    )
