# Factor `237e0bd3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`342dcb53`; explore=`9333400d`; inspirations=`1a05e225`, `3ca67649`

## Why this mutation
Increased the EMA smoothing window for the microstructure pressure signal to 60 days to reduce noise and turnover, directly addressing the high churn problem. Integrated a Parkinson-range based volatility damping mechanism to convert the multiplicative conviction signal into a more robust regime-aware alpha, addressing the inconsistency in performance identified in the Martin recency metric.

## Insights used
- Factor churn is too high (signal_turnover_ann=93.7). Current EMA window (20) for price/vwap pressure is insufficient to stabilize ranks. Increase EMA window to 60-120 to improve factor_autocorr_raw.
- The pressure signal (c/vwap-1) ignores the intraday range. Incorporate Parkinson range vol (high/low) to scale conviction, identifying regimes where price/vwap deviations are noise vs signal.

## Concrete changes from the parent
1. **Increased the EMA smoothing window for the microstructure pressure signal from 20 to 60 bars.** — Extending the smoothing window reduces high-frequency noise and lowers signal turnover, which is critical for lowering transaction costs and improving the stability of rank-based signals.
2. **Integrated Parkinson-range volatility into the conviction normalization to dynamically dampen signals during high-volatility regimes.** — Scaling by the Parkinson range (high/low) provides a better proxy for intraday price discovery quality than vanilla volume, helping to distinguish between meaningful momentum and noise.

