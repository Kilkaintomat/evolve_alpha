"""A user source must become an isolated, usable panel or leave no output behind."""
from pathlib import Path
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest
import yaml

from import_data import import_panel
from foundation.data_schema import derive_price_features
from foundation.panel_contract import verify_certificate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def source(tmp_path):
    dates = pd.bdate_range("2018-01-01", "2021-12-31", name="begin")
    names = pd.Index([f"{i:03d}" for i in range(24)], name="secid")
    rng = np.random.default_rng(41)
    market = rng.normal(.0002, .008, len(dates))
    close = 100 * (1 + market[:, None] + rng.normal(.0002, .01, (len(dates), len(names)))).cumprod(axis=0)
    frame = pd.DataFrame(index=pd.MultiIndex.from_product([dates, names]))
    for col in ("open", "high", "low", "close", "vwap"):
        frame[col] = close.ravel()
    frame["volume"] = 1e6
    frame["value"] = frame.close * frame.volume
    frame["cap"] = frame.close * 1e8
    frame["turnover"] = .01
    frame["dividend"] = 0.
    frame["shares_factor"] = 1.
    frame["div_covered"] = 1
    frame["sector"] = "sample"
    for col, value in (("imoex", 3000.), ("mkt_ret", 0.), ("usdrub", 70.), ("ruonia", .06), ("brent", 60.)):
        frame[col] = value
    frame["mkt_ret"] = np.repeat(market, len(names))
    frame["imoex"] = np.repeat(3000 * (1 + market).cumprod(), len(names))
    # A dividend exactly on a split boundary must use preceding training prices.
    frame.loc[(pd.Timestamp("2021-01-01"), "001"), "dividend"] = 2.
    csv = tmp_path / "source.csv"
    frame.reset_index().rename(columns={"begin": "timestamp", "secid": "ticker"}).sample(frac=1, random_state=1).to_csv(csv, index=False)
    spec = yaml.safe_load((ROOT / "configs/import_daily.example.yaml").read_text())
    spec.update(source=str(csv), multipliers={"ruonia": 100}, periods=dict(
        sim_start="2019-01-01", train_end="2020-12-31", val_start="2021-01-01",
        val_end="2021-06-30", test_start="2021-07-01", test_end="2021-12-31"))
    path = tmp_path / "import.yaml"
    path.write_text(yaml.safe_dump(spec))
    return path, spec, frame


def test_csv_to_certified_panel_and_real_seed_preflight(source, tmp_path):
    path, _, original = source
    out = tmp_path / "panel"
    run = import_panel(path, out, ROOT / "configs/demo.yaml", "examples")
    verify_certificate(out, contour="daily", required=True)
    actual = pd.concat(pd.read_parquet(out / f"{p}.parquet") for p in ("train", "val", "test"))
    expected = derive_price_features(original)
    pd.testing.assert_index_equal(actual.index, expected.index)
    np.testing.assert_allclose(actual.ret, expected.ret, equal_nan=True, atol=1e-14)
    np.testing.assert_allclose(actual.ruonia, 6)
    assert actual.index.get_level_values("secid")[0] == "000"
    config = yaml.safe_load(run.read_text())
    assert config["data"]["panel_dir"] == str(out)
    assert config["data"]["fit_exclude"] == ""
    result = subprocess.run([sys.executable, "scripts/preflight.py", "--config", str(run), "--evaluate"],
                            cwd=ROOT, capture_output=True, text=True, env=os.environ.copy())
    assert result.returncode == 0, result.stdout + result.stderr
    assert "3/3 seeds OK" in result.stdout
    hashes = json.loads((out / "panel_contract.json").read_text())
    with pytest.raises(ValueError, match="already exists"):
        import_panel(path, out, ROOT / "configs/demo.yaml", "examples")
    assert json.loads((out / "panel_contract.json").read_text()) == hashes


@pytest.mark.parametrize("problem", ["duplicates", "missing", "units", "zero_units", "timezone", "gap", "future", "dividend", "empty", "unknown", "bad_pool"])
def test_bad_sources_do_not_publish(source, tmp_path, problem):
    path, spec, frame = source
    seeds = "examples"
    if problem == "duplicates":
        frame = pd.concat([frame, frame.iloc[:1]])
    elif problem == "missing":
        frame = frame.drop(columns="volume")
    elif problem == "units":
        frame["cap"] *= 100
    elif problem == "zero_units":
        frame["value"] = 0
    elif problem == "timezone":
        spec["timezone"] = "UTC"  # midnight UTC is not a Moscow daily session date
    elif problem == "gap":
        spec["periods"]["val_start"] = "2021-01-02"
    elif problem == "future":
        frame["fwd_ret"] = 0.
    elif problem == "dividend":
        frame["dividend"] = np.nan
    elif problem == "empty":
        frame = frame.loc[:"2020-12-31"]
    elif problem == "unknown":
        spec["timezon"] = "UTC"
    elif problem == "bad_pool":
        seeds = "does_not_exist"
    file = tmp_path / "bad.parquet"
    frame.to_parquet(file)
    spec.update(source=str(file), columns={})
    path.write_text(yaml.safe_dump(spec))
    out = tmp_path / "unpublished"
    with pytest.raises(ValueError):
        import_panel(path, out, ROOT / "configs/demo.yaml", seeds)
    assert not out.exists()
    assert not list(tmp_path.glob(".unpublished*"))


def test_hourly_preserves_supplied_returns_and_converts_timezone(source, tmp_path):
    path, spec, frame = source
    frame = derive_price_features(frame)
    frame["ret"] = .00123  # source-owned open-to-open convention, never recalculate using close
    raw = frame.reset_index()
    raw["begin"] = raw.begin.dt.tz_localize("Europe/Moscow") + pd.Timedelta(hours=10)
    raw["begin"] = raw.begin.dt.tz_convert("UTC")
    file = tmp_path / "hourly.parquet"
    raw.to_parquet(file, index=False)
    spec.update(source=str(file), columns={}, contour="intraday_hour", returns="provided_open_to_open", timezone="UTC")
    path.write_text(yaml.safe_dump(spec))
    out = tmp_path / "hourly_panel"
    import_panel(path, out, ROOT / "configs/hourly.yaml", "hourly")
    verify_certificate(out, contour="intraday_hour", required=True)
    actual = pd.read_parquet(out / "train.parquet")
    assert (actual.index.get_level_values("begin").hour == 10).all()
    np.testing.assert_array_equal(actual.ret, .00123)


def test_failed_certificate_does_not_leave_partial_panel(source, tmp_path, monkeypatch):
    path, _, _ = source
    def fail(*args, **kwargs):
        raise OSError("simulated output failure")
    monkeypatch.setattr("import_data.write_certificate", fail)
    out = tmp_path / "incomplete"
    with pytest.raises(OSError, match="simulated"):
        import_panel(path, out, ROOT / "configs/demo.yaml", "examples")
    assert not out.exists()
    assert not list(tmp_path.glob(".incomplete*"))


def test_prepare_dated_panel_truncates_before_features_and_moves_partition(source, tmp_path, monkeypatch):
    from foundation import data_schema
    from prepare_data import prepare

    _, spec, raw = source
    src = tmp_path / "original"
    src.mkdir()
    days = raw.index.get_level_values("begin")
    for name, mask in (("train", days.year <= 2019), ("val", days.year == 2020), ("test", days.year == 2021)):
        raw.loc[mask].to_parquet(src / f"{name}.parquet")
    config = tmp_path / "periods.yaml"
    bounds = {**spec["periods"], "test_end": "2021-08-31"}
    config.write_text(yaml.safe_dump({"data": bounds}))
    seen = []
    def derive(frame):
        seen.append(frame.index.get_level_values("begin").max())
        return derive_price_features(frame)
    monkeypatch.setattr(data_schema, "derive_price_features", derive)
    out = tmp_path / "dated"
    prepare(src, out, periods_from=config)
    assert seen == [pd.Timestamp("2021-08-31")]
    assert pd.read_parquet(out / "train.parquet").index[-1][0] == pd.Timestamp("2020-12-31")
    assert pd.read_parquet(out / "test.parquet").index[-1][0] == pd.Timestamp("2021-08-31")
    assert json.loads((out / "BUILD.json").read_text())["periods"] == bounds
