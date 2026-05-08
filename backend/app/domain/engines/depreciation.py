from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult
from app.domain.models.schemas import NormalizedProjectInput


MAX_REPORT_YEARS = 25


class DepreciationResult(BaseModel):
    annual_depreciation_wan: float
    replacement_annual_depreciation_wan: float
    depreciation_years: int
    yearly_depreciation_wan: list[float]
    total_depreciation_wan: float


def calculate_depreciation(
    project_input: NormalizedProjectInput,
    build_cost: BuildCostResult,
) -> DepreciationResult:
    annual_depreciation_wan = round(
        build_cost.depreciation_base_wan
        * (1 - project_input.advanced.residual_value_rate)
        / project_input.advanced.depreciation_years,
        6,
    )
    replacement_annual_depreciation_wan = round(
        project_input.advanced.replacement_material_cost_wan
        * (1 - project_input.advanced.replacement_residual_value_rate)
        / project_input.advanced.replacement_depreciation_years,
        6,
    )
    yearly_depreciation_wan: list[float] = []
    replacement_end_year = (
        project_input.advanced.replacement_year + project_input.advanced.replacement_depreciation_years - 1
    )
    for year in range(1, MAX_REPORT_YEARS + 1):
        value = 0.0
        if year <= project_input.advanced.depreciation_years:
            value += annual_depreciation_wan
        if project_input.advanced.replacement_year <= year <= replacement_end_year:
            value += replacement_annual_depreciation_wan
        yearly_depreciation_wan.append(round(value, 6))
    return DepreciationResult(
        annual_depreciation_wan=annual_depreciation_wan,
        replacement_annual_depreciation_wan=replacement_annual_depreciation_wan,
        depreciation_years=project_input.advanced.depreciation_years,
        yearly_depreciation_wan=yearly_depreciation_wan,
        total_depreciation_wan=round(sum(yearly_depreciation_wan), 6),
    )
