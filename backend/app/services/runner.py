from __future__ import annotations

import json
from pathlib import Path

from app.adapters.excel import ExcelAdapter
from app.adapters.pv import PVAdapter
from app.config import RUNS_DIR
from app.domain.engines.build_cost import calculate_build_cost
from app.domain.engines.cashflow import calculate_cashflow
from app.domain.engines.cost import calculate_cost
from app.domain.engines.depreciation import calculate_depreciation
from app.domain.engines.finance_utils import annuity_debt_schedule
from app.domain.engines.inputs import normalize_input
from app.domain.engines.profit import calculate_profit
from app.domain.engines.report_builder import build_report_bundle
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.sensitivity import generate_sensitivity
from app.domain.engines.tax import calculate_tax
from app.domain.models.schemas import ArtifactStatus, ComparisonEntry, ImageArtifact, ProjectVersionRecord, ReportOutputBundle, RunMode
from app.domain.models.schemas import SensitivityMatrix


def _rmb_to_usd(value: float, exchange_rate: float) -> float:
    return round(value / exchange_rate, 6)


def _convert_matrix_axes_to_usd(matrix: SensitivityMatrix, *, x_currency_axis: bool = False, y_currency_axis: bool = False, exchange_rate: float) -> SensitivityMatrix:
    x_values = [_rmb_to_usd(value, exchange_rate) for value in matrix.x_values] if x_currency_axis else matrix.x_values
    y_values = [_rmb_to_usd(value, exchange_rate) for value in matrix.y_values] if y_currency_axis else matrix.y_values
    x_label = matrix.x_label
    y_label = matrix.y_label
    if x_currency_axis and "USD" not in x_label:
        x_label = f"{x_label} (USD/kWh)"
    if y_currency_axis and "USD" not in y_label:
        y_label = f"{y_label} (USD/W)"
    return matrix.model_copy(update={"x_values": x_values, "y_values": y_values, "x_label": x_label, "y_label": y_label})


def _pv_images_from_run_dir(run_dir: Path) -> list[ImageArtifact]:
    pv_dir = run_dir / "pv"
    if not pv_dir.exists():
        return []
    images: list[ImageArtifact] = []
    for image_path in sorted(pv_dir.glob("*.png")):
        images.append(
            ImageArtifact(
                id=image_path.stem,
                title_key="section.pv_images",
                path=str(image_path),
                relative_path=str(image_path.relative_to(run_dir.parent.parent)),
                status="generated",
            )
        )
    return images


class RunService:
    def __init__(self) -> None:
        self.excel_adapter = ExcelAdapter()
        self.pv_adapter = PVAdapter()

    def _run_dir(self, project_id: str, version_id: str) -> Path:
        return RUNS_DIR / project_id / version_id

    def execute(self, version: ProjectVersionRecord, mode: RunMode = "full") -> tuple[ReportOutputBundle, Path]:
        normalized_input = normalize_input(version.input)
        exchange_rate = normalized_input.advanced.usd_to_rmb_exchange_rate
        run_dir = self._run_dir(version.project_id, version.version_id)
        excel_dir = run_dir / "excel"
        pv_dir = run_dir / "pv"
        logs_dir = run_dir / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)

        input_snapshot_path = run_dir / "input_snapshot.json"
        input_snapshot_path.write_text(
            json.dumps(normalized_input.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        build_cost = calculate_build_cost(normalized_input)
        revenue = calculate_revenue(normalized_input, build_cost)
        cost = calculate_cost(normalized_input, build_cost)
        depreciation = calculate_depreciation(normalized_input, build_cost)
        debt_schedule = annuity_debt_schedule(
            build_cost.scheduled_loan_amount_wan,
            normalized_input.advanced.financing_interest_rate,
            normalized_input.advanced.financing_term_years,
        )
        tax = calculate_tax(
            normalized_input,
            revenue,
            cost,
            debt_schedule.annual_interest_wan,
            depreciation.yearly_depreciation_wan,
        )
        profit = calculate_profit(
            normalized_input,
            revenue,
            cost,
            debt_schedule.annual_interest_wan,
            depreciation.yearly_depreciation_wan,
            tax,
        )
        cashflow = calculate_cashflow(
            normalized_input,
            build_cost.total_investment_wan,
            build_cost.equity_capital_wan,
            revenue,
            cost,
            tax,
            debt_schedule.annual_payment_wan,
        )
        sensitivity = generate_sensitivity(normalized_input)
        sensitivity_irr_vs_consumption = _convert_matrix_axes_to_usd(
            sensitivity.irr_vs_consumption,
            y_currency_axis=True,
            exchange_rate=exchange_rate,
        )
        sensitivity_irr_vs_weighted_price = _convert_matrix_axes_to_usd(
            sensitivity.irr_vs_weighted_price,
            x_currency_axis=True,
            y_currency_axis=True,
            exchange_rate=exchange_rate,
        )
        sensitivity_payback_vs_weighted_price = _convert_matrix_axes_to_usd(
            sensitivity.payback_vs_weighted_price,
            x_currency_axis=True,
            y_currency_axis=True,
            exchange_rate=exchange_rate,
        )

        excel_status = "skipped"
        excel_messages: list[str] = []
        comparison_report: list[ComparisonEntry] = []
        compare_status = "not_yet_compared"
        excel_recalculated = False
        pv_status = "skipped"
        pv_messages: list[str] = []
        pv_images = []
        excel_input_path = excel_dir / "reference_input.xlsx"
        excel_output_path = excel_dir / "reference_output.xlsx"
        if mode in {"excel_only", "full", "engine_compare"}:
            excel_input_path = excel_dir / "reference_input.xlsx"
            excel_output_path = excel_dir / "reference_output.xlsx"
            excel_dir.mkdir(parents=True, exist_ok=True)
            excel_preparation = self.excel_adapter.prepare_reference_workbook(normalized_input, excel_input_path, excel_output_path)
            excel_status = excel_preparation.status
            excel_recalculated = excel_preparation.recalculated
            excel_messages.extend(excel_preparation.messages)

        bundle = build_report_bundle(
            project_id=version.project_id,
            version_id=version.version_id,
            version_name=version.version_name,
            note=version.note,
            build_cost=build_cost,
            revenue=revenue,
            cost=cost,
            profit=profit,
            cashflow=cashflow,
            sensitivity_irr_vs_consumption=sensitivity_irr_vs_consumption,
            sensitivity_irr_vs_weighted_price=sensitivity_irr_vs_weighted_price,
            sensitivity_payback_vs_weighted_price=sensitivity_payback_vs_weighted_price,
            artifact_status=ArtifactStatus(
                engine_status="calculated_with_program_engine",
                excel_status=excel_status,
                pv_status=pv_status,
                compare_status=compare_status,
                messages=[],
            ),
            usd_to_rmb_exchange_rate=exchange_rate,
            created_at=version.created_at,
        )

        if mode in {"pv_only", "full"}:
            pv_required_values = (
                normalized_input.pv_power_kw,
                normalized_input.pv_tilt_degree,
                normalized_input.latitude,
                normalized_input.longitude,
            )
            if all(value is not None for value in pv_required_values):
                try:
                    pv_images, pv_messages, pv_status = self.pv_adapter.capture_images(normalized_input, pv_dir)
                except Exception as exc:
                    pv_status = "capture_failed"
                    pv_messages.append(f"PV 网页截图失败，但主测算结果已保留：{exc}")
            else:
                pv_status = "skipped_missing_pv_simulation_inputs"
                pv_messages.append("PV 仿真输入未填完整，已跳过网页截图。")
        elif mode == "engine_compare":
            pv_status = "skipped_in_engine_compare_mode"
            pv_messages.append("当前是快速测算+Excel对拍模式，已跳过 PV 网页截图以保证结果优先返回。")

        if mode in {"excel_only", "full", "engine_compare"}:
            try:
                reference_path = excel_output_path if excel_output_path.exists() else excel_input_path
                reference_result = self.excel_adapter.extract_reference_results(reference_path, exchange_rate)
                self.excel_adapter.dump_reference_payload(reference_result, excel_dir / "reference_extract.json")
                comparison_report = self.excel_adapter.build_comparison_report(bundle, reference_result)
                compare_status = (
                    "compared_to_excel_reference"
                    if excel_recalculated
                    else "compared_to_non_recalculated_reference"
                )
                (excel_dir / "comparison_report.json").write_text(
                    json.dumps([item.model_dump() for item in comparison_report], ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                excel_messages.extend(reference_result.messages)
            except Exception as exc:
                compare_status = "compare_failed"
                excel_messages.append(f"Excel extraction / comparison failed: {exc}")

        bundle.artifacts = ArtifactStatus(
            engine_status="calculated_with_program_engine",
            excel_status=excel_status,
            pv_status=pv_status,
            compare_status=compare_status,
            messages=excel_messages + pv_messages,
        )
        bundle.comparison_report = comparison_report
        bundle.pv_images = pv_images

        result_path = run_dir / "result_bundle.json"
        result_path.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
        (logs_dir / "run.log").write_text(
            "Run completed.\n" + "\n".join(bundle.artifacts.messages),
            encoding="utf-8",
        )
        return bundle, result_path

    def load_result(self, project_id: str, version_id: str) -> ReportOutputBundle | None:
        result_path = self._run_dir(project_id, version_id) / "result_bundle.json"
        if not result_path.exists():
            return None
        bundle = ReportOutputBundle.model_validate_json(result_path.read_text(encoding="utf-8"))
        if not bundle.pv_images:
            hydrated_images = _pv_images_from_run_dir(self._run_dir(project_id, version_id))
            if hydrated_images:
                bundle.pv_images = hydrated_images
                if bundle.artifacts.pv_status in {"capture_timeout", "capture_failed", "skipped_in_engine_compare_mode"}:
                    bundle.artifacts.pv_status = "captured_from_saved_files"
        return bundle
