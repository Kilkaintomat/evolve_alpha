"""Замок на тестовое окно кампании (2023-2024): случайно прочитать нельзя, санкционированно
один раз — можно. Зеркало замка холдаута 2025+ (foundation.holdout_lock).

ALPHA_PARTITION закрывает только 2025+, а в кампании розыгрышей тестом стали 2023-2024.
Здесь: объявленное окно (ALPHA_CAMPAIGN_TEST) вырезается загрузчиком из любого среза,
партиция целиком внутри окна не отдаётся, а явное чтение требует ALPHA_CAMPAIGN_TEST_OK.
"""
from __future__ import annotations

import importlib

import pandas as pd
import pytest

import foundation.holdout_lock as hl


def _write_panel(dir_, name, start, end):
    dates = pd.bdate_range(start, end, name="begin")
    idx = pd.MultiIndex.from_product([dates, ["AAA", "BBB"]], names=["begin", "secid"])
    df = pd.DataFrame({"close": 1.0, "ret": 0.0, "mcftrr": 100.0}, index=idx)
    df.to_parquet(dir_ / f"{name}.parquet")


@pytest.fixture()
def loader(tmp_path, monkeypatch):
    _write_panel(tmp_path, "train", "2013-01-01", "2022-12-30")
    _write_panel(tmp_path, "val", "2023-01-03", "2024-12-30")
    _write_panel(tmp_path, "test", "2025-01-03", "2025-06-30")
    monkeypatch.setenv("ALPHA_PANEL_DIR", str(tmp_path))
    monkeypatch.delenv("ALPHA_CAMPAIGN_TEST", raising=False)
    monkeypatch.delenv("ALPHA_CAMPAIGN_TEST_OK", raising=False)
    monkeypatch.delenv("ALPHA_PARTITION", raising=False)
    import foundation.panel_loader as pl
    mod = importlib.reload(pl)
    yield mod
    monkeypatch.delenv("ALPHA_PANEL_DIR", raising=False)
    importlib.reload(pl)


def _begins(df):
    return pd.DatetimeIndex(df.index.get_level_values("begin"))


class TestLoaderWithoutDeclaration:
    def test_train_val_is_untouched(self, loader):
        df = loader.load_panel("train_val")
        assert _begins(df).max() == pd.Timestamp("2024-12-30")

    def test_val_with_warmup_is_untouched(self, loader):
        df = loader.load_panel("val", include_warmup=True)
        assert _begins(df).min() < pd.Timestamp("2023-01-01")


class TestLoaderUnderLock:
    def test_train_val_is_truncated(self, loader, monkeypatch, capsys):
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST", "2023-01-01:2024-12-31")
        df = loader.load_panel("train_val")
        assert _begins(df).max() == pd.Timestamp("2022-12-30")
        assert "тестовое окно кампании" in capsys.readouterr().out

    def test_val_alone_is_refused(self, loader, monkeypatch):
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST", "2023-01-01:2024-12-31")
        with pytest.raises(PermissionError, match="campaign"):
            loader.load_panel("val")
        # с прогревом val отдаёт и бары 2022 года, но сам тест остаётся вырезанным
        df = loader.load_panel("val", include_warmup=True)
        assert _begins(df).max() < pd.Timestamp("2023-01-01")

    def test_sanctioned_read_needs_the_flag(self, loader, monkeypatch):
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST", "2023-01-01:2024-12-31")
        with pytest.raises(SystemExit):
            loader.load_panel("train_val", campaign_test=True)
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST_OK", "1")
        df = loader.load_panel("train_val", campaign_test=True)
        assert _begins(df).max() == pd.Timestamp("2024-12-30")
        df = loader.load_panel("val", campaign_test=True)
        assert _begins(df).min() == pd.Timestamp("2023-01-03")

    def test_holdout_lock_still_holds(self, loader, monkeypatch):
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST", "2023-01-01:2024-12-31")
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST_OK", "1")
        with pytest.raises(PermissionError):
            loader.load_panel("test", campaign_test=True)

    def test_benchmark_is_truncated_too(self, loader, monkeypatch):
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST", "2023-01-01:2024-12-31")
        bench = loader.load_benchmark("train_val")
        assert bench.index.max() == pd.Timestamp("2022-12-30")

    def test_partial_window_is_cut_not_refused(self, loader, monkeypatch):
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST", "2024-01-01:2024-12-31")
        df = loader.load_panel("val")
        assert _begins(df).max() < pd.Timestamp("2024-01-01")
        assert _begins(df).min() == pd.Timestamp("2023-01-03")


class TestMarker:
    @pytest.fixture()
    def sandbox(self, tmp_path, monkeypatch):
        monkeypatch.setattr(hl, "_EXPERIMENTS", tmp_path)
        return tmp_path

    def test_single_use(self, sandbox):
        assert hl.is_campaign_test_opened(5) is False
        hl.mark_campaign_test_opened(5)
        assert hl.is_campaign_test_opened(5) is True
        with pytest.raises(SystemExit):
            hl.mark_campaign_test_opened(5)
        assert str(hl.campaign_test_flag_path(5)).endswith(
            "exp_5/campaign_test/OPENED_ONCE.flag")

    def test_sanction_fails_closed(self, monkeypatch):
        monkeypatch.delenv("ALPHA_CAMPAIGN_TEST_OK", raising=False)
        with pytest.raises(SystemExit):
            hl.sanction_campaign_test_open("t")
        monkeypatch.setenv("ALPHA_CAMPAIGN_TEST_OK", "yes")
        hl.sanction_campaign_test_open("t")
