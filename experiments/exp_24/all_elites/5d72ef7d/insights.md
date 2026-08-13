# Factor `5d72ef7d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d005baa9`; explore=`fd62151c`; inspirations=`2aedce5a`, `a4b538c2`

## Why this mutation
To address the high style_max_corr (0.94) and improve turnover efficiency, I am replacing the standard gap/Amihud mechanism with an abnormal volume-conditioned reversal factor. This approach targets liquidity constraints directly while incorporating a macro-regime trigger (USDRUB trend) to ensure the signal is not just another momentum clone.

## Insights used
- style_convergence
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Replaced standard Amihud/Gap components with abnormal volume ratio (current volume vs 60-day average) multiplied by return-sign.** — Targets liquidity-constrained reversals instead of raw Amihud, which reduces style correlation by focusing on relative volume anomalies.
2. **Integrated a macro-regime trigger based on 20-day USDRUB trend to scale the cross-sectional signal.** — Introduces a non-momentum risk factor that conditions the alpha signal on broad market macro-context, helping to differentiate from pure style clones.
3. **Reduced smoothing window (DECAYLINEAR) and added volatility-of-volatility (Parkinson range) scaling using a 10-day window.** — Sharpens the signal sensitivity to recent volatility regimes, improving the recency-weighted RankICIR and correcting for the overly slow turnover observed.

