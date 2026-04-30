from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult


class DepreciationResult(BaseModel):
    annual_depreciation_wan: float
    depreciation_years: int
    yearly_depreciation_wan: list[float]
    total_depreciation_wan: float


def calculate_depreciation(build_cost: BuildCostResult, years: int = 5) -> DepreciationResult:
    annual = round(
        (
            build_cost.storage_system_cost_wan * 0.95
            + build_cost.module_cost_wan * 0.95
            + build_cost.construction_cost_wan
            + build_cost.business_cost_wan
        )
        / years,
        5,
    )
    yearly = [annual if year < years else 0.0 for year in range(20)]
    return DepreciationResult(
        annual_depreciation_wan=annual,
        depreciation_years=years,
        yearly_depreciation_wan=yearly,
        total_depreciation_wan=round(sum(yearly), 5),
    )
