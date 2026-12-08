from datetime import date, datetime, timedelta


def build_date_dimension_rows(start_date, end_date):
    """
    Generate calendar dimension records for an inclusive date range.

    Date keys use YYYYMMDD.
    Weekday numbers follow ISO 8601:
    Monday = 1, Sunday = 7.

    This function performs no database operations.
    """

    if (
        not isinstance(start_date, date)
        or isinstance(start_date, datetime)
    ):
        raise TypeError("start_date must be a datetime.date instance.")

    if (
        not isinstance(end_date, date)
        or isinstance(end_date, datetime)
    ):
        raise TypeError("end_date must be a datetime.date instance.")

    if end_date < start_date:
        raise ValueError("end_date cannot be earlier than start_date.")

    rows = []
    current_date = start_date

    while current_date <= end_date:
        rows.append({
            "date_key": int(current_date.strftime("%Y%m%d")),
            "full_date": current_date,
            "day_of_month": current_date.day,
            "month_number": current_date.month,
            "quarter_number": (current_date.month - 1) // 3 + 1,
            "year_number": current_date.year,
            "day_name": current_date.strftime("%A"),
            "weekday_number": current_date.isoweekday(),
        })

        current_date += timedelta(days=1)

    return rows
