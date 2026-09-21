"""Общие фикстуры тестов контракта.

Назначение: подключить clasters_research/src к sys.path, один раз прочитать config
            и выдать временный каталог внутри разрешённого корня записи.
Входы:      clasters_research/config.json.
Выходы:     фикстуры cfg, research_root и research_tmp_dir.
План:       clasters_research/AGENT_PLAN.md, §7.3 (сессии S1 и S3).
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
import numpy as np

RESEARCH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RESEARCH_ROOT / "src"))

from clasters import config as config_mod, paths  # noqa: E402


@pytest.fixture(scope="session")
def cfg() -> dict:
    """Замороженная конфигурация исследования."""
    return config_mod.load()


@pytest.fixture(scope="session")
def research_root() -> Path:
    """Корень разрешённой для записи папки."""
    return RESEARCH_ROOT


@pytest.fixture()
def synthetic_geometry():
    """Factory for a mutually consistent synthetic corr/d_abs/E geometry.

    S6 uses ``d_abs`` for silhouette and ``E`` for the Euclidean indices.  Returning
    both from one PSD correlation matrix prevents tests from accidentally validating
    plausible metrics computed in unrelated spaces.
    """
    def build(sizes: tuple[int, ...]) -> dict[str, object]:
        n_points = sum(sizes)
        corr = np.full((n_points, n_points), 0.1, dtype=np.float64)
        labels = np.empty(n_points, dtype=np.int64)
        start = 0
        for cluster, size in enumerate(sizes):
            stop = start + size
            corr[start:stop, start:stop] = 0.8
            labels[start:stop] = cluster
            start = stop
        np.fill_diagonal(corr, 1.0)
        d_abs = 1.0 - np.abs(corr)
        np.fill_diagonal(d_abs, 0.0)
        k_abs = np.square(corr)
        eigenvalues, eigenvectors = np.linalg.eigh(k_abs)
        order = np.argsort(eigenvalues, kind="stable")[::-1]
        eigenvalues = eigenvalues[order]
        eigenvectors = eigenvectors[:, order]
        keep = eigenvalues > eigenvalues[0] * n_points * np.finfo(np.float64).eps
        embedding = eigenvectors[:, keep] * np.sqrt(eigenvalues[keep])[None, :]
        return {
            "fids": tuple(f"{index:08x}" for index in range(n_points)),
            "labels": labels,
            "corr": corr,
            "d_abs": d_abs,
            "k_abs": k_abs,
            "embedding": embedding,
        }

    return build


@pytest.fixture()
def research_tmp_dir() -> Iterator[Path]:
    """Временный каталог внутри clasters_research/.

    Штатный pytest-овый tmp_path лежит вне разрешённого корня, и path guard
    справедливо запрещает туда писать. Поэтому тесты артефактов работают под
    `.runtime/pytest/`, который и так не публикуется в git.
    """
    base = paths.ensure_dir(paths.RUNTIME_DIR / "pytest")
    directory = Path(tempfile.mkdtemp(prefix="s3_", dir=base))
    try:
        yield paths.guard_write(directory)
    finally:
        shutil.rmtree(directory, ignore_errors=True)
