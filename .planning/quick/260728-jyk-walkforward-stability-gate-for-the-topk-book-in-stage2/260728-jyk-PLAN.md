---
phase: quick/260728-jyk
plan: 01
type: execute
wave: 1
depends_on: []
autonomous: true
requirements: [QUICK-260728-jyk]
files_modified:
  - src/factor_portfolio/stage2_book.py
  - tests/test_stage2_book.py
  - src/factor_research/pool.py
  - scripts/run_stage2.py
  - tests/test_wf_gate_preset.py
  - scripts/postrun_alpha.sh
  - scripts/run_alpha.sh

must_haves:
  truths:
    - "The top-k stage-2 book reports one entry per test window (start, end, net_pnl, mdd) plus the aggregates block_pos_frac and worst_block_mdd, built with the same rebase-per-window convention as tz_walkforward"
    - "Window geometry comes from ALPHA_WF_TEST / ALPHA_WF_STEP / ALPHA_WF_LOOKBACK, the same three variables the tz book reads: on the 506-bar gate span 2022-01-03..2023-12-29 the defaults give 17 windows, the last one 26 bars"
    - "run_stage2 --block-consistency turns the per-window stability gate into a hard gate under any preset, including research_relaxed, using the existing ALPHA_BLOCK_POS_MIN / ALPHA_WORST_BLOCK_MDD thresholds"
    - "--gates wf_relaxed with ALPHA_STAGE2_BOOK=topk no longer exits; a book layer that emits no block metrics still exits loudly before any per-candidate work"
    - "stage2_report.json carries the per-window detail for every candidate and stage2_report.md shows blk+ / blkDD per candidate, so a rejection names the windows that caused it"
    - "run_alpha.sh --walkforward reaches run_stage2 as --block-consistency through postrun_alpha.sh --walkforward"
    - "src/foundation/tz_walkforward.py has an empty git diff and the tz book's blocks / block_pos_frac / worst_block_mdd keep their values"
    - "No evolution run, Redis instance or experiment was started; ALPHA_HOLDOUT_OK and ALPHA_PARTITION were never set and the 2024+ sample stays closed"
  artifacts:
    - path: "src/factor_portfolio/stage2_book.py"
      provides: "Per-test-window split of the top-k equity path plus the two aggregates the gate consumes"
      contains: "def equity_blocks"
    - path: "tests/test_stage2_book.py"
      provides: "Window-splitting tests: tz equivalence, geometry from env, short span, partial trailing window, lookback clamp"
      contains: "equity_blocks"
    - path: "src/factor_research/pool.py"
      provides: "gate_regime_admit gains the preset-independent block_consistency switch"
      contains: "block_consistency: bool = False"
    - path: "scripts/run_stage2.py"
      provides: "--block-consistency flag, capability check instead of the topk SystemExit, per-window report fields"
      contains: "--block-consistency"
    - path: "scripts/postrun_alpha.sh"
      provides: "--walkforward passes --block-consistency to run_stage2"
      contains: "--block-consistency"
    - path: "scripts/run_alpha.sh"
      provides: "--walkforward is forwarded to the post-run chain"
      contains: "POSTRUN_ARGV+=(--walkforward)"
  key_links:
    - from: "src/factor_portfolio/stage2_book.py"
      to: "foundation.tz_walkforward MINITEST / STEP"
      via: "call-time default for the window geometry, one reader of ALPHA_WF_TEST / ALPHA_WF_STEP"
      pattern: "tz_walkforward"
    - from: "scripts/run_stage2.py"
      to: "pool.gate_regime_admit"
      via: "block_consistency=args.block_consistency"
      pattern: "block_consistency=args\\.block_consistency"
    - from: "scripts/run_stage2.py"
      to: "factor_portfolio.stage2_book.book_emits_block_metrics"
      via: "require_block_metric_book capability check"
      pattern: "book_emits_block_metrics"
    - from: "scripts/run_alpha.sh"
      to: "scripts/postrun_alpha.sh"
      via: "--walkforward in POSTRUN_ARGV"
      pattern: "POSTRUN_ARGV\\+=\\(--walkforward\\)"
    - from: "scripts/postrun_alpha.sh"
      to: "scripts/run_stage2.py"
      via: "--block-consistency added to the stage-2 invocation"
      pattern: "block-consistency"
---

<objective>
Make the per-window stability gate usable with the top-k book: the top-k stage-2 book layer
starts reporting per-test-window results, the startup guard becomes a capability check, and
an explicit `--block-consistency` flag turns the gate on under any preset.

Purpose: `pool.block_consistency_gate` already implements the wanted rule (block_pos_frac >=
ALPHA_BLOCK_POS_MIN AND worst_block_mdd <= ALPHA_WORST_BLOCK_MDD, failing closed on missing
values), but only the tz walk-forward emits those two fields. `run_stage2.py:134-152` turns
the combination `--gates wf_relaxed` + `ALPHA_STAGE2_BOOK=topk` into a SystemExit, and the
production chain runs `ALPHA_STAGE2_BOOK=topk --gates research_relaxed`, so exp_17/18/19
were selected with no per-window requirement at all: a factor carried by two lucky months
out of seventeen passes the same gates as one that holds up in every window.

Output: `factor_portfolio.stage2_book` produces `blocks` + the two aggregates for the top-k
book, `run_stage2.py` gains `--block-consistency` and reports the per-window detail, and
`run_alpha.sh --walkforward` switches the gate on for the whole run.

NOT in scope: stage 3 (`run_stage3.py` keeps the tz book, decision 05-06), any change to
`src/foundation/tz_walkforward.py`, any new default threshold, any run.
</objective>

<execution_context>
@/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/.claude/get-shit-done/workflows/execute-plan.md
@/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@CLAUDE.md
@/home/kulichenko/trading/CLAUDE.md

Read only the files and line ranges cited below. Everything else is stated in this plan.
Do not re-explore the repository.

Files to read (each exactly once, at the cited ranges):
- `src/factor_portfolio/stage2_book.py` (92 lines, whole file): the layer to extend.
- `src/foundation/tz_walkforward.py:186-231`: the block construction and the two aggregates
  to mirror. READ ONLY, this file must end with an empty git diff.
- `scripts/run_stage2.py:134-152` (the guard), `:182-290` (argparse + book resolution),
  `:439-504` (the per-candidate gate loop), `:566-658` (report assembly, MD table).
- `src/factor_research/pool.py:917-953` (`gate_regime_admit`).
- `tests/test_stage2_book.py:57-135` (the TopkV1Book fixtures to reuse).
- `tests/test_wf_gate_preset.py:220-247` (`TestRequireBlockMetricBookGuard`, to be rewritten).
- `scripts/postrun_alpha.sh:50-96` (arg parser + COMMON_ENV) and `:148-152` (the stage-2 call).
- `scripts/run_alpha.sh:137-152` (the wf block) and `:242-253` (POSTRUN_ARGV + dry run).

<verified_mechanism>
Confirmed against the code during planning on 2026-07-28. Do not re-derive.

1. `tz_walkforward.run_walkforward` builds one block per minitest segment
   (`:213-221`): `block_path = seg["equity"] / seg["equity"].iloc[0]`,
   `net_pnl = block_path[-1] - 1.0`, `mdd = (1 - block_path / cummax(block_path)).max()`,
   `start = seg.index[0]`, `end = seg.index[-1]`. Aggregates (`:227-229`):
   `block_pos_frac = mean(net_pnl > 0)` over blocks, `worst_block_mdd = max(mdd)`, and
   BOTH fall back to `0.0` when the block list is empty. Because the block path is rebased
   at the segment's first bar, a block's net_pnl excludes that first bar's own return.
2. The tz segments are pieces of one continuous book, so `daily["equity"]` is exactly the
   concatenation of the per-block equity columns when `step == minitest` (the production
   geometry). `daily["ret"]` is recomputed after the concat; `daily["equity"]` is not
   touched. Slicing that equity series into consecutive `minitest`-bar chunks from index 0
   therefore reproduces `result.blocks` field for field.
3. Window loop shape (`:190-222`): `stop = min(i + minitest, t_end)`, `i = min(i + step,
   t_end)`. A trailing partial window IS emitted as a block. The first window starts at
   `t0 = max(searchsorted(sim_start), lookback)` over `data.dates`, which includes the
   warmup bars, so the lookback only shifts the first window when the panel carries fewer
   than `lookback` bars before `sim_start`. On production panels it never fires.
4. Geometry constants, read at IMPORT time in `src/foundation/tz_walkforward.py:28-32`:
   `_LOOKBACK` = ALPHA_WF_LOOKBACK (default 100), `VAL_LEN = 30` hardcoded,
   `MINI_TRAIN = _LOOKBACK - VAL_LEN`, `MINITEST` = ALPHA_WF_TEST (default 30),
   `STEP` = ALPHA_WF_STEP (default MINITEST).
5. `factor_portfolio.topk_sim.simulate_topk_dropout` returns `equity` (a pd.Series indexed
   by bar) and `net`; `topk_v1_book` currently drops both from `metrics`
   (`stage2_book.py:91`) and keeps only `daily` = {ret, cash_frac}. The equity path needed
   for the blocks is `card["equity"]`.
6. The top-k book has NO tunable strategy layer: k / n_drop / fee come from ALPHA_TK_TOPK /
   ALPHA_TK_NDROP / ALPHA_TK_FEE_BPS (10 / 1 / 3 bp) and are constant across windows. So
   the lookback plays exactly one role here, the same clamp as item 3: how much history
   must precede the first window. There is no per-window argmax to mirror.
7. Gate span in production: `postrun_alpha.sh:90-91` sets ALPHA_GATE_START=2022-01-01 and
   ALPHA_GATE_END=2023-12-31; the panel has 506 trading days in 2022-01-03..2023-12-29.
   With ALPHA_WF_TEST=30 that is 17 windows (16 full + a 26-bar trailing one); with 60 it
   is 9 windows (8 full + 26). Both books get the same split, because both take t0 at the
   first gate bar (the train_val panel carries thousands of warmup bars, item 3).
8. `run_stage2.py:454-455` already passes `wf_val.metrics.get("block_pos_frac")` and
   `...get("worst_block_mdd")` into `pool.factor_gate_report`, which surfaces
   `block_pos_frac` / `worst_block_mdd` / `block_consistency_pass` on the row when BOTH
   are non-None (`pool.py:907-912`). Once the top-k book emits them, that call site needs
   no change.
9. `pool.gate_regime_admit(rep, *, gates)` (`pool.py:944-952`) ANDs the base battery with
   leak_ok / fit_consistency_pass / mdd_gate_pass, adds stability_full_pass for
   paper_strict and wf_relaxed, and adds block_consistency_pass for wf_relaxed only.
10. MD table (`run_stage2.py:635-655`) has 11 columns. The error row is
    `f"| {fid[:8]} | ERR | {r['error'][:60]} | | | | | | | | no |"`, also 11 cells: adding
    columns means adding empty cells there and entries in the `|----|` separator.
11. `lines.insert(5, ...)` (`run_stage2.py:632`) depends on the count of fixed bullets
    above it; its comment says so. Extend the EXISTING block-consistency bullet at
    `:618-620` rather than adding a new line above the insert point.
12. `json.dumps(report, indent=2, default=float)` (`:601`) cannot serialize a
    pd.Timestamp: `default=float` raises TypeError on it. Block dates must be written as
    `str(ts.date())`.
13. `run_alpha.sh:141-152` exports ALPHA_WF_LOOKBACK / ALPHA_WF_TEST / ALPHA_WF_STEP only
    under `--walkforward`; `postrun_alpha.sh:83-85` documents that `env VAR=val ...`
    extends the environment, so those exports already reach every stage.
14. Test baseline: `PYTHONPATH=src .venv/bin/python -m pytest tests/` = 547 passed,
    2 skipped.
15. `experiments/exp_19/all_elites/` holds 382 factor directories (`strategy.py` +
    `metrics.json`). Some of them import pool operators (SLOPE_T, RSQUARE_T) that
    `src/alpha_factors/helper.py` does not re-export, so an offline check must skip the
    ones that fail to execute instead of assuming the first one works.
</verified_mechanism>

<scope_reading>
"The tz path must stay byte-identical in its outputs" is read as: `src/foundation/
tz_walkforward.py` is not edited at all (empty git diff, pinned in every task's verify),
and `WalkForwardResult.daily / metrics / blocks` keep their current values. The stage-2
REPORT gains fields in both book modes, because the whole point of item 4 of the brief is
that a rejection must be explainable, and splitting the report format by book layer would
produce two report dialects.

"Over the fit span" is read as: over the span the caller runs the book on. Both books take
that span from `GATE_START` / `GATE_END` in `run_stage2.py:360-362`, which the production
chain sets to 2022-01-01..2023-12-31. Inventing a second span for the top-k book would
break the one thing the brief insists on, that the two books mean the same thing.
</scope_reading>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Per-test-window blocks for the top-k stage-2 book</name>
  <files>src/factor_portfolio/stage2_book.py, tests/test_stage2_book.py</files>
  <behavior>
    - `equity_blocks(eq, minitest=10, step=10)` on a 25-bar equity series returns 3 blocks of lengths 10 / 10 / 5, with `start`/`end` taken from the index and `net_pnl` / `mdd` computed on each block's own rebased path.
    - Equivalence with tz: for a synthetic panel run through `run_walkforward(..., mini_train=10, val=10, minitest=10, step=10)`, `equity_blocks(result.daily["equity"], minitest=10, step=10)` equals `result.blocks` field for field (start, end, net_pnl, mdd), and `block_metrics(...)` reproduces `result.metrics["block_pos_frac"]` and `["worst_block_mdd"]` exactly.
    - Span shorter than one window: a 7-bar equity series with minitest=30 yields exactly 1 block covering all 7 bars.
    - Empty span: an empty equity series yields 0 blocks, and `block_metrics([])` returns `{"block_pos_frac": 0.0, "worst_block_mdd": 0.0}`, which `pool.block_consistency_gate` rejects (fails closed, same as tz's empty-block fallback).
    - A 1-bar trailing window yields `net_pnl == 0.0` and `mdd == 0.0` and counts as non-positive in `block_pos_frac`, matching tz.
    - `topk_v1_book(...)` on the 260-bar fixture exposes `res.blocks` and carries `block_pos_frac` / `worst_block_mdd` in `res.metrics`; the aggregates equal `block_metrics(res.blocks)`.
    - Geometry follows the env: with ALPHA_WF_TEST=60 the same fixture yields ceil(n/60) blocks instead of ceil(n/30), read at CALL time (monkeypatching `foundation.tz_walkforward.MINITEST` is enough, no module reload).
    - Lookback clamp: on a panel whose history before `sim_start` is shorter than `ALPHA_WF_LOOKBACK`, the first block starts `lookback - n_warmup` bars after the first simulated bar; with enough warmup it starts at the first simulated bar.
    - `res.metrics` still excludes `net` and `equity`, `res.daily` still has ret and cash_frac, and every metric key the existing tests check is unchanged.
  </behavior>
  <action>
Extend `src/factor_portfolio/stage2_book.py`. English, matching the file. No em-dashes.

**1. Two module-level functions.**

`def equity_blocks(equity: pd.Series, *, minitest: int, step: int, first: int = 0) -> list[dict]`

Slices a continuous equity path into test windows and returns one dict per window with the
keys `start`, `end`, `net_pnl`, `mdd`, in that order. Implementation, mirroring
`tz_walkforward.run_walkforward:190-222` (verified_mechanism 1 and 3):

- start at index `first`, step by `step`, cut each window at `min(i + minitest, len(equity))`;
- rebase: `path = values[i:stop] / values[i]`; `net_pnl = float(path[-1] - 1.0)`;
  `mdd = float((1.0 - path / np.maximum.accumulate(path)).max())`;
- `start = equity.index[i]`, `end = equity.index[stop - 1]`;
- a window whose first equity value is not finite or is <= 0 is skipped (the tz simulator
  cannot produce that on a live book, and a zero divisor would poison the aggregates);
- return `[]` when `first >= len(equity)` or the series is empty.

Raise `ValueError` for `minitest < 1` or `step < 1`.

`def block_metrics(blocks: list[dict]) -> dict`

Returns `{"block_pos_frac": ..., "worst_block_mdd": ...}` with tz's exact definitions and
tz's empty-list fallback: `mean(b["net_pnl"] > 0)` and `max(b["mdd"])`, both `0.0` when
`blocks` is empty. Docstring states that 0.0 / 0.0 makes `pool.block_consistency_gate`
reject the candidate, so an unsplittable span fails closed.

**2. `TopkBookResult` gains `blocks: list[dict]`** (default `field(default_factory=list)`
so nothing that constructs it positionally breaks). Docstring: the field mirrors
`tz_walkforward.WalkForwardResult.blocks` so both books hand stage 2 the same structure.

**3. `topk_v1_book` computes the blocks.** New keyword-only parameters
`minitest: int | None = None`, `step: int | None = None`, `lookback: int | None = None`,
each defaulting to the tz module attribute read at CALL time:

```
import foundation.tz_walkforward as tzwf
...
minitest = tzwf.MINITEST if minitest is None else int(minitest)
step = tzwf.STEP if step is None else int(step)
lookback = tzwf.MINI_TRAIN + tzwf.VAL_LEN if lookback is None else int(lookback)
```

Import the module (not the names) so tests can monkeypatch the attributes and so there is
exactly ONE reader of ALPHA_WF_TEST / ALPHA_WF_STEP / ALPHA_WF_LOOKBACK in the codebase.
Confirm no import cycle: `tz_walkforward` imports `factor_portfolio.tz_sim`, which imports
nothing from `factor_portfolio.stage2_book`.

Lookback clamp, mirroring verified_mechanism 3: count the panel dates strictly before
`sim_start` (`panel.index.get_level_values("begin").unique()`), call it `n_warmup`; the
first window starts at index `max(0, lookback - n_warmup)` of the simulated equity series.
Comment must state why this is the mirror of tz's `t0 = max(searchsorted(sim_start),
lookback)` and that on the production train_val panel it resolves to 0.

Then `blocks = equity_blocks(card["equity"], minitest=minitest, step=step, first=...)` and
`metrics.update(block_metrics(blocks))`. `card["equity"]` stays out of `metrics` (the
existing exclusion list already drops `net` and `equity`).

**4. Capability predicate.** Add

```
BOOKS_WITH_BLOCK_METRICS = ("tz", "topk")

def book_emits_block_metrics(book: str) -> bool
```

returning `book in BOOKS_WITH_BLOCK_METRICS`. Keep the tuple separate from `_STAGE2_BOOKS`
so a book layer added later is missing from it by default and the stage-2 guard fires.

**5. Module docstring.** Append a paragraph: the top-k book now reports per-test-window
results over the span it is run on, using the same three ALPHA_WF_* variables and the same
rebase-per-window definitions as the tz walk-forward, so `block_pos_frac` and
`worst_block_mdd` mean the same thing in both books. State the one asymmetry: the top-k
book has no tunable strategy layer (k / n_drop / fee are fixed by ALPHA_TK_*), so the
lookback only sets how much history must precede the first window; there is no per-window
parameter argmax to mirror. Give the production numbers from verified_mechanism 7 (506 gate
bars, 17 windows at ALPHA_WF_TEST=30, the last one 26 bars).

**6. Tests** in `tests/test_stage2_book.py`, as new classes after `TestTopkV1Book`, reusing
its `_panel` helper and fixture style:

- `class TestEquityBlocks` covering the pure-function behaviors (sizes, boundary cases,
  1-bar trailing window, ValueError on minitest/step < 1, `block_metrics` empty fallback
  plus the `pool.block_consistency_gate({...}) is False` assertion on that fallback).
- `class TestBlocksMatchTzConvention`: build the synthetic panel with
  `tests/test_wf_block_consistency.py:_mk_panel` / `_flat_factor` (copy those two helpers
  into this file rather than importing across test modules, matching how that file itself
  adapted them from `tests/test_tz_sim.py`), run
  `run_walkforward(pan, factor_wide, sim_start=px.index[0], mini_train=10, val=10,
  minitest=10, step=10)`, and assert field-for-field equality against
  `equity_blocks(result.daily["equity"], minitest=10, step=10)` plus aggregate equality via
  `block_metrics`. Docstring must say the equivalence is pinned for `step == minitest`
  (the production geometry: `run_alpha.sh` sets ALPHA_WF_STEP = ALPHA_WF_TEST), and that
  with `step < minitest` the tz driver re-runs bars through its stateful simulator while
  the top-k splitter takes overlapping slices of one continuous path.
- `class TestTopkBookBlocks`: `res.blocks` present, aggregates equal
  `block_metrics(res.blocks)`, geometry follows a monkeypatched
  `foundation.tz_walkforward.MINITEST`, the lookback clamp shifts the first block on a
  short-warmup panel and does not shift it when warmup >= lookback, and the pre-existing
  metric/daily contract is unchanged.

Do not call `importlib.reload` on `foundation.tz_walkforward` anywhere: the reason is
recorded in `tests/test_wf_block_consistency.py:77-88`. Monkeypatch the module attribute.

**7. Real-data check script** (scratchpad, not the repo). Write
`/tmp/claude-569202852/-home-kulichenko-trading/25aa65ad-1db5-4ac4-b41c-206b435c7d64/scratchpad/exp19_blocks_check.py`:
insert `src/alpha_factors` on `sys.path`, `load_panel("train_val", include_warmup=True)`,
iterate the first 25 directories of `experiments/exp_19/all_elites/`, exec each
`strategy.py`, call `entrypoint(panel)` (unstack when it returns a Series), run
`topk_v1_book(F.astype(float), panel, sim_start=pd.Timestamp("2022-01-03"),
sim_stop=pd.Timestamp("2023-12-29"))`, skip any candidate that raises, and on the first one
that runs assert `len(res.blocks) == 17`, `res.blocks[0]["start"] == 2022-01-03`,
`res.blocks[-1]["end"] == 2023-12-29`, `0 <= block_pos_frac <= 1`, `worst_block_mdd >= 0`,
print the three numbers and exit 0. Exit non-zero with "no elite executed" if all 25 fail.
Set no ALPHA_* variable: defaults 100 / 30 / 30 are what the assertion of 17 windows tests.
Never set ALPHA_PARTITION or ALPHA_HOLDOUT_OK.
  </action>
  <verify>
    <automated>cd /home/kulichenko/trading/evolve_alpha && PYTHONPATH=src .venv/bin/python -m pytest tests/test_stage2_book.py tests/test_wf_block_consistency.py tests/test_wf_contour_smoke.py -q 2>&1 | tail -3 && git diff --quiet src/foundation/tz_walkforward.py && echo "tz_walkforward untouched" && PYTHONPATH=src .venv/bin/python /tmp/claude-569202852/-home-kulichenko-trading/25aa65ad-1db5-4ac4-b41c-206b435c7d64/scratchpad/exp19_blocks_check.py</automated>
  </verify>
  <done>The three test files pass; `git diff` on `src/foundation/tz_walkforward.py` is empty; the offline check prints 17 blocks for a real exp_19 elite over 2022-01-03..2023-12-29 with block_pos_frac in [0,1] and worst_block_mdd >= 0.</done>
</task>

<task type="auto">
  <name>Task 2: Stage-2 flag, capability check and per-window reporting</name>
  <files>src/factor_research/pool.py, scripts/run_stage2.py, tests/test_wf_gate_preset.py</files>
  <action>
**pool.py.** `gate_regime_admit(rep, *, gates)` gains `block_consistency: bool = False`.
The last conjunct becomes `if gates == "wf_relaxed" or block_consistency:`. Docstring
bullet for block_consistency_pass updated: HARD under wf_relaxed, and under any preset when
the caller passes `block_consistency=True` (`run_stage2.py --block-consistency`). Default
False keeps every existing call site and test unchanged. Nothing else in pool.py changes:
`block_consistency_gate`, `ALPHA_BLOCK_POS_MIN` (0.55), `ALPHA_WORST_BLOCK_MDD` (0.35) and
their env overrides stay exactly as they are.

**run_stage2.py, five edits.**

1. Import: `from factor_portfolio.stage2_book import (book_emits_block_metrics,
   stage2_book, topk_v1_book)`.

2. `require_block_metric_book(gates: str, book: str, *, block_consistency: bool = False)`.
   Body: the gate is needed when `gates == "wf_relaxed" or block_consistency`; raise
   `SystemExit` only when it is needed AND `not book_emits_block_metrics(book)`. Message
   names the book layer, the two required fields, and the tuple of book layers that do
   supply them, for example:
   `f"stage-2 block-consistency needs block_pos_frac/worst_block_mdd; book layer {book!r} does not produce them (layers that do: {', '.join(BOOKS_WITH_BLOCK_METRICS)})"`.
   Rewrite the docstring: it no longer describes a topk ban but a capability check, and it
   records that the top-k layer started emitting the two fields in this task. Keep the
   existing note that `book` is the stage2 book LAYER, not `book_side()`.

3. New argparse flag after `--fit-calmar-min`, matching the surrounding style:
   ```
   ap.add_argument("--block-consistency", action="store_true",
                   help="hard-gate per-window stability under ANY preset: "
                        "block_pos_frac >= ALPHA_BLOCK_POS_MIN and worst_block_mdd <= "
                        "ALPHA_WORST_BLOCK_MDD over the test windows of the gate span "
                        "(wf_relaxed folds it in by itself)")
   ```
   Call site: `require_block_metric_book(args.gates, book_layer,
   block_consistency=args.block_consistency)`. Admission call:
   `pool.gate_regime_admit(rep, gates=args.gates, block_consistency=args.block_consistency)`.
   Define `block_gate_on = args.gates == "wf_relaxed" or args.block_consistency` once, next
   to `book_layer`, and reuse it for the report stamps below.

4. Per-window detail in the JSON. In the per-candidate loop, after the `rep[...]_val`
   assignments, add the block list when the book produced one:
   ```
   blocks = getattr(wf_val, "blocks", None)
   if blocks:
       rep["blocks"] = [{"start": str(b["start"].date()), "end": str(b["end"].date()),
                         "net_pnl": float(b["net_pnl"]), "mdd": float(b["mdd"])}
                        for b in blocks]
   ```
   Dates as ISO strings, not Timestamps (verified_mechanism 12). Comment: 379 candidates x
   17 windows is about 6500 objects, which is why the fields are trimmed to four.
   In the report dict, when `block_gate_on`, stamp
   `report["params"]["block_consistency_gate"] = True` and
   `report["params"]["wf_window"] = {"lookback": tzwf.MINI_TRAIN + tzwf.VAL_LEN,
   "test": tzwf.MINITEST, "step": tzwf.STEP}` (import the module alongside the existing
   `from foundation.tz_walkforward import ...` line). Stamp both only when the gate is on,
   matching the existing `if book_layer != "tz"` convention so reports from the default
   path do not change shape.

5. MD table. Extend the existing block-consistency bullet (currently
   `"- block-consistency (Task 5, wf_relaxed only): ..."`) to state whether the gate is
   ACTIVE for this run, which flag switched it on, and which book layer produced the
   numbers, for example
   `f"- block-consistency ({'ACTIVE' if block_gate_on else 'diagnostic only'}, book {book_layer}): block_pos_frac>={pool.ALPHA_BLOCK_POS_MIN} AND worst_block_mdd<={pool.ALPHA_WORST_BLOCK_MDD} over {tzwf.MINITEST}-bar test windows, step {tzwf.STEP}"`.
   Do NOT add a new fixed bullet line: `lines.insert(5, ...)` counts them
   (verified_mechanism 11). Add two columns after `stab9y`, so the header reads
   `| id | leak | t_NW(v1) | fit_cal | stab | stab9y | blk+ | blkDD | DSR(v1) | autocorr | style | {crit}(v1) | admissible |`,
   and add the two matching entries to the `|----|` separator. Cells: `blk+` =
   `f"{r['block_pos_frac']:.2f}"` and `blkDD` = `f"{r['worst_block_mdd']:.2f}"`, both
   `"n/a"` when the key is absent; append `"!"` to `blk+` when
   `r.get("block_consistency_pass")` is False, mirroring the existing `stab9 += "!"`
   convention. Add the two extra empty cells to the ERR row (verified_mechanism 10).

**tests/test_wf_gate_preset.py.** Rewrite `TestRequireBlockMetricBookGuard` to the new
contract, keeping the class name and the module docstring's account of Concern 2 but
recording that the top-k layer now supplies the fields:
- `require_block_metric_book("wf_relaxed", "topk")` does not raise;
- `require_block_metric_book("wf_relaxed", "tz")` does not raise;
- `require_block_metric_book("wf_relaxed", "future_book")` raises SystemExit whose message
  names `future_book`;
- `require_block_metric_book("research_relaxed", "future_book", block_consistency=True)`
  raises SystemExit;
- `require_block_metric_book("research_relaxed", "future_book")` does not raise (gate off);
- `require_block_metric_book("research_relaxed", "topk")` and the paper_strict / ensemble
  cases still do not raise.
Add to `TestWfRelaxedGatePreset`: candidate C (`worst_block_mdd=0.50`) is rejected under
`gates="research_relaxed", block_consistency=True` and still admitted under
`gates="research_relaxed"` alone; candidate A passes both. Keep every existing test in the
file passing unchanged, which pins the `block_consistency=False` default.
  </action>
  <verify>
    <automated>cd /home/kulichenko/trading/evolve_alpha && PYTHONPATH=src .venv/bin/python -m pytest tests/test_wf_gate_preset.py tests/test_pool.py -q 2>&1 | tail -3 && PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --help | grep -q -- "--block-consistency" && echo "flag exposed" && PYTHONPATH=src .venv/bin/python -c "
import sys; sys.path.insert(0,'scripts')
import run_stage2
from factor_research.pool import gate_regime_admit
run_stage2.require_block_metric_book('wf_relaxed','topk')
try:
    run_stage2.require_block_metric_book('research_relaxed','future_book',block_consistency=True); raise AssertionError('must raise')
except SystemExit as e: assert 'future_book' in str(e), e
rep={'admissible':True,'leak_ok':True,'fit_consistency_pass':True,'mdd_gate_pass':True,'stability_full_pass':True,'block_consistency_pass':False}
assert gate_regime_admit(rep,gates='research_relaxed') is True
assert gate_regime_admit(rep,gates='research_relaxed',block_consistency=True) is False
print('capability check and preset-independent gate OK')" && git diff --quiet src/foundation/tz_walkforward.py && PYTHONPATH=src .venv/bin/python -m pytest tests/ -q 2>&1 | tail -3</automated>
  </verify>
  <done>`run_stage2.py --help` lists `--block-consistency`; the topk book no longer trips the guard while an unknown book layer still does; `gate_regime_admit` rejects a failing block row under research_relaxed only when `block_consistency=True`; `src/foundation/tz_walkforward.py` has an empty diff; the full suite is at 547 + N passed, 2 skipped with no pre-existing test broken.</done>
</task>

<task type="auto">
  <name>Task 3: --walkforward reaches the stage-2 gate through the post-run chain</name>
  <files>scripts/postrun_alpha.sh, scripts/run_alpha.sh</files>
  <action>
Russian comments, matching both files. No em-dashes, no filler.

**postrun_alpha.sh.**
- New flag `--walkforward` (no argument), parsed like `--open-holdout`: `WF=0` by default,
  `--walkforward) WF=1; shift ;;`. Add it to the `usage()` block with the line
  `--walkforward       включить гейт устойчивости по окнам в stage2 (--block-consistency)`.
- Build the stage-2 argv as an array so the flag is appended conditionally:
  ```
  S2_ARGV=(--exp "$EXP" --gates research_relaxed --book long_only --allow-fallback --fallback-top 15)
  [ "$WF" = 1 ] && S2_ARGV+=(--block-consistency)
  ```
  and pass `"${S2_ARGV[@]}"` to the existing `run env ... "$PY" scripts/run_stage2.py`
  invocation. Change nothing else about that call.
- Extend the comment block above the stage-2 call with three sentences: `--block-consistency`
  makes the per-window stability check a hard gate on top of research_relaxed; the windows
  are ALPHA_WF_TEST bars long with step ALPHA_WF_STEP over the gate span (with
  ALPHA_GATE_START=2022-01-01 / ALPHA_GATE_END=2023-12-31 and the defaults that is 17
  windows on 506 bars, the last one 26 bars); the thresholds stay ALPHA_BLOCK_POS_MIN=0.55
  and ALPHA_WORST_BLOCK_MDD=0.35. Also state that the geometry variables arrive through the
  inherited environment, which the existing comment at lines 83-85 already explains.
- The `--dry-run` path already prints the full argv through `run()`, so the flag shows up
  with no extra work.

**run_alpha.sh.**
- After `POSTRUN_ARGV=(...)`, add `[ "$WF" = 1 ] && POSTRUN_ARGV+=(--walkforward)` next to
  the existing `--open-holdout` line.
- Update the `usage()` line for `--walkforward` to say it does two things now:
  `--walkforward     геометрия walk-forward + гейт устойчивости по окнам в stage2`
  and keep the `--wf-lookback` / `--wf-test` lines as they are.
- Update the comment at lines 137-140: the sentence "Тот же набор переменных будет читать
  отдельная задача про гейт устойчивости на отборе" is now wrong. Replace it with a
  statement that these three variables drive both the fitness walk-forward and the stage-2
  per-window gate, and that `--walkforward` therefore also adds `--block-consistency` to
  the post-run chain.
- The `--dry-run` walk-forward line stays; the postrun argv is already printed by the
  existing `printf '[dry-run] postrun:'` block, so the flag becomes visible there.
  </action>
  <verify>
    <automated>cd /home/kulichenko/trading/evolve_alpha && bash -n scripts/postrun_alpha.sh && bash -n scripts/run_alpha.sh && bash scripts/postrun_alpha.sh --exp 99 --fitness rank_ic --redis-port 6499 --contract-dir src/alpha_factors_run/exp99 --walkforward --dry-run | grep -q -- "--block-consistency" && echo "postrun --walkforward -> --block-consistency" && ! bash scripts/postrun_alpha.sh --exp 99 --fitness rank_ic --redis-port 6499 --contract-dir src/alpha_factors_run/exp99 --dry-run | grep -q -- "--block-consistency" && echo "off by default" && bash scripts/run_alpha.sh --name exp99 --model m/m --epochs 1 --candidates 2 --parallel 2 --fitness rank_ic --walkforward --wf-lookback 250 --wf-test 60 --dry-run | grep "postrun:" | grep -q -- "--walkforward" && echo "run_alpha forwards --walkforward" && ! bash scripts/run_alpha.sh --name exp99 --model m/m --epochs 1 --candidates 2 --parallel 2 --fitness rank_ic --dry-run | grep "postrun:" | grep -q -- "--walkforward" && echo "not forwarded without the flag" && bash scripts/run_alpha.sh --help | grep -q -- "--walkforward" && ! ls experiments/exp_99 .redis_runtime_exp99 2>/dev/null && ! (tmux ls 2>/dev/null | grep -q alpha_exp99) && git diff --quiet src/foundation/tz_walkforward.py && PYTHONPATH=src .venv/bin/python -m pytest tests/ -q 2>&1 | tail -3 && git status --porcelain src/alpha_factors src/alpha_factors_exp13 src/alpha_factors_exp14 src/alpha_factors_exp17 src/alpha_factors_exp18 src/alpha_factors_exp19 src/alpha_factors_tk_martin src/alpha_factors_tk_ulcer src/gigaevo_core</automated>
  </verify>
  <done>Both scripts pass `bash -n`; the postrun dry run emits `--block-consistency` only with `--walkforward`; the run_alpha dry run forwards `--walkforward` to the postrun argv only when it was given; no tmux session, Redis process, contract or `experiments/exp_99` was created; the full suite passes; `git status --porcelain` prints nothing for the protected problem directories or `src/gigaevo_core`.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| archived candidate code -> stage-2 process | `strategy.py` from `experiments/exp_N/all_elites/` is exec'd in-process by run_stage2 and by the offline check script |
| env geometry (ALPHA_WF_*) -> two book layers | one set of variables must produce one window split, or the two books stop being comparable |
| stage-2 gate -> library handed to stage 3 | a gate that silently passes everything launders a two-lucky-months factor into the deployed library |
| research pipeline -> 2024+ holdout panel | any second look at the deferred sample destroys the only evidentiary window |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-jyk-01 | Tampering | window geometry drift between the tz and top-k books | mitigate | `topk_v1_book` reads `foundation.tz_walkforward.MINITEST / STEP / MINI_TRAIN + VAL_LEN` at call time instead of re-reading `os.environ`, so there is one reader of the three variables; `TestBlocksMatchTzConvention` pins the block fields against `run_walkforward`'s own output field for field |
| T-jyk-02 | Repudiation | an unexplainable rejection | mitigate | per-window `blocks` (start, end, net_pnl, mdd) in `stage2_report.json` plus `blk+` / `blkDD` columns and the geometry stamp in `stage2_report.md` |
| T-jyk-03 | Elevation of privilege | a future book layer silently bypassing the gate | mitigate | `BOOKS_WITH_BLOCK_METRICS` is a separate tuple from `_STAGE2_BOOKS`, so a new layer is absent from it by default and `require_block_metric_book` exits loudly; pinned by the `future_book` test |
| T-jyk-04 | Denial of service | the gate rejecting everything on a degenerate span | accept | zero blocks yields 0.0 / 0.0, which fails the gate closed, matching tz's own empty-block fallback and `block_consistency_gate`'s missing-value discipline; the soft `--allow-fallback` path in the production chain is unchanged |
| T-jyk-05 | Information disclosure | 2024+ holdout | mitigate | no task sets `ALPHA_HOLDOUT_OK` or `ALPHA_PARTITION`; the offline check loads `train_val` only and asserts a span ending 2023-12-29; verification is limited to pytest, `--help` and `--dry-run` |
| T-jyk-06 | Tampering | exec of archived candidate code in the offline check | accept | unchanged from `run_stage2.py:66-74`, which already execs the same files in the same process; the check adds no new execution surface and runs on the existing archive |
| T-jyk-SC | Tampering | package installs | n/a | no package manager install in this plan, no new dependency |
</threat_model>

<source_coverage_audit>
Source = the `<required_work>`, `<user_intent>` and `<constraints>` blocks of the quick-task
brief (no ROADMAP phase, no REQUIREMENTS ids, no RESEARCH.md, no CONTEXT.md in quick mode).

| Item | Source | Covered by |
|------|--------|-----------|
| Per-test-window results from the top-k book layer | REQ 1 | Task 1, `equity_blocks` + `TopkBookResult.blocks` |
| Windows of ALPHA_WF_TEST bars, step ALPHA_WF_STEP, preceded by ALPHA_WF_LOOKBACK | REQ 1 | Task 1, call-time defaults from `tz_walkforward` + the lookback clamp |
| Per-window net return and max drawdown | REQ 1 | Task 1, rebased path per window |
| Derive block_pos_frac and worst_block_mdd | REQ 1 | Task 1, `block_metrics` |
| Reuse the tz definitions, do not invent a second convention | REQ 1 | Task 1, `TestBlocksMatchTzConvention` field-for-field equality |
| Replace the SystemExit with a capability check | REQ 2 | Task 2, `book_emits_block_metrics` + rewritten `require_block_metric_book` |
| Still fail loudly for a book without the metrics | REQ 2 | Task 2, `BOOKS_WITH_BLOCK_METRICS` + the `future_book` test |
| Explicit stage-2 flag, independent of wf_relaxed | REQ 3 | Task 2, `--block-consistency` + `gate_regime_admit(block_consistency=)` |
| Flag named in the existing style | REQ 3 | Task 2, `store_true` alongside `--allow-fallback` / `--strict` |
| postrun_alpha.sh passes it when run_alpha.sh got --walkforward | REQ 3 | Task 3, both scripts |
| Per-window detail in stage2_report.json | REQ 4 | Task 2, `rep["blocks"]` with ISO dates |
| Two fields in the stage2_report.md table | REQ 4 | Task 2, `blk+` / `blkDD` columns + ERR row and separator fixes |
| Keep ALPHA_BLOCK_POS_MIN / ALPHA_WORST_BLOCK_MDD and their env overrides, no new defaults | Threshold constraint | Task 2 leaves `pool.py:26-27` and `block_consistency_gate` untouched |
| Stability across ALL test windows of the span, not one stitched curve | user_intent | Tasks 1-2: every window of the gate span is measured on its own rebased path; the admission threshold stays the existing 0.55 / 0.35 pair by explicit instruction |
| Tests for splitting and aggregation incl. short span and partial trailing window | Test constraint | Task 1 `<behavior>` items 1, 3, 4, 5 |
| tz book unchanged, byte-identical outputs | Constraint | `git diff --quiet src/foundation/tz_walkforward.py` in all three verifies; scope reading stated in `<context>` |
| No run, Redis, experiment or holdout access | Constraint | every verify is pytest, `--help`, `--dry-run` or an offline read of `experiments/exp_19` |
| Protected directories untouched | Constraint | `git status --porcelain` gate in Task 3 |
| Anti-slop writing rules, language matching the file | Constraint | stated per task; commit messages listed in `<output>` |

No unplanned item.
</source_coverage_audit>

<verification>
1. `PYTHONPATH=src .venv/bin/python -m pytest tests/ -q` -> 547 + N passed, 2 skipped, no
   regression against the 547/2 baseline.
2. `git diff --quiet src/foundation/tz_walkforward.py` -> empty diff; the tz block tests
   (`tests/test_wf_block_consistency.py`, `tests/test_wf_contour_smoke.py`) still pass
   unchanged.
3. `equity_blocks` reproduces `run_walkforward(...).blocks` field for field on a synthetic
   panel at `step == minitest`, and `block_metrics` reproduces both aggregates exactly.
4. Offline recomputation on `experiments/exp_19/all_elites/`: a real archived factor over
   2022-01-03..2023-12-29 splits into 17 windows with the default geometry, the last one
   26 bars, with `block_pos_frac` in [0,1] and `worst_block_mdd >= 0`.
5. `run_stage2.py --help` lists `--block-consistency`; `require_block_metric_book` accepts
   `("wf_relaxed", "topk")` and rejects an unknown book layer.
6. `postrun_alpha.sh --walkforward --dry-run` emits `--block-consistency`; without the flag
   it does not. `run_alpha.sh --walkforward ... --dry-run` forwards `--walkforward` to the
   postrun argv; without it, it does not.
7. Nothing was started: no tmux session, no Redis process, no `experiments/exp_99`, no
   contract directory, and `ALPHA_HOLDOUT_OK` / `ALPHA_PARTITION` were never set.
8. `git status --porcelain` prints nothing for `src/alpha_factors`,
   `src/alpha_factors_exp13|14|17|18|19`, `src/alpha_factors_tk_martin`,
   `src/alpha_factors_tk_ulcer` and `src/gigaevo_core`.
</verification>

<success_criteria>
- `ALPHA_STAGE2_BOOK=topk` produces `block_pos_frac` and `worst_block_mdd` over the gate
  span with the configured window geometry, computed exactly as the tz walk-forward does.
- `run_stage2.py --gates research_relaxed --block-consistency` admits a factor only when at
  least ALPHA_BLOCK_POS_MIN of its test windows end net positive and no single window draws
  down past ALPHA_WORST_BLOCK_MDD.
- `--gates wf_relaxed` with the top-k book runs; a book layer that emits no block metrics
  still exits before any per-candidate work.
- `stage2_report.json` carries the per-window detail per candidate and the window geometry;
  `stage2_report.md` shows `blk+` / `blkDD` with a `!` on failure.
- `scripts/run_alpha.sh --walkforward` switches the gate on for the whole run without any
  further flag.
- The thresholds are the pre-existing 0.55 / 0.35 with their env overrides; no new default
  was introduced.
- `src/foundation/tz_walkforward.py` is unmodified and the tz book's numbers are unchanged.
- Comments, docstrings and commit messages follow the anti-slop rules: no em-dashes, no
  filler, no "not X but Y", concrete numbers, English in the python and Russian in the
  shell scripts, matching each file's neighbours.
</success_criteria>

<output>
Create `.planning/quick/260728-jyk-walkforward-stability-gate-for-the-topk-book-in-stage2/260728-jyk-SUMMARY.md`
when done.

Commit messages (one per task, anti-slop):
- `feat(stage2): per-test-window blocks for the top-k book`
- `feat(stage2): --block-consistency gate on the per-window metrics`
- `feat(launcher): --walkforward turns on the stage-2 window gate`
</output>
</content>
</invoke>
