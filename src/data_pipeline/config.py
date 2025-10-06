"""Configuration helpers for the data validation pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


def _default_config() -> Dict[str, object]:
    """Return the default configuration dictionary.

    The values provided here are safe defaults that can be customised by
    callers. Tests provide their own paths to fixtures via this dictionary.
    """

    return {
        "database_path": "data/agriculture.db",
        "field_query": "SELECT * FROM MD_agric_df",
        "weather_csv_paths": ["data/weather_station.csv"],
        "field_id_column": "field_id",
        "weather_station_column": "station_id",
        "column_renames": {
            "cassaval_yield": "cassava_yield",
            "rain_mm": "rainfall_mm",
        },
        "crop_corrections": {
            "cassaval": "cassava",
        },
        "significance_level": 0.05,
        "measurement_columns": [
            "temperature_c",
            "rainfall_mm",
            "pollution_index",
        ],
    }


@dataclass
class PipelineConfig:
    """Dataclass wrapper around the configuration dictionary."""

    params: Dict[str, object] = field(default_factory=_default_config)

    def copy(self) -> "PipelineConfig":
        return PipelineConfig(params=dict(self.params))

    def update(self, **kwargs: object) -> None:
        self.params.update(kwargs)


config_params = PipelineConfig()
"""Module level configuration used by the pipeline."""
