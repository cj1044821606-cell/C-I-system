from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult, calculate_build_cost
from app.domain.engines.cashflow import calculate_cashflow
from app.domain.engines.cost import calculate_cost
from app.domain.engines.depreciation import calculate_depreciation
from app.domain.engines.finance_utils import annuity_debt_schedule
from app.domain.engines.profit import calculate_profit
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.tax import calculate_tax
from app.domain.models.schemas import NormalizedProjectInput, SensitivityMatrix


class SensitivityResult(BaseModel):
    irr_vs_consumption: SensitivityMatrix
    irr_vs_weighted_price: SensitivityMatrix
    payback_vs_weighted_price: SensitivityMatrix


def _scale_build_cost(baseline: BuildCostResult, target_project_price_rmb_per_w: float) -> BuildCostResult:
    if baseline.project_total_price_rmb_per_w <= 0:
        return baseline

    factor = target_project_price_rmb_per_w / baseline.project_total_price_rmb_per_w
    scaled_fields = {
        "project_total_price_rmb_per_w": round(target_project_price_rmb_per_w, 12),
        "storage_total_cost_wan": round(baseline.storage_total_cost_wan * factor, 12),
        "pv_total_cost_wan": round(baseline.pv_total_cost_wan * factor, 12),
        "total_investment_wan": round(baseline.total_investment_wan * factor, 12),
        "fixed_asset_total_wan": round(baseline.fixed_asset_total_wan * factor, 12),
        "depreciation_base_wan": round(baseline.depreciation_base_wan * factor, 12),
        "equipment_cost_wan": round(baseline.equipment_cost_wan * factor, 12),
        "roof_equipment_cost_wan": round(baseline.roof_equipment_cost_wan * factor, 12),
        "roof_civil_cost_wan": round(baseline.roof_civil_cost_wan * factor, 12),
        "parking_equipment_cost_wan": round(baseline.parking_equipment_cost_wan * factor, 12),
        "parking_civil_cost_wan": round(baseline.parking_civil_cost_wan * factor, 12),
        "carport_steel_cost_wan": round(baseline.carport_steel_cost_wan * factor, 12),
        "other_cost_wan": round(baseline.other_cost_wan * factor, 12),
        "equity_capital_wan": round(baseline.equity_capital_wan * factor, 12),
        "loan_amount_wan": round(baseline.loan_amount_wan * factor, 12),
        "insurance_cost_wan_per_year": round(baseline.insurance_cost_wan_per_year * factor, 12),
    }
    return baseline.model_copy(update=scaled_fields)


def _evaluate_case(
    project_input: NormalizedProjectInput,
    build_cost: BuildCostResult,
    *,
    weighted_price_gap_override: float | None = None,
    consumption_ratio_override: float | None = None,
):
    revenue = calculate_revenue(
        project_input,
        build_cost,
        weighted_price_gap_override=weighted_price_gap_override,
        consumption_ratio_override=consumption_ratio_override,
    )
    cost = calculate_cost(project_input, build_cost)
    depreciation = calculate_depreciation(project_input, build_cost)
    debt_schedule = annuity_debt_schedule(
        build_cost.scheduled_loan_amount_wan,
        project_input.advanced.financing_interest_rate,
        project_input.advanced.financing_term_years,
    )
    tax = calculate_tax(
        project_input,
        revenue,
        cost,
        debt_schedule.annual_interest_wan,
        depreciation.yearly_depreciation_wan,
    )
    profit = calculate_profit(
        project_input,
        revenue,
        cost,
        debt_schedule.annual_interest_wan,
        depreciation.yearly_depreciation_wan,
        tax,
    )
    cashflow = calculate_cashflow(
        project_input,
        build_cost.total_investment_wan,
        build_cost.equity_capital_wan,
        revenue,
        cost,
        tax,
        debt_schedule.annual_payment_wan,
    )
    return revenue, cost, depreciation, tax, profit, cashflow


def generate_sensitivity(project_input: NormalizedProjectInput) -> SensitivityResult:
    baseline_build_cost = calculate_build_cost(project_input)

    consumption_x_values = [float(value) for value in range(25, 101, 5)]
    project_price_y_values = [round(3.0 + 0.1 * step, 10) for step in range(19)]
    irr_vs_consumption_values: list[list[float]] = []
    for project_price in project_price_y_values:
        scaled_build_cost = _scale_build_cost(baseline_build_cost, project_price)
        row: list[float] = []
        for consumption_pct in consumption_x_values:
            _, _, _, _, _, cashflow = _evaluate_case(
                project_input,
                scaled_build_cost,
                consumption_ratio_override=consumption_pct / 100.0,
            )
            row.append(round(cashflow.project_irr * 100, 12))
        irr_vs_consumption_values.append(row)

    weighted_price_x_values = [round(1.0 + 0.1 * step, 10) for step in range(16)]
    total_price_y_values = [round(6.5 + 0.1 * step, 10) for step in range(19)]
    irr_vs_weighted_price_values: list[list[float]] = []
    payback_vs_weighted_price_values: list[list[float]] = []
    for total_price in total_price_y_values:
        scaled_build_cost = _scale_build_cost(baseline_build_cost, total_price)
        irr_row: list[float] = []
        payback_row: list[float] = []
        for weighted_price in weighted_price_x_values:
            _, _, _, _, _, cashflow = _evaluate_case(
                project_input,
                scaled_build_cost,
                weighted_price_gap_override=weighted_price,
            )
            irr_row.append(round(cashflow.project_irr * 100, 12))
            payback_row.append(round(cashflow.project_static_payback_years, 12))
        irr_vs_weighted_price_values.append(irr_row)
        payback_vs_weighted_price_values.append(payback_row)

    return SensitivityResult(
        irr_vs_consumption=SensitivityMatrix(
            id="sensitivity_irr_vs_consumption",
            title_key="section.sensitivity_irr_vs_consumption",
            x_label="光伏消纳率",
            y_label="项目总价",
            x_values=consumption_x_values,
            y_values=project_price_y_values,
            values=irr_vs_consumption_values,
            unit="%",
        ),
        irr_vs_weighted_price=SensitivityMatrix(
            id="sensitivity_irr_vs_weighted_price",
            title_key="section.sensitivity_irr_vs_weighted_price",
            x_label="加权电价",
            y_label="项目总价",
            x_values=weighted_price_x_values,
            y_values=total_price_y_values,
            values=irr_vs_weighted_price_values,
            unit="%",
        ),
        payback_vs_weighted_price=SensitivityMatrix(
            id="sensitivity_payback_vs_weighted_price",
            title_key="section.sensitivity_payback_vs_weighted_price",
            x_label="加权电价",
            y_label="项目总价",
            x_values=weighted_price_x_values,
            y_values=total_price_y_values,
            values=payback_vs_weighted_price_values,
            unit="年",
        ),
    )
