from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


RunMode = Literal["excel_only", "pv_only", "full", "engine_compare"]


class AdvancedInput(BaseModel):
    usd_to_rmb_exchange_rate: float = Field(default=7.2, gt=0)
    diesel_price_rmb_per_l: float = Field(default=5.05, ge=0)
    diesel_generation_kwh_per_l: float = Field(default=3.5, gt=0)
    grid_price_rmb_per_kwh: float = Field(default=0.36, ge=0)
    client_discharge_diesel_ratio_pct: float = Field(default=65.0, ge=0, le=100)
    client_charge_pv_ratio_pct: float = Field(default=63.55, ge=0, le=100)
    dry_season_days: int = Field(default=156, ge=0)
    rainy_season_days: int = Field(default=209, ge=0)
    first_year_degradation_pct: float = Field(default=2.5, ge=0, le=100)
    year_2_10_degradation_pct: float = Field(default=0.55, ge=0, le=100)
    year_11_25_degradation_pct: float = Field(default=0.55, ge=0, le=100)
    depreciation_years: int = Field(default=10, gt=0, le=30)
    residual_value_rate_pct: float = Field(default=5.0, ge=0, le=100)
    equipment_vat_rate_pct: float = Field(default=7.5, ge=0, le=100)
    construction_vat_rate_pct: float = Field(default=7.5, ge=0, le=100)
    consulting_vat_rate_pct: float = Field(default=7.5, ge=0, le=100)
    urban_maintenance_tax_pct: float = Field(default=0.0, ge=0, le=100)
    education_surcharge_pct: float = Field(default=0.0, ge=0, le=100)
    local_education_surcharge_pct: float = Field(default=0.0, ge=0, le=100)
    national_subsidy_price_rmb_per_kwh: float = Field(default=0.0, ge=0)
    national_subsidy_years: int = Field(default=20, ge=0, le=30)
    national_subsidy_first_collect_year: int = Field(default=1, ge=0, le=30)
    local_subsidy_price_rmb_per_kwh: float = Field(default=0.0, ge=0)
    local_subsidy_years: int = Field(default=3, ge=0, le=30)
    local_subsidy_first_collect_year: int = Field(default=1, ge=0, le=30)
    fixed_asset_ratio_pct: float = Field(default=100.0, ge=0, le=100)
    input_vat_credit_factor_pct: float = Field(default=0.0, ge=0, le=100)
    annual_fixed_operating_expense_wan: float = Field(default=0.0, ge=0)
    parking_capacity_mw: float = Field(default=0.0, ge=0)
    roof_discount_pct: float = Field(default=100.0, ge=0, le=100)
    parking_discount_pct: float = Field(default=100.0, ge=0, le=100)
    voltage_level: str = Field(default="1-10kV", min_length=1, max_length=50)
    overhaul_cost_rmb_per_w: float = Field(default=0.015, ge=0)
    maintenance_cost_rmb_per_w: float = Field(default=0.08, ge=0)
    annual_opex_growth_pct: float = Field(default=0.5, ge=0, le=100)
    manual_labor_cost_wan_per_year: float = Field(default=0.0, ge=0)
    insurance_rate_pct: float = Field(default=0.2, ge=0, le=100)
    financing_equity_ratio_pct: float = Field(default=30.0, ge=0, le=100)
    financing_loan_ratio_pct: float = Field(default=80.0, ge=0, le=100)
    financing_interest_rate_pct: float = Field(default=7.0, ge=0, le=100)
    financing_term_years: int = Field(default=8, gt=0, le=30)
    replacement_year: int = Field(default=11, gt=0, le=25)
    replacement_material_cost_wan: float = Field(default=20.0, ge=0)
    replacement_depreciation_years: int = Field(default=10, gt=0, le=30)
    replacement_residual_value_rate_pct: float = Field(default=5.0, ge=0, le=100)


class ProjectInput(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)
    storage_capacity_kwh: float = Field(gt=0)
    storage_unit_cost_rmb_per_wh: float = Field(gt=0)
    storage_total_cost_wan_override: float | None = Field(default=None, ge=0)
    pv_capacity_kwp: float = Field(gt=0)
    pv_unit_cost_rmb_per_w: float = Field(gt=0)
    pv_total_cost_wan_override: float | None = Field(default=None, ge=0)
    year1_effective_hours: float = Field(gt=0)
    consumption_ratio_pct: float = Field(ge=0, le=100)
    sell_price_rmb_per_kwh: float = Field(ge=0)
    operation_years: int = Field(gt=0, le=25)
    discount_rate_pct: float = Field(ge=0, le=100)
    income_tax_rate_year_1_3_pct: float = Field(ge=0, le=100)
    income_tax_rate_year_4_6_pct: float = Field(ge=0, le=100)
    income_tax_rate_year_7_25_pct: float = Field(ge=0, le=100)
    pv_power_kw: float | None = Field(default=None, gt=0)
    pv_tilt_degree: float | None = Field(default=None, ge=0, le=90)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    advanced: AdvancedInput = Field(default_factory=AdvancedInput)


class NormalizedAdvancedInput(BaseModel):
    usd_to_rmb_exchange_rate: float
    diesel_price_rmb_per_l: float
    diesel_generation_kwh_per_l: float
    grid_price_rmb_per_kwh: float
    client_discharge_diesel_ratio: float
    client_charge_pv_ratio: float
    dry_season_days: int
    rainy_season_days: int
    first_year_degradation: float
    year_2_10_degradation: float
    year_11_25_degradation: float
    depreciation_years: int
    residual_value_rate: float
    equipment_vat_rate: float
    construction_vat_rate: float
    consulting_vat_rate: float
    urban_maintenance_tax_rate: float
    education_surcharge_rate: float
    local_education_surcharge_rate: float
    national_subsidy_price_rmb_per_kwh: float
    national_subsidy_years: int
    national_subsidy_first_collect_year: int
    local_subsidy_price_rmb_per_kwh: float
    local_subsidy_years: int
    local_subsidy_first_collect_year: int
    fixed_asset_ratio: float
    input_vat_credit_factor: float
    annual_fixed_operating_expense_wan: float
    parking_capacity_mw: float
    roof_discount_ratio: float
    parking_discount_ratio: float
    voltage_level: str
    overhaul_cost_rmb_per_w: float
    maintenance_cost_rmb_per_w: float
    annual_opex_growth: float
    manual_labor_cost_wan_per_year: float
    insurance_rate: float
    financing_equity_ratio: float
    financing_loan_ratio: float
    financing_interest_rate: float
    financing_term_years: int
    replacement_year: int
    replacement_material_cost_wan: float
    replacement_depreciation_years: int
    replacement_residual_value_rate: float


class NormalizedProjectInput(BaseModel):
    project_name: str
    storage_capacity_kwh: float
    storage_unit_cost_rmb_per_wh: float
    storage_total_cost_wan: float
    pv_capacity_kwp: float
    pv_unit_cost_rmb_per_w: float
    pv_total_cost_wan: float
    year1_effective_hours: float
    consumption_ratio: float
    sell_price_rmb_per_kwh: float
    operation_years: int
    discount_rate: float
    income_tax_rate_year_1_3: float
    income_tax_rate_year_4_6: float
    income_tax_rate_year_7_25: float
    pv_power_kw: float | None
    pv_tilt_degree: float | None
    latitude: float | None
    longitude: float | None
    weighted_price_gap_rmb_per_kwh: float
    advanced: NormalizedAdvancedInput


class CreateProjectRequest(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)


class ProjectRecord(BaseModel):
    project_id: str
    project_name: str
    created_at: datetime


class CreateVersionRequest(BaseModel):
    version_name: str = Field(min_length=1, max_length=120)
    note: str = ""
    input: ProjectInput


class ProjectVersionRecord(BaseModel):
    version_id: str
    project_id: str
    version_name: str
    note: str
    created_at: datetime
    input: ProjectInput


class RunRequest(BaseModel):
    mode: RunMode = "full"


class TableColumn(BaseModel):
    key: str
    label_key: str
    unit: str | None = None


class TableRow(BaseModel):
    key: str
    values: dict[str, Any]


class DataTable(BaseModel):
    id: str
    title_key: str
    columns: list[TableColumn]
    rows: list[TableRow]
    source: Literal["engine", "excel_reference"] = "engine"


class SensitivityMatrix(BaseModel):
    id: str
    title_key: str
    x_label: str
    y_label: str
    x_values: list[float]
    y_values: list[float]
    values: list[list[float]]
    unit: str
    source: Literal["engine", "excel_reference"] = "engine"


class ArtifactStatus(BaseModel):
    engine_status: str
    excel_status: str
    pv_status: str = "disabled"
    compare_status: str
    messages: list[str] = Field(default_factory=list)


class ComparisonEntry(BaseModel):
    category: str
    target_id: str
    label: str
    engine_value: float | None
    excel_value: float | None
    delta: float | None
    delta_ratio: float | None
    status: Literal["match", "warning", "mismatch", "missing"]


class VersionManifest(BaseModel):
    project_id: str
    version_id: str
    version_name: str
    created_at: datetime
    note: str = ""


class ImageArtifact(BaseModel):
    id: str
    title_key: str
    path: str
    relative_path: str
    status: str


class CurrencyContext(BaseModel):
    display_currency: Literal["USD"] = "USD"
    usd_to_rmb_exchange_rate: float = 7.2


class ReportOutputBundle(BaseModel):
    investment_summary_table: DataTable
    generation_revenue_table: DataTable
    sensitivity_irr_vs_consumption: SensitivityMatrix
    sensitivity_irr_vs_weighted_price: SensitivityMatrix
    sensitivity_payback_vs_weighted_price: SensitivityMatrix
    pv_images: list[ImageArtifact] = Field(default_factory=list)
    artifacts: ArtifactStatus
    comparison_report: list[ComparisonEntry] = Field(default_factory=list)
    currency_context: CurrencyContext = Field(default_factory=CurrencyContext)
    version_manifest: VersionManifest


class RunJobRecord(BaseModel):
    run_id: str
    project_id: str
    version_id: str
    mode: RunMode
    status: Literal["pending", "completed", "failed"]
    created_at: datetime
    finished_at: datetime | None = None
    result_path: str | None = None
