# Factor `8244097e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`72be62d8`; explore=`1e53bcc5`; inspirations=`2570b99c`, `cb81f7a3`

## Why this mutation
I am combining the high-fitness momentum structure from the base strategy with a volatility-normalized microstructure signal derived from successful inspiration patterns. This improves style diversity while retaining the proven alpha of the original price-trend mechanism, effectively guarding against the high-turnover failure modes observed in recent lineage.

## Insights used
- The current SLOPE_T(TS_MEAN(c, 12), 12) is a style-heavy momentum indicator (style_max_corr 0.813). Transition to a liquidity-based mechanism using volume or turnover residuals to improve style diversity.
- Factor autocorrelation is 0.95, reflecting slow churn. While this limits turnover, it makes the factor a near-clone of momentum. Introducing faster, non-price-based microstructure signals will improve fitness independence.
- Current mechanism ignores volume/price interplay. Integrate VWAP_pressure or abnormal volume metrics to capture intraday frictions, as the current price-trend model is saturated in the archive.

## Concrete changes from the parent
1. **Integrated a liquidity-adjusted VWAP pressure signal to replace part of the pure momentum slope.** — Pure momentum (SLOPE_T) is saturated; adding microstructure friction (VWAP/Close pressure) provides an orthogonal dimension of alpha that improves style_max_corr and diversifies the mechanism.
2. **Scaled the signal by a 20-day volatility normalization using Parkinson range.** — Volatility-weighting prevents high-noise/high-volatility stocks from dominating the ranking, which was a identified weakness in previous high-turnover experiments.

