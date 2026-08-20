# Factor `50e479e0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0a9e8fa`; explore=`5dc1c0dc`; inspirations=`0d26eac4`, `9da0a560`

## Why this mutation
Increased signal responsiveness by reducing the decay horizon and integrated a volatility-adjusted overnight gap to capture microstructure anomalies. These changes address the turnover inefficiency and rigid weighting while preserving the successful residual-based mechanism.

## Insights used
- Turnover is excessive (28.4 vs target 10); autocorrelation 0.988 is slow but the signal churns. Reduce DECAYLINEAR window from 40 to 60-80 to dampen volatility and stabilize rank positions.
- Factor uses price-volume divergence (vwap_pressure) and residuals. Introduce 'overnight vs intraday' gap returns to capture microstructure anomalies distinct from the current reversal-heavy logic.
- The factor lacks calendar seasonality. Add a term for same-month or same-day-of-week returns to capture recurring liquidity patterns common in the MOEX index participants.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 120 to 80 bars and introduced a volatility-adjusted overnight gap component.** — Shortening the decay window improves reactivity to recent information, while the volatility-adjusted gap captures microstructure-specific mean reversion, diversifying the alpha beyond purely residual-based trends.
2. **Integrated a calendar seasonality term based on the current day of the week to identify recurring liquidity patterns.** — MOEX exhibits strong cyclicality; adding day-of-week signals captures predictable liquidity shifts that are orthogonal to residual price trends, improving the robustness of the ranking.

