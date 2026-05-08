from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult
from app.domain.models.schemas import NormalizedProjectInput


MAX_REPORT_YEARS = 25


class CostResult(BaseModel):
    annual_overhaul_wan_by_year: list[float]
    annual_insurance_wan_by_year: list[float]
    annual_opex_wan_by_year: list[float]
    annual_operating_cost_wan_by_year: list[float]
    annual_cash_operating_cost_wan_by_year: list[float]
    total_operating_cost_wan: float


def calculate_cost(project_input: NormalizedProjectInput, build_cost: BuildCostResult) -> CostResult:
    annual_overhaul_wan = round(
        build_cost.installed_capacity_wan_kw * project_input.advanced.overhaul_cost_rmb_per_w * 1000.0,
        6,
    )
    year1_maintenance_wan = round(
        build_cost.installed_capacity_wan_kw * project_input.advanced.maintenance_cost_rmb_per_w * 1000.0,
        6,
    )
    year1_opex_wan = round(
        project_input.advanced.manual_labor_cost_wan_per_year
        + year1_maintenance_wan
        + project_input.advanced.annual_fixed_operating_expense_wan,
        6,
    )

    annual_overhaul_wan_by_year: list[float] = []
    annual_insurance_wan_by_year: list[float] = []
    annual_opex_wan_by_year: list[float] = []
    annual_operating_cost_wan_by_year: list[float] = []
    annual_cash_operating_cost_wan_by_year: list[float] = []

    previous_opex_wan = year1_opex_wan
    for year in range(1, MAX_REPORT_YEARS + 1):
        if year > project_input.operation_years:
            annual_overhaul_wan_by_year.append(0.0)
            annual_insurance_wan_by_year.append(0.0)
            annual_opex_wan_by_year.append(0.0)
            annual_operating_cost_wan_by_year.append(0.0)
            annual_cash_operating_cost_wan_by_year.append(0.0)
            continue

        if year == 1:
            opex_wan = year1_opex_wan
        else:
            opex_wan = round(
                (previous_opex_wan - project_input.advanced.annual_fixed_operating_expense_wan)
                * (1 + project_input.advanced.annual_opex_growth)
                + project_input.advanced.annual_fixed_operating_expense_wan,
                6,
            )
        previous_opex_wan = opex_wan

        overhaul_wan = annual_overhaul_wan if year >= 6 else 0.0
        insurance_wan = build_cost.insurance_cost_wan_per_year
        operating_cost_wan = round(opex_wan + insurance_wan, 6)
        cash_operating_cost_wan = round(opex_wan + insurance_wan + overhaul_wan, 6)

        annual_overhaul_wan_by_year.append(round(overhaul_wan, 6))
        annual_insurance_wan_by_year.append(round(insurance_wan, 6))
        annual_opex_wan_by_year.append(round(opex_wan, 6))
        annual_operating_cost_wan_by_year.append(operating_cost_wan)
        annual_cash_operating_cost_wan_by_year.append(cash_operating_cost_wan)

    return CostResult(
        annual_overhaul_wan_by_year=annual_overhaul_wan_by_year,
        annual_insurance_wan_by_year=annual_insurance_wan_by_year,
        annual_opex_wan_by_year=annual_opex_wan_by_year,
        annual_operating_cost_wan_by_year=annual_operating_cost_wan_by_year,
        annual_cash_operating_cost_wan_by_year=annual_cash_operating_cost_wan_by_year,
        total_operating_cost_wan=round(sum(annual_cash_operating_cost_wan_by_year), 6),
    )
