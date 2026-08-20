# Factor `fde5e3f2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`3439c8da`; inspirations=`88afc093`, `cf3b6caa`

## Why this mutation
I replaced the high-turnover microstructure residual logic with a volume-weighted relative turnover anomaly scaled by Parkinson volatility. This mechanism captures liquidity-driven price discovery rather than noise, significantly reducing turnover and improving signal stability.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover is extremely high (841.4), destroying fitness.
- [mechanism_design][neutral][high]: Current signal (vw/c - 1) is a basic VWAP divergence. Introduce volume-weighted turnover relative to a moving average.
- [strategy_mutation][beneficial][medium]: The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility.

## Concrete changes from the parent
1. **Implemented a volume-relative anomaly scaled by intraday volatility; specifically used (volume / TS_MEAN(volume, 60)) / (Parkinson_Vol).** — Normalizing turnover against its own moving average detects abnormal liquidity events without being biased by absolute size, while scaling by the Parkinson volatility (high/low range) penalizes noisy, unreliable signals.
2. **Replaced high-churn EMA(20) with a DECAYLINEAR(20) low-pass filter.** — DECAYLINEAR provides a more robust, non-linear smoothing profile that preserves the most recent information while aggressively damping the transient noise that caused the high turnover in the original EMA(20) formulation.

