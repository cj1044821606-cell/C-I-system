from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.cost import CostResult
from app.domain.engines.math_utils import irr, npv, payback_years
from app.domain.engines.revenue import RevenueResult
from app.domain.engines.tax import TaxResult
from app.domain.models.schemas import NormalizedProjectInput


class CashFlowResult(BaseModel):
    project_irr: float
    project_npv_wan: float
    project_static_payback_years: float
    project_dynamic_payback_years: float
    equity_irr: float
    equity_static_payback_years: float
    equity_dynamic_payback_years: float
    project_cash_flows: list[float]
    project_discounted_cash_flows: list[float]
    equity_cash_flows: list[float]
    equity_discounted_cash_flows: list[float]


def _discounted_cash_flows(rate: float, cash_flows: list[float]) -> list[float]:
    discounted: list[float] = []
    cumulative_factor = 1.0
    for index, cash_flow in enumerate(cash_flows):
        if index <= 1:
            cumulative_factor = 1.0
        else:
            cumulative_factor *= 1 + rate
        discounted.append(round(cash_flow / cumulative_factor, 12))
    return discounted


def calculate_cashflow(
    project_input: NormalizedProjectInput,
    total_investment_wan: float,
    equity_capital_wan: float,
    revenue: RevenueResult,
    cost: CostResult,
    tax: TaxResult,
    annual_debt_service_wan: list[float],
) -> CashFlowResult:
    project_cash_flows = [-round(total_investment_wan, 12)]
    equity_cash_flows = [-round(equity_capital_wan, 12)]

    for idx, revenue_year in enumerate(revenue.yearly):
        replacement_capex_wan = (
            project_input.advanced.replacement_material_cost_wan
            if idx + 1 == project_input.advanced.replacement_year
            else 0.0
        )
        operating_cash_cost_wan = cost.annual_operating_cost_wan_by_year[idx] + tax.annual_surcharge_wan[idx]
        project_year_cash = (
            revenue_year.gross_revenue_wan
            - operating_cash_cost_wan
            - tax.annual_vat_wan[idx]
            - tax.annual_income_tax_wan[idx]
            - replacement_capex_wan
        )
        equity_year_cash = project_year_cash - annual_debt_service_wan[idx]
        project_cash_flows.append(round(project_year_cash, 12))
        equity_cash_flows.append(round(equity_year_cash, 12))

    project_discounted_cash_flows = _discounted_cash_flows(project_input.discount_rate, project_cash_flows)
    equity_discounted_cash_flows = _discounted_cash_flows(project_input.discount_rate, equity_cash_flows)

    return CashFlowResult(
        project_irr=round(irr(project_cash_flows), 12),
        project_npv_wan=round(npv(project_input.discount_rate, project_cash_flows), 12),
        project_static_payback_years=round(payback_years(project_cash_flows), 12),
        project_dynamic_payback_years=round(payback_years(project_discounted_cash_flows), 12),
        equity_irr=round(irr(equity_cash_flows), 12),
        equity_static_payback_years=round(payback_years(equity_cash_flows), 12),
        equity_dynamic_payback_years=round(payback_years(equity_discounted_cash_flows), 12),
        project_cash_flows=project_cash_flows,
        project_discounted_cash_flows=project_discounted_cash_flows,
        equity_cash_flows=equity_cash_flows,
        equity_discounted_cash_flows=equity_discounted_cash_flows,
    )
