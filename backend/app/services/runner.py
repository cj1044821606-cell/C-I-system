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
from app.domain.engines.inputs import normalize_input
from app.domain.engines.profit import calculate_profit
from app.domain.engines.report_builder import build_report_bundle
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.sensitivity import generate_sensitivity
from app.domain.engines.tax import calculate_tax
from app.domain.models.schemas import ArtifactStatus, ComparisonEntry, ProjectVersionRecord, ReportOutputBundle, RunMode


class RunService:
    def __init__(self) -> None:
        self.excel_adapter = ExcelAdapter()
        self.pv_adapter = PVAdapter()

    def _run_dir(self, project_id: str, version_id: str) -> Path:
        return RUNS_DIR / project_id / version_id

    def execute(self, version: ProjectVersionRecord, mode: RunMode = "full") -> tuple[ReportOutputBundle, Path]:
        normalized_input = normalize_input(version.input)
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
        revenue = calculate_revenue(normalized_input)
        cost = calculate_cost(normalized_input, build_cost)
        depreciation = calculate_depreciation(build_cost)
        tax = calculate_tax(normalized_input, revenue, cost, depreciation)
        profit = calculate_profit(normalized_input, build_cost, revenue, cost, depreciation, tax)
        cashflow = calculate_cashflow(normalized_input, build_cost, revenue, cost, tax)
        sensitivity = generate_sensitivity(normalized_input)

        excel_status = "skipped"
        excel_messages: list[str] = []
        comparison_report: list[ComparisonEntry] = []
        compare_status = "not_yet_compared"
        excel_recalculated = False
        if mode in {"excel_only", "full", "engine_compare"}:
            excel_input_path = excel_dir / "reference_input.xlsx"
            excel_output_path = excel_dir / "reference_output.xlsx"
            excel_dir.mkdir(parents=True, exist_ok=True)
            excel_preparation = self.excel_adapter.prepare_reference_workbook(normalized_input, excel_input_path, excel_output_path)
            excel_status = excel_preparation.status
            excel_recalculated = excel_preparation.recalculated
            excel_messages.extend(excel_preparation.messages)

        pv_images = []
        pv_status = "skipped"
        pv_messages: list[str] = []
        if mode in {"pv_only", "full"}:
            try:
                pv_images, pv_messages, pv_status = self.pv_adapter.capture_images(normalized_input, pv_dir)
            except Exception as exc:
                pv_status = "capture_failed"
                pv_messages = [f"PV automation failed: {exc}"]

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
            sensitivity_cost_vs_days=sensitivity.cost_vs_days,
            sensitivity_spread_vs_days=sensitivity.spread_vs_days,
            pv_images=pv_images,
            artifact_status=ArtifactStatus(
                engine_status="calculated_with_program_engine",
                excel_status=excel_status,
                pv_status=pv_status,
                compare_status=compare_status,
                messages=[],
            ),
            created_at=version.created_at,
        )

        if mode in {"excel_only", "full", "engine_compare"}:
            try:
                reference_path = excel_output_path if excel_output_path.exists() else excel_input_path
                reference_result = self.excel_adapter.extract_reference_results(reference_path)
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
        return ReportOutputBundle.model_validate_json(result_path.read_text(encoding="utf-8"))
