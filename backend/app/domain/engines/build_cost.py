from __future__ import annotations

from pydantic import BaseModel

from app.domain.models.schemas import ProjectInput


class BuildCostResult(BaseModel):
    total_investment_wan: float
    equity_capital_wan: float
    loan_amount_wan: float
    system_capacity_mwh: float
    pcs_power_mw: float
    module_cost_wan: float
    storage_system_cost_wan: float
    construction_cost_wan: float
    business_cost_wan: float
    terminal_residual_wan: float


def calculate_build_cost(project_input: ProjectInput) -> BuildCostResult:
    total_investment_wan = round(project_input.capacity_kwh * project_input.build_unit_cost_per_wh * 1000 / 10000, 4)
    loan_amount_wan = round(total_investment_wan * project_input.loan_ratio, 4)
    equity_capital_wan = round(total_investment_wan - loan_amount_wan, 4)
    module_cost_wan = round(project_input.capacity_kwh * 0.5 * 1000 / 10000, 4)
    storage_system_cost_wan = round(project_input.capacity_kwh * 0.5 * 1000 / 10000, 4)
    construction_cost_wan = round(project_input.capacity_kwh * 0.2 * 1000 / 10000, 4)
    business_cost_wan = round(
        max(
            total_investment_wan
            - module_cost_wan
            - storage_system_cost_wan
            - construction_cost_wan,
            0.0,
        ),
        4,
    )
    terminal_residual_wan = round(
        storage_system_cost_wan * 0.05 + module_cost_wan * 0.05,
        4,
    )
    return BuildCostResult(
        total_investment_wan=total_investment_wan,
        equity_capital_wan=equity_capital_wan,
        loan_amount_wan=loan_amount_wan,
        system_capacity_mwh=round(project_input.capacity_kwh / 1000, 2),
        pcs_power_mw=round(project_input.pcs_kw / 1000, 2),
        module_cost_wan=module_cost_wan,
        storage_system_cost_wan=storage_system_cost_wan,
        construction_cost_wan=construction_cost_wan,
        business_cost_wan=business_cost_wan,
        terminal_residual_wan=terminal_residual_wan,
    )
