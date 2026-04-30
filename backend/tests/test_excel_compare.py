from pathlib import Path

from app.adapters.excel import ExcelAdapter
from app.domain.engines.build_cost import calculate_build_cost
from app.domain.engines.cashflow import calculate_cashflow
from app.domain.engines.cost import calculate_cost
from app.domain.engines.depreciation import calculate_depreciation
from app.domain.engines.profit import calculate_profit
from app.domain.engines.report_builder import build_report_bundle
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.sensitivity import generate_sensitivity
from app.domain.engines.tax import calculate_tax
from app.domain.models.schemas import ArtifactStatus, ProjectInput


def sample_input() -> ProjectInput:
    return ProjectInput(
        project_name="Sample Project",
        capacity_kwh=500,
        pcs_kw=300,
        annual_run_days=130,
        first_year_run_days=345,
        build_unit_cost_per_wh=1.67,
        spread_price=2.0,
        revenue_share_ratio=0.0,
        enterprise_income_tax_rate=0.0,
        discount_rate=0.07,
        spread_income_tax_rate=0.0,
        weighted_charge_price=0.24,
        weighted_discharge_price=2.24,
        pv_power_kw=125,
        pv_tilt_degree=10,
        latitude=6.59651,
        longitude=3.34205,
    )


def test_extract_reference_results_from_baseline_workbook(tmp_path: Path) -> None:
    adapter = ExcelAdapter()
    prepared = adapter.prepare_reference_workbook(
        sample_input(),
        tmp_path / "reference_input.xlsx",
        tmp_path / "reference_output.xlsx",
    )
    reference = adapter.extract_reference_results(prepared.output_workbook_path)
    assert "irr" in reference.summary_metrics
    assert len(reference.discharge_rows) == 20
    assert len(reference.sensitivity_cost_vs_days["values"]) == 14


def test_build_comparison_report_returns_entries(tmp_path: Path) -> None:
    project_input = sample_input()
    build_cost = calculate_build_cost(project_input)
    revenue = calculate_revenue(project_input)
    cost = calculate_cost(project_input, build_cost)
    depreciation = calculate_depreciation(build_cost)
    tax = calculate_tax(project_input, revenue, cost, depreciation)
    profit = calculate_profit(project_input, build_cost, revenue, cost, depreciation, tax)
    cashflow = calculate_cashflow(project_input, build_cost, revenue, cost, tax)
    sensitivity = generate_sensitivity(project_input)
    bundle = build_report_bundle(
        project_id="project",
        version_id="version",
        version_name="v1",
        note="note",
        build_cost=build_cost,
        revenue=revenue,
        cost=cost,
        profit=profit,
        cashflow=cashflow,
        sensitivity_cost_vs_days=sensitivity.cost_vs_days,
        sensitivity_spread_vs_days=sensitivity.spread_vs_days,
        pv_images=[],
        artifact_status=ArtifactStatus(
            engine_status="engine",
            excel_status="excel",
            pv_status="pv",
            compare_status="compare",
            messages=[],
        ),
    )
    adapter = ExcelAdapter()
    prepared = adapter.prepare_reference_workbook(
        project_input,
        tmp_path / "reference_input.xlsx",
        tmp_path / "reference_output.xlsx",
    )
    reference = adapter.extract_reference_results(prepared.output_workbook_path)
    report = adapter.build_comparison_report(bundle, reference)
    assert report
    assert any(item.category == "cashflow" for item in report)
