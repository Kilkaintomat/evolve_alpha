# Factor `897cf7ea` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6a9c5f3`; explore=`fef4f9b8`; inspirations=`1ba3e7c6`, `8f7f325a`

## Why this mutation
Used a multi-factor structural approach to improve recency-weighted metrics while reducing turnover via a stronger smoothing filter and a more robust regime-aware signal construction. This hybrid approach preserves the effective microstructure components of Parent 2 while incorporating volatility-normalized path quality to enhance performance consistency.

## Insights used
- turnover_optimization
- mechanism_introduction
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a trend-consistency filter using RSQUARE_T to replace noisy components, increasing signal quality.** — Replacing or augmenting distance-based metrics with R-squared trend consistency filters helps isolate reliable momentum, reducing the sensitivity to transient price spikes and improving the stability of the signal.
2. **Replaced multiplicative regime filters with a thresholded sign-based approach to reduce signal variance.** — Multiplicative filters can explode volatility in extreme market regimes; using a bounded or sign-based approach creates a more stable, adaptive signal that is less prone to noise in turbulent periods.
3. **Increased the DECAYLINEAR smoothing window to 60 bars and added a stronger penalty for high-turnover signals.** — To bring turnover under the 10x target, increasing the smoothing duration and penalizing high-churn components helps align the signal with the fitness harness's turnover-neutral requirements.

