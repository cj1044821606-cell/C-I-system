from __future__ import annotations

import pytest

from app.domain.models.schemas import ProjectInput


@pytest.fixture
def pakistan_sample_input() -> ProjectInput:
    return ProjectInput(
        project_name="Pakistan C&I Demo",
        storage_capacity_kwh=200,
        storage_unit_cost_rmb_per_wh=2.0,
        pv_capacity_kwp=300,
        pv_unit_cost_rmb_per_w=2.5,
        year1_effective_hours=1700,
        consumption_ratio_pct=80,
        sell_price_rmb_per_kwh=0.25,
        operation_years=20,
        discount_rate_pct=7,
        income_tax_rate_year_1_3_pct=0,
        income_tax_rate_year_4_6_pct=0,
        income_tax_rate_year_7_25_pct=0,
        advanced={
            "usd_to_rmb_exchange_rate": 1.0,
        },
    )
