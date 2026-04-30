from app.domain.engines.build_cost import calculate_build_cost
from app.domain.engines.cashflow import calculate_cashflow
from app.domain.engines.cost import calculate_cost
from app.domain.engines.depreciation import calculate_depreciation
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.tax import calculate_tax
from app.domain.models.schemas import ProjectInput


def baseline_like_input() -> ProjectInput:
    return ProjectInput(
        project_name="Baseline",
        capacity_kwh=1232,
        pcs_kw=550,
        annual_run_days=130,
        first_year_run_days=345,
        build_unit_cost_per_wh=1.66866964285714,
        spread_price=4.0,
        revenue_share_ratio=0.0,
        enterprise_income_tax_rate=0.0,
        discount_rate=0.07,
        spread_income_tax_rate=0.0,
        weighted_charge_price=0.24,
        weighted_discharge_price=2.24,
        pv_power_kw=100,
        pv_tilt_degree=7,
        latitude=6.59651,
        longitude=3.34205,
    )


def test_revenue_matches_excel_baseline_shape() -> None:
    revenue = calculate_revenue(baseline_like_input())
    assert round(revenue.yearly[0].revenue_wan, 3) == 51.301
    assert round(revenue.yearly[6].revenue_wan, 3) == 42.751
    assert revenue.yearly[10].revenue_wan == 0
    assert round(revenue.total_revenue_wan, 3) == 447.898


def test_cashflow_moves_close_to_excel_baseline() -> None:
    project_input = baseline_like_input()
    build_cost = calculate_build_cost(project_input)
    cost = calculate_cost(project_input, build_cost)
    revenue = calculate_revenue(project_input)
    depreciation = calculate_depreciation(build_cost)
    tax = calculate_tax(project_input, revenue, cost, depreciation)
    cashflow = calculate_cashflow(project_input, build_cost, revenue, cost, tax)
    assert abs(cashflow.project_irr - 0.1749) < 0.0005
    assert abs(cashflow.project_npv_wan - 104.2732) < 1.0
    assert round(cashflow.payback_years, 2) == 4.41


def test_tax_and_depreciation_follow_excel_baseline() -> None:
    project_input = baseline_like_input()
    build_cost = calculate_build_cost(project_input)
    cost = calculate_cost(project_input, build_cost)
    revenue = calculate_revenue(project_input)
    depreciation = calculate_depreciation(build_cost)
    tax = calculate_tax(project_input, revenue, cost, depreciation)
    assert round(depreciation.annual_depreciation_wan, 5) == 39.88402
    assert round(build_cost.terminal_residual_wan, 2) == 6.16
    assert round(tax.annual_surcharge_wan[0], 4) == 0.0154
