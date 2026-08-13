# Factor `c4489eae` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`687dfccb`; explore=`4eecc7f6`; inspirations=`98ee55d0`, `c01f37c0`

## Why this mutation
I am replacing the overly slow 60-day EMA and unstable volatility adjustment with a faster 10-day decay framework and a robust turnover-normalized microstructure signal. This change targets the identified high-autocorrelation and instability issues, aiming to improve signal responsiveness while maintaining liquidity awareness.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Reduced signal smoothing window from 60 days to 10 days using DECAYLINEAR to improve responsiveness and reduce lag.** — The 60-day window was creating excessive inertia (autocorr=0.995). Faster decay allows the factor to adapt to regime shifts more quickly, improving IC-related metrics.
2. **Replaced the additive volatility adjustment (ZSCORE(vol_smooth) + 1.0) with a multiplicative inverse-volatility weight (1 / (1 + vol_smooth)).** — Mathematical instability in the additive ZSCORE approach was suppressing signal variance; a simple multiplicative scaling ensures that periods of high volatility dampen the signal more predictably.
3. **Added macro-conditioning by multiplying the final signal by the sign of the 20-day trend in USDRUB.** — Integrating macro-regime context (USDRUB trend) leverages the beneficial insight to capture directional dependencies in the liquidity signal, enhancing signal persistence across regimes.

