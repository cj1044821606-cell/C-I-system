from __future__ import annotations

from app.adapters.excel import ExcelAdapter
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
from app.domain.models.schemas import ArtifactStatus
from app.services.runner import RunService


def _build_bundle(pakistan_sample_input):
    normalized = normalize_input(pakistan_sample_input)
    build_cost = calculate_build_cost(normalized)
    revenue = calculate_revenue(normalized, build_cost)
    cost = calculate_cost(normalized, build_cost)
    depreciation = calculate_depreciation(normalized, build_cost)
    debt_schedule = annuity_debt_schedule(
        build_cost.scheduled_loan_amount_wan,
        normalized.advanced.financing_interest_rate,
        normalized.advanced.financing_term_years,
    )
    tax = calculate_tax(
        normalized,
        revenue,
        cost,
        debt_schedule.annual_interest_wan,
        depreciation.yearly_depreciation_wan,
    )
    profit = calculate_profit(
        normalized,
        revenue,
        cost,
        debt_schedule.annual_interest_wan,
        depreciation.yearly_depreciation_wan,
        tax,
    )
    cashflow = calculate_cashflow(
        normalized,
        build_cost.total_investment_wan,
        build_cost.equity_capital_wan,
        revenue,
        cost,
        tax,
        debt_schedule.annual_payment_wan,
    )
    sensitivity = generate_sensitivity(normalized)
    bundle = build_report_bundle(
        project_id="project",
        version_id="version",
        version_name="v2",
        note="note",
        build_cost=build_cost,
        revenue=revenue,
        cost=cost,
        profit=profit,
        cashflow=cashflow,
        sensitivity_irr_vs_consumption=sensitivity.irr_vs_consumption,
        sensitivity_irr_vs_weighted_price=sensitivity.irr_vs_weighted_price,
        sensitivity_payback_vs_weighted_price=sensitivity.payback_vs_weighted_price,
        artifact_status=ArtifactStatus(
            engine_status="engine",
            excel_status="excel",
            compare_status="compare",
            messages=[],
        ),
        usd_to_rmb_exchange_rate=normalized.advanced.usd_to_rmb_exchange_rate,
    )
    return normalized, bundle


def test_extract_reference_results_from_new_baseline_workbook(tmp_path, pakistan_sample_input) -> None:
    normalized, _ = _build_bundle(pakistan_sample_input)
    adapter = ExcelAdapter()
    prepared = adapter.prepare_reference_workbook(
        normalized,
        tmp_path / "reference_input.xlsx",
        tmp_path / "reference_output.xlsx",
    )
    reference = adapter.extract_reference_results(prepared.output_workbook_path)

    assert reference.summary_values["project_irr_pct"] > 29
    assert len(reference.generation_revenue_table.rows) == 26
    assert len(reference.sensitivity_irr_vs_consumption.values) == 19
    assert len(reference.sensitivity_irr_vs_weighted_price.values[0]) == 16


def test_build_comparison_report_returns_entries(tmp_path, pakistan_sample_input) -> None:
    normalized, bundle = _build_bundle(pakistan_sample_input)
    adapter = ExcelAdapter()
    prepared = adapter.prepare_reference_workbook(
        normalized,
        tmp_path / "reference_input.xlsx",
        tmp_path / "reference_output.xlsx",
    )
    reference = adapter.extract_reference_results(prepared.output_workbook_path)
    report = adapter.build_comparison_report(bundle, reference)

    assert report
    assert any(item.category == "summary" for item in report)
    assert any(item.category == "sensitivity" for item in report)


def test_run_service_can_persist_v2_result(tmp_path, pakistan_sample_input) -> None:
    from datetime import UTC, datetime

    from app.domain.models.schemas import ProjectVersionRecord

    service = RunService()
    service._run_dir = lambda project_id, version_id: tmp_path / project_id / version_id  # type: ignore[method-assign]
    version = ProjectVersionRecord(
        version_id="version-1",
        project_id="project-1",
        version_name="Pakistan V2",
        note="test",
        created_at=datetime.now(UTC),
        input=pakistan_sample_input,
    )

    bundle, result_path = service.execute(version, mode="engine_compare")

    assert result_path.exists()
    assert bundle.investment_summary_table.id == "investment_summary_table"
    assert bundle.generation_revenue_table.rows[-1].values["year"] == "合计"
    assert bundle.artifacts.engine_status == "calculated_with_program_engine"
