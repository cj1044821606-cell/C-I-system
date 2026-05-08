from __future__ import annotations

from pydantic import BaseModel

from app.domain.engines.build_cost import BuildCostResult
from app.domain.models.schemas import NormalizedProjectInput


MAX_REPORT_YEARS = 25


class RevenueYear(BaseModel):
    year: int
    generation_wan_kwh: float
    gross_revenue_wan: float
    revenue_no_tax_wan: float
    output_vat_wan: float
    subsidy_revenue_wan: float
    sell_revenue_wan: float


class RevenueResult(BaseModel):
    yearly: list[RevenueYear]
    total_generation_wan_kwh: float
    total_revenue_wan: float
    weighted_price_gap_rmb_per_kwh: float
    full_generation_wan_kwh: float


def _apply_subsidy_receipt_schedule(
    theoretical_values: list[float],
    *,
    first_collect_year: int,
) -> list[float]:
    received: list[float] = []
    cumulative_theoretical = 0.0
    for year, value in enumerate(theoretical_values, start=1):
        cumulative_theoretical += value
        if year < first_collect_year:
            received.append(0.0)
        elif year == first_collect_year:
            received.append(round(cumulative_theoretical, 12))
        else:
            received.append(round(value, 12))
    return received


def calculate_revenue(
    project_input: NormalizedProjectInput,
    build_cost: BuildCostResult,
    *,
    weighted_price_gap_override: float | None = None,
    consumption_ratio_override: float | None = None,
) -> RevenueResult:
    weighted_price_gap = (
        project_input.weighted_price_gap_rmb_per_kwh
        if weighted_price_gap_override is None
        else weighted_price_gap_override
    )
    consumption_ratio = (
        project_input.consumption_ratio
        if consumption_ratio_override is None
        else consumption_ratio_override
    )

    full_generation_wan_kwh = round(project_input.year1_effective_hours * build_cost.installed_capacity_wan_kw, 12)

    generation_series: list[float] = []
    previous_generation = round(full_generation_wan_kwh * consumption_ratio, 12)
    for year in range(1, MAX_REPORT_YEARS + 1):
        if year > project_input.operation_years:
            generation_series.append(0.0)
            continue
        if year == 1:
            current_generation = previous_generation
        elif year == 2:
            current_generation = previous_generation * (1 - project_input.advanced.first_year_degradation)
        elif year <= 10:
            current_generation = previous_generation * (1 - project_input.advanced.year_2_10_degradation)
        else:
            current_generation = previous_generation * (1 - project_input.advanced.year_11_25_degradation)
        current_generation = round(current_generation, 12)
        generation_series.append(current_generation)
        previous_generation = current_generation

    national_subsidy_theoretical: list[float] = []
    local_subsidy_theoretical: list[float] = []
    for year, generation_wan_kwh in enumerate(generation_series, start=1):
        national_subsidy_theoretical.append(
            round(
                project_input.advanced.national_subsidy_price_rmb_per_kwh * generation_wan_kwh
                if year <= project_input.advanced.national_subsidy_years
                else 0.0,
                12,
            )
        )
        local_subsidy_theoretical.append(
            round(
                project_input.advanced.local_subsidy_price_rmb_per_kwh * generation_wan_kwh
                if year <= project_input.advanced.local_subsidy_years
                else 0.0,
                12,
            )
        )

    national_subsidy_received = _apply_subsidy_receipt_schedule(
        national_subsidy_theoretical,
        first_collect_year=project_input.advanced.national_subsidy_first_collect_year,
    )
    local_subsidy_received = _apply_subsidy_receipt_schedule(
        local_subsidy_theoretical,
        first_collect_year=project_input.advanced.local_subsidy_first_collect_year,
    )

    yearly: list[RevenueYear] = []
    total_generation_wan_kwh = 0.0
    total_revenue_wan = 0.0
    for year, generation_wan_kwh in enumerate(generation_series, start=1):
        if generation_wan_kwh <= 0:
            gross_revenue_wan = 0.0
            subsidy_revenue_wan = 0.0
            sell_revenue_wan = 0.0
        else:
            price_gap_revenue_wan = weighted_price_gap * generation_wan_kwh
            sell_revenue_wan = max(full_generation_wan_kwh - generation_wan_kwh, 0.0) * project_input.sell_price_rmb_per_kwh
            subsidy_revenue_wan = national_subsidy_received[year - 1] + local_subsidy_received[year - 1]
            gross_revenue_wan = price_gap_revenue_wan + subsidy_revenue_wan + sell_revenue_wan

        output_vat_wan = gross_revenue_wan * project_input.advanced.equipment_vat_rate
        revenue_no_tax_wan = gross_revenue_wan - output_vat_wan
        yearly.append(
            RevenueYear(
                year=year,
                generation_wan_kwh=round(generation_wan_kwh, 12),
                gross_revenue_wan=round(gross_revenue_wan, 12),
                revenue_no_tax_wan=round(revenue_no_tax_wan, 12),
                output_vat_wan=round(output_vat_wan, 12),
                subsidy_revenue_wan=round(subsidy_revenue_wan, 12),
                sell_revenue_wan=round(sell_revenue_wan, 12),
            )
        )
        total_generation_wan_kwh += generation_wan_kwh
        total_revenue_wan += gross_revenue_wan

    return RevenueResult(
        yearly=yearly,
        total_generation_wan_kwh=round(total_generation_wan_kwh, 12),
        total_revenue_wan=round(total_revenue_wan, 12),
        weighted_price_gap_rmb_per_kwh=round(weighted_price_gap, 12),
        full_generation_wan_kwh=full_generation_wan_kwh,
    )
