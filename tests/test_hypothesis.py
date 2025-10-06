from __future__ import annotations

from data_pipeline.hypothesis import HypothesisTester


def test_hypothesis_tester_detects_difference():
    field_records = [
        {"temperature_c": 30.0, "rainfall_mm": 5.0, "pollution_index": 40.0},
        {"temperature_c": 29.0, "rainfall_mm": 5.2, "pollution_index": 41.0},
        {"temperature_c": 31.0, "rainfall_mm": 4.8, "pollution_index": 39.5},
    ]
    weather_records = [
        {"temperature_c": 20.0, "rainfall_mm": 3.0, "pollution_index": 20.0},
        {"temperature_c": 21.0, "rainfall_mm": 3.2, "pollution_index": 19.5},
        {"temperature_c": 19.0, "rainfall_mm": 2.8, "pollution_index": 21.0},
    ]
    tester = HypothesisTester(
        measurement_columns=["temperature_c", "rainfall_mm", "pollution_index"],
        alpha=0.05,
    )
    results = tester.run_tests(field_records, weather_records)
    assert all(result.reject_null for result in results)
