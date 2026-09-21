"""Read-only inputs and FIT/VAL windows for clustering research.

Purpose: validate base/strong membership and load archived factor wides without
         reading the 2025+ holdout or recomputing any factor.
Inputs:  config.json plus exp_22/exp33 JSON, CSV, factor.py and parquet artifacts.
Outputs: immutable universe/window metadata and a FIT matrix ordered factor x observation.
Plan:    clasters_research/AGENT_PLAN.md, sections 2, 3.2, 3.4, 5 and S2.

This module opens inputs only through guard_read; guard_write is intentionally absent.
"""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from . import paths


class DataContractError(RuntimeError):
    """An immutable input, universe membership, axis, or date contract was violated."""


@dataclass(frozen=True)
class Universe:
    """Canonical factor sets and their reproducibility fingerprints."""

    base_fids: tuple[str, ...]
    strong_fids: tuple[str, ...]
    wide_checksums: dict[str, str]
    wides_manifest_sha256: str
    base_fids_sha256: str
    strong_fids_sha256: str
    library_fingerprint: str
    wide_files_verified: bool


@dataclass(frozen=True)
class Windows:
    """Canonical bar axes derived from the already-truncated archived wides."""

    all_dates: pd.DatetimeIndex
    columns: pd.Index
    fit_dates: pd.DatetimeIndex
    val_book_dates: pd.DatetimeIndex
    val_rankic_dates: pd.DatetimeIndex
    fit_dates_sha256: str


def sha256_file(path: Path) -> str:
    """Streaming SHA-256 for immutable input verification."""
    digest = hashlib.sha256()
    with paths.guard_read(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_json_list(values: list[str] | tuple[str, ...]) -> str:
    """Stable hash of an ordered string list, independent of JSON whitespace."""
    payload = json.dumps(list(values), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def dates_sha256(dates: pd.DatetimeIndex) -> str:
    """Exact exp33 date hash: sha256(json.dumps([YYYY-MM-DD, ...]))."""
    payload = json.dumps([str(pd.Timestamp(value).date()) for value in dates])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _csv_fids(path: Path) -> list[str]:
    with paths.guard_read(path).open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        if rows.fieldnames is None or "fid" not in rows.fieldnames:
            raise DataContractError(f"{paths.rel(path)}: отсутствует колонка fid")
        return [str(row["fid"]) for row in rows]


def _factor_dirs(path: Path) -> set[str]:
    directory = paths.guard_read(path)
    return {entry.name for entry in directory.iterdir()
            if entry.is_dir() and (entry / "factor.py").is_file()}


def _strong_dirs(path: Path) -> set[str]:
    directory = paths.guard_read(path)
    return {entry.name for entry in directory.iterdir()
            if entry.is_dir() and len(entry.name) == 8
            and all(char in "0123456789abcdef" for char in entry.name)}


def _require_unique(name: str, values: list[str], expected: int) -> tuple[str, ...]:
    duplicates = sorted({value for value in values if values.count(value) > 1})
    if duplicates:
        raise DataContractError(f"{name}: повторяющиеся fid {duplicates[:10]}")
    if len(values) != expected:
        raise DataContractError(f"{name}: {len(values)} fid вместо {expected}")
    return tuple(sorted(values))


def library_fingerprint(library_dir: Path, fids: tuple[str, ...]) -> str:
    """Match exp33: sha256 over sorted ``fid:sha256(factor.py)`` pairs."""
    digest = hashlib.sha256()
    for fid in sorted(fids):
        factor = paths.guard_read(library_dir / fid / "factor.py")
        digest.update(f"{fid}:{sha256_file(factor)}".encode("utf-8"))
    return digest.hexdigest()


def load_universe(cfg: dict[str, Any], *, verify_wide_files: bool = True,
                  progress: Callable[[str], None] | None = None) -> Universe:
    """Validate the only required nesting, all cross-sources, and optional file hashes."""
    emit = progress or (lambda _message: None)
    spec = cfg["inputs"]
    expected_base = int(spec["expected_n_factors"])
    expected_strong = int(spec["expected_n_strong"])

    factor_stats = paths.repo_input(spec["factor_stats"])
    base_fids = _require_unique("factor_stats/base", _csv_fids(factor_stats), expected_base)

    feature_sets_path = paths.repo_input(spec["exp33_feature_sets"])
    feature_sets = json.loads(feature_sets_path.read_text(encoding="utf-8"))
    published_fids = feature_sets.get("fids_sorted")
    if not isinstance(published_fids, list) or not all(
            isinstance(fid, str) for fid in published_fids):
        raise DataContractError("feature_sets_primary.json:fids_sorted должен быть списком fid")
    if tuple(published_fids) != base_fids:
        raise DataContractError("feature_sets_primary.json:fids_sorted не совпадает с base")
    if feature_sets.get("n_factors") != expected_base:
        raise DataContractError(
            f"feature_sets_primary.json:n_factors={feature_sets.get('n_factors')!r} "
            f"вместо {expected_base}"
        )

    library_dir = paths.repo_input(spec["library_dir"])
    library_ids = _factor_dirs(library_dir)
    if library_ids != set(base_fids):
        raise DataContractError(
            f"base library != factor_stats: missing={sorted(set(base_fids) - library_ids)[:10]}, "
            f"extra={sorted(library_ids - set(base_fids))[:10]}"
        )

    checksums_path = paths.repo_input(spec["wides_checksums"])
    checksums_raw = json.loads(checksums_path.read_text(encoding="utf-8"))
    if not isinstance(checksums_raw, dict):
        raise DataContractError("wides.sha256 должен быть JSON-объектом fid -> sha256")
    wide_checksums = {str(fid): str(value) for fid, value in checksums_raw.items()}
    if set(wide_checksums) != set(base_fids):
        raise DataContractError("набор fid в wides.sha256 не совпадает с base")

    wides_dir = paths.repo_input(spec["wides_dir"])
    wide_ids = {entry.stem for entry in wides_dir.glob("*.parquet") if entry.is_file()}
    if wide_ids != set(base_fids):
        raise DataContractError(
            f"wides != base: missing={sorted(set(base_fids) - wide_ids)[:10]}, "
            f"extra={sorted(wide_ids - set(base_fids))[:10]}"
        )

    report_path = paths.repo_input(spec["strong_universe_report"])
    report = json.loads(report_path.read_text(encoding="utf-8"))
    admitted = report.get("admitted")
    if not isinstance(admitted, list) or not all(isinstance(fid, str) for fid in admitted):
        raise DataContractError("stage2_report_strong.json:admitted должен быть списком fid")
    strong_fids = _require_unique("strong/admitted", admitted, expected_strong)
    strong_dir_ids = _strong_dirs(paths.repo_input(spec["strong_universe_dir"]))
    if strong_dir_ids != set(strong_fids):
        raise DataContractError("selected_strong и stage2_report_strong.json:admitted расходятся")
    if not set(strong_fids) < set(base_fids):
        raise DataContractError("требование strong ⊂ base нарушено")

    if verify_wide_files:
        for index, fid in enumerate(base_fids, 1):
            actual = sha256_file(wides_dir / f"{fid}.parquet")
            expected = wide_checksums[fid]
            if actual != expected:
                raise DataContractError(
                    f"checksum wide {fid}: {actual} != manifest {expected}"
                )
            if index % 50 == 0 or index == len(base_fids):
                emit(f"checksum wides: {index}/{len(base_fids)}")

    actual_library_fingerprint = library_fingerprint(library_dir, base_fids)
    published_library_fingerprint = feature_sets.get("library_fingerprint")
    if actual_library_fingerprint != published_library_fingerprint:
        raise DataContractError(
            f"library fingerprint {actual_library_fingerprint} != published exp33 "
            f"{published_library_fingerprint}"
        )

    return Universe(
        base_fids=base_fids,
        strong_fids=strong_fids,
        wide_checksums=wide_checksums,
        wides_manifest_sha256=sha256_file(checksums_path),
        base_fids_sha256=sha256_json_list(base_fids),
        strong_fids_sha256=sha256_json_list(strong_fids),
        library_fingerprint=actual_library_fingerprint,
        wide_files_verified=verify_wide_files,
    )


def read_wide(path: Path) -> pd.DataFrame:
    """Read one archived wide and normalize only its axis metadata, never its values."""
    wide = pd.read_parquet(paths.guard_read(path))
    if not isinstance(wide, pd.DataFrame):
        raise DataContractError(f"{paths.rel(path)}: parquet не является DataFrame")
    wide.index = pd.DatetimeIndex(wide.index)
    if wide.index.has_duplicates or not wide.index.is_monotonic_increasing:
        raise DataContractError(f"{paths.rel(path)}: даты не уникальны или не отсортированы")
    if wide.columns.has_duplicates:
        raise DataContractError(f"{paths.rel(path)}: secid-колонки не уникальны")
    wide.index.name = "begin"
    wide.columns.name = "secid"
    return wide


def derive_windows(index: pd.DatetimeIndex, columns: pd.Index,
                   cfg: dict[str, Any]) -> Windows:
    """Derive FIT/book/RankIC bars exactly once and reject any 2025+ input."""
    spec = cfg["windows"]
    dates = pd.DatetimeIndex(index)
    forbidden = pd.Timestamp(spec["forbidden"]["test_holdout_from"])
    if len(dates) == 0:
        raise DataContractError("wide не содержит дат")
    if bool((dates >= forbidden).any()):
        raise DataContractError(
            f"wide содержит запрещённые даты начиная с {forbidden.date()}"
        )

    fit = dates[(dates >= pd.Timestamp(spec["fit"]["start"]))
                & (dates <= pd.Timestamp(spec["fit"]["end"]))]
    trim = int(spec["fit"]["tail_trim_bars"])
    if trim:
        if len(fit) <= trim:
            raise DataContractError("FIT короче обязательного tail trim")
        fit = fit[:-trim]

    val_book = dates[(dates >= pd.Timestamp(spec["val"]["start"]))
                     & (dates <= pd.Timestamp(spec["val"]["end"]))]
    rankic_trim = int(spec["val"]["expected_book_bars"]) - int(
        spec["val"]["expected_rankic_bars"]
    )
    if rankic_trim < 0 or len(val_book) <= rankic_trim:
        raise DataContractError("некорректная длина tail trim для VAL RankIC")
    val_rankic = val_book[:-rankic_trim] if rankic_trim else val_book

    if len(fit) != int(spec["fit"]["expected_bars"]):
        raise DataContractError(
            f"FIT: {len(fit)} баров вместо {spec['fit']['expected_bars']}"
        )
    if len(val_book) != int(spec["val"]["expected_book_bars"]):
        raise DataContractError(
            f"VAL book: {len(val_book)} баров вместо {spec['val']['expected_book_bars']}"
        )
    if len(val_rankic) != int(spec["val"]["expected_rankic_bars"]):
        raise DataContractError(
            f"VAL RankIC: {len(val_rankic)} баров вместо {spec['val']['expected_rankic_bars']}"
        )
    if len(fit) and len(val_book) and not fit.max() < val_book.min():
        raise DataContractError("FIT и VAL пересекаются")

    digest = dates_sha256(fit)
    if digest != spec["fit"]["dates_sha256"]:
        raise DataContractError(
            f"FIT dates sha256 {digest} != reference {spec['fit']['dates_sha256']}"
        )
    return Windows(dates, columns.copy(), fit, val_book, val_rankic, digest)


def inspect_windows(cfg: dict[str, Any], universe: Universe) -> Windows:
    """Read the canonical first base wide and derive immutable axes and windows."""
    wides_dir = paths.repo_input(cfg["inputs"]["wides_dir"])
    wide = read_wide(wides_dir / f"{universe.base_fids[0]}.parquet")
    return derive_windows(wide.index, wide.columns, cfg)


def xs_winsorize(wide: pd.DataFrame, *, n_mad: float = 3.0) -> pd.DataFrame:
    """Exact local copy of combiner._xs_winsorize for an auditable S2 dependency."""
    median = wide.median(axis=1)
    mad = wide.sub(median, axis=0).abs().median(axis=1).replace(0.0, np.nan)
    return wide.clip(lower=median - n_mad * mad, upper=median + n_mad * mad, axis=0)


def xs_zscore(wide: pd.DataFrame, *, n_mad: float = 3.0) -> pd.DataFrame:
    """Exact exp33 cross-sectional median±3MAD, sample z-score, then fillna(0)."""
    clipped = xs_winsorize(wide, n_mad=n_mad)
    mean = clipped.mean(axis=1)
    std = clipped.std(axis=1).replace(0.0, np.nan)
    return clipped.sub(mean, axis=0).div(std, axis=0).fillna(0.0)


def flatten_fit(wide: pd.DataFrame, windows: Windows, *, n_mad: float = 3.0) -> np.ndarray:
    """Return the factor vector in documented C order: begin major, secid minor."""
    block = wide.reindex(index=windows.fit_dates, columns=windows.columns)
    values = xs_zscore(block, n_mad=n_mad).to_numpy(dtype=np.float64, copy=False)
    return np.asarray(values, dtype=np.float64).ravel(order="C")


def normalized_factor_matrix(cfg: dict[str, Any], fids: tuple[str, ...], windows: Windows,
                             *, progress: Callable[[str], None] | None = None) -> np.ndarray:
    """Load selected archived wides into a factor x (begin, secid) FIT matrix.

    The function is shared by the S2 base geometry and the S6 ARI-data cache.  The
    latter intentionally loads only ``strong``: materialising the 347-factor base
    matrix again would add memory and I/O without changing any bootstrap partition.
    """
    emit = progress or (lambda _message: None)
    n_observations = len(windows.fit_dates) * len(windows.columns)
    matrix = np.empty((len(fids), n_observations), dtype=np.float64)
    wides_dir = paths.repo_input(cfg["inputs"]["wides_dir"])
    n_mad = float(cfg["similarity"]["preprocess"]["winsorize"]["n_mad"])

    for index, fid in enumerate(fids):
        wide = read_wide(wides_dir / f"{fid}.parquet")
        if not wide.index.equals(windows.all_dates):
            raise DataContractError(f"{fid}: ось begin расходится с канонической")
        if not wide.columns.equals(windows.columns):
            raise DataContractError(f"{fid}: порядок/состав secid расходится с каноническим")
        matrix[index] = flatten_fit(wide, windows, n_mad=n_mad)
        if (index + 1) % 25 == 0 or index + 1 == len(fids):
            emit(f"normalization: {index + 1}/{len(fids)}")
    return matrix


def normalized_base_matrix(cfg: dict[str, Any], universe: Universe, windows: Windows,
                           *, progress: Callable[[str], None] | None = None) -> np.ndarray:
    """Load all archived base wides once and build factor x (begin, secid) FIT matrix."""
    return normalized_factor_matrix(
        cfg, universe.base_fids, windows, progress=progress,
    )
