# Factor `5bc6d64f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44fc947e`; explore=`f26cad8d`; inspirations=`9678f328`, `b46e361e`

## Why this mutation
The parent factor exhibits high style correlation and excessive signal persistence (autocorr 0.965). By incorporating a non-linear VWAP-drift alpha and replacing the multiplicative liquidity/volatility gates with an additive, ZSCORE-based synthesis, I aim to break the style-crowding while retaining the benefits of microstructure-aware ranking.

## Insights used
- strategy_mutation[beneficial][medium]
- mechanism_expansion[fragile][high]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Replaced multiplicative gating with additive ZSCORE synthesis of trend, microstructure, and liquidity components.** — Multiplicative gating can aggressively suppress signals in regime shifts, leading to style-heavy behavior; additive combination allows balanced contributions from disparate alpha sources, reducing style_max_corr.
2. **Incorporated VWAP-drift (close vs vwap) as a microstructure alpha component.** — VWAP drift is a proven microstructure friction proxy that diversifies the factor away from pure momentum and reversal styles, addressing the high style_max_corr.
3. **Reduced EMA smoothing from 20 to 12 days to improve signal recency.** — High autocorr (0.965) indicates excessive suppression of recent information; faster processing improves the IC and Martin ratio by capturing intraday-to-daily information decay more efficiently.

