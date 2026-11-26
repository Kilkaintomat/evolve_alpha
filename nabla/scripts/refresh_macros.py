"""Append official MCFTRR and RUONIA observations to a verified Paris dataset version."""

import argparse
import math
from tempfile import TemporaryDirectory
from html import unescape
import json
import re
import shutil
import sys
import urllib.request
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory.cli import read_json, resolve, sha256
from alpha_factory.daily_data import inspect, load, local_output, merge_frames, names, verify_version
from alpha_factory.data.common import write_json

UA = {"User-Agent": "alpha-factory-macro-refresh/0.1"}
MCFTRR = ("https://iss.moex.com/iss/history/engines/stock/markets/index/"
          "securities/MCFTRR.json?iss.meta=off&from={start}&till={till}&start={offset}")
RUONIA = ("https://www.cbr.ru/hd_base/ruonia/dynamics/?UniDbQuery.Posted=True"
          "&UniDbQuery.From={start}&UniDbQuery.To={till}")


class RefreshError(Exception):
    pass


def fetch(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                timeout=timeout) as response:
        return response.read()


def mcftrr(start, till):
    """Index closes for the window; every page is requested with the same bounds."""
    rows, offset, sources = [], 0, []
    while True:
        url = MCFTRR.format(start=start, till=till, offset=offset)
        sources.append(url)
        payload = json.loads(fetch(url))
        block = payload["history"]
        batch = [dict(zip(block["columns"], values)) for values in block["data"]]
        rows.extend(batch)
        index, total, page = payload["history.cursor"]["data"][0]
        if index != offset or page <= 0 or len(batch) != min(page, total - index):
            raise RefreshError("Incomplete ISS pagination")
        offset = index + page
        if offset >= total or not batch:
            break
    return [{"date": row["TRADEDATE"], "value": float(row["CLOSE"])} for row in rows
            if row["SECID"] == "MCFTRR" and str(row["TRADINGSESSION"]) == "3"], sources


def ruonia(start, till):
    """Official Bank of Russia rate plus the fields a value column cannot keep."""
    url = RUONIA.format(
        start=datetime.strptime(start, "%Y-%m-%d").strftime("%d.%m.%Y"),
        till=datetime.strptime(till, "%Y-%m-%d").strftime("%d.%m.%Y"),
    )
    body = fetch(url).decode("utf-8", "replace")
    table = re.search(r"<table[^>]*>(.*?)</table>", body, re.S)
    if not table:
        raise RefreshError("RUONIA page has no table; markup changed, stop and inspect raw HTML")
    cells = lambda row: [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip()
                         for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
    number = lambda text: float(Decimal(
        text.replace("\xa0", "").replace(" ", "").replace(",", ".")))
    headers = re.findall(r"<th\b[^>]*>(.*?)</th>", table.group(1), re.S)
    expected = {0: "Дата ставки", 1: "RUONIA", 2: "Объем", 3: "Количество сделок",
                4: "участник", 9: "Статус расчета", 10: "Дата публикации"}
    if len(headers) != 11 or any(label.lower() not in headers[i].lower() for i, label in expected.items()):
        raise RefreshError("Unexpected RUONIA table")
    rows = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table.group(1), re.S):
        values = cells(unescape(row))
        if not values:
            continue
        if len(values) != 11:
            raise RefreshError("Unexpected RUONIA row")
        rows.append({
            "date": datetime.strptime(values[0], "%d.%m.%Y").date().isoformat(),
            "value": number(values[1]),
            "volume_bln_rub": number(values[2]),
            "deals": int(values[3].replace("\xa0", "").replace(" ", "")),
            "participants": int(values[4].replace("\xa0", "").replace(" ", "")),
            "status": values[9],
            "published": datetime.strptime(values[10], "%d.%m.%Y").date().isoformat(),
        })
    rows.sort(key=lambda row: row["date"])
    return rows, url, body


def refresh(base, output, as_of=None, series="both"):
    base, output = resolve(base), resolve(output)
    local_output(output)
    if output.exists() or output.is_relative_to(base):
        raise RefreshError("Choose a new version directory outside the input")
    till = date.fromisoformat(as_of or date.today().isoformat()).isoformat()
    pairs = read_json(base / "coverage.json")["pairs"]
    required = names(pairs)
    parent_hash = sha256(base / "dataset.manifest.json")
    parent = verify_version(base, required)
    files = parent["files"]
    stored = {}
    starts = {}
    choices = {"both": ("mcftrr", "ruonia-3"), "mcftrr": ("mcftrr",), "ruonia": ("ruonia-3",)}
    if series not in choices:
        raise RefreshError("Choose mcftrr, ruonia or both")
    for name in choices[series]:
        stored[name], _ = load(base / f"{name}.xlsx")
        starts[name] = stored[name].date.max().date().isoformat()
    if max(starts.values()) > till:
        raise RefreshError("Requested end precedes the base version")
    provenance = {"requested_through": till, "series": series}
    changes = {}
    merged = {}
    last_dates = {}
    for name, start in starts.items():
        if name == "mcftrr":
            rows, provenance["mcftrr_urls"] = mcftrr(start, till)
        else:
            rows, provenance["ruonia_url"], _ = ruonia(start, till)
        if any(not starts[name] <= row["date"] <= till for row in rows):
            raise RefreshError("Source returned dates outside the requested interval")
        selected = [r for r in rows if r.get("published", r["date"]) <= till]
        if name == "ruonia-3":
            provenance["ruonia_observations"] = selected
        dates = [r["date"] for r in selected]
        if starts[name] not in dates or len(set(dates)) != len(dates):
            raise RefreshError("Source overlap missing or duplicate date")
        if any(not math.isfinite(r["value"]) for r in selected):
            raise RefreshError("Invalid macro value")
        incoming = pd.DataFrame(selected)[["date", "value"]]
        incoming["date"] = pd.to_datetime(incoming["date"])
        filename = name + ".xlsx"
        merged[filename], changes[filename] = merge_frames(stored[name], incoming, ["date"])
        last_dates[filename] = merged[filename].date.max().date().isoformat()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "version"
        stage.mkdir()
        for filename, expected in files.items():
            if filename in merged:
                merged[filename].to_excel(stage / filename, index=False)
            elif filename != "coverage.json":
                shutil.copyfile(base / filename, stage / filename)
                if sha256(stage / filename) != expected:
                    raise RefreshError("Input changed during refresh")
        manifest = {
            "status": "complete", "schema": "paris-input-version-v1",
            "created_at": datetime.now(timezone.utc).isoformat(), "changes": changes,
            "parents": [{"sha256": parent_hash}], "network_download_performed": True,
            "macro_refresh": {**provenance, "last_dates": last_dates},
            "files": {p.name: sha256(p) for p in stage.iterdir()},
        }
        write_json(stage / "dataset.manifest.json", manifest)
        write_json(stage / "coverage.json", inspect(stage, pairs))
        verify_version(base, required)
        if sha256(base / "dataset.manifest.json") != parent_hash or output.exists():
            raise RefreshError("Base changed or destination already exists")
        stage.rename(output)
    return {"version": str(output), "changes": changes, "last_dates": last_dates}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True, help="dataset version to extend")
    parser.add_argument("--output", required=True, help="new version directory")
    parser.add_argument("--as-of", default=None, help="right bound of the request (today by default)")
    parser.add_argument("--series", choices=("both", "ruonia", "mcftrr"), default="both",
                        help="Only contact the selected source; default updates both series")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(refresh(args.base, args.output, args.as_of, args.series),
                         ensure_ascii=False, indent=1))
    except (RefreshError, OSError, ValueError, KeyError, ArithmeticError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
