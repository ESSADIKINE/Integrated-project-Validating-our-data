from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import pytest

from data_pipeline.config import PipelineConfig


@pytest.fixture
def sample_database(tmp_path: Path) -> Path:
    db_path = tmp_path / "agriculture.db"
    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()
    cursor.execute(
        """
        CREATE TABLE MD_agric_df (
            field_id INTEGER,
            cassaval_yield REAL,
            temperature_c REAL,
            rain_mm REAL,
            pollution_index REAL,
            crop TEXT,
            station_id TEXT
        )
        """
    )
    rows = [
        (1, 10.0, 30.0, 5.0, 40.0, "cassaval", "A"),
        (2, 12.0, 29.5, 5.5, 41.0, "maize", "B"),
        (3, 11.0, 31.0, 4.8, 39.5, "cassaval", "C"),
    ]
    cursor.executemany(
        "INSERT INTO MD_agric_df VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    connection.commit()
    connection.close()
    return db_path


@pytest.fixture
def weather_csv(tmp_path: Path) -> Path:
    csv_path = tmp_path / "weather.csv"
    rows = [
        {"station_id": "A", "temperature_c": 20.0, "rain_mm": 3.0, "pollution_index": 20.0},
        {"station_id": "B", "temperature_c": 21.0, "rain_mm": 3.2, "pollution_index": 19.5},
        {"station_id": "C", "temperature_c": 19.5, "rain_mm": 2.8, "pollution_index": 21.0},
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return csv_path


@pytest.fixture
def pipeline_config(sample_database: Path, weather_csv: Path) -> PipelineConfig:
    config = PipelineConfig()
    config.update(
        database_path=str(sample_database),
        weather_csv_paths=[str(weather_csv)],
        weather_field_mapping=[
            {"field_id": 1, "station_id": "A"},
            {"field_id": 2, "station_id": "B"},
            {"field_id": 3, "station_id": "C"},
            {"field_id": 4, "station_id": "D"},
        ],
    )
    return config
