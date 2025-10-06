from __future__ import annotations

from data_pipeline.pipeline import DataValidationPipeline


def test_pipeline_runs_end_to_end(pipeline_config, capsys):
    pipeline = DataValidationPipeline(config=pipeline_config)
    results = pipeline.run()
    captured = capsys.readouterr().out
    assert results, "Expected hypothesis test results"
    assert "Reject H0" in captured
