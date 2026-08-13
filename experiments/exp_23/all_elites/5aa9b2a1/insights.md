# Factor `5aa9b2a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3922b5de`; explore=`8a2b5977`; inspirations=`adc74e75`, `43f157c5`

## Why this mutation
The factor incorporates an overnight gap component and replaces simple return volatility with Parkinson's high-low range to capture microstructure inefficiencies. Smoothing the final signal with a 30-day DECAYLINEAR window balances responsiveness with the need for lower signal turnover as requested.

## Insights used
- strategy_mutation
- mechanism_expansion
- liquidity_optimization

## Concrete changes from the parent
1. **Incorporated microstructure-aware features including overnight gaps and Parkinson range volatility.** — Overnight gaps (open vs. close) and high-low range volatility (Parkinson) better capture intraday microstructure frictions compared to standard daily price returns, leading to more robust alpha signals.
2. **Adjusted the DECAYLINEAR smoothing window to 30 days.** — The previous 60-day window was excessively smooth (autocorr ~0.99), while the 20-day window was too noisy. 30 days provides a balanced horizon for signal persistence and turnover reduction.

