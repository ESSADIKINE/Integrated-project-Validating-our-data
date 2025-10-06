"""Hypothesis testing utilities for agricultural data validation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence


@dataclass
class HypothesisResult:
    measurement: str
    statistic: float
    p_value: float
    reject_null: bool


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def _variance(values: Sequence[float], mean_value: float) -> float:
    if len(values) < 2:
        return 0.0
    return sum((value - mean_value) ** 2 for value in values) / (len(values) - 1)


def _student_t_pdf(x: float, df: float) -> float:
    numerator = math.gamma((df + 1.0) / 2.0)
    denominator = math.sqrt(df * math.pi) * math.gamma(df / 2.0)
    return numerator / denominator * (1.0 + x * x / df) ** (-(df + 1.0) / 2.0)


def _student_t_cdf(x: float, df: float) -> float:
    if df <= 0:
        raise ValueError("Degrees of freedom must be positive")
    if x == 0:
        return 0.5
    sign = 1.0 if x > 0 else -1.0
    upper = abs(x)
    # Adaptive Simpson's integration over [0, upper]
    intervals = max(200, int(upper * 400))
    if intervals % 2 == 1:
        intervals += 1
    step = upper / intervals
    total = 0.0
    for i in range(intervals + 1):
        point = i * step
        weight = 1
        if 0 < i < intervals:
            weight = 4 if i % 2 == 1 else 2
        total += weight * _student_t_pdf(point, df)
    integral = total * step / 3.0
    cdf = 0.5 + sign * integral
    return max(0.0, min(1.0, cdf))


@dataclass
class HypothesisTester:
    """Execute two-sample t-tests between field and weather data."""

    measurement_columns: Iterable[str]
    alpha: float

    def filter_measurements(
        self,
        field_records: Sequence[Dict[str, object]],
        weather_records: Sequence[Dict[str, object]],
    ) -> Dict[str, Dict[str, List[float]]]:
        """Filter paired measurement series ensuring non-missing values."""

        filtered: Dict[str, Dict[str, List[float]]] = {}
        for column in self.measurement_columns:
            field_values = [
                float(record[column])
                for record in field_records
                if column in record and isinstance(record[column], (int, float))
            ]
            weather_values = [
                float(record[column])
                for record in weather_records
                if column in record and isinstance(record[column], (int, float))
            ]
            if len(field_values) >= 2 and len(weather_values) >= 2:
                filtered[column] = {
                    "field": field_values,
                    "weather": weather_values,
                }
        return filtered

    def t_test(self, field_values: Sequence[float], weather_values: Sequence[float]) -> HypothesisResult:
        """Perform a Welch's t-test for unequal variances."""

        mean_field = _mean(field_values)
        mean_weather = _mean(weather_values)
        var_field = _variance(field_values, mean_field)
        var_weather = _variance(weather_values, mean_weather)
        n_field = len(field_values)
        n_weather = len(weather_values)

        if var_field == 0 and var_weather == 0:
            statistic = 0.0
            p_value = 1.0
        else:
            se = math.sqrt(var_field / n_field + var_weather / n_weather)
            statistic = (mean_field - mean_weather) / se if se else 0.0
            df_numerator = (var_field / n_field + var_weather / n_weather) ** 2
            df_denominator = 0.0
            if var_field > 0:
                df_denominator += (var_field / n_field) ** 2 / (n_field - 1)
            if var_weather > 0:
                df_denominator += (var_weather / n_weather) ** 2 / (n_weather - 1)
            degrees_of_freedom = df_numerator / df_denominator if df_denominator else 1.0
            cdf_value = _student_t_cdf(statistic, degrees_of_freedom)
            p_value = 2 * min(cdf_value, 1 - cdf_value)

        reject_null = p_value < self.alpha
        return HypothesisResult(
            measurement="",
            statistic=float(statistic),
            p_value=float(p_value),
            reject_null=reject_null,
        )

    def run_tests(
        self,
        field_records: Sequence[Dict[str, object]],
        weather_records: Sequence[Dict[str, object]],
    ) -> List[HypothesisResult]:
        """Run t-tests for the configured measurement columns."""

        filtered = self.filter_measurements(field_records, weather_records)
        results: List[HypothesisResult] = []
        for column, values in filtered.items():
            result = self.t_test(values["field"], values["weather"])
            result.measurement = column
            results.append(result)
        return results

    def interpret_results(self, results: Iterable[HypothesisResult]) -> str:
        """Return a human readable interpretation of hypothesis tests."""

        lines: List[str] = []
        for result in results:
            decision = "Reject H0" if result.reject_null else "Fail to reject H0"
            lines.append(
                f"{result.measurement}: t={result.statistic:.3f}, p={result.p_value:.3f} -> {decision}"
            )
        return "\n".join(lines)
