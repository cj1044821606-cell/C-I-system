from __future__ import annotations

from app.domain.engines.inputs import normalize_input
from app.domain.engines.sensitivity import generate_sensitivity


def test_generate_sensitivity_matrix_shapes_and_ranges(pakistan_sample_input) -> None:
    result = generate_sensitivity(normalize_input(pakistan_sample_input))

    assert result.irr_vs_consumption.x_values == [float(value) for value in range(25, 101, 5)]
    assert result.irr_vs_consumption.y_values == [round(3.0 + 0.1 * step, 10) for step in range(19)]
    assert len(result.irr_vs_consumption.values) == 19
    assert len(result.irr_vs_consumption.values[0]) == 16

    assert result.irr_vs_weighted_price.x_values == [round(1.0 + 0.1 * step, 10) for step in range(16)]
    assert result.irr_vs_weighted_price.y_values == [round(6.5 + 0.1 * step, 10) for step in range(19)]
    assert len(result.payback_vs_weighted_price.values) == 19
    assert len(result.payback_vs_weighted_price.values[0]) == 16


def test_generate_sensitivity_moves_in_expected_direction(pakistan_sample_input) -> None:
    result = generate_sensitivity(normalize_input(pakistan_sample_input))

    assert result.irr_vs_consumption.values[0][0] < result.irr_vs_consumption.values[-1][-1]
    assert result.irr_vs_weighted_price.values[0][0] < result.irr_vs_weighted_price.values[-1][-1]
    assert result.payback_vs_weighted_price.values[0][0] > result.payback_vs_weighted_price.values[-1][-1]


def test_generate_sensitivity_key_points_track_reference_workbook(pakistan_sample_input) -> None:
    result = generate_sensitivity(normalize_input(pakistan_sample_input))

    assert abs(result.irr_vs_consumption.values[0][0] - 17.232894980983526) < 0.1
    assert abs(result.irr_vs_consumption.values[9][8] - 25.747529732066844) < 1.5
    assert abs(result.irr_vs_consumption.values[-1][-1] - 27.408805216030996) < 0.1

    assert abs(result.irr_vs_weighted_price.values[0][0] - 17.409151531665334) < 0.1
    assert abs(result.irr_vs_weighted_price.values[9][8] - 29.15461689887035) < 0.1
    assert abs(result.irr_vs_weighted_price.values[-1][-1] - 36.51391560943143) < 0.1

    assert abs(result.payback_vs_weighted_price.values[0][0] - 5.342662454479306) < 0.1
    assert abs(result.payback_vs_weighted_price.values[9][8] - 3.3561239285019164) < 0.1
    assert abs(result.payback_vs_weighted_price.values[-1][-1] - 2.696354002414875) < 0.1
