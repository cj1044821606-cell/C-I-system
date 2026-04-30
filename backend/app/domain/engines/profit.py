from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult
from app.domain.engines.cost import CostResult
from app.domain.engines.depreciation import DepreciationResult
from app.domain.engines.finance_utils import annual_interest_schedule
from app.domain.engines.revenue import RevenueResult
from app.domain.engines.tax import TaxResult
from app.domain.models.schemas import ProjectInput


class ProfitResult(BaseModel):
    total_profit_wan: float
    total_net_profit_wan: float
    annual_total_profit_wan: list[float]
    annual_net_profit_wan: list[float]
    annual_ebit_wan: list[float]
    annual_ebitda_wan: list[float]
    roi: float


def calculate_profit(
    project_input: ProjectInput,
    build_cost: BuildCostResult,
    revenue: RevenueResult,
    cost: CostResult,
    depreciation: DepreciationResult,
    tax: TaxResult,
) -> ProfitResult:
    annual_interest = annual_interest_schedule(
        build_cost.loan_amount_wan,
        project_input.loan_interest_rate,
        project_input.loan_years,
        total_years=len(revenue.yearly),
    )

    annual_total_profit: list[float] = []
    annual_net_profit: list[float] = []
    annual_ebit: list[float] = []
    annual_ebitda: list[float] = []

    for idx, year in enumerate(revenue.yearly[: project_input.project_years]):
        operating_cost = cost.annual_operating_cost_wan_by_year[idx]
        surcharge = tax.annual_surcharge_wan[idx]
        depreciation_cost = depreciation.yearly_depreciation_wan[idx]
        total_profit = year.revenue_no_tax_wan - operating_cost - surcharge - annual_interest[idx] - depreciation_cost
        net_profit = total_profit - tax.annual_capital_income_tax_wan[idx]
        ebit = total_profit + annual_interest[idx]
        ebitda = ebit + depreciation_cost

        annual_total_profit.append(round(total_profit, 4))
        annual_net_profit.append(round(net_profit, 4))
        annual_ebit.append(round(ebit, 4))
        annual_ebitda.append(round(ebitda, 4))

    total_profit_wan = round(sum(annual_total_profit), 4)
    total_ebit_wan = round(sum(annual_ebit), 4)
    average_annual_ebit = total_ebit_wan / project_input.project_years if project_input.project_years else 0.0
    roi = average_annual_ebit / build_cost.total_investment_wan if build_cost.total_investment_wan else 0.0

    return ProfitResult(
        total_profit_wan=total_profit_wan,
        total_net_profit_wan=round(sum(annual_net_profit), 4),
        annual_total_profit_wan=annual_total_profit,
        annual_net_profit_wan=annual_net_profit,
        annual_ebit_wan=annual_ebit,
        annual_ebitda_wan=annual_ebitda,
        roi=round(roi, 6),
    )
