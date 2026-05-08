from __future__ import annotations

from app.domain.models.schemas import AdvancedInput, NormalizedAdvancedInput, NormalizedProjectInput, ProjectInput


def _ratio_from_pct(value: float) -> float:
    return round(value / 100.0, 8)


def _effective_total_cost_wan(
    capacity_value: float,
    unit_cost: float,
    override_value: float | None,
) -> float:
    derived_value = capacity_value * unit_cost / 10.0
    return round(override_value if override_value is not None else derived_value, 6)


def _money_to_rmb(value: float, exchange_rate: float) -> float:
    return round(value * exchange_rate, 12)


def _normalize_advanced_input(advanced: AdvancedInput) -> NormalizedAdvancedInput:
    exchange_rate = advanced.usd_to_rmb_exchange_rate
    return NormalizedAdvancedInput(
        usd_to_rmb_exchange_rate=exchange_rate,
        diesel_price_rmb_per_l=_money_to_rmb(advanced.diesel_price_rmb_per_l, exchange_rate),
        diesel_generation_kwh_per_l=advanced.diesel_generation_kwh_per_l,
        grid_price_rmb_per_kwh=_money_to_rmb(advanced.grid_price_rmb_per_kwh, exchange_rate),
        client_discharge_diesel_ratio=_ratio_from_pct(advanced.client_discharge_diesel_ratio_pct),
        client_charge_pv_ratio=_ratio_from_pct(advanced.client_charge_pv_ratio_pct),
        dry_season_days=advanced.dry_season_days,
        rainy_season_days=advanced.rainy_season_days,
        first_year_degradation=_ratio_from_pct(advanced.first_year_degradation_pct),
        year_2_10_degradation=_ratio_from_pct(advanced.year_2_10_degradation_pct),
        year_11_25_degradation=_ratio_from_pct(advanced.year_11_25_degradation_pct),
        depreciation_years=advanced.depreciation_years,
        residual_value_rate=_ratio_from_pct(advanced.residual_value_rate_pct),
        equipment_vat_rate=_ratio_from_pct(advanced.equipment_vat_rate_pct),
        construction_vat_rate=_ratio_from_pct(advanced.construction_vat_rate_pct),
        consulting_vat_rate=_ratio_from_pct(advanced.consulting_vat_rate_pct),
        urban_maintenance_tax_rate=_ratio_from_pct(advanced.urban_maintenance_tax_pct),
        education_surcharge_rate=_ratio_from_pct(advanced.education_surcharge_pct),
        local_education_surcharge_rate=_ratio_from_pct(advanced.local_education_surcharge_pct),
        national_subsidy_price_rmb_per_kwh=_money_to_rmb(advanced.national_subsidy_price_rmb_per_kwh, exchange_rate),
        national_subsidy_years=advanced.national_subsidy_years,
        national_subsidy_first_collect_year=advanced.national_subsidy_first_collect_year,
        local_subsidy_price_rmb_per_kwh=_money_to_rmb(advanced.local_subsidy_price_rmb_per_kwh, exchange_rate),
        local_subsidy_years=advanced.local_subsidy_years,
        local_subsidy_first_collect_year=advanced.local_subsidy_first_collect_year,
        fixed_asset_ratio=_ratio_from_pct(advanced.fixed_asset_ratio_pct),
        input_vat_credit_factor=_ratio_from_pct(advanced.input_vat_credit_factor_pct),
        annual_fixed_operating_expense_wan=_money_to_rmb(advanced.annual_fixed_operating_expense_wan, exchange_rate),
        parking_capacity_mw=advanced.parking_capacity_mw,
        roof_discount_ratio=_ratio_from_pct(advanced.roof_discount_pct),
        parking_discount_ratio=_ratio_from_pct(advanced.parking_discount_pct),
        voltage_level=advanced.voltage_level,
        overhaul_cost_rmb_per_w=_money_to_rmb(advanced.overhaul_cost_rmb_per_w, exchange_rate),
        maintenance_cost_rmb_per_w=_money_to_rmb(advanced.maintenance_cost_rmb_per_w, exchange_rate),
        annual_opex_growth=_ratio_from_pct(advanced.annual_opex_growth_pct),
        manual_labor_cost_wan_per_year=_money_to_rmb(advanced.manual_labor_cost_wan_per_year, exchange_rate),
        insurance_rate=_ratio_from_pct(advanced.insurance_rate_pct),
        financing_equity_ratio=_ratio_from_pct(advanced.financing_equity_ratio_pct),
        financing_loan_ratio=_ratio_from_pct(advanced.financing_loan_ratio_pct),
        financing_interest_rate=_ratio_from_pct(advanced.financing_interest_rate_pct),
        financing_term_years=advanced.financing_term_years,
        replacement_year=advanced.replacement_year,
        replacement_material_cost_wan=_money_to_rmb(advanced.replacement_material_cost_wan, exchange_rate),
        replacement_depreciation_years=advanced.replacement_depreciation_years,
        replacement_residual_value_rate=_ratio_from_pct(advanced.replacement_residual_value_rate_pct),
    )


def normalize_input(payload: ProjectInput) -> NormalizedProjectInput:
    normalized_advanced = _normalize_advanced_input(payload.advanced)
    exchange_rate = normalized_advanced.usd_to_rmb_exchange_rate
    storage_total_cost_wan = _effective_total_cost_wan(
        payload.storage_capacity_kwh,
        _money_to_rmb(payload.storage_unit_cost_rmb_per_wh, exchange_rate),
        None if payload.storage_total_cost_wan_override is None else _money_to_rmb(payload.storage_total_cost_wan_override, exchange_rate),
    )
    pv_total_cost_wan = _effective_total_cost_wan(
        payload.pv_capacity_kwp,
        _money_to_rmb(payload.pv_unit_cost_rmb_per_w, exchange_rate),
        None if payload.pv_total_cost_wan_override is None else _money_to_rmb(payload.pv_total_cost_wan_override, exchange_rate),
    )

    diesel_unit_price = (
        normalized_advanced.diesel_price_rmb_per_l / normalized_advanced.diesel_generation_kwh_per_l
    )
    weighted_discharge_price = (
        diesel_unit_price * normalized_advanced.client_discharge_diesel_ratio
        + normalized_advanced.grid_price_rmb_per_kwh * (1 - normalized_advanced.client_discharge_diesel_ratio)
    )
    weighted_charge_price = normalized_advanced.grid_price_rmb_per_kwh * (1 - normalized_advanced.client_charge_pv_ratio)
    weighted_price_gap = round(weighted_discharge_price - weighted_charge_price, 12)

    return NormalizedProjectInput(
        project_name=payload.project_name.strip(),
        storage_capacity_kwh=payload.storage_capacity_kwh,
        storage_unit_cost_rmb_per_wh=_money_to_rmb(payload.storage_unit_cost_rmb_per_wh, exchange_rate),
        storage_total_cost_wan=storage_total_cost_wan,
        pv_capacity_kwp=payload.pv_capacity_kwp,
        pv_unit_cost_rmb_per_w=_money_to_rmb(payload.pv_unit_cost_rmb_per_w, exchange_rate),
        pv_total_cost_wan=pv_total_cost_wan,
        year1_effective_hours=payload.year1_effective_hours,
        consumption_ratio=_ratio_from_pct(payload.consumption_ratio_pct),
        sell_price_rmb_per_kwh=_money_to_rmb(payload.sell_price_rmb_per_kwh, exchange_rate),
        operation_years=payload.operation_years,
        discount_rate=_ratio_from_pct(payload.discount_rate_pct),
        income_tax_rate_year_1_3=_ratio_from_pct(payload.income_tax_rate_year_1_3_pct),
        income_tax_rate_year_4_6=_ratio_from_pct(payload.income_tax_rate_year_4_6_pct),
        income_tax_rate_year_7_25=_ratio_from_pct(payload.income_tax_rate_year_7_25_pct),
        pv_power_kw=payload.pv_power_kw if payload.pv_power_kw is not None else payload.pv_capacity_kwp,
        pv_tilt_degree=payload.pv_tilt_degree,
        latitude=payload.latitude,
        longitude=payload.longitude,
        weighted_price_gap_rmb_per_kwh=weighted_price_gap,
        advanced=normalized_advanced,
    )
