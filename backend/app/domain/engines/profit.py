from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.cost import CostResult
from app.domain.engines.revenue import RevenueResult
from app.domain.engines.tax import TaxResult
from app.domain.models.schemas import NormalizedProjectInput


class ProfitResult(BaseModel):
    annual_total_profit_wan: list[float]
    annual_net_profit_wan: list[float]
    annual_ebit_wan: list[float]
    annual_ebitda_wan: list[float]
    total_profit_wan: float
    total_net_profit_wan: float


def calculate_profit(
    project_input: NormalizedProjectInput,
    revenue: RevenueResult,
    cost: CostResult,
    annual_interest_wan: list[float],
    annual_depreciation_wan: list[float],
    tax: TaxResult,
) -> ProfitResult:
    annual_total_profit_wan: list[float] = []
    annual_net_profit_wan: list[float] = []
    annual_ebit_wan: list[float] = []
    annual_ebitda_wan: list[float] = []

    for idx, revenue_year in enumerate(revenue.yearly):
        total_profit_wan = (
            revenue_year.revenue_no_tax_wan
            - cost.annual_operating_cost_wan_by_year[idx]
            - annual_interest_wan[idx]
            - tax.annual_surcharge_wan[idx]
            - annual_depreciation_wan[idx]
        )
        income_tax_wan = tax.annual_income_tax_wan[idx]
        net_profit_wan = total_profit_wan - income_tax_wan
        ebit_wan = net_profit_wan + income_tax_wan + annual_interest_wan[idx]
        ebitda_wan = ebit_wan + annual_depreciation_wan[idx]

        annual_total_profit_wan.append(round(total_profit_wan, 12))
        annual_net_profit_wan.append(round(net_profit_wan, 12))
        annual_ebit_wan.append(round(ebit_wan, 12))
        annual_ebitda_wan.append(round(ebitda_wan, 12))

    return ProfitResult(
        annual_total_profit_wan=annual_total_profit_wan,
        annual_net_profit_wan=annual_net_profit_wan,
        annual_ebit_wan=annual_ebit_wan,
        annual_ebitda_wan=annual_ebitda_wan,
        total_profit_wan=round(sum(annual_total_profit_wan), 12),
        total_net_profit_wan=round(sum(annual_net_profit_wan), 12),
    )
