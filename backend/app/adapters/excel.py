from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook

from app.config import EXCEL_TEMPLATE_PATH
from app.domain.models.schemas import ComparisonEntry, ProjectInput, ReportOutputBundle


SHEET_SUMMARY = "01投资收益汇总表"
SHEET_SENSITIVITY_COST = "01-1敏感性分析"
SHEET_SENSITIVITY_SPREAD = "01-2敏感性分析"
SHEET_PARAMETERS = "02基础参数-税率成本"
SHEET_REPORT = "项目报告输出表"

INPUT_CELL_MAP = {
    "capacity_kwh": (SHEET_PARAMETERS, "D3"),
    "pcs_kw": (SHEET_PARAMETERS, "D4"),
    "annual_run_days": (SHEET_PARAMETERS, "D5"),
    "annual_operation_fee_per_wh": (SHEET_PARAMETERS, "D12"),
    "project_years": (SHEET_PARAMETERS, "D18"),
    "charge_efficiency": (SHEET_PARAMETERS, "D19"),
    "discharge_efficiency": (SHEET_PARAMETERS, "D20"),
    "depth_of_discharge": (SHEET_PARAMETERS, "D21"),
    "loan_ratio": (SHEET_PARAMETERS, "L3"),
    "loan_years": (SHEET_PARAMETERS, "L4"),
    "loan_interest_rate": (SHEET_PARAMETERS, "L5"),
    "enterprise_income_tax_rate": (SHEET_PARAMETERS, "L18"),
    "discount_rate": (SHEET_PARAMETERS, "L19"),
    "spread_income_tax_rate": (SHEET_PARAMETERS, "L20"),
    "weighted_discharge_price": (SHEET_PARAMETERS, "E27"),
    "weighted_charge_price": (SHEET_PARAMETERS, "E28"),
    "first_year_run_days": (SHEET_SENSITIVITY_SPREAD, "B1"),
    "build_unit_cost_per_wh": (SHEET_SENSITIVITY_SPREAD, "B2"),
    "spread_price": (SHEET_SENSITIVITY_SPREAD, "B3"),
    "revenue_share_ratio": (SHEET_SENSITIVITY_SPREAD, "B4"),
}


@dataclass
class ExcelPreparationResult:
    status: str
    messages: list[str]
    input_workbook_path: Path
    output_workbook_path: Path
    recalculated: bool


@dataclass
class ExcelReferenceResult:
    status: str
    messages: list[str]
    workbook_path: Path
    summary_metrics: dict[str, float]
    discharge_rows: list[dict[str, float]]
    operating_cost_rows: list[dict[str, float]]
    tax_rows: list[dict[str, float]]
    profit_rows: list[dict[str, float]]
    sensitivity_cost_vs_days: dict[str, list]
    sensitivity_spread_vs_days: dict[str, list]


def _safe_float(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class ExcelAdapter:
    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or EXCEL_TEMPLATE_PATH

    def prepare_reference_workbook(
        self,
        project_input: ProjectInput,
        input_destination: Path,
        output_destination: Path,
    ) -> ExcelPreparationResult:
        if not self.template_path.exists():
            return ExcelPreparationResult(
                status="template_missing",
                messages=["Excel template not found; reference workbook not generated."],
                input_workbook_path=input_destination,
                output_workbook_path=output_destination,
                recalculated=False,
            )

        input_destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.template_path, input_destination)
        workbook = load_workbook(input_destination)
        for field_name, (sheet_name, cell) in INPUT_CELL_MAP.items():
            workbook[sheet_name][cell] = getattr(project_input, field_name)
        workbook.save(input_destination)
        workbook.close()

        shutil.copy2(input_destination, output_destination)
        recalculated, recalc_messages = self._recalculate_with_excel(output_destination)
        status = "recalculated_with_excel" if recalculated else "prepared_without_recalc"
        return ExcelPreparationResult(
            status=status,
            messages=recalc_messages,
            input_workbook_path=input_destination,
            output_workbook_path=output_destination,
            recalculated=recalculated,
        )

    def _recalculate_with_excel(self, workbook_path: Path) -> tuple[bool, list[str]]:
        if workbook_path.suffix.lower() != ".xlsx":
            return False, [f"Unsupported workbook format for recalculation: {workbook_path.suffix}"]

        script_content = """
param([string]$WorkbookPath)
$ErrorActionPreference = 'Stop'
$excel = $null
$workbook = $null
try {
  $excel = New-Object -ComObject Excel.Application
  $excel.Visible = $false
  $excel.DisplayAlerts = $false
  $workbook = $excel.Workbooks.Open($WorkbookPath)
  $workbook.RefreshAll()
  $excel.CalculateFullRebuild()
  Start-Sleep -Milliseconds 800
  $workbook.Save()
  Write-Output 'EXCEL_RECALC_OK'
}
finally {
  if ($workbook -ne $null) {
    $workbook.Close($true)
  }
  if ($excel -ne $null) {
    $excel.Quit()
  }
  [System.GC]::Collect()
  [System.GC]::WaitForPendingFinalizers()
}
""".strip()

        script_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8") as handle:
                handle.write(script_content)
                script_path = Path(handle.name)

            completed = subprocess.run(
                [
                    "powershell.exe",
                    "-NoLogo",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(script_path),
                    str(workbook_path.resolve()),
                ],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
        except FileNotFoundError:
            return False, ["PowerShell is unavailable; skipping Excel recalculation."]
        except subprocess.TimeoutExpired:
            return False, ["Excel recalculation timed out after 180 seconds."]
        finally:
            if script_path is not None and script_path.exists():
                script_path.unlink(missing_ok=True)

        stdout = (completed.stdout or "").strip()
        stderr = (completed.stderr or "").strip()
        if completed.returncode == 0 and "EXCEL_RECALC_OK" in stdout:
            return True, ["Reference workbook recalculated through local Excel COM subprocess."]

        messages = ["Excel COM recalculation failed; falling back to cached workbook values."]
        if stdout:
            messages.append(f"stdout: {stdout}")
        if stderr:
            messages.append(f"stderr: {stderr}")
        return False, messages

    def extract_reference_results(self, workbook_path: Path) -> ExcelReferenceResult:
        workbook = load_workbook(workbook_path, data_only=True)
        summary_sheet = workbook[SHEET_SUMMARY]
        report_sheet = workbook[SHEET_REPORT]
        sensitivity_cost_sheet = workbook[SHEET_SENSITIVITY_COST]
        sensitivity_spread_sheet = workbook[SHEET_SENSITIVITY_SPREAD]
        cost_sheet = workbook["05成本"]
        tax_sheet = workbook["06税金"]
        profit_sheet = workbook["08损益测算表"]

        summary_metrics = {
            "total_investment": _safe_float(summary_sheet["E8"].value) or 0.0,
            "total_revenue": _safe_float(summary_sheet["E11"].value) or 0.0,
            "payback_years": _safe_float(summary_sheet["E15"].value) or 0.0,
            "irr": ((_safe_float(summary_sheet["E17"].value) or 0.0) * 100),
            "npv": _safe_float(summary_sheet["E18"].value) or 0.0,
            "roi": ((_safe_float(summary_sheet["E24"].value) or 0.0) * 100),
        }

        discharge_rows: list[dict[str, float]] = []
        groups = [
            (1, 3, 6),
            (5, 7, 10),
            (9, 11, 14),
            (13, 15, 18),
            (17, 19, 22),
        ]
        for start_year, start_row, end_row in groups:
            start_col = 3
            end_col = 6
            for year_offset, col_idx in enumerate(range(start_col, end_col + 1)):
                year = start_year + year_offset
                discharge_rows.append(
                    {
                        "year": float(year),
                        "discharge_mwh": ((_safe_float(report_sheet.cell(start_row, col_idx).value) or 0.0) * 10),
                        "revenue_wan": _safe_float(report_sheet.cell(start_row + 1, col_idx).value) or 0.0,
                        "customer_revenue_wan": _safe_float(report_sheet.cell(start_row + 2, col_idx).value) or 0.0,
                    }
                )

        operating_cost_rows: list[dict[str, float]] = []
        tax_rows: list[dict[str, float]] = []
        profit_rows: list[dict[str, float]] = []
        for year_offset, col_idx in enumerate(range(5, 25), start=1):
            operating_cost_rows.append(
                {
                    "year": float(year_offset),
                    "opex_wan": _safe_float(cost_sheet.cell(7, col_idx).value) or 0.0,
                    "insurance_wan": _safe_float(cost_sheet.cell(10, col_idx).value) or 0.0,
                    "risk_reserve_wan": _safe_float(cost_sheet.cell(11, col_idx).value) or 0.0,
                    "depreciation_wan": _safe_float(cost_sheet.cell(13, col_idx).value) or 0.0,
                }
            )
        for year_offset, col_idx in enumerate(range(4, 24)):
            tax_rows.append(
                {
                    "year": float(year_offset),
                    "vat_wan": _safe_float(tax_sheet.cell(3, col_idx).value) or 0.0,
                    "surcharge_wan": _safe_float(tax_sheet.cell(8, col_idx).value) or 0.0,
                    "capital_income_tax_wan": _safe_float(tax_sheet.cell(15, col_idx).value) or 0.0,
                    "total_tax_wan": _safe_float(tax_sheet.cell(16, col_idx).value) or 0.0,
                }
            )
        for year_offset, col_idx in enumerate(range(6, 26), start=0):
            profit_rows.append(
                {
                    "year": float(year_offset),
                    "total_profit_wan": _safe_float(profit_sheet.cell(22, col_idx).value) or 0.0,
                    "capital_income_tax_wan": _safe_float(profit_sheet.cell(25, col_idx).value) or 0.0,
                    "project_income_tax_wan": _safe_float(profit_sheet.cell(31, col_idx).value) or 0.0,
                    "net_profit_wan": _safe_float(profit_sheet.cell(26, col_idx).value) or 0.0,
                    "ebit_wan": _safe_float(profit_sheet.cell(28, col_idx).value) or 0.0,
                    "ebitda_wan": _safe_float(profit_sheet.cell(27, col_idx).value) or 0.0,
                }
            )

        sensitivity_cost = {
            "x_values": [(_safe_float(sensitivity_cost_sheet.cell(1, col).value) or 0.0) for col in range(2, 19)],
            "y_values": [(_safe_float(sensitivity_cost_sheet.cell(row, 1).value) or 0.0) for row in range(2, 16)],
            "values": [
                [((_safe_float(sensitivity_cost_sheet.cell(row, col).value) or 0.0) * 100) for col in range(2, 19)]
                for row in range(2, 16)
            ],
        }
        sensitivity_spread = {
            "x_values": [(_safe_float(sensitivity_spread_sheet.cell(24, col).value) or 0.0) for col in range(3, 20)],
            "y_values": [(_safe_float(sensitivity_spread_sheet.cell(row, 2).value) or 0.0) for row in range(25, 37)],
            "values": [
                [((_safe_float(sensitivity_spread_sheet.cell(row, col).value) or 0.0) * 100) for col in range(3, 20)]
                for row in range(25, 37)
            ],
        }
        workbook.close()

        return ExcelReferenceResult(
            status="extracted",
            messages=[f"Extracted reference values from {workbook_path.name}."],
            workbook_path=workbook_path,
            summary_metrics=summary_metrics,
            discharge_rows=discharge_rows,
            operating_cost_rows=operating_cost_rows,
            tax_rows=tax_rows,
            profit_rows=profit_rows,
            sensitivity_cost_vs_days=sensitivity_cost,
            sensitivity_spread_vs_days=sensitivity_spread,
        )

    def build_comparison_report(
        self,
        report_bundle: ReportOutputBundle,
        reference: ExcelReferenceResult,
    ) -> list[ComparisonEntry]:
        entries: list[ComparisonEntry] = []

        def append_entry(
            category: str,
            target_id: str,
            label: str,
            engine_value: float | None,
            excel_value: float | None,
        ) -> None:
            if engine_value is None or excel_value is None:
                entries.append(
                    ComparisonEntry(
                        category=category,
                        target_id=target_id,
                        label=label,
                        engine_value=engine_value,
                        excel_value=excel_value,
                        delta=None,
                        delta_ratio=None,
                        status="missing",
                    )
                )
                return

            delta = round(engine_value - excel_value, 4)
            delta_ratio = None if excel_value == 0 else round(delta / excel_value, 4)
            magnitude = abs(delta_ratio) if delta_ratio is not None else abs(delta)
            status = "match" if magnitude <= 0.03 else "warning" if magnitude <= 0.1 else "mismatch"
            entries.append(
                ComparisonEntry(
                    category=category,
                    target_id=target_id,
                    label=label,
                    engine_value=round(engine_value, 4),
                    excel_value=round(excel_value, 4),
                    delta=delta,
                    delta_ratio=delta_ratio,
                    status=status,
                )
            )

        summary_lookup = {metric.id: metric.value for metric in report_bundle.summary_metrics}
        summary_categories = {
            "total_investment": "build_cost",
            "total_revenue": "revenue",
            "irr": "cashflow",
            "npv": "cashflow",
            "payback_years": "cashflow",
            "roi": "profit",
        }
        for key, excel_value in reference.summary_metrics.items():
            append_entry(summary_categories.get(key, "summary"), key, key, summary_lookup.get(key), excel_value)

        excel_rows = {int(item["year"]): item for item in reference.discharge_rows}
        focus_years = {1, max(1, len(report_bundle.discharge_revenue_table.rows) // 2), 10}
        for row in report_bundle.discharge_revenue_table.rows:
            year = int(float(row.values["year"]))
            excel_row = excel_rows.get(year)
            if year not in focus_years:
                continue
            append_entry(
                "revenue",
                f"year_{year}_discharge",
                f"year_{year}_discharge",
                float(row.values["discharge_mwh"]),
                excel_row["discharge_mwh"] if excel_row else None,
            )
            append_entry(
                "revenue",
                f"year_{year}_revenue",
                f"year_{year}_revenue",
                float(row.values["revenue_wan"]),
                excel_row["revenue_wan"] if excel_row else None,
            )

        cost_matrix_points = [
            (0, 0, "cost_matrix_top_left"),
            (
                len(report_bundle.sensitivity_matrix_cost_vs_days.y_values) // 2,
                len(report_bundle.sensitivity_matrix_cost_vs_days.x_values) // 2,
                "cost_matrix_center",
            ),
            (-1, -1, "cost_matrix_bottom_right"),
        ]
        for row_idx, col_idx, label in cost_matrix_points:
            append_entry(
                "sensitivity_cost_vs_days",
                label,
                label,
                report_bundle.sensitivity_matrix_cost_vs_days.values[row_idx][col_idx] * 100,
                reference.sensitivity_cost_vs_days["values"][row_idx][col_idx],
            )

        spread_matrix_points = [
            (0, 0, "spread_matrix_top_left"),
            (
                len(report_bundle.sensitivity_matrix_spread_vs_days.y_values) // 2,
                len(report_bundle.sensitivity_matrix_spread_vs_days.x_values) // 2,
                "spread_matrix_center",
            ),
            (-1, -1, "spread_matrix_bottom_right"),
        ]
        for row_idx, col_idx, label in spread_matrix_points:
            append_entry(
                "sensitivity_spread_vs_days",
                label,
                label,
                report_bundle.sensitivity_matrix_spread_vs_days.values[row_idx][col_idx] * 100,
                reference.sensitivity_spread_vs_days["values"][row_idx][col_idx],
            )

        return entries

    def dump_reference_payload(self, reference: ExcelReferenceResult, destination: Path) -> None:
        destination.write_text(
            json.dumps(
                {
                    "status": reference.status,
                    "messages": reference.messages,
                    "summary_metrics": reference.summary_metrics,
                    "discharge_rows": reference.discharge_rows,
                    "operating_cost_rows": reference.operating_cost_rows,
                    "tax_rows": reference.tax_rows,
                    "profit_rows": reference.profit_rows,
                    "sensitivity_cost_vs_days": reference.sensitivity_cost_vs_days,
                    "sensitivity_spread_vs_days": reference.sensitivity_spread_vs_days,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
