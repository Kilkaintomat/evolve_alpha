"""Блочная геометрия выреза: один объект вместо разбросанных по коду констант.

Статистика стадии 2 на вырезе (factor_research.pool) пулит по блокам или ресэмплит
блоки целиком, и каждому тесту нужны одни и те же вещи: позиции строк каждого блока
на оси дат, число блоков K, длины блоков в барах, эмбарго, календарный охват. До
10.09.2026 они жили в модульных глобалах run_stage2.py, читались из окружения на
импорте, а «девять» и «0.6» были разбросаны по умолчаниям. Здесь всё это собрано в один
неизменяемый объект; окружение читает только BlockGeometry.from_env, остальной код
получает объект в аргументе.

Ведомость просмотров блоков (record_block_view): каждый скрипт, читающий бары блоков,
оставляет строку в experiments/exp_N/hole_views.jsonl — стадия 2 читает блоки один раз,
комбайнер второй, кластеризация третий. Свод кампании считает эти строки явно.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.splits import (CAMPAIGN_TEST_ENV, EXCLUDE_EMBARGO_ENV, EXCLUDE_ENV,
                               TRAIN_END, VAL_END, exclude_window_dates, hidden_mask,
                               in_windows, parse_campaign_test, parse_exclude_windows)

Window = tuple[pd.Timestamp, pd.Timestamp]
FITNESS_END_ENV = "ALPHA_FITNESS_END"
MANIFEST_ENV = "ALPHA_FIT_EXCLUDE_MANIFEST"
LEDGER_NAME = "hole_views.jsonl"


def _spec_of(windows) -> str:
    return ",".join(f"{lo.date()}:{hi.date()}" for lo, hi in windows)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True)
class BlockGeometry:
    """Описание блочной схемы: окна (дыры), эмбарго, правый край обучения, тест кампании."""

    windows: tuple[Window, ...] = ()
    embargo_bars: int = 0
    fit_end: pd.Timestamp = TRAIN_END
    campaign_test: Window | None = None
    provenance: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        wins = tuple((pd.Timestamp(lo), pd.Timestamp(hi)) for lo, hi in self.windows)
        object.__setattr__(self, "windows", wins)
        object.__setattr__(self, "fit_end", pd.Timestamp(self.fit_end))
        if self.embargo_bars < 0:
            raise ValueError("embargo_bars не может быть отрицательным")
        for lo, hi in wins:
            if hi < lo:
                raise ValueError(f"окно кончается раньше начала: {lo.date()}..{hi.date()}")
        for (lo_a, hi_a), (lo_b, _) in zip(wins, wins[1:]):
            if lo_b <= hi_a:
                raise ValueError(
                    f"окна пересекаются: {lo_a.date()}..{hi_a.date()} и {lo_b.date()}..")
        if self.campaign_test is not None:
            t_lo, t_hi = self.campaign_test
            for lo, hi in wins:
                if lo <= t_hi and hi >= t_lo:
                    raise ValueError(
                        f"окно {lo.date()}..{hi.date()} лежит в тестовом окне кампании "
                        f"{t_lo.date()}..{t_hi.date()}: блоки допуска не могут читать test")

    # --- конструкторы -----------------------------------------------------------------
    @classmethod
    def flat(cls) -> "BlockGeometry":
        """Без выреза: прежний контур, окно допуска П-7."""
        return cls(provenance={"source": "flat"})

    @classmethod
    def from_windows(cls, windows, *, embargo_bars: int = 0, fit_end=None,
                     campaign_test=None, provenance=None) -> "BlockGeometry":
        wins = tuple(sorted((pd.Timestamp(lo), pd.Timestamp(hi)) for lo, hi in windows))
        prov = {"source": "windows", "spec": _spec_of(wins),
                "spec_sha256": _sha(_spec_of(wins))}
        prov.update(provenance or {})
        return cls(windows=wins, embargo_bars=int(embargo_bars),
                   fit_end=TRAIN_END if fit_end is None else pd.Timestamp(fit_end),
                   campaign_test=campaign_test, provenance=prov)

    @classmethod
    def from_spec(cls, spec: str, *, embargo_bars: int = 0, fit_end=None,
                  campaign_test=None, provenance=None) -> "BlockGeometry":
        wins = parse_exclude_windows(spec or "")
        prov = {"source": "spec", "spec": spec or "", "spec_sha256": _sha(spec or "")}
        prov.update(provenance or {})
        return cls.from_windows(wins, embargo_bars=embargo_bars, fit_end=fit_end,
                                campaign_test=campaign_test, provenance=prov)

    @classmethod
    def from_manifest(cls, path, *, embargo_bars=None, fit_end=None,
                      campaign_test=None) -> "BlockGeometry":
        """Манифест розыгрыша (scripts/cutout_windows.py): спецификация и её отпечаток."""
        p = Path(path)
        raw = p.read_bytes()
        man = json.loads(raw)
        emb = (int(man.get("embargo_bars", 0) or 0) if embargo_bars is None
               else int(embargo_bars))
        prov = {"source": "manifest", "manifest": str(p),
                "manifest_sha256": hashlib.sha256(raw).hexdigest(),
                "manifest_seed": man.get("seed")}
        return cls.from_spec(man["alpha_fit_exclude"], embargo_bars=emb, fit_end=fit_end,
                             campaign_test=campaign_test, provenance=prov)

    @classmethod
    def from_env(cls, environ=None) -> "BlockGeometry":
        """Единственное место чтения окружения: ALPHA_FIT_EXCLUDE, ALPHA_FIT_EXCLUDE_EMBARGO,
        ALPHA_FITNESS_END, ALPHA_CAMPAIGN_TEST, ALPHA_FIT_EXCLUDE_MANIFEST (только след).

        Правый край обучения повторяет прежнюю логику run_stage2: с вырезом он берётся из
        ALPHA_FITNESS_END (пустая строка = до конца окна допуска П-7, то есть VAL_END; не
        задана = TRAIN_END); без выреза ALPHA_FITNESS_END не двигает ничего.
        """
        env = os.environ if environ is None else environ
        spec = env.get(EXCLUDE_ENV, "")
        raw_emb = (env.get(EXCLUDE_EMBARGO_ENV, "0") or "0").strip() or "0"
        emb = int(raw_emb)
        if emb < 0:
            raise ValueError(
                f"{EXCLUDE_EMBARGO_ENV}={raw_emb!r}: эмбарго не может быть отрицательным")
        windows = parse_exclude_windows(spec)
        if windows and FITNESS_END_ENV in env:
            raw_end = env[FITNESS_END_ENV].strip()
            fit_end = pd.Timestamp(raw_end) if raw_end else VAL_END
        else:
            fit_end = TRAIN_END
        prov = {"source": "env", "spec": spec, "spec_sha256": _sha(spec)}
        manifest = (env.get(MANIFEST_ENV) or "").strip()
        if manifest:
            prov["manifest"] = manifest
            mp = Path(manifest)
            if mp.is_file():
                prov["manifest_sha256"] = hashlib.sha256(mp.read_bytes()).hexdigest()
        return cls.from_windows(
            windows, embargo_bars=emb, fit_end=fit_end,
            campaign_test=parse_campaign_test(env.get(CAMPAIGN_TEST_ENV, "")),
            provenance=prov)

    # --- свойства ---------------------------------------------------------------------
    @property
    def is_cutout(self) -> bool:
        return len(self.windows) > 0

    @property
    def n_blocks(self) -> int:
        return len(self.windows)

    @property
    def span(self) -> Window | None:
        return (self.windows[0][0], self.windows[-1][1]) if self.windows else None

    @property
    def years(self) -> tuple[int, ...]:
        ys: set[int] = set()
        for lo, hi in self.windows:
            ys.update(range(lo.year, hi.year + 1))
        return tuple(sorted(ys))

    # --- разрезы на оси дат -----------------------------------------------------------
    def blocks(self, index) -> list[np.ndarray]:
        """Позиции строк `index` внутри каждого окна, в порядке окон; пустые окна опущены."""
        idx = pd.DatetimeIndex(index)
        pos = np.arange(len(idx))
        out: list[np.ndarray] = []
        for lo, hi in self.windows:
            m = (idx >= lo) & (idx <= hi)
            if m.any():
                out.append(pos[m])
        return out

    def block_bars(self, index) -> list[int]:
        return [int(len(b)) for b in self.blocks(index)]

    def gate_dates(self, dates, *, trim_tail: bool = True):
        """Даты окна допуска: объединение окон, хвост каждого обрезан по П-7."""
        return exclude_window_dates(dates, list(self.windows), trim_tail=trim_tail)

    def hidden(self, dates) -> np.ndarray:
        """Маска дат, скрытых от эволюции: окна плюс эмбарго."""
        return hidden_mask(dates, list(self.windows), embargo_bars=self.embargo_bars)

    def in_windows(self, dates) -> np.ndarray:
        return in_windows(dates, list(self.windows))

    # --- отчёт ------------------------------------------------------------------------
    def describe(self, index=None) -> dict:
        d = {
            "n_blocks": self.n_blocks,
            "windows": [[str(lo.date()), str(hi.date())] for lo, hi in self.windows],
            "embargo_bars": int(self.embargo_bars),
            "fit_end": str(self.fit_end.date()),
            "span": ([str(self.span[0].date()), str(self.span[1].date())]
                     if self.span else None),
            "years": list(self.years),
            "campaign_test": ([str(self.campaign_test[0].date()),
                               str(self.campaign_test[1].date())]
                              if self.campaign_test else None),
            "provenance": dict(self.provenance),
        }
        if index is not None:
            bars = self.block_bars(index)
            d.update(block_bars=bars, block_bars_total=int(sum(bars)),
                     block_bars_min=int(min(bars)) if bars else 0,
                     block_bars_max=int(max(bars)) if bars else 0)
        return d


# --- ведомость просмотров блоков ---------------------------------------------------------

def record_block_view(exp_dir, *, consumer: str, purpose: str, n_blocks: int,
                      n_bars: int, extra: dict | None = None) -> Path:
    """Дописать в experiments/exp_N/hole_views.jsonl факт чтения баров блоков."""
    path = Path(exp_dir) / LEDGER_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "consumer": consumer,
           "purpose": purpose, "n_blocks": int(n_blocks), "n_bars": int(n_bars),
           "extra": dict(extra or {})}
    with path.open("a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return path


def read_block_views(exp_dir) -> list[dict]:
    path = Path(exp_dir) / LEDGER_NAME
    if not path.is_file():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out
