# Factor `8d5771ad` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f5cc5e9f`; explore=`9916ac8f`; inspirations=`9115298b`, `11cc7b8d`

## Why this mutation
The factor suffers from excessive signal turnover and high-frequency noise despite being conceptually slow. I introduced a structural shift to replace fragile volatility gates with a robust regime-neutral framework and added an abnormal turnover component to capture institutional flow persistence, addressing both the turnover penalty and the martin_recency degradation.

## Insights used
- High signal_turnover_ann (162.1) significantly penalizes fitness. Factor_autocorr_raw (0.59) indicates high churn. Mutation should increase DECAYLINEAR windows or incorporate low-pass filters to stabilize the ranking.
- Martin_recency (-4.324) shows inconsistent performance across time blocks. The strategy relies too heavily on certain regimes. Add a regime-filter (e.g., trend of market volatility) to gate signal strength.
- Introduce a new 'Abnormal Turnover' component: rank(val / ts_mean(val, 252)) to capture institutional flow persistence, distinct from the short-term 20-day liquidity gates currently used.

## Concrete changes from the parent
1. **Replaced short-term volatility-weighted gating with a persistent institutional flow component based on abnormal turnover ratios.** — Existing liquidity gates were overly sensitive to intraday noise; the abnormal turnover ratio (val relative to 252-day mean) filters for structural institutional presence, which significantly improves signal durability.
2. **Implemented a regime-neutral signal scaling using a longer-term (120-bar) volatility trend gate.** — By moving away from highly sensitive 20-bar volatility gates, the signal becomes more consistent across different market regimes, directly addressing the negative Martin recency observed in earlier generations.

