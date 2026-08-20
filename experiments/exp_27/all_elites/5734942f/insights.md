# Factor `5734942f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8865a0be`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `8db653dd`

## Why this mutation
Increased signal diversification by replacing raw return-based signals with liquidity-adjusted volume-price interplay and overnight gap decomposition. These changes act on the high style-correlation in Parent 2 and incorporate microstructure alpha to improve the beta-neutral book performance.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Decomposed returns into overnight gaps and intraday momentum, normalized by a range-based volatility proxy.** — Separating these components isolates distinct microstructure behaviors (overnight information vs. intraday price discovery), reducing the reliance on aggregate momentum and lowering style-max-correlation.
2. **Replaced static log-volume weights with a relative turnover measure (turnover divided by 20-day mean).** — Relative turnover identifies abnormal volume shocks, which are more indicative of institutional liquidity flow and signal validity than absolute trade size, improving the robustness of the liquidity-adjustment mechanism.
3. **Reduced DECAYLINEAR smoothing window from 63 to 30 bars.** — Excessive persistence (autocorr 0.968) suggests the signal was too slow to react to mean-reversion. Reducing the window improves turnover adaptability while staying within acceptable churn boundaries.

