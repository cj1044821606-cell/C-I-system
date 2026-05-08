from __future__ import annotations

from app.domain.engines.build_cost import calculate_build_cost
from app.domain.engines.cashflow import calculate_cashflow
from app.domain.engines.cost import calculate_cost
from app.domain.engines.depreciation import calculate_depreciation
from app.domain.engines.finance_utils import annuity_debt_schedule
from app.domain.engines.inputs import normalize_input
from app.domain.engines.profit import calculate_profit
from app.domain.engines.revenue import calculate_revenue
from app.domain.engines.tax import calculate_tax


def test_engine_matches_pakistan_reference_core_outputs(pakistan_sample_input) -> None:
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

    assert build_cost.total_investment_wan == 115.0
    assert build_cost.fixed_asset_total_wan == 115.0
    assert round(build_cost.equity_capital_wan, 2) == 49.62
    assert abs(revenue.total_generation_wan_kwh - 760.34771629231) < 1e-6
    assert abs(revenue.total_revenue_wan - 774.041592627736) < 1e-6
    assert abs(cashflow.project_irr * 100 - 29.112646534871867) < 0.02
    assert abs(cashflow.project_static_payback_years - 3.34391189480393) < 0.02
    assert abs(cashflow.project_dynamic_payback_years - 3.657882347862061) < 0.02
    assert abs(cashflow.equity_irr * 100 - 45.290083803212156) < 0.02
    assert abs(profit.annual_net_profit_wan[0] - 18.99989201642471) < 1e-6
    assert abs(profit.annual_net_profit_wan[10] - 31.043303810315102) < 1e-6


def test_override_costs_take_priority_over_unit_costs(pakistan_sample_input) -> None:
    payload = pakistan_sample_input.model_copy(
        update={
            "storage_total_cost_wan_override": 45.0,
            "pv_total_cost_wan_override": 80.0,
        }
    )
    normalized = normalize_input(payload)

    assert normalized.storage_total_cost_wan == 45.0
    assert normalized.pv_total_cost_wan == 80.0


def test_usd_inputs_are_converted_back_to_internal_rmb_values(pakistan_sample_input) -> None:
    payload = pakistan_sample_input.model_copy(
        update={
            "storage_unit_cost_rmb_per_wh": 1.0,
            "pv_unit_cost_rmb_per_w": 2.0,
            "sell_price_rmb_per_kwh": 0.1,
            "advanced": pakistan_sample_input.advanced.model_copy(
                update={
                    "usd_to_rmb_exchange_rate": 7.0,
                    "diesel_price_rmb_per_l": 1.5,
                }
            ),
        }
    )

    normalized = normalize_input(payload)

    assert normalized.storage_unit_cost_rmb_per_wh == 7.0
    assert normalized.pv_unit_cost_rmb_per_w == 14.0
    assert normalized.sell_price_rmb_per_kwh == 0.7
    assert normalized.advanced.diesel_price_rmb_per_l == 10.5
