from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult
from app.domain.models.schemas import ProjectInput


MAX_REPORT_YEARS = 20


class CostResult(BaseModel):
    annual_opex_wan: float
    annual_opex_wan_by_year: list[float]
    annual_insurance_wan_by_year: list[float]
    annual_risk_reserve_wan_by_year: list[float]
    annual_operating_cost_wan_by_year: list[float]
    total_operating_cost_wan: float
    total_cost_wan: float


def calculate_cost(project_input: ProjectInput, build_cost: BuildCostResult) -> CostResult:
    annual_opex = round(project_input.capacity_kwh * project_input.annual_operation_fee_per_wh * 1000 / 10000, 4)
    insured_asset_base = build_cost.module_cost_wan + build_cost.storage_system_cost_wan
    insurance_rate = 0.0
    risk_reserve_per_wh = 0.0

    annual_opex_by_year: list[float] = []
    annual_insurance_by_year: list[float] = []
    annual_risk_reserve_by_year: list[float] = []
    annual_operating_cost_by_year: list[float] = []

    for year in range(1, MAX_REPORT_YEARS + 1):
        if year <= project_input.project_years:
            year_opex = annual_opex
            year_insurance = round(insured_asset_base * insurance_rate, 4)
            year_risk_reserve = round(project_input.capacity_kwh * risk_reserve_per_wh * 1000 / 10000, 4)
        else:
            year_opex = 0.0
            year_insurance = 0.0
            year_risk_reserve = 0.0

        annual_opex_by_year.append(year_opex)
        annual_insurance_by_year.append(year_insurance)
        annual_risk_reserve_by_year.append(year_risk_reserve)
        annual_operating_cost_by_year.append(round(year_opex + year_insurance + year_risk_reserve, 4))

    total_operating_cost = round(sum(annual_operating_cost_by_year), 4)
    total_cost = round(build_cost.total_investment_wan + total_operating_cost, 4)
    return CostResult(
        annual_opex_wan=annual_opex,
        annual_opex_wan_by_year=annual_opex_by_year,
        annual_insurance_wan_by_year=annual_insurance_by_year,
        annual_risk_reserve_wan_by_year=annual_risk_reserve_by_year,
        annual_operating_cost_wan_by_year=annual_operating_cost_by_year,
        total_operating_cost_wan=total_operating_cost,
        total_cost_wan=total_cost,
    )
