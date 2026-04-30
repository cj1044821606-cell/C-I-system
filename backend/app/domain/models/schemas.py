from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


RunMode = Literal["excel_only", "pv_only", "full", "engine_compare"]


class ProjectInput(BaseModel):
    project_name: str = Field(min_length=1, max_length=200)
    capacity_kwh: float = Field(gt=0)
    pcs_kw: float = Field(gt=0)
    annual_run_days: int = Field(gt=0, le=366)
    first_year_run_days: int = Field(gt=0, le=366)
    build_unit_cost_per_wh: float = Field(gt=0)
    spread_price: float = Field(gt=0)
    revenue_share_ratio: float = Field(ge=0, le=1)
    enterprise_income_tax_rate: float = Field(ge=0, le=1)
    discount_rate: float = Field(ge=0, le=1)
    spread_income_tax_rate: float = Field(ge=0, le=1)
    weighted_charge_price: float = Field(ge=0)
    weighted_discharge_price: float = Field(ge=0)
    project_years: int = Field(default=10, gt=0, le=25)
    daily_cycles: float = Field(default=2.0, gt=0, le=10)
    charge_efficiency: float = Field(default=0.93, gt=0, le=1)
    discharge_efficiency: float = Field(default=0.93, gt=0, le=1)
    depth_of_discharge: float = Field(default=0.9, gt=0, le=1)
    annual_operation_fee_per_wh: float = Field(default=0.015, ge=0)
    loan_ratio: float = Field(default=0.7, ge=0, le=1)
    loan_years: int = Field(default=8, gt=0, le=30)
    loan_interest_rate: float = Field(default=0.04, ge=0, le=1)
    residual_value_rate: float = Field(default=0.03, ge=0, le=1)
    pv_power_kw: float = Field(gt=0)
    pv_tilt_degree: float = Field(ge=0, le=90)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    @field_validator("weighted_discharge_price")
    @classmethod
    def discharge_price_not_lower_than_charge(cls, value: float, info) -> float:
        charge_price = info.data.get("weighted_charge_price")
        if charge_price is not None and value < charge_price:
            raise ValueError("weighted_discharge_price must be >= weighted_charge_price")
        return value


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


class SummaryMetric(BaseModel):
    id: str
    label_key: str
    unit: str
    value: float
    source: Literal["engine", "excel_reference"] = "engine"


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
    source: Literal["engine", "excel_reference"] = "engine"


class ImageArtifact(BaseModel):
    id: str
    title_key: str
    path: str
    relative_path: str
    status: Literal["generated", "placeholder", "skipped"] = "placeholder"


class ArtifactStatus(BaseModel):
    engine_status: str
    excel_status: str
    pv_status: str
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


class ReportOutputBundle(BaseModel):
    summary_metrics: list[SummaryMetric]
    investment_summary_table: DataTable
    discharge_revenue_table: DataTable
    sensitivity_matrix_cost_vs_days: SensitivityMatrix
    sensitivity_matrix_spread_vs_days: SensitivityMatrix
    pv_images: list[ImageArtifact]
    artifacts: ArtifactStatus
    comparison_report: list[ComparisonEntry] = Field(default_factory=list)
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
