from datetime import date, datetime

import pytest

from src.warehouse.dimensions import build_date_dimension_rows


def test_date_dimension_generates_inclusive_date_range():
    rows = build_date_dimension_rows(
        date(2026, 12, 7),
        date(2026, 12, 9),
    )

    assert len(rows) == 3
    assert [row["date_key"] for row in rows] == [
        20261207,
        20261208,
        20261209,
    ]


def test_date_dimension_generates_correct_calendar_attributes():
    rows = build_date_dimension_rows(
        date(2026, 12, 8),
        date(2026, 12, 8),
    )

    assert rows == [{
        "date_key": 20261208,
        "full_date": date(2026, 12, 8),
        "day_of_month": 8,
        "month_number": 12,
        "quarter_number": 4,
        "year_number": 2026,
        "day_name": "Tuesday",
        "weekday_number": 2,
    }]


def test_date_dimension_calculates_first_quarter():
    rows = build_date_dimension_rows(
        date(2026, 1, 1),
        date(2026, 1, 1),
    )

    assert rows[0]["quarter_number"] == 1


def test_date_dimension_calculates_second_quarter():
    rows = build_date_dimension_rows(
        date(2026, 4, 1),
        date(2026, 4, 1),
    )

    assert rows[0]["quarter_number"] == 2


def test_date_dimension_calculates_third_quarter():
    rows = build_date_dimension_rows(
        date(2026, 7, 1),
        date(2026, 7, 1),
    )

    assert rows[0]["quarter_number"] == 3


def test_date_dimension_calculates_fourth_quarter():
    rows = build_date_dimension_rows(
        date(2026, 10, 1),
        date(2026, 10, 1),
    )

    assert rows[0]["quarter_number"] == 4


def test_date_dimension_handles_leap_year():
    rows = build_date_dimension_rows(
        date(2024, 2, 28),
        date(2024, 3, 1),
    )

    assert [row["full_date"] for row in rows] == [
        date(2024, 2, 28),
        date(2024, 2, 29),
        date(2024, 3, 1),
    ]


def test_date_dimension_uses_iso_weekday_numbering():
    rows = build_date_dimension_rows(
        date(2026, 12, 7),
        date(2026, 12, 13),
    )

    assert [row["weekday_number"] for row in rows] == [
        1, 2, 3, 4, 5, 6, 7
    ]


def test_date_dimension_rejects_end_date_before_start_date():
    with pytest.raises(ValueError, match="earlier"):
        build_date_dimension_rows(
            date(2026, 12, 9),
            date(2026, 12, 7),
        )


@pytest.mark.parametrize("invalid_date", [
    "2026-12-08",
    None,
    20261208,
    datetime(2026, 12, 8),
])
def test_date_dimension_rejects_invalid_start_date(invalid_date):
    with pytest.raises(TypeError):
        build_date_dimension_rows(
            invalid_date,
            date(2026, 12, 9),
        )


def test_date_dimension_rejects_invalid_end_date():
    with pytest.raises(TypeError):
        build_date_dimension_rows(
            date(2026, 12, 8),
            "2026-12-09",
        )
