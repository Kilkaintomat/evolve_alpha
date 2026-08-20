# Factor `9170e4ad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7def41d8`; explore=`d4c3c87e`; inspirations=`f0519a21`, `31322f36`

## Why this mutation
I am replacing the overly rigid, high-latency 300-day EMA with a more responsive 60-day EMA to reduce the lag in anomaly capture. I am also replacing the incorrect residualization formula with a standard market-residualization approach and integrating a volatility-regime adjustment to manage risk more effectively.

## Insights used
- The current alpha uses a heavy 300-day EMA, resulting in extremely high rank autocorrelation (0.998). While this minimizes turnover, it leads to a very slow information decay (ic_decay_horizon_raw 2.4).
- The beta-neutralization step (resid_alpha = raw_signal - beta.shift(1) * mkt_ret) is likely mathematically incorrect as it subtracts a return value from an alpha signal. Use market-neutral rank-standardization instead.
- MDD is currently 0.51, suggesting the strategy captures high volatility or tail risk. Incorporate a volatility-adjustment mechanism like Parkinson's range to modulate signal strength.

## Concrete changes from the parent
1. **Reduced smoothing latency by replacing the 300-day EMA with a 60-day EMA to improve signal responsiveness.** — High-latency smoothing results in persistent rank autocorrelation that suppresses alpha decay, preventing the strategy from adapting to price regime shifts.
2. **Corrected residualization by using rank-standardized market-neutralization instead of raw return subtraction.** — Subtracting raw returns directly from an alpha rank signal shifts the distribution improperly; neutralising the cross-sectional rank preserves the intended factor ordering.
3. **Added Parkinson-range volatility normalization to the alpha signal.** — Scaling by local volatility reduces exposure to high-noise regimes where microstructure signals (like intraday gaps) are unreliable.

