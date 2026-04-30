from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult
from app.domain.engines.cost import CostResult
from app.domain.engines.math_utils import irr, npv, payback_years
from app.domain.engines.revenue import RevenueResult
from app.domain.engines.tax import TaxResult
from app.domain.models.schemas import ProjectInput


class CashFlowResult(BaseModel):
    project_irr: float
    project_npv_wan: float
    payback_years: float
    project_cash_flows: list[float]


def calculate_cashflow(
    project_input: ProjectInput,
    build_cost: BuildCostResult,
    revenue: RevenueResult,
    cost: CostResult,
    tax: TaxResult,
) -> CashFlowResult:
    cash_flows = [-build_cost.total_investment_wan]
    for year in range(1, len(revenue.yearly) + 1):
        if year <= project_input.project_years:
            annual_revenue = revenue.yearly[year - 1].cash_revenue_wan
            operating_cash_cost = cost.annual_operating_cost_wan_by_year[year - 1] + tax.annual_surcharge_wan[year - 1]
            net_cash_flow = (
                annual_revenue
                - operating_cash_cost
                - tax.annual_vat_wan[year - 1]
                - tax.annual_project_income_tax_wan[year - 1]
            )
            if year == project_input.project_years:
                net_cash_flow += build_cost.terminal_residual_wan
        else:
            net_cash_flow = 0.0
        cash_flows.append(round(net_cash_flow, 4))

    project_irr = irr(cash_flows)
    project_npv = npv(project_input.discount_rate, cash_flows)
    payback = payback_years(cash_flows)
    return CashFlowResult(
        project_irr=round(project_irr, 6),
        project_npv_wan=round(project_npv, 4),
        payback_years=round(payback, 2),
        project_cash_flows=cash_flows,
    )
