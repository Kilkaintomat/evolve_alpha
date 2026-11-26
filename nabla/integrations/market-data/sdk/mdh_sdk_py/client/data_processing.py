from datetime import datetime, timezone, timedelta
import pandas as pd

MOSCOW_TIMEZONE = timezone(timedelta(hours=3))
EUROPE_MOSCOW = 'Europe/Moscow'


def validate_time_range(start_time: datetime, end_time: datetime) -> None:
    """Проверяем, что время начала указано раньше времени окончания"""
    if start_time >= end_time:
        raise ValueError("start_time must be before end_time.")


def localize_to_moscow(dt: datetime) -> datetime:
    """Приводит datetime к часовому поясу Москвы"""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=MOSCOW_TIMEZONE)
    return dt.astimezone(MOSCOW_TIMEZONE)


def process_dataframe_time(df: pd.DataFrame,
                           time_column: str = 'time',
                           time_format: str = 'mixed',
                           source_timezone: str = EUROPE_MOSCOW
                           ) -> pd.DataFrame:
    """Обрабатывает DataFrame, преобразуя колонку времени в
    часовой пояс Москвы."""
    if df.empty:
        raise ValueError("DataFrame is empty, check the request parameters")

    if time_column not in df.columns:
        raise ValueError(f"Column '{time_column}' not found in DataFrame")

    df[time_column] = pd.to_datetime(df[time_column], format=time_format)

    if df[time_column].dt.tz is None:
        df[time_column] = df[time_column].dt.tz_localize(source_timezone)

    df[time_column] = df[time_column].dt.tz_convert(EUROPE_MOSCOW)

    return df
