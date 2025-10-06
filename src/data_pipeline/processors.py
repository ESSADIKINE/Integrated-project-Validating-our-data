"""Data processors for field and weather datasets."""

from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence


def _rename_record(record: Dict[str, object], renames: Dict[str, str]) -> Dict[str, object]:
    renamed: Dict[str, object] = {}
    for key, value in record.items():
        renamed[renames.get(key, key)] = value
    return renamed


@dataclass
class FieldDataProcessor:
    """Processor responsible for ingesting and transforming field data."""

    database_path: Path
    query: str
    column_renames: Dict[str, str]
    crop_corrections: Dict[str, str]
    field_id_column: str

    def load(self) -> List[Dict[str, object]]:
        """Load field data from the SQLite database."""

        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            cursor = connection.execute(self.query)
            rows = cursor.fetchall()
        finally:
            connection.close()
        return [dict(row) for row in rows]

    def transform(self, records: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
        """Clean column names and crop types."""

        cleaned: List[Dict[str, object]] = []
        for record in records:
            renamed = _rename_record(record, self.column_renames)
            crop_value = renamed.get("crop")
            if isinstance(crop_value, str):
                renamed["crop"] = self.crop_corrections.get(crop_value, crop_value)
            cleaned.append(renamed)
        return cleaned

    def process(self) -> List[Dict[str, object]]:
        """Load and transform field data."""

        return self.transform(self.load())


@dataclass
class WeatherDataProcessor:
    """Processor responsible for ingesting and transforming weather data."""

    csv_paths: Iterable[Path]
    column_renames: Dict[str, str]
    field_id_column: str
    weather_station_column: str

    def load(self) -> List[Dict[str, object]]:
        """Load weather data from the configured CSV files."""

        records: List[Dict[str, object]] = []
        for path in self.csv_paths:
            with open(path, "r", newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    parsed_row: Dict[str, object] = {}
                    for key, value in row.items():
                        if value is None:
                            parsed_row[key] = None
                            continue
                        try:
                            parsed_row[key] = float(value)
                        except ValueError:
                            parsed_row[key] = value
                    records.append(parsed_row)
        if not records:
            raise ValueError("No weather CSV files provided")
        return records

    def transform(self, records: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
        """Clean column names and normalise identifiers."""

        cleaned: List[Dict[str, object]] = []
        for record in records:
            renamed = _rename_record(record, self.column_renames)
            station_value = renamed.get(self.weather_station_column)
            if station_value is not None:
                renamed[self.weather_station_column] = str(station_value)
            cleaned.append(renamed)
        return cleaned

    def process(self) -> List[Dict[str, object]]:
        """Load and transform weather data."""

        return self.transform(self.load())

    def map_to_fields(
        self,
        weather_records: Sequence[Dict[str, object]],
        mapping_records: Sequence[Dict[str, object]],
    ) -> List[Dict[str, object]]:
        """Map weather stations to field identifiers using mapping records."""

        if not mapping_records:
            return []

        for key in (self.weather_station_column, self.field_id_column):
            if key not in mapping_records[0]:
                raise KeyError(f"Mapping records must include '{key}'")

        weather_lookup = {
            record.get(self.weather_station_column): record for record in weather_records
        }

        mapped: List[Dict[str, object]] = []
        for mapping in mapping_records:
            station_id = mapping.get(self.weather_station_column)
            combined = dict(mapping)
            weather_values = weather_lookup.get(station_id, {})
            for key, value in weather_values.items():
                if key == self.weather_station_column:
                    continue
                combined.setdefault(key, value)
            mapped.append(combined)
        return mapped
