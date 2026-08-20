# Factor `508e15e9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0684924`; explore=`59ea35d9`; inspirations=`7d7e9a87`, `85385215`

## Why this mutation
The refined strategy replaces high-frequency price signals with a regime-conditioned, volatility-adjusted cross-sectional mechanism. By integrating Parkinson range volatility and a macro-trend filter (USDRUB), we improve signal persistence and align with structural alpha decay objectives to reduce turnover and enhance RankIC stability.

## Insights used
- [strategy_mutation][beneficial][medium]
- [mechanism_design][fragile][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Implemented a regime-conditioned volatility-adjusted alpha by normalizing price-volume interplay with the Parkinson range.** — Normalizing by range volatility (High-Low) makes the alpha more robust to market noise and regime shifts, while the USDRUB trend conditioning provides structural macro-alignment to improve B2 book performance.
2. **Extended smoothing windows and introduced EMA-based decay for signal persistence.** — Increasing the memory of the smoothed signal reduces daily churn and aligns with library goals for slow, high-autocorrelation signals, effectively minimizing the turnover penalty.

