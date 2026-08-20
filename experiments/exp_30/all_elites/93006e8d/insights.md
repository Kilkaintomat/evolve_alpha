# Factor `93006e8d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3439c8da`; explore=`f0a0d89a`; inspirations=`88afc093`, `63cc1482`

## Why this mutation
The mutation combines the high-conviction microstructure signal from Parent 1 with a robust macro-conditioning mechanism derived from Inspiration 1, focusing on reducing signal turnover and style correlation. By replacing the noisy RSI ratio with a volatility-scaled VWAP divergence and applying USDRUB-trend macro modulation, the factor shifts from a fragile momentum clone to a structural, regime-aware liquidity anomaly.

## Insights used
- The signal turnover is extremely high (841.4), destroying fitness. Replace the EMA(20) with a stronger low-pass filter or use DECAYLINEAR to enforce lower signal churn.
- The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility, reducing noise in the cross-section.
- Integrate volume-price interplay by using volume-weighted returns or VWAP-deviation instead of raw close-price returns to reduce noise and improve execution stability.

## Concrete changes from the parent
1. **Introduced volatility scaling using the Parkinson Range (High/Low) to normalize the microstructure signal.** — Normalizing the signal by realized intraday volatility helps dampen noise during high-volatility regimes, leading to a more consistent and cross-sectionally stable factor ranking.
2. **Replaced simple EMA smoothing with a 60-bar DECAYLINEAR filter and incorporated a 60-bar rolling USDRUB FX trend as a structural multiplier.** — DECAYLINEAR provides a more persistent signal by assigning higher weight to recent information while preserving historical context; FX trend conditioning adds a macro-structural alpha layer that differentiates the factor from simple style clones.

