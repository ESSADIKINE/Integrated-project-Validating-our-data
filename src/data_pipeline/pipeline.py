"""End-to-end orchestration for the agricultural data validation pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from .config import PipelineConfig, config_params
from .hypothesis import HypothesisResult, HypothesisTester
from .processors import FieldDataProcessor, WeatherDataProcessor


@dataclass
class DataValidationPipeline:
    """Convenience wrapper bundling the entire processing workflow."""

    config: PipelineConfig = field(default_factory=config_params.copy)

    def _create_field_processor(self) -> FieldDataProcessor:
        params = self.config.params
        return FieldDataProcessor(
            database_path=Path(params["database_path"]),
            query=str(params["field_query"]),
            column_renames=dict(params.get("column_renames", {})),
            crop_corrections=dict(params.get("crop_corrections", {})),
            field_id_column=str(params["field_id_column"]),
        )

    def _create_weather_processor(self) -> WeatherDataProcessor:
        params = self.config.params
        csv_paths = [Path(path) for path in params["weather_csv_paths"]]
        return WeatherDataProcessor(
            csv_paths=csv_paths,
            column_renames=dict(params.get("column_renames", {})),
            field_id_column=str(params["field_id_column"]),
            weather_station_column=str(params["weather_station_column"]),
        )

    def _create_hypothesis_tester(self) -> HypothesisTester:
        params = self.config.params
        return HypothesisTester(
            measurement_columns=params.get("measurement_columns", []),
            alpha=float(params.get("significance_level", 0.05)),
        )

    def run(self) -> List[HypothesisResult]:
        """Execute the data ingestion, transformation and hypothesis testing."""

        field_processor = self._create_field_processor()
        weather_processor = self._create_weather_processor()
        tester = self._create_hypothesis_tester()

        field_records = field_processor.process()
        weather_records = weather_processor.process()

        # Optionally map weather to fields if mapping data provided.
        mapping = self.config.params.get("weather_field_mapping")
        if mapping is not None:
            weather_records = weather_processor.map_to_fields(weather_records, mapping)

        results = tester.run_tests(field_records, weather_records)
        interpretation = tester.interpret_results(results)
        if interpretation:
            print(interpretation)
        return results
