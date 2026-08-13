# Factor `b9a90b26` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a73163fe`; explore=`397f9531`; inspirations=`2121848d`, `0bbdd230`

## Why this mutation
The current signal structure is too slow and heavily correlated with existing momentum styles. I replaced the fixed 30-day linearity and static reversal with a more responsive 10-day decay-weighted momentum and a volatility-adjusted liquidity anomaly to improve information horizon and reduce style correlation.

## Insights used
- High factor_autocorr_raw (0.953) and signal_turnover_ann (55.0) indicate the signal is too slow, yet churns heavily.
- Integrate overnight gap information (Open/Close ratio) as a new mechanism.
- Testing shorter horizons (10-20d) for trend linearity could improve ic_decay_horizon_raw (3.3)

## Concrete changes from the parent
1. **Replaced fixed 30-day RSQUARE_T trend with a decay-weighted beta-residual momentum using a shorter 10-day lookback.** — Shortening the trend horizon directly addresses the low information decay horizon and improves the factor's responsiveness to recent price shocks.
2. **Integrated an overnight gap component normalized by ATR-based volatility.** — Overnight gaps provide an independent source of alpha that is less prone to the intraday crowding observed in the previous price-volume signal.
3. **Applied dynamic volatility scaling to the reversal component based on 20-day realized volatility.** — Scaling by recent volatility prevents the reversal component from overreacting during high-volatility regimes, mitigating the negative PnL observed in the parent.

