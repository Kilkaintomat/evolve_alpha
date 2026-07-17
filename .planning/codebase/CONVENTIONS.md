# Coding Conventions

**Analysis Date:** 2026-07-17

This is a Python 3.12 research repo with two very different code populations living
side by side, and conventions differ between them:

1. **`src/gigaevo_core`** — a vendored, general-purpose LLM+MAP-Elites evolution engine
   (package `gigaevo`). English-only, has its own `pyproject.toml` with a real ruff/mypy
   config, pydantic-heavy, ABC-heavy, async.
2. **Domain/research code** — `src/foundation`, `src/alpha_factors` (+ `alpha_factors_exp13`,
   `alpha_factors_exp14` variants), `src/factor_portfolio`, `src/factor_research`, and
   `tests/`. English docstrings/APIs with Russian inline comments citing the governing spec
   (`ТЗ.txt`), numpy/pandas-heavy, almost no pydantic, no linter config at all.

Follow the convention of whichever population you are editing; do not import one
population's style into the other (e.g. do not add pydantic configs to `factor_research`,
do not add Russian docstrings to `gigaevo_core`).

## Naming Patterns

**Files:**
- Always `snake_case.py`.
- Test files: `test_<topic>.py`. Some map 1:1 to a source module (`test_pool.py` ↔
  `factor_research/pool.py`, `test_tz_sim.py` ↔ `factor_portfolio/tz_sim.py`). Others are
  named after the dated audit/protocol change that motivated them and span multiple
  modules: `test_protocol_2026_07.py`, `test_selection_2026_07b.py`,
  `test_gigaevo_status_set_repair.py`. Prefer the incident/date name when a change cuts
  across modules; prefer the module name for straightforward unit coverage.
- Seed factor definitions: `src/alpha_factors/initial_programs/seed_<N>_<short_name>.py`
  (e.g. `seed_1_mom_12_1.py`, `seed_33_trend_quality.py`), sequentially numbered.

**Functions / methods:**
- `snake_case`. Private/internal helpers are prefixed with a single underscore:
  `_signal_weights_wide`, `_clone_signature`, `_recency_icir`, `_to_wide`
  (`src/alpha_factors/validate.py`). A public entry point (e.g. `validate()`) composes
  many small `_`-prefixed helpers rather than being one long function.

**Classes:**
- `PascalCase`: `Program`, `EvolutionEngine`, `ArchiveSelector`, `ParentSelector`,
  `TZParams`, `EngineConfig`, `AstViolation`.
- Test grouping classes: `TestXxx` (see Testing patterns in `TESTING.md`).

**Constants:**
- `SCREAMING_SNAKE_CASE` at module level: `SIM_START`, `EVAL_PROTOCOL`, `COVERAGE_MIN`,
  `FITNESS_METRIC`, `CORR_GATE`, `TSTAT_GATE`, `GENESIS_GENERATION`, `SENTINEL`.
- Environment-driven knobs use an `ALPHA_*` prefix and are read once into a module-level
  constant at import time: `ALPHA_FITNESS_METRIC`, `ALPHA_TARGET_MODE`, `ALPHA_BOOK`,
  `ALPHA_CLONE_CACHE`, `ALPHA_COVERAGE_MIN` — see `src/alpha_factors/helper.py` lines
  28-70 for the canonical pattern:
  ```python
  COVERAGE_MIN = float(os.environ.get("ALPHA_COVERAGE_MIN", "0.5"))
  FITNESS_METRIC = os.environ.get("ALPHA_FITNESS_METRIC", "calmar").strip().lower()
  ```
  Because these are read once at import, tests that need to change them must either
  `monkeypatch.setenv(...)` + `importlib.reload(module)`, or `monkeypatch.setattr(module,
  "CONST_NAME", value)` directly (see `TESTING.md`).

**Factor operator vocabulary (DSL):**
- `src/alpha_factors/helper.py` exposes ALL-CAPS function names (`RANK`, `ZSCORE`,
  `TS_MEAN`, `TS_STD`, `SHIFT`, `DELTA`, `EMA`, `REGBETA`, `CORR`, `SIGN`, `LOG`, ...) via
  `from helper import *`, deliberately distinct from normal snake_case so they read as a
  domain-specific language when composed inside an LLM-authored `entrypoint(panel)`.
  `__all__` is declared explicitly for this module; nowhere else in the codebase is
  `__all__` used.

## Code Style

**No active linter/formatter in this checkout.** `ruff`, `black`, `mypy`, and `flake8`
are all absent from `.venv` (verified: `pip list` shows none installed). A style config
exists but is scoped **only** to `src/gigaevo_core/pyproject.toml` (the vendored engine
package), not the repo root:

```toml
[tool.ruff]
line-length = 88                 # same as black
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP"]   # pycodestyle, pyflakes, isort, pyupgrade
ignore = ["E501"]                # line-too-long handled by ruff-format

[tool.ruff.lint.isort]
known-first-party = ["gigaevo"]
force-sort-within-sections = true

[tool.mypy]
python_version = "3.12"
warn_unused_configs = true
check_untyped_defs = true
strict_optional = true
no_implicit_optional = true
```

Treat this config as the *target style* even though it is not enforced by tooling in this
environment: 88-column lines, `E`/`F`/`I`/`UP` rule families, isort-style import grouping.
`src/foundation`, `src/alpha_factors`, `src/factor_portfolio`, `src/factor_research`, and
`tests/` have **no** style config of any kind — consistency there is maintained by code
review / imitation of neighboring files, not automation.

**Typing:**
- `from __future__ import annotations` is present at the top of nearly every file in
  `foundation`/`alpha_factors`/`factor_portfolio`/`factor_research`/`tests` (add it to new
  files in those packages). It is inconsistently present in `gigaevo_core` (present in
  roughly half its files) — follow whatever the file you're editing already does.
- Modern PEP 604/585 syntax throughout: `list[str]`, `dict[str, float]`, `X | None`.
  Never `Optional[...]`/`List[...]`/`Dict[...]` from `typing`.

## Import Organization

**Order** (stdlib → third-party → first-party, blank line between groups):
```python
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import market_return, market_clean_enabled, ic_target
from factor_research.ic_metrics import residualize_returns, ic_report, ic_series
```

**Package resolution:** `factor_portfolio`, `factor_research`, `foundation`, `alpha_factors`
are **plain directories under `src/`, not installed packages** — they resolve only via
`PYTHONPATH=src`. Only `gigaevo` (from `src/gigaevo_core`) is registered as an editable
dependency: `[tool.uv.sources] gigaevo = { path = "src/gigaevo_core", editable = true }`
in the root `pyproject.toml`. Do not assume `import foundation` works without
`PYTHONPATH=src` set — it will raise `ModuleNotFoundError`.

**Local/deferred imports** inside function bodies are common and intentional, used to
avoid heavy or circular import chains at module load time:
```python
def _clone_scan(sig: np.ndarray) -> tuple[float, float]:
    from pathlib import Path
    ...
```
`src/foundation/__init__.py` states this explicitly as policy:
> "Import submodules directly (for example `from foundation.scoring import
> sharpe_from_returns`) to avoid eager import cascades."

`src/gigaevo_core/gigaevo/evolution/strategies/selectors.py` imports `from loguru import
logger` **inside** each `__call__` method rather than at module top, for the same reason.

**`sys.path.insert`** at the top of a test file is the escape hatch for reaching a
sibling `src/*` package that isn't on `PYTHONPATH`, followed by `# noqa: E402` on the
import that comes after it:
```python
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))
...
import helper  # noqa: E402
```
(`tests/test_gigaevo_status_set_repair.py`, `tests/test_leakcheck.py`).

## Pydantic Config Pattern

Pydantic v2 `BaseModel` is used for **engine/config/data objects**, never for the hot
numeric path (validators/backtest math return plain `float`/`np.ndarray`/`dict`, not
models). Canonical example, `src/gigaevo_core/gigaevo/evolution/engine/config.py`:

```python
class EngineConfig(BaseModel):
    """Configuration options controlling EvolutionEngine behaviour."""

    loop_interval: float = Field(default=1.0, gt=0)
    max_generations: int | None = Field(
        default=None, gt=0,
        description="Maximum number of generations to run (None = unlimited)",
    )
    parent_selector: ParentSelector = Field(
        default_factory=lambda: RandomParentSelector(num_parents=1)
    )
    model_config = ConfigDict(arbitrary_types_allowed=True)
```

Conventions to follow when adding a new config model:
- Every field gets `Field(default=..., description="...")`, even trivial ones —
  descriptions are first-class documentation, not decoration (see
  `src/gigaevo_core/gigaevo/problems/config.py` for a config schema with ~15 such fields).
  Descriptions often carry operational tuning advice, not just a type restatement, e.g.
  `SteadyStateEngineConfig.max_in_flight`'s description explains "~4 concurrent per GPU
  server is the sweet spot (measured on Qwen3-235B)."
- Numeric bounds via `Field(gt=0)` / `Field(ge=0)` / `Field(ge=1)`, not hand-written
  validators, for simple constraints.
- `model_config = ConfigDict(arbitrary_types_allowed=True)` when a field's type is a plain
  Python object rather than a `BaseModel` (e.g. `parent_selector: ParentSelector`, an ABC).
- Cross-field validation via `@model_validator(mode="after")` that raises `ValueError`
  with a newline-joined multi-error message, not the first error only:
  ```python
  @model_validator(mode="after")
  def _run_validations(self) -> ProblemConfig:
      errors = ProblemConfigValidator.validate_all(self)
      if errors:
          raise ValueError("\n".join(errors))
      return self
  ```
- Derived read-only values via `@computed_field` + `@property`, annotated
  `# type: ignore[prop-decorator]` (pydantic/mypy interaction):
  ```python
  @computed_field  # type: ignore[prop-decorator]
  @property
  def has_programs(self) -> bool:
      return self.total_programs > 0
  ```

## ABC Selector / Strategy Pattern

Every pluggable extension point in `gigaevo_core` is an `abc.ABC` with `@abstractmethod`
methods; concrete strategies live as sibling classes in the same file:

| ABC | Concrete subclasses | File |
|---|---|---|
| `ArchiveSelector` | `SumArchiveSelector`, `ParetoFrontSelector` | `src/gigaevo_core/gigaevo/evolution/strategies/selectors.py` |
| `EliteSelector` | `RandomEliteSelector`, `FitnessProportionalEliteSelector`, `WeightedEliteSelector`, `ScalarTournamentEliteSelector`, `ParetoTournamentEliteSelector` | `.../evolution/strategies/elite_selectors.py` |
| `ParentSelector` | `RandomParentSelector`, `AllCombinationsParentSelector` | `.../evolution/mutation/parent_selector.py` |
| `EvolutionStrategy` | `MapElitesMultiIsland` (and others) | `.../evolution/strategies/base.py` |

`EvolutionStrategy` (the top-level ABC) demonstrates the required convention for adding a
new abstract base in this codebase: required contract methods are `@abstractmethod`
(`add`, `select_elites`, `get_program_ids`); *optional* capabilities get a default body in
the base class instead of `@abstractmethod` — either a harmless no-op, `return None`, or
`raise NotImplementedError("<explanation>")` — and are documented under an "Optional
capabilities" comment banner:
```python
async def remove_program_by_id(self, program_id: str) -> bool:
    raise NotImplementedError("Strategy does not support program removal")

# Optional capabilities - strategies can override these for enhanced functionality

async def get_metrics(self) -> StrategyMetrics | None:
    return None

async def cleanup(self) -> None:
    """Override this method if strategy supports cleanup operations."""
```
Method docstrings on ABC contracts use Google-style `Args:`/`Returns:` sections;
concrete subclasses usually shorten or omit them since the contract is already documented
on the base class.

## Hydra `_target_` Instantiation

All pluggable objects are wired from YAML using Hydra's `_target_: <dotted.path>` plus
constructor kwargs, nested recursively (selector → island → evolution_strategy). See
`src/gigaevo_core/config/algorithm/single_island.yaml`:
```yaml
# @package _global_
islands:
  - _target_: gigaevo.evolution.strategies.map_elites.IslandConfig
    island_id: ${island_id}
    archive_selector:
      _target_: gigaevo.evolution.strategies.map_elites.SumArchiveSelector
      fitness_keys: [${primary_key}]
    elite_selector:
      _target_: gigaevo.evolution.strategies.map_elites.FitnessProportionalEliteSelector
      fitness_key: ${primary_key}
evolution_strategy:
  _target_: gigaevo.evolution.strategies.map_elites.MapElitesMultiIsland
  island_configs: ${islands}
```
Conventions:
- Every algorithm/experiment YAML starts with `# @package _global_` (Hydra package
  directive placing its keys at the config root).
- Experiment configs (`src/gigaevo_core/config/experiment/*.yaml`) compose named Hydra
  config groups through a `defaults:` list (`/redis: default`, `/llm: qwen_local`,
  `/algorithm: single_island`, ...), then override leaf values under `_self_`.
- Custom OmegaConf resolvers live in `src/gigaevo_core/gigaevo/config/resolvers.py`:
  `${ref:path}` resolves-and-instantiates a config subtree once and writes the result back
  into the tree (idempotent, so it can be referenced from multiple places); also
  `${eval:...}`, `${get_object:...}`, `${merge:x,y}`, `${len:arr}`.
- Deprecated experiment configs are kept in place with a top-of-file comment banner
  rather than deleted, so history stays discoverable, e.g. `configs/experiment_factor.yaml`:
  ```
  # DEPRECATED (2026-07-02): этот файл описывает раннюю 5-минутную концепцию и НЕ
  # используется. Рабочий конфиг: src/gigaevo_core/config/experiment/alpha_factors.yaml
  ```

## Error Handling

Two distinct, deliberately different regimes — match whichever your file belongs to.

**1. `gigaevo_core` engine internals — typed exception hierarchy.**
`src/gigaevo_core/gigaevo/exceptions.py` defines a single-root hierarchy:
```python
class GigaEvoError(Exception):
    """Base for all GigaEvo exceptions."""

class ProgramError(GigaEvoError): ...
class ProgramValidationError(ProgramError): ...
class ProgramExecutionError(ProgramError): ...
class ProgramTimeoutError(ProgramError): ...
```
(also `ValidationError`, `StorageError`, `EvolutionError`, `SecurityError` →
`SecurityViolationError`, `LLMError` → `LLMValidationError`/`LLMAPIError`, `MemoryError` →
`MemoryRetrieverError`/`MemorySearchError`/`MemoryStorageError`, `MutationError`,
`ResourceError`, `StageExecutionError`). Every subclass is a one-line `pass`-bodied class
with a docstring only, no custom fields — add new exceptions the same way, nested under
the closest existing family. When a raised error needs structured detail beyond a message,
give it explicit constructor fields instead of stuffing them into the string, e.g.
`foundation/ast_guard.py`:
```python
class AstViolation(Exception):
    def __init__(self, rule: int, line: int, col: int, message: str, snippet: str = ""):
        self.rule, self.line, self.col = rule, line, col
        ...
```
The engine's main loop catches broadly but never swallows cancellation
(`src/gigaevo_core/gigaevo/evolution/engine/core.py`):
```python
try:
    await self.step()
except asyncio.CancelledError:
    raise                                    # always propagate — shutdown must stay clean
except Exception as e:
    logger.exception("[EvolutionEngine] step() failed: {}", e)   # log + continue
```

**2. Research/evolution-candidate seam — fail-closed, never raise.**
`src/alpha_factors/validate.py: validate()` (the fitness function called once per
candidate) wraps its **entire body** in `try/except Exception: return _sentinels()`. A
candidate factor that raises is scored as invalid via sentinel values (`SENTINEL = -10.0`
for ratio-like keys, `0.0`/`1.0` for the rest) — it must never propagate and crash the
evolution loop. The same pattern recurs in every "axis"/"cache" helper that must not be
allowed to take down the validator, each with an explanatory `# noqa: BLE001` comment
justifying the blind except:
```python
except Exception:  # noqa: BLE001 - the axis must never crash the validator
    return 1.0
```
```python
except Exception:  # noqa: BLE001 - a torn write must not kill the validator
    continue
```
Use this pattern (broad catch + sentinel/no-op return + `# noqa: BLE001 - <why>` comment)
for any new code on the fitness-scoring seam; use the typed-exception pattern for
anything in the engine/orchestration layer that a caller is expected to handle.

**Narrow contract violations** inside pure functions raise built-in exceptions with an
actionable message, e.g. `src/alpha_factors/helper.py`:
```python
def SHIFT(x, periods: int):
    if periods < 0:
        raise ValueError("SHIFT periods must be positive: negative periods read the future")
```

## Logging

`loguru` exclusively — no stdlib `logging` module anywhere. Import as
`from loguru import logger`, frequently as a **local import inside the method** rather
than at module top (see `evolution/strategies/selectors.py`) to avoid import cost in
modules that log only occasionally.

**Placeholder style:** brace-style, not f-strings — arguments are passed positionally to
`logger.info/debug/warning/error`, never pre-formatted into the message string:
```python
logger.info(
    "[EvolutionEngine] Start | max_generations={} strategy={} acceptor={}",
    self.config.max_generations, type(self.strategy).__name__, ...,
)
```

**Bracketed component-tag prefix:** every engine log line starts with `[ComponentName]`
(`[EvolutionEngine]`, `SumArchiveSelector: {} vs {} -> {}`), keeping multi-component async
logs greppable. Follow this convention for any new engine-level logger call.

**Level usage:**
- `debug` — per-phase step tracing (`"[EvolutionEngine] gen={} Phase 1: Idle confirmed"`).
- `info` — generation/run lifecycle boundaries (start, stop, generation markers).
- `warning` — recoverable anomalies.
- `error` — hook/handler failures that don't stop the loop.
- `logger.exception(...)` (not `logger.error`) specifically inside `except Exception as e:`
  blocks, to capture the traceback: `logger.exception("[EvolutionEngine] step() failed: {}", e)`.

Research/domain code (`foundation`, `alpha_factors`, `factor_portfolio`,
`factor_research`) barely logs at all — it communicates via returned sentinel dict fields
and docstring/comment narration instead. Logging is concentrated in the
engine/orchestration layer (`gigaevo_core`); don't add routine logging calls to the
numeric/statistical helpers.

## Comments and Docstrings — Language Mix (Russian/English)

Structural rule observed consistently across the whole tree: **docstrings, public API
names, and identifiers are English; Russian appears only in free-text inline comments and
product-facing prose documents.** Apply the same split to new code.

- **`src/gigaevo_core/gigaevo/**`** — essentially 100% English (1 stray Cyrillic
  occurrence found across 204 `.py` files). It's a general-purpose vendored engine, not
  project-specific — do not add Russian here.
- **`src/foundation`, `src/alpha_factors`, `src/factor_portfolio`, `src/factor_research`**
  — English module docstrings and public API descriptions, but inline `#` comments
  frequently cite the governing spec in Russian by clause number, referencing `ТЗ`
  (техническое задание = "technical specification", the document `../ТЗ.txt`), e.g.
  `helper.py`/`validate.py`: `"ТЗ п.10 'лонги'"`, `"ТЗ п.14 'весовые схемы (недавние
  данные важнее)'"`.
- **`src/alpha_factors/initial_programs/seed_*.py`** (60 seed factor definitions) — English
  module docstring with academic citations, but **trailing per-line comments explaining
  each transform are in Russian**. Example, `seed_1_mom_12_1.py`:
  ```python
  """Seed #1 (A. Momentum): 12-1 price momentum (Jegadeesh-Titman 1993; Carhart 1997 UMD).
  ...
  """
  def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
      px = panel["adj_close"].unstack("secid")   # скорректированные цены: строки — даты, колонки — бумаги
      mom = px.shift(21) / px.shift(252) - 1.0   # доходность с t-252 по t-21: год без последнего месяца
      return RANK(mom)                           # ранг по сечению в (0,1]: 1 — сильнейший импульс
  ```
  New seed files should follow this exact split: English docstring with citation, Russian
  per-line rationale comments.
- **`README.md` and `docs/*.md`** (product-facing documents) are written entirely in
  Russian.
- **`tests/*.py`** — predominantly English; 3 of 16 files carry Russian inline comments
  narrating a specific business-rule assertion, e.g. `test_target_mode.py`:
  `# первый бар: cal_days=0 -> ставка 0; будни: 16%/100/365; понедельник: x3 дня`. Test
  module docstrings commonly cite `ТЗ.txt` clause numbers even when the body is English,
  e.g. `test_tz_sim.py`: `"""п.8 rebalance only on composition change; п.9 decide t /
  fill t+1..."""`.

**Narrative, dated docstrings.** Module/class/test docstrings routinely encode *why*, not
just *what* — they narrate the experiment or incident that produced the code, with dates
and `exp_N` references, e.g. `tests/test_gigaevo_status_set_repair.py`'s docstring
explains the exact production incident (orphan-loop wedge, Redis status-set desync) the
test guards against, down to the observed symptom ("8 ids x 287 cycles, 40+ min without
an epoch"). `src/alpha_factors/helper.py` documents *why* each fitness metric knob exists
by citing the diagnostic run that motivated it (exp_9, exp_11, exp_12). When adding
audit-driven code, keep this habit: date-stamp the docstring/filename and name the
experiment/incident that motivated the change.

## Function Design

- Small, single-purpose private helpers prefixed `_`, composed by one public entry point
  (`validate()` in `src/alpha_factors/validate.py` calls `_to_wide`,
  `_signal_weights_wide`, `_style_max_corr`, `_clone_signature`, `_recency_icir`, ...).
- Numeric/statistical functions return plain `float` / `np.ndarray` / `dict[str, float]`,
  never pydantic models — pydantic is reserved for engine/config objects, kept off the
  hot numeric path.
- **Sentinel-value convention:** a function that cannot produce a meaningful ratio (too
  little data, degenerate input) returns a fixed sentinel (`SENTINEL = -10.0` for
  ratio-like metrics) rather than raising or returning `NaN`, so downstream MAP-Elites
  archiving always receives a comparable float. `validate()` ends with a normalization
  pass that replaces any non-finite value with the appropriate sentinel/zero before
  returning.
- Operator docstrings (`src/alpha_factors/helper.py`) are one-line, imperative, and state
  the causality/shape contract explicitly, e.g. `"""Trailing rolling mean over *window*
  bars."""` — the word "trailing"/"past-only" is used deliberately everywhere because
  look-ahead leakage is the central correctness risk in this codebase (see also
  `src/foundation/ast_guard.py`, a 1700-line static analyzer solely dedicated to catching
  look-ahead patterns in LLM-authored strategy code).

## Module Design

- `__init__.py` files are minimal: a one-line docstring describing the package's role in
  the pipeline, no re-exports:
  ```python
  """factor_research: standalone IC metrics + correlation-gated pool."""
  ```
  `src/foundation/__init__.py` is the one exception with a longer docstring, and it
  explicitly instructs callers to import submodules directly rather than relying on
  package-level exports (see Import Organization above).
- No barrel-file re-export pattern anywhere — call sites always import from the specific
  submodule (`from factor_research.pool import admit`, never `from factor_research import
  admit`).
- `__all__` is used only in the DSL-facing `src/alpha_factors/helper.py` (the operator
  vocabulary exposed to LLM-authored strategies via `from helper import *`); everywhere
  else, explicit imports are required and `__all__` is absent.

---

*Convention analysis: 2026-07-17*
