
import logging

import pytest

from src.ingestion import logger_config


@pytest.fixture
def isolated_logger():
    logger = logging.getLogger("test_logger_config")

    # Remove and close any handlers left by earlier tests.
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    logger.setLevel(logging.NOTSET)
    logger.propagate = True

    yield logger

    # Clean up handlers created during this test.
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

def test_get_logger_uses_configured_file_paths(
    tmp_path,
    monkeypatch,
    isolated_logger,
):
    text_log = tmp_path / "custom_pipeline.log"
    json_log = tmp_path / "custom_pipeline.jsonl"

    monkeypatch.setattr(logger_config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(logger_config, "LOG_FILE", text_log)
    monkeypatch.setattr(logger_config, "JSON_LOG_FILE", json_log)

    result = logger_config.get_logger("test_logger_config")

    file_paths = {
        handler.baseFilename
        for handler in result.handlers
        if isinstance(handler, logging.FileHandler)
    }

    assert str(text_log.resolve()) in file_paths
    assert str(json_log.resolve()) in file_paths


def test_get_logger_does_not_duplicate_handlers(
    tmp_path,
    monkeypatch,
    isolated_logger,
):
    monkeypatch.setattr(logger_config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(
        logger_config,
        "LOG_FILE",
        tmp_path / "etl_pipeline.log",
    )
    monkeypatch.setattr(
        logger_config,
        "JSON_LOG_FILE",
        tmp_path / "etl_pipeline.jsonl",
    )

    first_logger = logger_config.get_logger("test_logger_config")
    initial_handler_count = len(first_logger.handlers)

    second_logger = logger_config.get_logger("test_logger_config")

    assert first_logger is second_logger
    assert len(second_logger.handlers) == initial_handler_count
    assert initial_handler_count == 3


def test_get_logger_completes_partial_handler_configuration(
    tmp_path,
    monkeypatch,
    isolated_logger,
):
    monkeypatch.setattr(logger_config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(
        logger_config,
        "LOG_FILE",
        tmp_path / "etl_pipeline.log",
    )
    monkeypatch.setattr(
        logger_config,
        "JSON_LOG_FILE",
        tmp_path / "etl_pipeline.jsonl",
    )

    # Simulate a logger that already has an unrelated handler.
    existing_handler = logging.NullHandler()
    isolated_logger.addHandler(existing_handler)

    result = logger_config.get_logger("test_logger_config")

    file_handlers = [
        handler
        for handler in result.handlers
        if isinstance(handler, logging.FileHandler)
    ]

    assert len(file_handlers) == 2
    assert existing_handler in result.handlers
    assert len(result.handlers) == 4
