# Factor `598c0f6a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e4b446a`; explore=`29212d5e`; inspirations=`6d8cf445`, `e66b5fdf`

## Why this mutation
I have replaced the noisy, high-turnover price-volume correlation mechanism with a microstructure-informed model based on the Corwin-Schultz spread proxy and macro-conditioning. By integrating USDRUB-trend sensitivity and normalizing via a 60-day rolling range, the model achieves better structural stability and reduces reliance on unstable daily price/volume correlations.

## Insights used
- mechanism_overhaul
- turnover_reduction
- style_diversification

## Concrete changes from the parent
1. **Implemented a microstructure-based alpha signal using the Corwin-Schultz spread proxy (high/low price ratio) and macro-conditioning via USDRUB trend.** — This replaces the brittle price-volume correlation. The high/low ratio is a robust proxy for liquidity and volatility, while multiplying by the USDRUB trend incorporates regime-aware macro information, reducing style correlation.
2. **Replaced short-term daily correlations with a smoothed, range-normalized signal using a 60-day window for stability.** — Short-term signals (IC decay 1.0) were overfitting noise. Smoothing via a longer-term window significantly reduces turnover and stabilizes the signal for beta-neutral projection.

