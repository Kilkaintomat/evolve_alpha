"""Общие помощники пост-обработки контура top-k (exp_15 / exp_16, план 05-07).

Используется скриптами plot_ic_decay.py и plot_tk_backtest.py: выбор факторов
из selection_no_cluster.json (или фолбэк — топ архива по целевой оценке с пометкой
research-only), исполнение архивного кода фактора (паттерн run_stage2:
exec + entrypoint(panel)), карточка stage-2, границы выборок и оформление
фигур по образцу docs/report_src2/make_figs_results.py (шрифты PT Serif,
палитра, цвета текста).

Замок отложенной выборки 2024+: модуль работает только с партициями train
(подбор, fit 2014-2019) и val (отбор, select 2020-2023); партиция test нигде
не запрашивается, переменные окружения замка не изменяются (контролируется
тестом по исходному тексту модуля).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(REPO_ROOT / "src"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import matplotlib as mpl  # noqa: E402
import pandas as pd  # noqa: E402

from foundation.splits import SIM_START, TRAIN_END, VAL_START, VAL_END  # noqa: E402

# Выборки контура: подбор (fit) 2014-01-01..2019-12-31, отбор (select)
# 2020-01-01..2023-12-31. Панели загружаются с прогревом (include_warmup=True),
# но все метрики и графики режутся по этим границам.
FIT_SPAN: tuple[pd.Timestamp, pd.Timestamp] = (SIM_START, TRAIN_END)
SELECT_SPAN: tuple[pd.Timestamp, pd.Timestamp] = (VAL_START, VAL_END)
FIT_LABEL = "подбор 2014-2019 (fit)"
SELECT_LABEL = "отбор 2020-2023 (select)"

# Палитра и цвета текста make_figs_results.py (домашний стиль отчётов).
INK = "#1A1A1A"
GREY = "#9AA0A6"
LGREY = "#EEF0F1"
LAMBER = "#FBEAD0"
POS_GREEN = "#2E7D5B"
NEG_RED = "#C0392B"
COLORS = ["#2F6DA3", "#D98A12", "#2E7D5B", "#C0392B", "#7B5EA7",
          "#B0743A", "#4C9A9A", "#C05580", "#6B7F2A", "#5A6B7F"]

RESEARCH_ONLY_NOTE = "research-only: статистические гейты не пройдены"

_FONTS_DIR = REPO_ROOT / "docs" / "report_src2" / "fonts"
_FONT_FILES = ("PTSerif-Regular.ttf", "PTSerif-Bold.ttf", "PTSerif-Italic.ttf")


def setup_house_style() -> None:
    """rcParams по образцу make_figs_results.py; шрифты подключаются при наличии."""
    family = None
    if _FONTS_DIR.exists():
        import matplotlib.font_manager as fm
        found = False
        for name in _FONT_FILES:
            f = _FONTS_DIR / name
            if f.exists():
                fm.fontManager.addfont(str(f))
                found = True
        if found:
            family = "PT Serif"
    mpl.rcParams.update({
        "font.size": 12,
        "axes.edgecolor": GREY, "axes.linewidth": 1.0,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": INK,
        "axes.labelcolor": INK, "xtick.color": "#444", "ytick.color": "#444",
        "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
        "text.color": INK, "axes.grid": False,
        # Embed real TrueType glyphs (Type 42), NOT matplotlib's default Type 3: Type-3
        # Cyrillic renders as empty boxes in Preview / Chrome / many Linux PDF viewers.
        # Applies to every plot that uses the house style (growth, A/B/C comparison, ...).
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    if family:
        mpl.rcParams["font.family"] = family


def short_of(pid: str) -> str:
    """Короткий идентификатор фактора: конвенция build_experiment._short."""
    return pid.split("-")[0][:8]


def load_selection(exp_dir: Path | str) -> dict | None:
    """selection_no_cluster.json (выход плана 05-06) или None, если отсутствует."""
    p = Path(exp_dir) / "selection_no_cluster.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def load_stage2(exp_dir: Path | str) -> dict | None:
    """stage2_report.json (карточки статистических тестов) или None."""
    p = Path(exp_dir) / "stage2_report.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def stage2_row_for(stage2: dict | None, short_id: str) -> dict | None:
    """Строка карточки stage-2 по короткому идентификатору фактора."""
    if not stage2:
        return None
    factors = stage2.get("factors") or {}
    for fid, row in factors.items():
        if short_of(str(fid)) == short_id:
            return row
    return None


def _ids_from_selection(sel: dict) -> list[str]:
    ids: list[str] = []
    entries = sel.get("library") or sel.get("admitted") or []
    for entry in entries:
        if isinstance(entry, str):
            ids.append(entry)
        elif isinstance(entry, dict):
            fid = entry.get("short_id") or entry.get("id") or entry.get("fid")
            if fid:
                ids.append(str(fid))
    return ids


def load_selected_factors(exp_dir: Path | str, *, top_fallback: int = 5,
                          ) -> tuple[list[dict], bool]:
    """Список факторов для пост-обработки: (factors, research_only).

    Основной источник — selection_no_cluster.json (library, затем admitted).
    Если списка нет или он пуст — фолбэк по решению 05-06: топ архива
    all_elites по целевой оценке с пометкой research-only (гейты не пройдены).
    Каждый элемент: {"short_id", "code", "metrics"}.
    """
    exp_dir = Path(exp_dir)
    elites = exp_dir / "all_elites"
    sel = load_selection(exp_dir)
    ids = _ids_from_selection(sel) if sel else []
    research_only = False

    if not ids:
        research_only = True
        scored: list[tuple[float, str]] = []
        for d in sorted(elites.glob("*/")):
            try:
                m = json.loads((d / "metrics.json").read_text())
            except (OSError, json.JSONDecodeError):
                continue
            try:
                if float(m.get("is_valid", 0)) != 1.0:
                    continue
                fit = float(m.get("fitness"))
            except (TypeError, ValueError):
                continue
            if fit != fit:
                continue
            scored.append((fit, d.name))
        scored.sort(key=lambda t: (-t[0], t[1]))
        ids = [sid for _, sid in scored[:top_fallback]]

    factors: list[dict] = []
    for fid in ids:
        sid = short_of(str(fid))
        code_path = elites / sid / "strategy.py"
        if not code_path.exists():
            print(f"внимание: {code_path} отсутствует — фактор {sid} пропущен")
            continue
        metrics: dict = {}
        mp = elites / sid / "metrics.json"
        if mp.exists():
            try:
                metrics = json.loads(mp.read_text())
            except (OSError, json.JSONDecodeError):
                metrics = {}
        factors.append({"short_id": sid, "code": code_path.read_text(),
                        "metrics": metrics})
    return factors, research_only


def factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
    """Исполнить архивный код фактора и вернуть широкую матрицу (begin x secid).

    Паттерн run_stage2._entrypoint / make_figs_results: exec скомпилированного
    кода, вызов entrypoint(panel). Код кандидатов — архивный, из закрытых
    партиций train/val (существующая практика stage-скриптов).
    """
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)  # noqa: S102
    F = ns["entrypoint"](panel)
    if isinstance(F, pd.Series):
        if not isinstance(F.index, pd.MultiIndex):
            raise ValueError("factor Series must carry a (begin, secid) MultiIndex")
        F = F.unstack("secid")
    elif isinstance(F, pd.DataFrame) and isinstance(F.index, pd.MultiIndex):
        F = F.iloc[:, 0].unstack("secid")
    return F.astype(float)


def slice_span(s: pd.Series | pd.DataFrame,
               span: tuple[pd.Timestamp, pd.Timestamp]):
    """Срез по датам индекса: span[0] <= index <= span[1]."""
    return s[(s.index >= span[0]) & (s.index <= span[1])]
