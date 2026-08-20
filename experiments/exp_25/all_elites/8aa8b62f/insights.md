# Factor `8aa8b62f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d2b8235`; explore=`2d9b0ded`; inspirations=`1e725c2a`, `e613d833`

## Why this mutation
This mutation stabilizes the signal by replacing the noisy Parkinson range with a more robust volume-normalized VWAP-close divergence, and introduces a mean-reverting component using short-term return rank, addressing the lack of mean-reversion identified in the lineage. The use of a longer, multi-scale decay stabilizes the signal turnover, directly attacking the high turnover identified as a harmful pattern in the lineage.

## Insights used
- The signal lacks a mean-reversion component. Introduce a short-term reversal (e.g., 5-day return rank) multiplied by the liquidity weight to capture liquidity-driven microstructure effects.
- Autocorrelation of 0.944 causes excessive turnover costs (48.4 ann). Reduce the DECAYLINEAR window or apply stronger smoothing to reduce turnover and align with 0.9+ target.
- RANK(range_pressure) is overly sensitive to noise. Replace with a ZSCORE or a non-linear normalization to better capture the cross-sectional dispersion of volatility pressure.

## Concrete changes from the parent
1. **Replaced Parkinson volatility signal with volume-normalized VWAP-close divergence and integrated a 5-day return reversal rank.** — Parkinson volatility is prone to high-frequency noise; shifting to VWAP divergence provides a more structural interpretation of microstructure imbalance. Adding a 5-day reversal rank introduces a necessary mean-reversion mechanism that was previously missing, helping to capture liquidity-driven price corrections.
2. **Replaced raw DECAYLINEAR with a multi-scale exponential decay (EMA) and increased the persistence window.** — The previous decay window was too short, driving high turnover. Switching to a tuned EMA provides a more consistent, persistent signal that reduces execution costs while remaining responsive to market shifts.

