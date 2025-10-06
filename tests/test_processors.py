from __future__ import annotations

from data_pipeline.processors import FieldDataProcessor, WeatherDataProcessor


def test_field_data_processor_renames_columns(sample_database, pipeline_config):
    processor = FieldDataProcessor(
        database_path=sample_database,
        query="SELECT * FROM MD_agric_df",
        column_renames=pipeline_config.params["column_renames"],
        crop_corrections=pipeline_config.params["crop_corrections"],
        field_id_column=pipeline_config.params["field_id_column"],
    )
    processed = processor.process()
    assert all("cassava_yield" in record for record in processed)
    assert all("rainfall_mm" in record for record in processed)
    assert {record["crop"] for record in processed} == {"cassava", "maize"}


def test_weather_mapping_handles_missing_station(weather_csv, pipeline_config):
    weather_processor = WeatherDataProcessor(
        csv_paths=pipeline_config.params["weather_csv_paths"],
        column_renames=pipeline_config.params["column_renames"],
        field_id_column=pipeline_config.params["field_id_column"],
        weather_station_column=pipeline_config.params["weather_station_column"],
    )
    weather_records = weather_processor.process()
    mapping_records = pipeline_config.params["weather_field_mapping"]
    mapped = weather_processor.map_to_fields(weather_records, mapping_records)
    missing_station = next(record for record in mapped if record["station_id"] == "D")
    assert "temperature_c" not in missing_station
