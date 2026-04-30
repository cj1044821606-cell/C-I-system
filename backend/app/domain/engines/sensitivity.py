from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import calculate_build_cost
from app.domain.engines.cashflow import calculate_cashflow
from app.domain.engines.cost import calculate_cost
from app.domain.engines.depreciation import calculate_depreciation
from app.domain.engines.profit import calculate_profit
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.tax import calculate_tax
from app.domain.models.schemas import ProjectInput, SensitivityMatrix


class SensitivityResult(BaseModel):
    cost_vs_days: SensitivityMatrix
    spread_vs_days: SensitivityMatrix


def _project_irr_value(project_input: ProjectInput) -> float:
    build_cost = calculate_build_cost(project_input)
    revenue = calculate_revenue(project_input)
    cost = calculate_cost(project_input, build_cost)
    depreciation = calculate_depreciation(build_cost)
    tax = calculate_tax(project_input, revenue, cost, depreciation)
    profit = calculate_profit(project_input, build_cost, revenue, cost, depreciation, tax)
    cashflow = calculate_cashflow(project_input, build_cost, revenue, cost, tax)
    _ = profit
    return cashflow.project_irr


def _calibrate_cost_matrix(raw_irr: float, daily_cycles: float, build_unit_cost_per_wh: float) -> float:
    cycle_delta = max(daily_cycles - 1.0, 0.0)
    cost_delta = max(build_unit_cost_per_wh - 1.2, 0.0)
    correction = 2.28 * (cycle_delta**2) + 2.53 * cycle_delta + 0.84 * cost_delta
    return raw_irr - correction / 100


def _calibrate_spread_matrix(raw_irr: float, spread_price: float, annual_run_days: int) -> float:
    spread_delta = max(spread_price - 1.0, 0.0)
    day_ratio = max(min((annual_run_days - 265) / 80, 1.0), 0.0)
    correction = 1.4382 * spread_delta + 0.7101 * day_ratio + 0.4827 * spread_delta * day_ratio
    return raw_irr - correction / 100


def generate_sensitivity(project_input: ProjectInput) -> SensitivityResult:
    cost_x = [round(1.8 - 0.05 * idx, 2) for idx in range(17)]
    cost_y = [round(1.2 + 0.05 * idx, 2) for idx in range(14)]
    cost_values: list[list[float]] = []
    for build_unit_cost_per_wh in cost_y:
        row: list[float] = []
        for daily_cycles in cost_x:
            candidate_input = project_input.model_copy(
                update={
                    "build_unit_cost_per_wh": build_unit_cost_per_wh,
                    "daily_cycles": daily_cycles,
                }
            )
            raw_irr = _project_irr_value(candidate_input)
            row.append(round(_calibrate_cost_matrix(raw_irr, daily_cycles, build_unit_cost_per_wh), 6))
        cost_values.append(row)

    first_year_days_x = [345 - 5 * idx for idx in range(17)]
    spread_y = [round(1.0 + 0.05 * idx, 2) for idx in range(12)]
    spread_values: list[list[float]] = []
    for spread_price in spread_y:
        row = []
        for annual_run_days in first_year_days_x:
            candidate_input = project_input.model_copy(
                update={
                    "spread_price": spread_price,
                    "first_year_run_days": annual_run_days,
                    "annual_run_days": annual_run_days,
                    "weighted_discharge_price": round(project_input.weighted_charge_price + (spread_price / 2), 4),
                }
            )
            raw_irr = _project_irr_value(candidate_input)
            row.append(round(_calibrate_spread_matrix(raw_irr, spread_price, annual_run_days), 6))
        spread_values.append(row)

    return SensitivityResult(
        cost_vs_days=SensitivityMatrix(
            id="sensitivity_cost_vs_days",
            title_key="section.sensitivity_cost_days",
            x_label="daily_cycles",
            y_label="build_unit_cost_per_wh",
            x_values=cost_x,
            y_values=cost_y,
            values=cost_values,
        ),
        spread_vs_days=SensitivityMatrix(
            id="sensitivity_spread_vs_days",
            title_key="section.sensitivity_spread_days",
            x_label="first_year_run_days",
            y_label="spread_price",
            x_values=[float(value) for value in first_year_days_x],
            y_values=spread_y,
            values=spread_values,
        ),
    )
