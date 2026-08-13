# Factor `05338137` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d32b8de0`; explore=`c710e37a`; inspirations=`43c3d133`, `e90a4649`

## Why this mutation
The current factor suffers from extreme signal turnover (262.9) and high style correlation. I am introducing a dual-mechanism approach that separates the high-churn microstructure signal from a slow-moving macro-conditioned momentum component, utilizing Parkinson volatility normalized by trend R^2 to enforce robustness, and replacing the noisy gap signal with a trend-relative liquidity interaction.

## Insights used
- The signal_turnover_ann is 55.8, causing a 0.139 drag on fitness. Increase DECAYLINEAR windows from 120 to 250 to reduce churn and improve rank_icir.
- The regime_adjustment via FX volatility shows poor recency performance (martin_recency: -2.877). Replace USDRUB volatility with brent-oil price trend as a macro-conditioned tilt.
- Parkinson volatility (120-day) is ineffective for scaling. Use Corwin-Schultz spread estimation from high/low to capture microstructure-driven risk adjustments.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread estimator to replace Parkinson range for risk normalization.** — Corwin-Schultz provides a more direct proxy for bid-ask spreads and liquidity risk than mere range volatility, which improves the precision of signal scaling in illiquid names.
2. **Replaced USDRUB volatility adjustment with a Brent-oil price trend interaction.** — Brent oil prices provide a structural macro anchor for the Russian market, which is more relevant for regime-switching than currency volatility, helping to stabilize performance across long-term regimes.
3. **Increased decay windows for residual momentum from 120/180 to 250 bars.** — Extending the decay window acts as a natural low-pass filter, reducing high-frequency noise and turnover while focusing on long-term idiosyncratic persistent alpha.

