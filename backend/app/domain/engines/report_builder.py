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
    CurrencyContext,
    DataTable,
    ReportOutputBundle,
    SensitivityMatrix,
    TableColumn,
    TableRow,
    VersionManifest,
)


def _wan_rmb_to_wan_usd(value: float, exchange_rate: float) -> float:
    return round(value / exchange_rate, 6)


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
    sensitivity_irr_vs_consumption: SensitivityMatrix,
    sensitivity_irr_vs_weighted_price: SensitivityMatrix,
    sensitivity_payback_vs_weighted_price: SensitivityMatrix,
    artifact_status: ArtifactStatus,
    usd_to_rmb_exchange_rate: float,
    comparison_report: list[ComparisonEntry] | None = None,
    created_at: datetime | None = None,
) -> ReportOutputBundle:
    created_at = created_at or datetime.now(UTC)
    investment_table = DataTable(
        id="investment_summary_table",
        title_key="section.investment_summary_table",
        columns=[
            TableColumn(key="seq", label_key="序号"),
            TableColumn(key="item", label_key="项目"),
            TableColumn(key="unit", label_key="单位"),
            TableColumn(key="amount", label_key="金额"),
            TableColumn(key="note", label_key="备注"),
        ],
        rows=[
            TableRow(key="total_investment", values={"seq": 1, "item": "投资总额", "unit": "万美元", "amount": _wan_rmb_to_wan_usd(build_cost.total_investment_wan, usd_to_rmb_exchange_rate), "note": ""}),
            TableRow(key="fixed_asset_total", values={"seq": 1.1, "item": "—固定资产", "unit": "万美元", "amount": _wan_rmb_to_wan_usd(build_cost.fixed_asset_total_wan, usd_to_rmb_exchange_rate), "note": ""}),
            TableRow(key="equity_capital", values={"seq": 2, "item": "资本金", "unit": "万美元", "amount": _wan_rmb_to_wan_usd(build_cost.equity_capital_wan, usd_to_rmb_exchange_rate), "note": ""}),
            TableRow(key="total_generation", values={"seq": 3, "item": "项目总发电量（达产年平均）", "unit": "万度", "amount": revenue.total_generation_wan_kwh, "note": ""}),
            TableRow(key="total_revenue", values={"seq": 4, "item": "项目总收入（达产年平均）", "unit": "万美元", "amount": _wan_rmb_to_wan_usd(revenue.total_revenue_wan, usd_to_rmb_exchange_rate), "note": ""}),
            TableRow(key="net_profit", values={"seq": 5, "item": "净利润（达产年平均）", "unit": "万美元", "amount": _wan_rmb_to_wan_usd(profit.total_net_profit_wan, usd_to_rmb_exchange_rate), "note": ""}),
            TableRow(key="project_irr", values={"seq": 7, "item": "项目全资金内部收益率", "unit": "%", "amount": cashflow.project_irr * 100, "note": ""}),
            TableRow(key="project_static_payback", values={"seq": 8, "item": "项目全资金税后静态回收期", "unit": "年", "amount": cashflow.project_static_payback_years, "note": ""}),
            TableRow(key="project_dynamic_payback", values={"seq": 9, "item": "项目全资金税后动态回收期", "unit": "年", "amount": cashflow.project_dynamic_payback_years, "note": ""}),
            TableRow(key="equity_irr", values={"seq": 10, "item": "资本金资金内部收益率", "unit": "%", "amount": cashflow.equity_irr * 100, "note": ""}),
            TableRow(key="equity_static_payback", values={"seq": 11, "item": "自有资金税后静态回收期", "unit": "年", "amount": cashflow.equity_static_payback_years, "note": ""}),
            TableRow(key="equity_dynamic_payback", values={"seq": 12, "item": "自有资金税后动态回收期", "unit": "年", "amount": cashflow.equity_dynamic_payback_years, "note": ""}),
        ],
    )

    generation_table = DataTable(
        id="generation_revenue_table",
        title_key="section.generation_revenue_table",
        columns=[
            TableColumn(key="year", label_key="年度"),
            TableColumn(key="generation_wan_kwh", label_key="年发电量", unit="万度"),
            TableColumn(key="revenue_wan", label_key="收入（含税）", unit="万美元"),
        ],
        rows=[
            TableRow(
                key=f"year-{item.year}",
                values={
                    "year": f"第{item.year}年",
                    "generation_wan_kwh": item.generation_wan_kwh,
                    "revenue_wan": _wan_rmb_to_wan_usd(item.gross_revenue_wan, usd_to_rmb_exchange_rate),
                },
            )
            for item in revenue.yearly
        ]
        + [
            TableRow(
                key="total",
                values={
                    "year": "合计",
                    "generation_wan_kwh": revenue.total_generation_wan_kwh,
                    "revenue_wan": _wan_rmb_to_wan_usd(revenue.total_revenue_wan, usd_to_rmb_exchange_rate),
                },
            )
        ],
    )

    return ReportOutputBundle(
        investment_summary_table=investment_table,
        generation_revenue_table=generation_table,
        sensitivity_irr_vs_consumption=sensitivity_irr_vs_consumption,
        sensitivity_irr_vs_weighted_price=sensitivity_irr_vs_weighted_price,
        sensitivity_payback_vs_weighted_price=sensitivity_payback_vs_weighted_price,
        artifacts=artifact_status,
        comparison_report=comparison_report or [],
        currency_context=CurrencyContext(
            display_currency="USD",
            usd_to_rmb_exchange_rate=usd_to_rmb_exchange_rate,
        ),
        version_manifest=VersionManifest(
            project_id=project_id,
            version_id=version_id,
            version_name=version_name,
            created_at=created_at,
            note=note,
        ),
    )
