from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook

from app.config import EXCEL_TEMPLATE_PATH
from app.domain.models.schemas import (
    ComparisonEntry,
    DataTable,
    NormalizedProjectInput,
    ReportOutputBundle,
    SensitivityMatrix,
    TableColumn,
    TableRow,
)


SHEET_BASIC = "基础参数"
SHEET_PRICE = "巴基斯坦电价计算（RMB)"
SHEET_SENSITIVITY = "敏感性分析"
SHEET_SUMMARY = "投资收益汇总表"
SHEET_LOAN = "借款还本付息计划表"

USD_TO_RMB_DEFAULT = 7.2


CORE_INPUT_CELL_MAP = {
    "storage_capacity_kwh": (SHEET_BASIC, "Q3"),
    "pv_capacity_kwp": (SHEET_BASIC, "Q5"),
    "year1_effective_hours": (SHEET_BASIC, "Q7"),
    "sell_price_rmb_per_kwh": (SHEET_BASIC, "Q11"),
    "operation_years": (SHEET_BASIC, "D32"),
    "discount_rate": (SHEET_BASIC, "D44"),
    "income_tax_rate_year_1_3": (SHEET_BASIC, "D46"),
    "income_tax_rate_year_4_6": (SHEET_BASIC, "D47"),
    "income_tax_rate_year_7_25": (SHEET_BASIC, "D48"),
}

ADVANCED_INPUT_CELL_MAP = {
    "grid_price_rmb_per_kwh": (SHEET_PRICE, "D2"),
    "diesel_price_rmb_per_l": (SHEET_PRICE, "D1"),
    "diesel_generation_kwh_per_l": (SHEET_PRICE, "F1"),
    "client_discharge_diesel_ratio": (SHEET_PRICE, "D21"),
    "client_charge_pv_ratio": (SHEET_PRICE, "D25"),
    "roof_discount_ratio": (SHEET_SENSITIVITY, "B4"),
    "first_year_degradation": (SHEET_BASIC, "D33"),
    "year_2_10_degradation": (SHEET_BASIC, "D34"),
    "year_11_25_degradation": (SHEET_BASIC, "D35"),
    "depreciation_years": (SHEET_BASIC, "D36"),
    "residual_value_rate": (SHEET_BASIC, "D37"),
    "equipment_vat_rate": (SHEET_BASIC, "D38"),
    "construction_vat_rate": (SHEET_BASIC, "D39"),
    "consulting_vat_rate": (SHEET_BASIC, "D40"),
    "urban_maintenance_tax_rate": (SHEET_BASIC, "D41"),
    "education_surcharge_rate": (SHEET_BASIC, "D42"),
    "local_education_surcharge_rate": (SHEET_BASIC, "D43"),
    "fixed_asset_ratio": (SHEET_BASIC, "D50"),
    "input_vat_credit_factor": (SHEET_BASIC, "D52"),
    "annual_fixed_operating_expense_wan": (SHEET_BASIC, "D54"),
    "overhaul_cost_rmb_per_w": (SHEET_BASIC, "D55"),
    "maintenance_cost_rmb_per_w": (SHEET_BASIC, "D56"),
    "annual_opex_growth": (SHEET_BASIC, "D57"),
    "manual_labor_cost_wan_per_year": (SHEET_BASIC, "D59"),
    "insurance_rate": (SHEET_BASIC, "D61"),
    "financing_equity_ratio": (SHEET_BASIC, "D67"),
    "financing_loan_ratio": (SHEET_LOAN, "C4"),
    "financing_interest_rate": (SHEET_BASIC, "D68"),
    "financing_term_years": (SHEET_BASIC, "D69"),
    "replacement_year": (SHEET_BASIC, "D70"),
    "replacement_material_cost_wan": (SHEET_BASIC, "D71"),
    "replacement_depreciation_years": (SHEET_BASIC, "D72"),
    "replacement_residual_value_rate": (SHEET_BASIC, "D73"),
}


SUMMARY_METRIC_ROWS = {
    "total_investment_wan": 3,
    "fixed_asset_total_wan": 4,
    "equity_capital_wan": 5,
    "total_generation_wan_kwh": 6,
    "total_revenue_wan": 7,
    "net_profit_wan": 8,
    "project_irr_pct": 10,
    "project_static_payback_years": 11,
    "project_dynamic_payback_years": 12,
    "equity_irr_pct": 13,
    "equity_static_payback_years": 14,
    "equity_dynamic_payback_years": 15,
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
    summary_values: dict[str, float]
    investment_summary_table: DataTable
    generation_revenue_table: DataTable
    sensitivity_irr_vs_consumption: SensitivityMatrix
    sensitivity_irr_vs_weighted_price: SensitivityMatrix
    sensitivity_payback_vs_weighted_price: SensitivityMatrix


def _safe_float(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _delta_ratio(engine_value: float | None, excel_value: float | None) -> float | None:
    if engine_value is None or excel_value is None:
        return None
    if excel_value == 0:
        return None if engine_value == 0 else 1.0
    return (engine_value - excel_value) / excel_value


def _status_from_delta(delta: float | None, delta_ratio: float | None, *, tolerance: float, ratio_tolerance: float) -> str:
    if delta is None:
        return "missing"
    if abs(delta) <= tolerance or (delta_ratio is not None and abs(delta_ratio) <= ratio_tolerance):
        return "match"
    if abs(delta) <= tolerance * 5 or (delta_ratio is not None and abs(delta_ratio) <= ratio_tolerance * 5):
        return "warning"
    return "mismatch"


def _wan_rmb_to_wan_usd(value: float, exchange_rate: float) -> float:
    return round(value / exchange_rate, 6)


def _rmb_to_usd(value: float, exchange_rate: float) -> float:
    return round(value / exchange_rate, 6)


class ExcelAdapter:
    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or EXCEL_TEMPLATE_PATH

    def prepare_reference_workbook(
        self,
        project_input: NormalizedProjectInput,
        input_destination: Path,
        output_destination: Path,
    ) -> ExcelPreparationResult:
        if not self.template_path.exists():
            return ExcelPreparationResult(
                status="template_missing",
                messages=["Excel 参考模板不存在，已跳过参考对拍。"],
                input_workbook_path=input_destination,
                output_workbook_path=output_destination,
                recalculated=False,
            )

        input_destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.template_path, input_destination)
        workbook = load_workbook(input_destination)

        for field_name, (sheet_name, cell) in CORE_INPUT_CELL_MAP.items():
            workbook[sheet_name][cell] = getattr(project_input, field_name)

        workbook[SHEET_BASIC]["Q4"] = round(project_input.storage_total_cost_wan * 10.0 / project_input.storage_capacity_kwh, 12)
        workbook[SHEET_BASIC]["Q6"] = round(project_input.pv_total_cost_wan * 10.0 / project_input.pv_capacity_kwp, 12)
        workbook[SHEET_SENSITIVITY]["B3"] = round(project_input.consumption_ratio * 100, 12)

        for field_name, (sheet_name, cell) in ADVANCED_INPUT_CELL_MAP.items():
            workbook[sheet_name][cell] = getattr(project_input.advanced, field_name)

        workbook.save(input_destination)
        workbook.close()

        shutil.copy2(input_destination, output_destination)
        recalculated, recalc_messages = self._recalculate_with_excel(output_destination)
        if not recalculated:
            shutil.copy2(self.template_path, output_destination)
        status = "recalculated_with_excel" if recalculated else "prepared_without_recalc"
        if not recalculated:
            recalc_messages.append("当前环境没有可用的 Excel 重算能力，读取到的是模板里已有的缓存结果。")
        return ExcelPreparationResult(
            status=status,
            messages=recalc_messages,
            input_workbook_path=input_destination,
            output_workbook_path=output_destination,
            recalculated=recalculated,
        )

    def _recalculate_with_excel(self, workbook_path: Path) -> tuple[bool, list[str]]:
        if workbook_path.suffix.lower() != ".xlsx":
            return False, [f"不支持的参考模板格式：{workbook_path.suffix}"]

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
            return False, ["当前机器没有 PowerShell/Excel COM，无法自动重算参考表。"]
        except subprocess.TimeoutExpired:
            return False, ["Excel 参考表自动重算超时。"]
        finally:
            if script_path is not None and script_path.exists():
                script_path.unlink(missing_ok=True)

        stdout = (completed.stdout or "").strip()
        stderr = (completed.stderr or "").strip()
        if completed.returncode == 0 and "EXCEL_RECALC_OK" in stdout:
            return True, ["参考模板已通过本地 Excel 自动重算。"]

        messages = ["Excel 自动重算失败，将退回模板自带缓存结果。"]
        if stdout:
            messages.append(f"stdout: {stdout}")
        if stderr:
            messages.append(f"stderr: {stderr}")
        return False, messages

    def extract_reference_results(self, workbook_path: Path, usd_to_rmb_exchange_rate: float = USD_TO_RMB_DEFAULT) -> ExcelReferenceResult:
        workbook = load_workbook(workbook_path, data_only=True)

        investment_summary_table, summary_values = self._extract_investment_summary_table(
            workbook[SHEET_SUMMARY],
            usd_to_rmb_exchange_rate,
        )
        generation_revenue_table = self._extract_generation_revenue_table(workbook[SHEET_SUMMARY], usd_to_rmb_exchange_rate)
        irr_vs_consumption = self._extract_matrix(
            workbook[SHEET_SENSITIVITY],
            matrix_id="sensitivity_irr_vs_consumption",
            title_key="section.sensitivity_irr_vs_consumption",
            x_label="光伏消纳率",
            y_label="项目总价 (USD/W)",
            x_header_row=12,
            x_range=(3, 18),
            y_header_col=2,
            y_range=(13, 31),
            unit="%",
            multiplier=100.0,
            axis_exchange_rate=usd_to_rmb_exchange_rate,
            y_currency_axis=True,
        )
        irr_vs_weighted_price = self._extract_matrix(
            workbook[SHEET_SENSITIVITY],
            matrix_id="sensitivity_irr_vs_weighted_price",
            title_key="section.sensitivity_irr_vs_weighted_price",
            x_label="加权电价 (USD/kWh)",
            y_label="项目总价 (USD/W)",
            x_header_row=37,
            x_range=(3, 18),
            y_header_col=2,
            y_range=(38, 56),
            unit="%",
            multiplier=100.0,
            axis_exchange_rate=usd_to_rmb_exchange_rate,
            x_currency_axis=True,
            y_currency_axis=True,
        )
        payback_vs_weighted_price = self._extract_matrix(
            workbook[SHEET_SENSITIVITY],
            matrix_id="sensitivity_payback_vs_weighted_price",
            title_key="section.sensitivity_payback_vs_weighted_price",
            x_label="加权电价 (USD/kWh)",
            y_label="项目总价 (USD/W)",
            x_header_row=61,
            x_range=(3, 18),
            y_header_col=2,
            y_range=(62, 80),
            unit="年",
            multiplier=1.0,
            axis_exchange_rate=usd_to_rmb_exchange_rate,
            x_currency_axis=True,
            y_currency_axis=True,
        )
        workbook.close()

        return ExcelReferenceResult(
            status="loaded_from_workbook",
            messages=["已从 Excel 参考模板提取结果块。"],
            workbook_path=workbook_path,
            summary_values=summary_values,
            investment_summary_table=investment_summary_table,
            generation_revenue_table=generation_revenue_table,
            sensitivity_irr_vs_consumption=irr_vs_consumption,
            sensitivity_irr_vs_weighted_price=irr_vs_weighted_price,
            sensitivity_payback_vs_weighted_price=payback_vs_weighted_price,
        )

    def _extract_investment_summary_table(self, sheet, usd_to_rmb_exchange_rate: float) -> tuple[DataTable, dict[str, float]]:
        rows: list[TableRow] = []
        summary_values: dict[str, float] = {}
        row_key_lookup = {
            3: "total_investment_wan",
            4: "fixed_asset_total_wan",
            5: "equity_capital_wan",
            6: "total_generation_wan_kwh",
            7: "total_revenue_wan",
            8: "net_profit_wan",
            10: "project_irr_pct",
            11: "project_static_payback_years",
            12: "project_dynamic_payback_years",
            13: "equity_irr_pct",
            14: "equity_static_payback_years",
            15: "equity_dynamic_payback_years",
        }
        for row_index in [3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15]:
            seq = sheet[f"B{row_index}"].value
            item = sheet[f"C{row_index}"].value or ""
            unit = sheet[f"D{row_index}"].value or ""
            amount = _safe_float(sheet[f"E{row_index}"].value) or 0.0
            if row_index in {10, 13}:
                amount *= 100.0
            elif row_index in {3, 4, 5, 7, 8}:
                amount = _wan_rmb_to_wan_usd(amount, usd_to_rmb_exchange_rate)
                unit = "万美元"
            note = sheet[f"F{row_index}"].value or ""
            rows.append(
                TableRow(
                    key=row_key_lookup[row_index],
                    values={"seq": seq, "item": str(item).strip(), "unit": unit, "amount": amount, "note": note},
                )
            )
            summary_values[row_key_lookup[row_index]] = amount

        table = DataTable(
            id="investment_summary_table",
            title_key="section.investment_summary_table",
            columns=[
                TableColumn(key="seq", label_key="序号"),
                TableColumn(key="item", label_key="项目"),
                TableColumn(key="unit", label_key="单位"),
                TableColumn(key="amount", label_key="金额"),
                TableColumn(key="note", label_key="备注"),
            ],
            rows=rows,
            source="excel_reference",
        )
        return table, summary_values

    def _extract_generation_revenue_table(self, sheet, usd_to_rmb_exchange_rate: float) -> DataTable:
        rows: list[TableRow] = []
        year_groups = [(22, 23, 24), (25, 26, 27), (28, 29, 30), (31, 32, 33), (34, 35, 36)]
        for header_row, generation_row, revenue_row in year_groups:
            for col_index in range(3, 8):
                year = sheet.cell(header_row, col_index).value
                generation = _safe_float(sheet.cell(generation_row, col_index).value) or 0.0
                revenue = _safe_float(sheet.cell(revenue_row, col_index).value) or 0.0
                rows.append(
                    TableRow(
                        key=f"year-{len(rows) + 1}",
                        values={
                            "year": year,
                            "generation_wan_kwh": generation,
                            "revenue_wan": _wan_rmb_to_wan_usd(revenue, usd_to_rmb_exchange_rate),
                        },
                    )
                )

        rows.append(
            TableRow(
                key="total",
                values={
                    "year": "合计",
                    "generation_wan_kwh": _safe_float(sheet["D37"].value) or 0.0,
                    "revenue_wan": _wan_rmb_to_wan_usd(_safe_float(sheet["F37"].value) or 0.0, usd_to_rmb_exchange_rate),
                },
            )
        )
        return DataTable(
            id="generation_revenue_table",
            title_key="section.generation_revenue_table",
            columns=[
                TableColumn(key="year", label_key="年度"),
                TableColumn(key="generation_wan_kwh", label_key="年发电量", unit="万度"),
                TableColumn(key="revenue_wan", label_key="收入（含税）", unit="万美元"),
            ],
            rows=rows,
            source="excel_reference",
        )

    def _extract_matrix(
        self,
        sheet,
        *,
        matrix_id: str,
        title_key: str,
        x_label: str,
        y_label: str,
        x_header_row: int,
        x_range: tuple[int, int],
        y_header_col: int,
        y_range: tuple[int, int],
        unit: str,
        multiplier: float,
        axis_exchange_rate: float = USD_TO_RMB_DEFAULT,
        x_currency_axis: bool = False,
        y_currency_axis: bool = False,
    ) -> SensitivityMatrix:
        x_values = [(_safe_float(sheet.cell(x_header_row, col).value) or 0.0) for col in range(x_range[0], x_range[1] + 1)]
        y_values = [(_safe_float(sheet.cell(row, y_header_col).value) or 0.0) for row in range(y_range[0], y_range[1] + 1)]
        if x_currency_axis:
            x_values = [_rmb_to_usd(value, axis_exchange_rate) for value in x_values]
        if y_currency_axis:
            y_values = [_rmb_to_usd(value, axis_exchange_rate) for value in y_values]
        values: list[list[float]] = []
        for row in range(y_range[0], y_range[1] + 1):
            matrix_row: list[float] = []
            for col in range(x_range[0], x_range[1] + 1):
                value = (_safe_float(sheet.cell(row, col).value) or 0.0) * multiplier
                matrix_row.append(round(value, 12))
            values.append(matrix_row)
        return SensitivityMatrix(
            id=matrix_id,
            title_key=title_key,
            x_label=x_label,
            y_label=y_label,
            x_values=x_values,
            y_values=y_values,
            values=values,
            unit=unit,
            source="excel_reference",
        )

    def build_comparison_report(
        self,
        report_bundle: ReportOutputBundle,
        reference: ExcelReferenceResult,
    ) -> list[ComparisonEntry]:
        report: list[ComparisonEntry] = []
        engine_summary_lookup = {row.key: float(row.values["amount"]) for row in report_bundle.investment_summary_table.rows}
        engine_key_alias = {
            "total_investment_wan": "total_investment",
            "fixed_asset_total_wan": "fixed_asset_total",
            "equity_capital_wan": "equity_capital",
            "total_generation_wan_kwh": "total_generation",
            "total_revenue_wan": "total_revenue",
            "net_profit_wan": "net_profit",
            "project_irr_pct": "project_irr",
            "project_static_payback_years": "project_static_payback",
            "project_dynamic_payback_years": "project_dynamic_payback",
            "equity_irr_pct": "equity_irr",
            "equity_static_payback_years": "equity_static_payback",
            "equity_dynamic_payback_years": "equity_dynamic_payback",
        }

        labels = {
            "total_investment_wan": "投资总额",
            "fixed_asset_total_wan": "固定资产",
            "equity_capital_wan": "资本金",
            "total_generation_wan_kwh": "总发电量",
            "total_revenue_wan": "总电费收入",
            "net_profit_wan": "净利润",
            "project_irr_pct": "项目全资金内部收益率",
            "project_static_payback_years": "项目全资金静态回收期",
            "project_dynamic_payback_years": "项目全资金动态回收期",
            "equity_irr_pct": "资本金内部收益率",
        }
        for target_id, excel_value in reference.summary_values.items():
            if target_id not in labels:
                continue
            engine_value = engine_summary_lookup.get(engine_key_alias.get(target_id, target_id))
            delta = None if engine_value is None else engine_value - excel_value
            delta_ratio = _delta_ratio(engine_value, excel_value)
            report.append(
                ComparisonEntry(
                    category="summary",
                    target_id=target_id,
                    label=labels[target_id],
                    engine_value=engine_value,
                    excel_value=excel_value,
                    delta=delta,
                    delta_ratio=delta_ratio,
                    status=_status_from_delta(delta, delta_ratio, tolerance=0.02, ratio_tolerance=0.002),
                )
            )

        engine_generation_rows = report_bundle.generation_revenue_table.rows
        excel_generation_rows = reference.generation_revenue_table.rows
        sample_indices = [0, len(engine_generation_rows) // 2 - 1, len(engine_generation_rows) - 2]
        for idx in sample_indices:
            if idx < 0 or idx >= len(engine_generation_rows) - 1 or idx >= len(excel_generation_rows) - 1:
                continue
            engine_generation = float(engine_generation_rows[idx].values["generation_wan_kwh"])
            excel_generation = float(excel_generation_rows[idx].values["generation_wan_kwh"])
            delta = engine_generation - excel_generation
            delta_ratio = _delta_ratio(engine_generation, excel_generation)
            report.append(
                ComparisonEntry(
                    category="generation_table",
                    target_id=engine_generation_rows[idx].key,
                    label=f"{engine_generation_rows[idx].values['year']} 年发电量",
                    engine_value=engine_generation,
                    excel_value=excel_generation,
                    delta=delta,
                    delta_ratio=delta_ratio,
                    status=_status_from_delta(delta, delta_ratio, tolerance=0.02, ratio_tolerance=0.002),
                )
            )

        for matrix in [
            ("sensitivity_irr_vs_consumption", report_bundle.sensitivity_irr_vs_consumption, reference.sensitivity_irr_vs_consumption, 0.05),
            ("sensitivity_irr_vs_weighted_price", report_bundle.sensitivity_irr_vs_weighted_price, reference.sensitivity_irr_vs_weighted_price, 0.05),
            ("sensitivity_payback_vs_weighted_price", report_bundle.sensitivity_payback_vs_weighted_price, reference.sensitivity_payback_vs_weighted_price, 0.05),
        ]:
            matrix_id, engine_matrix, excel_matrix, tolerance = matrix
            sample_points = [
                (0, 0),
                (len(engine_matrix.y_values) // 2, len(engine_matrix.x_values) // 2),
                (len(engine_matrix.y_values) - 1, len(engine_matrix.x_values) - 1),
            ]
            for row_idx, col_idx in sample_points:
                engine_value = engine_matrix.values[row_idx][col_idx]
                excel_value = excel_matrix.values[row_idx][col_idx]
                delta = engine_value - excel_value
                delta_ratio = _delta_ratio(engine_value, excel_value)
                report.append(
                    ComparisonEntry(
                        category="sensitivity",
                        target_id=f"{matrix_id}:{row_idx}:{col_idx}",
                        label=f"{matrix_id}[{row_idx},{col_idx}]",
                        engine_value=engine_value,
                        excel_value=excel_value,
                        delta=delta,
                        delta_ratio=delta_ratio,
                        status=_status_from_delta(delta, delta_ratio, tolerance=tolerance, ratio_tolerance=0.01),
                    )
                )

        return report

    def dump_reference_payload(self, reference_result: ExcelReferenceResult, destination: Path) -> None:
        destination.write_text(
            json.dumps(
                {
                    "status": reference_result.status,
                    "messages": reference_result.messages,
                    "workbook_path": str(reference_result.workbook_path),
                    "summary_values": reference_result.summary_values,
                    "investment_summary_table": reference_result.investment_summary_table.model_dump(),
                    "generation_revenue_table": reference_result.generation_revenue_table.model_dump(),
                    "sensitivity_irr_vs_consumption": reference_result.sensitivity_irr_vs_consumption.model_dump(),
                    "sensitivity_irr_vs_weighted_price": reference_result.sensitivity_irr_vs_weighted_price.model_dump(),
                    "sensitivity_payback_vs_weighted_price": reference_result.sensitivity_payback_vs_weighted_price.model_dump(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
