"""Контракт блочной геометрии (задача «статистика для любой блочной CV», п.1).

Один объект описывает вырез: окна, число блоков, длины блоков в барах на данной оси
дат, календарный охват, эмбарго, происхождение. Все статистики принимают его, а не
читают окружение сами; окружение читает только BlockGeometry.from_env.
"""
from __future__ import annotations

import json

import pandas as pd
import pytest

from foundation.block_geometry import (BlockGeometry, read_block_views,
                                       record_block_view)
from foundation.splits import (CAMPAIGN_TEST_ENV, EXCLUDE_EMBARGO_ENV, EXCLUDE_ENV,
                               TRAIN_END, VAL_END, parse_campaign_test)

SPEC9 = ",".join(f"{y}-04-06:{y}-06-14" for y in range(2014, 2023))
DATES = pd.bdate_range("2013-01-01", "2024-12-31")


class TestCampaignTestParse:
    def test_window_form(self):
        lo, hi = parse_campaign_test("2023-01-01:2024-12-31")
        assert (lo, hi) == (pd.Timestamp("2023-01-01"), pd.Timestamp("2024-12-31"))

    def test_empty_means_none(self):
        assert parse_campaign_test("") is None
        assert parse_campaign_test("   ") is None

    @pytest.mark.parametrize("spec", ["2023-01-01", "2024-12-31:2023-01-01", "a:b"])
    def test_malformed_raises(self, spec):
        with pytest.raises(ValueError):
            parse_campaign_test(spec)


class TestConstruction:
    def test_flat_geometry(self):
        g = BlockGeometry.flat()
        assert g.is_cutout is False and g.n_blocks == 0 and g.span is None
        assert g.blocks(DATES) == [] and len(g.gate_dates(DATES)) == 0
        assert g.fit_end == TRAIN_END

    def test_from_spec_counts_blocks_and_years(self):
        g = BlockGeometry.from_spec(SPEC9, embargo_bars=2)
        assert g.n_blocks == 9 and g.years == tuple(range(2014, 2023))
        assert g.span == (pd.Timestamp("2014-04-06"), pd.Timestamp("2022-06-14"))
        assert g.embargo_bars == 2
        assert g.provenance["spec"] == SPEC9 and len(g.provenance["spec_sha256"]) == 64

    def test_blocks_and_bars_on_an_axis(self):
        g = BlockGeometry.from_spec(SPEC9)
        blocks = g.blocks(DATES)
        assert len(blocks) == 9
        assert g.block_bars(DATES) == [len(b) for b in blocks]
        for (lo, hi), b in zip(g.windows, blocks):
            assert ((DATES[b] >= lo) & (DATES[b] <= hi)).all()

    def test_gate_dates_trim_each_block_tail(self):
        g = BlockGeometry.from_spec(SPEC9)
        untrimmed = g.gate_dates(DATES, trim_tail=False)
        trimmed = g.gate_dates(DATES)
        assert len(untrimmed) - len(trimmed) == 9 * 2      # П-7: два бара с каждой дыры

    def test_hidden_grows_with_embargo(self):
        g0 = BlockGeometry.from_spec(SPEC9, embargo_bars=0)
        g5 = BlockGeometry.from_spec(SPEC9, embargo_bars=5)
        assert g5.hidden(DATES).sum() == g0.hidden(DATES).sum() + 9 * 10

    def test_window_inside_campaign_test_is_refused(self):
        spec = SPEC9 + ",2023-04-03:2023-06-11"
        with pytest.raises(ValueError, match="test"):
            BlockGeometry.from_spec(spec, campaign_test=parse_campaign_test(
                "2023-01-01:2024-12-31"))

    def test_negative_embargo_is_refused(self):
        with pytest.raises(ValueError):
            BlockGeometry.from_spec(SPEC9, embargo_bars=-1)

    def test_from_manifest_reads_spec_and_hashes_the_file(self, tmp_path):
        p = tmp_path / "draw.json"
        p.write_text(json.dumps({"alpha_fit_exclude": SPEC9, "embargo_bars": 2,
                                 "seed": 7}))
        g = BlockGeometry.from_manifest(p)
        assert g.n_blocks == 9 and g.embargo_bars == 2
        assert g.provenance["manifest"].endswith("draw.json")
        assert len(g.provenance["manifest_sha256"]) == 64
        assert g.provenance["manifest_seed"] == 7

    def test_describe_is_json_serialisable(self):
        g = BlockGeometry.from_spec(SPEC9, embargo_bars=2,
                                    campaign_test=parse_campaign_test("2023-01-01:2024-12-31"))
        d = g.describe(DATES)
        json.dumps(d)
        assert d["n_blocks"] == 9 and d["embargo_bars"] == 2
        assert d["block_bars_min"] >= 45 and d["block_bars_total"] == sum(d["block_bars"])
        assert d["campaign_test"] == ["2023-01-01", "2024-12-31"]
        assert d["windows"][0] == ["2014-04-06", "2014-06-14"]


class TestFromEnv:
    """Единственное место, где читается окружение."""

    def test_empty_env_is_flat(self, monkeypatch):
        for k in (EXCLUDE_ENV, EXCLUDE_EMBARGO_ENV, "ALPHA_FITNESS_END", CAMPAIGN_TEST_ENV):
            monkeypatch.delenv(k, raising=False)
        g = BlockGeometry.from_env()
        assert g.is_cutout is False and g.fit_end == TRAIN_END and g.campaign_test is None

    def test_cutout_env(self, monkeypatch):
        monkeypatch.setenv(EXCLUDE_ENV, SPEC9)
        monkeypatch.setenv(EXCLUDE_EMBARGO_ENV, "2")
        monkeypatch.setenv("ALPHA_FITNESS_END", "2022-12-31")
        monkeypatch.setenv(CAMPAIGN_TEST_ENV, "2023-01-01:2024-12-31")
        g = BlockGeometry.from_env()
        assert g.n_blocks == 9 and g.embargo_bars == 2
        assert g.fit_end == pd.Timestamp("2022-12-31")
        assert g.campaign_test == (pd.Timestamp("2023-01-01"), pd.Timestamp("2024-12-31"))
        assert g.provenance["source"] == "env"

    def test_fit_end_rules_match_stage2(self, monkeypatch):
        monkeypatch.setenv(EXCLUDE_ENV, SPEC9)
        monkeypatch.delenv("ALPHA_FITNESS_END", raising=False)
        assert BlockGeometry.from_env().fit_end == TRAIN_END
        monkeypatch.setenv("ALPHA_FITNESS_END", "")
        assert BlockGeometry.from_env().fit_end == VAL_END
        monkeypatch.delenv(EXCLUDE_ENV)
        monkeypatch.setenv("ALPHA_FITNESS_END", "2024-12-31")
        assert BlockGeometry.from_env().fit_end == TRAIN_END     # без выреза не двигается

    def test_env_dict_can_be_passed_explicitly(self):
        g = BlockGeometry.from_env({EXCLUDE_ENV: SPEC9, EXCLUDE_EMBARGO_ENV: "1"})
        assert g.n_blocks == 9 and g.embargo_bars == 1


class TestLedger:
    def test_records_append_and_read_back(self, tmp_path):
        record_block_view(tmp_path, consumer="run_stage2", purpose="gates",
                          n_blocks=9, n_bars=423)
        record_block_view(tmp_path, consumer="cutout_wf_rankers", purpose="combiner_oos",
                          n_blocks=9, n_bars=405, extra={"scheme": "holes"})
        views = read_block_views(tmp_path)
        assert [v["consumer"] for v in views] == ["run_stage2", "cutout_wf_rankers"]
        assert views[1]["extra"] == {"scheme": "holes"}
        assert all("at" in v for v in views)

    def test_missing_ledger_is_empty(self, tmp_path):
        assert read_block_views(tmp_path) == []
