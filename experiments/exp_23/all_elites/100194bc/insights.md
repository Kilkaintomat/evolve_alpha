# Factor `100194bc` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fc1ad6c8`; explore=`2bee9ca4`; inspirations=`ef50d377`, `5cd0358a`

## Why this mutation
The parent signal (Parent 1) suffered from high turnover due to excessive responsiveness in its momentum component. By extending the decay window and introducing a robust volatility-scaling filter, we reduce churn while maintaining the structural alpha derived from residual returns.

## Insights used
- High factor_autocorr_raw (0.944) and signaling turnover (43.2) suggest excessive smoothing. Reduce the DECAYLINEAR window from 60 to 20-30 to improve signal responsiveness and recency-weighted ICIR.
- Style_max_corr (0.7) is high. The signal relies heavily on residual momentum. Incorporate Amihud liquidity or Corwin-Schultz spread measures to reduce overlap with standard momentum and improve independence.
- The negative martin_recency (-2.035) indicates poor consistency across time blocks. Introduce a regime-dependent factor (e.g., multiply signal by sign of recent macro trend) to stabilize performance across market phases.

## Concrete changes from the parent
1. **Adjusted the smoothing window for the decay-linear operator and added a regime-based macro tilt.** — Reducing the decay window from 60 to 30 bars balances responsiveness with churn, while multiplying the signal by the sign of the 120-day macro slope helps the factor adapt to market regime shifts, improving consistency.
2. **Integrated a liquidity-weighted constraint using a 60-day median Amihud proxy.** — Applying a liquidity filter penalizes illiquid names that typically drive spurious turnover and noise, thereby reducing style correlation with pure momentum and improving net book quality.

