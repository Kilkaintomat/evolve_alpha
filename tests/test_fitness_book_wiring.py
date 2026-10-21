"""Книга приспособленности доходит от лончера до стадий, а паспорт прогона переживает их.

Пять дефектов, найденных 2026-07-29 перед серией из семи прогонов:

1. build_experiment стирал run_meta.json, паспорт прогона с коммитом и отпечатком панели;
2. ALPHA_FITNESS_BOOK читала только эволюция, стадии 2 и 3 ключ игнорировали;
3. selection_no_cluster.json зашивал книгу строкой независимо от ключей;
4. stage3 упорядочивал библиотеку метрикой книги B1 даже для прогона на книге B2;
5. финальный снимок redis падал, если фоновый снимок был в процессе.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.fitness_book import (BOOKS, book_scoped_criterion,  # noqa: E402
                                     fitness_book, normalize_book)


class TestFitnessBookHelper:
    def test_default_is_b1(self, monkeypatch):
        monkeypatch.delenv("ALPHA_FITNESS_BOOK", raising=False)
        assert fitness_book() == "b1"

    @pytest.mark.parametrize("raw,expected", [("b2", "b2"), (" B2 ", "b2"), ("", "b1"),
                                              (None, "b1")])
    def test_normalize_accepts_the_declared_forms(self, raw, expected):
        assert normalize_book(raw) == expected

    def test_unknown_book_fails_loudly(self):
        """Тихий откат к b1 означал бы прогон, помеченный b2 и посчитанный по B1."""
        with pytest.raises(ValueError, match="ALPHA_FITNESS_BOOK"):
            normalize_book("b3")

    def test_only_the_book_variants_are_scoped(self):
        """f2/f3/f4 книжной величины не содержат, их критерий от книги не зависит."""
        for metric in ("f2_ic", "f3_icir", "f4_ricir"):
            assert book_scoped_criterion(metric, "b1") is None
            assert book_scoped_criterion(metric, "b2") is None

    def test_book_variants_switch_criterion_with_the_book(self):
        assert book_scoped_criterion("f1_net_pnl", "b1") == "calmar"
        assert book_scoped_criterion("f5_martin", "b1") == "calmar"
        assert book_scoped_criterion("f1_net_pnl", "b2") == "b2_net_pnl"
        assert book_scoped_criterion("f5_martin", "b2") == "b2_sharpe"

    def test_every_declared_book_has_a_mapping(self):
        for book in BOOKS:
            for metric in ("f1_net_pnl", "f5_martin"):
                assert book_scoped_criterion(metric, book)


class TestValidateUsesTheSharedHelper:
    def test_no_second_definition_of_the_key(self):
        """Разбор ключа в двух местах разошёлся бы молча: эволюция считала бы одну книгу,
        стадии другую."""
        src = (ROOT / "src" / "alpha_factors" / "validate.py").read_text()
        assert "from foundation.fitness_book import fitness_book" in src
        assert 'os.environ.get("ALPHA_FITNESS_BOOK"' not in src


class TestStage3IsBookAware:
    @staticmethod
    def _stage3():
        spec = importlib.util.spec_from_file_location(
            "run_stage3_mod", ROOT / "scripts" / "run_stage3.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["run_stage3_mod"] = mod
        spec.loader.exec_module(mod)
        return mod

    def test_criterion_follows_the_fitness_book(self):
        m = self._stage3()
        assert m.resolve_criterion("f1_net_pnl", "b1") == "calmar"
        assert m.resolve_criterion("f1_net_pnl", "b2") == "b2_net_pnl"
        assert m.resolve_criterion("f5_martin", "b2") == "b2_sharpe"

    def test_ic_variants_are_untouched_by_the_book(self):
        m = self._stage3()
        for book in ("b1", "b2"):
            assert m.resolve_criterion("f2_ic", book) == "rank_ic"
            assert m.resolve_criterion("f3_icir", book) == "rank_icir"
            assert m.resolve_criterion("f4_ricir", book) == "rank_icir"

    def test_explicit_criterion_is_not_overridden(self):
        """`--criterion rank_icir` уже конкретен, книга его не трогает."""
        m = self._stage3()
        assert m.resolve_criterion("rank_icir", "b2") == "rank_icir"
        assert m.resolve_criterion("stability", "b2") == "stability"

    def test_b2_criteria_are_accepted_by_the_validator(self):
        m = self._stage3()
        for crit in m._B2_CRITS:
            assert crit in m._CRIT_CHOICES

    def test_champion_reports_the_b2_book(self):
        """Под b2 карта книги, на которой шёл отбор, обязана попасть в отчёт."""
        src = (ROOT / "scripts" / "run_stage3.py").read_text()
        assert "def _b2_card(" in src
        assert '"research_b2"' in src and '"holdout_b2"' in src
        assert '"fitness_book": fit_book' in src


class TestRunPassportSurvivesPostprocessing:
    def test_run_meta_survives_a_rebuild(self, tmp_path, monkeypatch):
        """build_experiment переписывает свои папки и до 2026-07-29 сносил паспорт.

        Проверяется поведение, а не текст списка: очистка обязана снести своё (папку
        прошлого архива) и не тронуть чужое (паспорт, отчёты стадии 2, логи).
        """
        spec = importlib.util.spec_from_file_location(
            "build_experiment_mod", ROOT / "scripts" / "build_experiment.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["build_experiment_mod"] = mod
        spec.loader.exec_module(mod)
        monkeypatch.setattr(mod, "EXPERIMENTS_DIR", tmp_path)
        monkeypatch.setattr(mod, "load_programs", lambda *a, **k: [])
        monkeypatch.setattr(mod, "load_done_ids", lambda *a, **k: set())

        d = tmp_path / "exp_5"
        (d / "all_elites" / "deadbeef").mkdir(parents=True)
        (d / "run_meta.json").write_text('{"commit": "abc1234", "panel": "a0703cab"}')
        (d / "stage2_report.json").write_text("{}")
        (d / "exp5_run.log").write_text("log")

        mod.build(5, redis_db=0, prefix="alpha_factors")

        assert json.loads((d / "run_meta.json").read_text())["commit"] == "abc1234"
        assert (d / "stage2_report.json").exists() and (d / "exp5_run.log").exists()
        assert not (d / "all_elites" / "deadbeef").exists()   # своё переписано

    def test_passport_is_not_swept_by_the_rewrite_rule(self):
        """Правило очистки пропускает только логи, pid, stage2_* и белый список."""
        src = (ROOT / "scripts" / "build_experiment.py").read_text()
        keep = re.search(r"_KEEP\s*=\s*\(([^)]*)\)", src).group(1)
        for name in ("champion", "REPORT.md", "run_meta.json"):
            assert name in keep


class TestSelectionSignature:
    def test_postrun_writes_the_real_book(self):
        """Поле было зашито строкой long_only и врало на прогоне b2."""
        src = (ROOT / "scripts" / "postrun_alpha.sh").read_text()
        assert '"fitness_book": fitbook' in src
        assert 'n, fit, gates, fitbook = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]' in src

    def test_postrun_passes_the_book_to_stage3(self):
        src = (ROOT / "scripts" / "postrun_alpha.sh").read_text()
        assert src.count('--fitness-book "$FITBOOK"') == 2   # ветки с холдаутом и без

    def test_dossier_reports_the_fitness_book(self, tmp_path, monkeypatch):
        spec = importlib.util.spec_from_file_location(
            "export_selected_mod", ROOT / "scripts" / "export_selected.py")
        es = importlib.util.module_from_spec(spec)
        sys.modules["export_selected_mod"] = es
        spec.loader.exec_module(es)
        monkeypatch.setattr(es, "ROOT", tmp_path)
        d = tmp_path / "experiments" / "exp_5"
        el = d / "all_elites" / "aaaaaaaa"
        el.mkdir(parents=True)
        (el / "strategy.py").write_text("def entrypoint(panel): return panel\n")
        (el / "metrics.json").write_text(json.dumps({"fitness": 1.0}))
        (el / "metadata.json").write_text(json.dumps({"source": "initial_program"}))
        (el / "lineage.json").write_text(json.dumps({"parents": [], "generation": 1}))
        (d / "selection_no_cluster.json").write_text(json.dumps(
            {"fitness_metric": "f5_martin", "fitness_book": "b2", "book": "long_only",
             "stage2_gates": "ensemble", "admitted": ["aaaaaaaa"]}))
        out = es.export(5)
        text = (out / "aaaaaaaa" / "dossier.md").read_text()
        assert "`f5_martin` на книге `b2`" in text
        assert "не записана" not in text

    def test_dossier_says_so_when_the_book_is_absent(self, tmp_path, monkeypatch):
        """У прогонов до 2026-07-29 поля нет; подставлять b1 молча нельзя."""
        es = sys.modules.get("export_selected_mod")
        if es is None:
            spec = importlib.util.spec_from_file_location(
                "export_selected_mod", ROOT / "scripts" / "export_selected.py")
            es = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(es)
        monkeypatch.setattr(es, "ROOT", tmp_path)
        d = tmp_path / "experiments" / "exp_6"
        el = d / "all_elites" / "bbbbbbbb"
        el.mkdir(parents=True)
        (el / "strategy.py").write_text("def entrypoint(panel): return panel\n")
        (el / "metrics.json").write_text(json.dumps({"fitness": 1.0}))
        (el / "metadata.json").write_text(json.dumps({"source": "initial_program"}))
        (el / "lineage.json").write_text(json.dumps({"parents": [], "generation": 1}))
        (d / "selection_no_cluster.json").write_text(json.dumps(
            {"fitness_metric": "f4_ricir", "book": "long_only", "admitted": ["bbbbbbbb"]}))
        out = es.export(6)
        assert "на книге `не записана`" in (out / "bbbbbbbb" / "dossier.md").read_text()


class TestRedisSnapshotWaitsForBgsave:
    def test_launcher_waits_instead_of_racing(self):
        """Голый SAVE отвечал 'Background save already in progress' и не делал ничего."""
        src = (ROOT / "scripts" / "run_alpha.sh").read_text()
        # Границы блока это заголовок шага и терминатор heredoc: слово "постобработка"
        # встречается внутри пояснения и концом блока служить не может.
        snap = src[src.index("снимок архива на диск"):]
        snap = snap[:snap.index("\nPY\n")]
        assert "rdb_bgsave_in_progress" in snap
        assert snap.index("rdb_bgsave_in_progress") < snap.index("r.save()")
        assert "TimeoutError" in snap   # ожидание ограничено, а не бесконечно


class TestRunLogIsNotSharedBetweenRuns:
    """Лог прогона дописывается ради резюма, поэтому новый прогон под тем же именем
    обязан отодвинуть чужую историю: иначе графики эволюции и счётчик эпох читают два
    прогона как один (серия 21-27, перезапуск 2026-07-29)."""

    def test_fresh_run_rotates_the_previous_log(self):
        src = (ROOT / "scripts" / "run_alpha.sh").read_text()
        block = src[src.index('log "эволюция: лог $RUN_LOG"') - 900:
                    src.index('env "${RUN_ENV[@]}" "${RUN_ARGV[@]}" >> "$RUN_LOG"')]
        assert '[ "$RESUME" != 1 ]' in block
        assert 'mv "$RUN_LOG"' in block

    def test_resume_keeps_appending(self):
        """Резюм обязан продолжать один файл, иначе постобработка потеряет ранние эпохи."""
        src = (ROOT / "scripts" / "run_alpha.sh").read_text()
        assert '>> "$RUN_LOG"' in src
        # ротация висит на условии не-резюма, а не выполняется всегда
        i = src.index('mv "$RUN_LOG"')
        assert '[ "$RESUME" != 1 ]' in src[i - 300:i]
