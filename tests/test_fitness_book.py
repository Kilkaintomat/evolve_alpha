"""Книга приспособленности: ключ ALPHA_FITNESS_BOOK=b1|b2 (Э-4, второй вопрос).

До этой правки рыночно-нейтральной книги как ЦЕЛИ эволюции в контуре не было вовсе.
Приспособленность всегда бралась с книги B1 (simulate_topk_dropout), книга B2 считалась
рядом, но только как диагностическая карта, а ALPHA_BOOK на эволюцию не влиял: он читается
в tz_walkforward, который из пути приспособленности убран правками П-4 и П-5.

Проверяется четыре утверждения:
  1. ключ меняет источник числа ровно у f1 и f5, у f2/f3/f4 приспособленность не двигается;
  2. неизвестное значение ключа это отказ на импорте, а не молчаливый откат на b1;
  3. провал построения B2 не выдаётся за посчитанную книгу: поле b2_ok = 0, служебные
     значения-заглушки вместо правдоподобных, а при ALPHA_FITNESS_BOOK=b2 кандидат
     становится невалидным целиком, потому что его приспособленности не существует;
  4. сборка контракта отклоняет b2 у формул, которые книгу не читают.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_run_contract as brc  # noqa: E402

BOOK_FREE = ("f2_ic", "f3_icir", "f4_ricir")   # считаются по рангам, книгу не читают
BOOK_BOUND = ("f1_net_pnl", "f5_martin")       # берут числа из книги


def _run(code: str, **env_extra) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    env.update({k: str(v) for k, v in env_extra.items()})
    return subprocess.run([sys.executable, "-c", code], env=env,
                          capture_output=True, text=True)


def _panel(n_bars: int = 420, n_names: int = 12, seed: int = 7) -> pd.DataFrame:
    """Синтетическая панель: хватает на 250-барную бету и на обе книги."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2014-01-01", periods=n_bars)
    names = [f"N{i:02d}" for i in range(n_names)]
    mkt = rng.normal(0.0003, 0.011, n_bars)
    beta = np.linspace(0.4, 1.4, n_names)
    ret = mkt[:, None] * beta[None, :] + rng.normal(0, 0.012, (n_bars, n_names))
    px = 100.0 * np.exp(np.cumsum(ret, axis=0))
    idx = pd.MultiIndex.from_product([dates, names], names=["begin", "secid"])
    frame = pd.DataFrame(index=idx)
    frame["ret"] = ret.ravel()
    frame["close"] = px.ravel()
    frame["adj_close"] = px.ravel()
    frame["open"] = px.ravel()
    frame["high"] = px.ravel() * 1.01
    frame["low"] = px.ravel() * 0.99
    frame["vwap"] = px.ravel()
    frame["volume"] = 1e5
    frame["value"] = 5e7
    frame["turnover"] = 0.01
    frame["cap"] = 1e10
    frame["dividend"] = 0.0
    frame["div_yield"] = 0.0
    frame["div_covered"] = True
    frame["shares_factor"] = 1.0
    frame["ruonia"] = 7.0
    frame["mkt_ret"] = np.repeat(mkt, n_names)
    frame["imoex"] = np.repeat(100.0 * np.exp(np.cumsum(mkt)), n_names)
    return frame


class TestSwitch:
    def test_unknown_book_raises_at_import(self):
        r = _run("import alpha_factors.validate", ALPHA_FITNESS_BOOK="b3")
        assert r.returncode != 0
        assert "ALPHA_FITNESS_BOOK" in r.stderr

    def test_default_is_b1(self):
        env = dict(os.environ)
        env.pop("ALPHA_FITNESS_BOOK", None)
        env["PYTHONPATH"] = str(ROOT / "src")
        r = subprocess.run([sys.executable, "-c",
                            "import alpha_factors.validate as v; print(v.FITNESS_BOOK)"],
                           env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert r.stdout.strip() == "b1"

    @pytest.mark.parametrize("book", ["b1", "b2"])
    def test_card_records_which_book_scored(self, book):
        code = ("import alpha_factors.validate as v;"
                "print(v._sentinels()['fitness_book'])")
        r = _run(code, ALPHA_FITNESS_BOOK=book)
        assert r.returncode == 0, r.stderr
        assert float(r.stdout.strip()) == (2.0 if book == "b2" else 1.0)


class TestRouting:
    """Приспособленность на b2 отличается от b1 у f1 и f5 и совпадает у остальных."""

    @staticmethod
    def _fitness(metric: str, book: str) -> float:
        code = (
            "import sys, json; sys.path.insert(0, %r);\n"
            "from test_fitness_book import _panel\n"
            "import alpha_factors.validate as v\n"
            "p = _panel()\n"
            "F = p['ret'].unstack('secid').rolling(21, min_periods=5).mean()\n"
            "m = v.validate(p, F)\n"
            "print(json.dumps({'fitness': m['fitness'], 'is_valid': m['is_valid'],\n"
            "                  'book': m['fitness_book'], 'b2_ok': m.get('b2_ok')}))"
        ) % str(Path(__file__).resolve().parent)
        r = _run(code, ALPHA_FITNESS_METRIC=metric, ALPHA_FITNESS_BOOK=book,
                 ALPHA_UNIVERSE="listed")
        assert r.returncode == 0, r.stderr[-1500:]
        import json
        return json.loads(r.stdout.strip().splitlines()[-1])

    @pytest.mark.parametrize("metric", BOOK_FREE)
    def test_book_free_formulas_are_unchanged(self, metric):
        a = self._fitness(metric, "b1")
        b = self._fitness(metric, "b2")
        assert a["book"] == 1.0 and b["book"] == 2.0
        assert a["fitness"] == pytest.approx(b["fitness"], abs=1e-12), (
            f"{metric} читает книгу, хотя не должен")

    @pytest.mark.parametrize("metric", BOOK_BOUND)
    def test_book_bound_formulas_move(self, metric):
        a = self._fitness(metric, "b1")
        b = self._fitness(metric, "b2")
        assert a["is_valid"] == 1.0 and b["is_valid"] == 1.0
        assert a["fitness"] != pytest.approx(b["fitness"], abs=1e-9), (
            f"{metric} не заметил смены книги")


class TestB2Failure:
    """Провал построения B2 не выдаётся за посчитанную книгу."""

    @staticmethod
    def _broken(book: str) -> dict:
        # simulate_beta_neutral подменяется на бросающую функцию: так проверяется именно
        # ветка обработки отказа, а не редкая панель, на которой книга не строится.
        code = (
            "import sys, json; sys.path.insert(0, %r)\n"
            "from test_fitness_book import _panel\n"
            "import alpha_factors.validate as v\n"
            "def boom(*a, **k): raise RuntimeError('B2 не построилась')\n"
            "v.simulate_beta_neutral = boom\n"
            "p = _panel()\n"
            "F = p['ret'].unstack('secid').rolling(21, min_periods=5).mean()\n"
            "m = v.validate(p, F)\n"
            "print(json.dumps({'is_valid': m['is_valid'], 'b2_ok': m['b2_ok'],\n"
            "                  'b2_net_pnl': m['b2_net_pnl'], 'fitness': m['fitness']}))"
        ) % str(Path(__file__).resolve().parent)
        r = _run(code, ALPHA_FITNESS_BOOK=book, ALPHA_FITNESS_METRIC="f1_net_pnl",
                 ALPHA_UNIVERSE="listed")
        assert r.returncode == 0, r.stderr[-1500:]
        import json
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_on_b1_candidate_survives_but_failure_is_visible(self):
        out = self._broken("b1")
        assert out["is_valid"] == 1.0, "провал ВТОРОЙ книги не должен ронять кандидата"
        assert out["b2_ok"] == 0.0
        # Прежний откат ставил -1.0, то есть худшую возможную доходность, неотличимую от
        # честно убыточной книги. Теперь это служебное значение-заглушка.
        assert out["b2_net_pnl"] == pytest.approx(-10.0)

    def test_on_b2_candidate_is_invalid(self):
        out = self._broken("b2")
        assert out["is_valid"] == 0.0, (
            "приспособленность считалась с B2, её нет, значит кандидата в архиве быть "
            "не должно")
        assert out["b2_ok"] == 0.0
        assert out["fitness"] == pytest.approx(-10.0)


class TestContract:
    def test_b2_refused_for_book_free_formulas(self, tmp_path):
        for metric in BOOK_FREE:
            with pytest.raises(SystemExit) as e:
                brc.fitness_text(metric, "b2")
            assert "бессмыслен" in str(e.value)

    @pytest.mark.parametrize("metric", BOOK_BOUND)
    def test_b2_prose_states_the_neutral_book(self, metric):
        body = brc.fitness_text(metric, "b2")
        assert "BETA-NEUTRAL" in body
        assert "beta exposure of the book are zero" in body

    @pytest.mark.parametrize("metric", BOOK_BOUND)
    def test_b1_prose_does_not_mention_the_neutral_fitness(self, metric):
        assert "THIS RUN SCORES YOU ON THE BETA-NEUTRAL BOOK" not in brc.fitness_text(metric)

    def test_manifest_records_the_book(self, tmp_path):
        man = brc.build_contract(fitness="f5_martin", pool="alpha101",
                                 out=tmp_path / "c", src=brc.DEFAULT_SRC,
                                 fitness_book="b2")
        assert man["fitness_book"] == "b2"
        assert "BETA-NEUTRAL" in (tmp_path / "c" / "task_description.txt").read_text()
