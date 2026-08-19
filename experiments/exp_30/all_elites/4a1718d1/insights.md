# Factor `4a1718d1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63cc1482`; explore=`a9afc4a3`; inspirations=`88afc093`, `57160801`

## Why this mutation
I am addressing the harmful signal instability of the previous generation by incorporating a regime-aware liquidity filter and a smoothed overnight gap mechanism. By normalizing the overnight gap with a rolling volume-weighted volatility and conditioning it on a macro-trend (USDRUB), the factor stabilizes its signal-to-noise ratio and reduces excessive turnover.

## Insights used
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][fragile][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a regime-aware volatility denominator for the overnight gap, utilizing a 60-bar rolling standard deviation of daily moves.** — Normalizing the overnight gap by a volatility measure rather than raw intraday returns prevents extreme outliers during quiet sessions and ensures the factor scales proportionally to market risk.
2. **Implemented a macro-tilt factor by interacting the overnight gap ratio with the 60-bar trend of USDRUB.** — Conditioning firm-specific overnight sentiment on the broader currency regime helps isolate firm-specific information from systematic macro-FX shocks, which often drive Russian market gaps.
3. **Increased EMA smoothing window to 60 bars to stabilize signal ranks.** — Extending the smoothing window directly addresses the high turnover observed in previous iterations, ensuring the ranking remains persistent over the required T+1 execution horizon.

