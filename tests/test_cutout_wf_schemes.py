"""Три схемы walk-forward на вырезанных окнах (стадия 4 задачи В-1).

Утверждение системы держится не на качестве моделей, а на дисциплине: ни один
оцениваемый бар не участвовал в обучении своего блока, обучение не содержит баров дыр,
оцениваемые блоки не пересекаются. Тесты проверяют ровно это, на всех трёх схемах, плюс
контракт индексных версий flatten_*, на которых схемы держатся.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_portfolio import wf_rankers as wf
from foundation.splits import in_windows, parse_exclude_windows

ROOT = Path(__file__).resolve().parents[1]


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "cutout_wf_rankers", ROOT / "scripts" / "cutout_wf_rankers.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cwf = _load_module()

DATES = pd.bdate_range("2013-01-01", "2024-12-31")
# Десять недель на год, как в постановке: понедельник 1 апреля не каждый год, поэтому
# границы заданы днями и дают ровно 70 календарных дней ≈ 50 торговых баров.
SPEC = ",".join(f"{y}-04-01:{y}-06-09" for y in range(2014, 2025))
WINDOWS = parse_exclude_windows(SPEC)
HOLE_MASK = in_windows(DATES, WINDOWS)
VISIBLE = np.flatnonzero(~HOLE_MASK).astype(np.int64)
HOLE_ROWS = [np.flatnonzero((DATES >= lo) & (DATES <= hi)).astype(np.int64)
             for lo, hi in WINDOWS]
GEOM = wf.WFGeometry(train_bars=100, tune_bars=30, oos_bars=30, step=30, skip=2)


def _all_schemes():
    return {
        "holes": cwf.blocks_holes(HOLE_ROWS, VISIBLE, train_bars=100, tune_bars=30, skip=2),
        "expanding": cwf.blocks_expanding(HOLE_ROWS, VISIBLE, tune_bars=30, skip=2),
        "continuous": cwf.blocks_continuous(len(DATES), int(DATES.searchsorted(
            pd.Timestamp("2014-01-01"))), HOLE_MASK, geom=GEOM),
    }


SCHEMES = _all_schemes()


@pytest.mark.parametrize("scheme", sorted(SCHEMES))
class TestSchemeDiscipline:
    def test_training_never_contains_a_hole_bar(self, scheme):
        for b in SCHEMES[scheme]:
            assert not HOLE_MASK[b["train"]].any()
            assert not HOLE_MASK[b["tune"]].any()

    def test_evaluated_bars_are_all_inside_holes(self, scheme):
        for b in SCHEMES[scheme]:
            assert HOLE_MASK[b["oos"]].all()

    def test_no_evaluated_bar_appears_in_its_own_training(self, scheme):
        for b in SCHEMES[scheme]:
            train_tune = np.concatenate([b["train"], b["tune"]])
            assert np.intersect1d(b["oos"], train_tune).size == 0

    def test_training_lies_strictly_left_of_the_evaluated_block(self, scheme):
        for b in SCHEMES[scheme]:
            for key in ("train", "tune"):
                if b[key].size:
                    assert b[key].max() < b["oos"].min()

    def test_evaluated_blocks_do_not_overlap(self, scheme):
        oos = np.concatenate([b["oos"] for b in SCHEMES[scheme]])
        assert oos.size == np.unique(oos).size

    def test_blocks_are_sorted_and_strictly_increasing(self, scheme):
        for b in SCHEMES[scheme]:
            for key in ("train", "tune", "oos"):
                if b[key].size > 1:
                    assert (np.diff(b[key]) > 0).all()

    def test_every_hole_is_read_at_least_partly(self, scheme):
        covered = np.concatenate([b["oos"] for b in SCHEMES[scheme]])
        for rows in HOLE_ROWS:
            assert np.intersect1d(rows, covered).size > 0


class TestSchemeShapes:
    def test_holes_gives_one_block_per_hole(self):
        assert len(SCHEMES["holes"]) == len(HOLE_ROWS)

    def test_expanding_gives_one_block_per_hole(self):
        assert len(SCHEMES["expanding"]) == len(HOLE_ROWS)

    def test_holes_training_is_exactly_the_lookback(self):
        for b in SCHEMES["holes"][1:]:            # первая дыра может не набрать окно
            assert b["train"].size == 100 - 2     # хвост обрезан на skip
            assert b["tune"].size == 30 - 2

    def test_expanding_training_grows_with_time(self):
        sizes = [b["train"].size for b in SCHEMES["expanding"] if b["train"].size]
        assert sizes == sorted(sizes) and sizes[-1] > sizes[0]

    def test_continuous_refits_inside_a_hole(self):
        """Единственная схема, где внутри дыры модель обновляется чаще одного раза."""
        per_hole = []
        for rows in HOLE_ROWS:
            n = sum(1 for b in SCHEMES["continuous"]
                    if np.intersect1d(b["oos"], rows).size)
            per_hole.append(n)
        assert max(per_hole) >= 2

    def test_continuous_spends_no_fit_on_holeless_windows(self):
        """Окна, чей OOS не задевает дыр, в план не попадают: фит стоит денег."""
        assert all(b["oos"].size > 0 for b in SCHEMES["continuous"])
        naive = len(wf.build_windows(len(DATES),
                                     int(DATES.searchsorted(pd.Timestamp("2014-01-01"))),
                                     GEOM))
        assert len(SCHEMES["continuous"]) < naive

    def test_holes_is_the_cheapest_scheme(self):
        assert len(SCHEMES["holes"]) <= len(SCHEMES["continuous"])

    def test_oos_tail_is_trimmed_by_skip(self):
        for b, rows in zip(SCHEMES["holes"], HOLE_ROWS):
            assert b["oos"].size == rows.size - 2

    def test_first_hole_without_enough_history_is_marked_not_silently_fitted(self):
        short_visible = VISIBLE[VISIBLE > HOLE_ROWS[0][0] - 10]
        blocks = cwf.blocks_holes(HOLE_ROWS[:1], short_visible, train_bars=100,
                                  tune_bars=30, skip=2)
        assert blocks[0]["skipped"] == "not_enough_visible_bars_left"
        assert blocks[0]["train"].size == 0


class TestFlattenRows:
    """Индексные версии flatten_*: на них держится разорванная ось обучения."""

    @staticmethod
    def _cube(n_bars=20, n_names=4, n_feat=3):
        rng = np.random.default_rng(0)
        cube = rng.normal(size=(n_bars, n_names, n_feat)).astype(np.float32)
        y = rng.normal(size=(n_bars, n_names))
        valid = rng.random((n_bars, n_names)) > 0.3
        return cube, y, valid

    def test_contiguous_rows_match_the_slice_version(self):
        cube, y, valid = self._cube()
        a = wf.flatten_valid(cube, y, valid, 4, 12)
        b = wf.flatten_valid_rows(cube, y, valid, np.arange(4, 12))
        for x, z in zip(a, b):
            assert np.array_equal(x, z)

    def test_gap_in_rows_drops_exactly_those_bars(self):
        cube, y, valid = self._cube()
        rows = np.array([4, 5, 6, 10, 11])
        X, yy, t_idx = wf.flatten_valid_rows(cube, y, valid, rows)
        assert X.shape[0] == int(valid[rows].sum()) == yy.size
        assert set(np.unique(t_idx)) <= set(range(rows.size))

    def test_group_index_stays_contiguous_after_a_gap(self):
        cube, y, valid = self._cube()
        _, _, t_idx = wf.flatten_valid_rows(cube, y, valid, np.array([1, 2, 9, 15]))
        wf.contiguous_group_ids(t_idx)          # падает, если группы разъехались

    def test_unsorted_rows_fail_loud(self):
        cube, y, valid = self._cube()
        with pytest.raises(wf.RankerTrainingError):
            wf.flatten_valid_rows(cube, y, valid, np.array([5, 3, 9]))

    def test_flatten_all_rows_covers_every_cell(self):
        cube, _, _ = self._cube()
        rows = np.array([2, 7, 8])
        X, mask = wf.flatten_all_rows(cube, rows)
        assert mask.shape == (rows.size, cube.shape[1])
        assert X.shape == (rows.size * cube.shape[1], cube.shape[2])

    def test_empty_rows_give_empty_blocks(self):
        cube, y, valid = self._cube()
        X, yy, t_idx = wf.flatten_valid_rows(cube, y, valid, np.empty(0, dtype=np.int64))
        assert X.shape == (0, cube.shape[2]) and yy.size == 0 and t_idx.size == 0


class TestSourceFilter:
    """Контроль «только сиды» (п.13): сид — фактор без родителей по lineage.json."""

    def test_seed_is_parentless(self, tmp_path):
        import json
        for fid, parents in (("a1", []), ("b2", ["a1"]), ("c3", None)):
            d = tmp_path / fid
            d.mkdir()
            (d / "factor.py").write_text("def entrypoint(p): return p['ret']\n")
            if parents is not None:
                (d / "lineage.json").write_text(json.dumps({"parents": parents}))
        assert cwf.filter_by_source(tmp_path, ["a1", "b2", "c3"], "seed") == ["a1"]
        assert cwf.filter_by_source(tmp_path, ["a1", "b2", "c3"], "evolved") == ["b2"]
        assert cwf.filter_by_source(tmp_path, ["a1", "b2", "c3"], "any") == ["a1", "b2", "c3"]


class TestCampaignTestBlock:
    """Тест кампании 2023-2024 (п.12): один блок, обучение слева от окна, оценка — всё окно."""

    def test_holes_scheme_takes_the_lookback_left_of_the_test(self):
        visible = np.arange(0, 1000)
        test_rows = np.arange(1000, 1500)
        b = cwf.campaign_test_block(test_rows, visible, scheme="holes", train_bars=100,
                                    tune_bars=30, skip=2)
        assert b["hole"] == "campaign_test"
        assert b["train"].size == 98 and b["tune"].size == 28
        assert b["train"].max() < b["tune"].min() < test_rows.min()
        assert b["oos"].size == 498

    def test_expanding_scheme_takes_everything_left(self):
        b = cwf.campaign_test_block(np.arange(1000, 1500), np.arange(1000),
                                    scheme="expanding", train_bars=100, tune_bars=30, skip=2)
        assert b["train"].size == 968 and b["tune"].size == 28

    def test_visible_bars_inside_the_test_are_never_training(self):
        # видимые бары справа от начала теста в обучение не попадают
        visible = np.concatenate([np.arange(0, 1000), np.arange(1500, 1600)])
        b = cwf.campaign_test_block(np.arange(1000, 1500), visible, scheme="holes",
                                    train_bars=100, tune_bars=30, skip=2)
        assert b["train"].max() < 1000 and b["tune"].max() < 1000


class TestBlockSeedIndex:
    """Семя блока теста кампании (регресс 11.09.2026).

    Блок теста помечен строкой "campaign_test", а не номером дыры, и ветка CatBoost
    считала семя как int(key) — `--campaign-test` с рукой catboost_yetirank падал на
    ValueError после всех девяти дыр, потеряв прогон целиком. Индекс блока должен
    получаться из ключа детерминированно, не совпадать ни с одной дырой и не зависеть
    от рук и схемы.
    """

    N_HOLES = 9

    def test_hole_key_is_its_own_index(self):
        for i in range(self.N_HOLES):
            assert cwf.block_seed_index(i, self.N_HOLES) == i

    def test_campaign_test_key_does_not_raise(self):
        assert isinstance(cwf.block_seed_index("campaign_test", self.N_HOLES), int)

    def test_campaign_test_index_is_past_the_last_hole(self):
        idx = cwf.block_seed_index("campaign_test", self.N_HOLES)
        assert idx not in range(self.N_HOLES)
        assert idx == self.N_HOLES

    def test_campaign_test_index_is_deterministic(self):
        assert (cwf.block_seed_index("campaign_test", self.N_HOLES)
                == cwf.block_seed_index("campaign_test", self.N_HOLES))

    @pytest.mark.parametrize("kind", ("single_tune", "single_fit"))
    def test_seeds_of_the_test_block_collide_with_no_hole(self, kind):
        test_seed = wf.seed_for(42, kind, cwf.block_seed_index("campaign_test",
                                                               self.N_HOLES))
        hole_seeds = {wf.seed_for(42, kind, cwf.block_seed_index(i, self.N_HOLES))
                      for i in range(self.N_HOLES)}
        assert test_seed not in hole_seeds

    def test_tune_and_fit_seeds_differ(self):
        idx = cwf.block_seed_index("campaign_test", self.N_HOLES)
        assert wf.seed_for(42, "single_tune", idx) != wf.seed_for(42, "single_fit", idx)
