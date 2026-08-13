# Factor `09de4a53` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88597396`; explore=`af52efe2`; inspirations=`f7fd1e3a`, `6ce92d29`

## Why this mutation
I integrated abnormal volume growth as a conditioning filter to reduce noise and introduced a dual-leg overnight gap mechanism to better capture structural inefficiency. These changes move the factor away from simple momentum crowding while preserving the core microstructure signals that showed positive rank IC.

## Insights used
- strategy_mutation[beneficial][high]: Integrate abnormal volume growth (TS_RANK(volume, 20)) as a conditioning filter for the existing microstructure signals.
- strategy_mutation[beneficial][medium]: Add an overnight-intraday spread component by comparing (close/open) to (open/prev_close) to capture systematic gap-filling behavior.
- strategy_mutation[harmful][high]: High factor_autocorr_raw (0.955) and signal_turnover_ann (58.3) indicate excessive smoothing via EMA(10). Reduce EMA window to 3-5 bars to improve responsiveness to residual price changes.

## Concrete changes from the parent
1. **Integrated abnormal volume growth as a liquidity-conviction filter for microstructure signals.** — Using abnormal volume (TS_RANK(volume, 20)) allows the factor to weigh signals only when institutional conviction is high, reducing noise from low-liquidity bars.
2. **Replaced simple overnight gap with a dual-leg gap-fill mechanism (close/open vs open/prev_close).** — This decomposition captures systematic mean-reversion behavior after overnight sentiment adjustments, preventing the signal from being purely directional.
3. **Reduced EMA smoothing window from 10 to 4 bars.** — Reducing the smoothing window directly addresses high signal turnover, allowing the strategy to react faster to residual price changes without over-smoothing.

