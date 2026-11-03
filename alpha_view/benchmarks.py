"""Offline RUONIA comparison using the official CBR accumulated index.

This is a separate benchmark, not portfolio cash interest or a Sharpe adjustment.
The first published observation anchors the benchmark at initial_capital.
"""
from __future__ import annotations

import datetime as dt
from functools import lru_cache
import hashlib
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

SOURCE_URL = "https://www.cbr.ru/hd_base/ruonia/dynamic/"
BUNDLED = Path(__file__).resolve().parent / "data" / "ruonia_index.json"


class _Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.cells, self.cell = [], [], None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.cells = []
        if tag in {"th", "td"}:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in {"th", "td"} and self.cell is not None:
            self.cells.append(" ".join("".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.cells:
            self.rows.append(self.cells)


def validate_observations(observations):
    if not isinstance(observations, list) or not observations:
        raise ValueError("RUONIA index contains no observations")
    previous = None
    for row in observations:
        day = dt.date.fromisoformat(row["date"])
        value = row["index"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError("RUONIA index must be positive and finite")
        if previous is not None and day != previous + dt.timedelta(days=1):
            raise ValueError("RUONIA calendar dates must be unique, ordered and continuous")
        previous = day
    return observations


def parse_cbr_index(html):
    table = _Table()
    table.feed(html)
    if not any(row[:2] == ["Дата", "Индекс"] for row in table.rows):
        raise ValueError("CBR response has no RUONIA index table")
    observations = []
    for row in table.rows:
        if len(row) < 2:
            continue
        try:
            day = dt.datetime.strptime(row[0], "%d.%m.%Y").date()
        except ValueError:
            continue
        value = float(row[1].replace(" ", "").replace(",", "."))
        observations.append({"date": day.isoformat(), "index": value})
    return validate_observations(sorted(observations, key=lambda row: row["date"]))


def download_index(start="2010-01-11", end=None):
    start_day = dt.date.fromisoformat(start)
    end_day = dt.date.fromisoformat(end) if end else dt.date.today()
    if start_day < dt.date(2010, 1, 11) or end_day < start_day:
        raise ValueError("RUONIA dates must start on/after 2010-01-11 and end on/after start")
    url = SOURCE_URL + "?" + urlencode({
        "UniDbQuery2.Posted": "True", "UniDbQuery2.From": start_day.strftime("%d.%m.%Y"),
        "UniDbQuery2.To": end_day.strftime("%d.%m.%Y"), "UniDbQuery2.I1": "true",
    })
    with urlopen(url, timeout=30) as response:
        raw = response.read()
    observations = parse_cbr_index(raw.decode("utf-8-sig"))
    # A changed query contract must not silently save the site's default week.
    if observations[0]["date"] != start_day.isoformat() or observations[-1]["date"] > end_day.isoformat():
        raise ValueError("CBR did not return the requested date range")
    return {"schema_version": 1, "source": "Банк России · индекс RUONIA", "source_url": SOURCE_URL,
            "download_url": url, "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source_sha256": hashlib.sha256(raw).hexdigest(), "observations": observations}


def save_index(path, payload):
    validate_observations(payload["observations"])
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


@lru_cache(maxsize=4)
def _read_index(path, mtime_ns, size):
    raw = Path(path).read_bytes()
    payload = json.loads(raw)
    if payload.get("schema_version") != 1:
        raise ValueError("Unsupported RUONIA snapshot version")
    observations = validate_observations(payload["observations"])
    return ({row["date"]: row["index"] for row in observations}, {
        "source": payload.get("source", "Банк России · индекс RUONIA"), "source_url": SOURCE_URL,
        "retrieved_at": payload.get("retrieved_at"), "snapshot_sha256": hashlib.sha256(raw).hexdigest(),
        "coverage_start": observations[0]["date"], "coverage_end": observations[-1]["date"],
    })


def with_ruonia(rows, config, root):
    """Copy enriched rows; never alter stored returns, metrics, or cached rows."""
    initial = config["initial_capital"]
    result = [dict(row, total_return=row["equity"] / initial - 1) for row in rows]
    info = {"available": False, "label": "RUONIA", "source_url": SOURCE_URL}
    if not rows:
        return result, dict(info, message="RUONIA появится после публикации временного ряда.")
    if config.get("currency") not in {None, "", "RUB", "RUR", "₽"}:
        return result, dict(info, message="RUONIA — рублёвый ориентир; валюта этого расчёта другая.")
    override = Path(root) / "benchmarks" / "ruonia_index.json"
    path = override if override.exists() else BUNDLED
    try:
        stat = path.stat()
        index, metadata = _read_index(str(path), stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError, KeyError, TypeError):
        return result, dict(info, message="Локальные данные RUONIA недоступны. Обновите снимок индекса.")
    info.update(metadata)
    # Contract timestamps are UTC; a daily index is constant within that UTC date.
    dates = [dt.datetime.fromisoformat(row["time"].replace("Z", "+00:00")).date().isoformat() for row in rows]
    missing = next((day for day in dates if day not in index), None)
    if missing:
        return result, dict(info, message=f"RUONIA недоступна на {missing}. Данные ЦБ: {info['coverage_start']} — {info['coverage_end']}.")
    base = index[dates[0]]
    # Include calendar-day peaks, including days absent from the trading series.
    peaks = {}
    peak = base
    for day, value in index.items():
        if dates[0] <= day <= dates[-1]:
            peak = max(peak, value)
            peaks[day] = peak
    for row, day in zip(result, dates):
        equity = initial * index[day] / base
        row.update(ruonia_equity=equity, ruonia_pnl=equity - initial,
                   ruonia_total_return=index[day] / base - 1,
                   ruonia_drawdown=index[day] / peaks[day] - 1)
    info.update(available=True, base_date=dates[0], end_date=dates[-1],
                total_return=index[dates[-1]] / base - 1,
                message="Индекс ЦБ от первой даты графика; тот же начальный капитал. Без комиссий и налогов.")
    return result, info
