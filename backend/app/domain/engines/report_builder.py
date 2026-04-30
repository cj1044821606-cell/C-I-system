from __future__ import annotations

from datetime import UTC, datetime

from app.domain.engines.build_cost import BuildCostResult
from app.domain.engines.cashflow import CashFlowResult
from app.domain.engines.cost import CostResult
from app.domain.engines.profit import ProfitResult
from app.domain.engines.revenue import RevenueResult
from app.domain.models.schemas import (
    ArtifactStatus,
    ComparisonEntry,
    DataTable,
    ImageArtifact,
    ReportOutputBundle,
    SummaryMetric,
    TableColumn,
    TableRow,
    VersionManifest,
)


def build_report_bundle(
    *,
    project_id: str,
    version_id: str,
    version_name: str,
    note: str,
    build_cost: BuildCostResult,
    revenue: RevenueResult,
    cost: CostResult,
    profit: ProfitResult,
    cashflow: CashFlowResult,
    sensitivity_cost_vs_days,
    sensitivity_spread_vs_days,
    pv_images: list[ImageArtifact],
    artifact_status: ArtifactStatus,
    comparison_report: list[ComparisonEntry] | None = None,
    created_at: datetime | None = None,
) -> ReportOutputBundle:
    created_at = created_at or datetime.now(UTC)
    summary = [
        SummaryMetric(id="total_investment", label_key="metric.total_investment", unit="万元", value=build_cost.total_investment_wan),
        SummaryMetric(id="total_revenue", label_key="metric.total_revenue", unit="万元", value=revenue.total_revenue_wan),
        SummaryMetric(id="irr", label_key="metric.irr", unit="%", value=round(cashflow.project_irr * 100, 2)),
        SummaryMetric(id="npv", label_key="metric.npv", unit="万元", value=cashflow.project_npv_wan),
        SummaryMetric(id="payback_years", label_key="metric.payback_years", unit="年", value=cashflow.payback_years),
        SummaryMetric(id="roi", label_key="metric.roi", unit="%", value=round(profit.roi * 100, 2)),
    ]

    investment_table = DataTable(
        id="investment_summary_table",
        title_key="section.investment_table",
        columns=[
            TableColumn(key="item", label_key="item"),
            TableColumn(key="value", label_key="value"),
            TableColumn(key="unit", label_key="unit"),
        ],
        rows=[
            TableRow(key="capacity", values={"item": "System Capacity", "value": build_cost.system_capacity_mwh, "unit": "MWh"}),
            TableRow(key="pcs", values={"item": "PCS Rated Power", "value": build_cost.pcs_power_mw, "unit": "MW"}),
            TableRow(key="investment", values={"item": "Total Investment", "value": build_cost.total_investment_wan, "unit": "万元"}),
            TableRow(key="equity", values={"item": "Equity Capital", "value": build_cost.equity_capital_wan, "unit": "万元"}),
            TableRow(key="loan", values={"item": "Loan Amount", "value": build_cost.loan_amount_wan, "unit": "万元"}),
            TableRow(key="revenue", values={"item": "Sales Revenue", "value": revenue.total_revenue_wan, "unit": "万元"}),
            TableRow(key="cost", values={"item": "Total Cost", "value": cost.total_cost_wan, "unit": "万元"}),
            TableRow(key="profit", values={"item": "Total Profit", "value": profit.total_profit_wan, "unit": "万元"}),
        ],
    )

    discharge_table = DataTable(
        id="discharge_revenue_table",
        title_key="section.discharge_table",
        columns=[
            TableColumn(key="year", label_key="year"),
            TableColumn(key="discharge_mwh", label_key="discharge_mwh", unit="MWh"),
            TableColumn(key="revenue_wan", label_key="revenue_wan", unit="万元"),
            TableColumn(key="customer_revenue_wan", label_key="customer_revenue_wan", unit="万元"),
        ],
        rows=[
            TableRow(
                key=f"year-{item.year}",
                values={
                    "year": item.year,
                    "discharge_mwh": round(item.discharge_kwh / 1000, 2),
                    "revenue_wan": round(item.revenue_wan, 2),
                    "customer_revenue_wan": round(item.customer_revenue_wan, 2),
                },
            )
            for item in revenue.yearly
        ],
    )

    return ReportOutputBundle(
        summary_metrics=summary,
        investment_summary_table=investment_table,
        discharge_revenue_table=discharge_table,
        sensitivity_matrix_cost_vs_days=sensitivity_cost_vs_days,
        sensitivity_matrix_spread_vs_days=sensitivity_spread_vs_days,
        pv_images=pv_images,
        artifacts=artifact_status,
        comparison_report=comparison_report or [],
        version_manifest=VersionManifest(
            project_id=project_id,
            version_id=version_id,
            version_name=version_name,
            created_at=created_at,
            note=note,
        ),
    )
