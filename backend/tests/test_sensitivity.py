from app.domain.engines.sensitivity import generate_sensitivity
from app.domain.models.schemas import ProjectInput


def sample_input() -> ProjectInput:
    return ProjectInput(
        project_name="Sample Project",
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


def test_generate_sensitivity_matrix_shapes() -> None:
    result = generate_sensitivity(sample_input())
    assert len(result.cost_vs_days.x_values) == 17
    assert len(result.cost_vs_days.y_values) == 14
    assert len(result.cost_vs_days.values) == 14
    assert len(result.cost_vs_days.values[0]) == 17
    assert len(result.spread_vs_days.x_values) == 17
    assert len(result.spread_vs_days.y_values) == 12


def test_generate_sensitivity_keeps_expected_direction() -> None:
    result = generate_sensitivity(sample_input())
    assert result.cost_vs_days.values[0][0] > result.cost_vs_days.values[-1][-1]
    assert result.spread_vs_days.values[-1][0] > result.spread_vs_days.values[0][-1]


def test_generate_sensitivity_key_points_move_toward_excel_reference() -> None:
    result = generate_sensitivity(sample_input())
    assert abs(result.cost_vs_days.values[0][0] * 100 - 20.9493) < 4.0
    assert abs(result.cost_vs_days.values[7][8] * 100 - 7.9692) < 2.0
    assert abs(result.cost_vs_days.values[-1][-1] * 100 - (-1.9091)) < 1.0
    assert abs(result.spread_vs_days.values[0][0] * 100 - 4.5617) < 1.0
    assert abs(result.spread_vs_days.values[6][8] * 100 - 8.1283) < 1.5
    assert abs(result.spread_vs_days.values[-1][-1] * 100 - 9.3247) < 1.0
