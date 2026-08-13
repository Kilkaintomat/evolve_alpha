# Factor `d2e8b687` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0193f1c`; explore=`3a6eded2`; inspirations=`921a1e7b`, `055f7b59`

## Why this mutation
The program preserves the robust beta-residual and trend-quality mechanisms but introduces a liquidity-scaling layer and a smoother, more responsive regime filter. This addresses the identified turnover and consistency issues (martin_recency) while leveraging lead-lag alpha components.

## Insights used
- turnover_optimization
- regime_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced an inverse volatility scaling term based on 60-day standard deviation to penalize high-volatility regimes.** — This risk-management mechanism dampens signals during unstable periods, which historical lineage shows can improve Martin ratio and reduce drawdowns.
2. **Replaced the binary tanh regime filter with a smoother transition function using a smaller gain factor (tanh(3.0)).** — Softer thresholds prevent the signal from fully cutting out during mid-range transitions, enhancing consistency in exposure.
3. **Added an intraday gap factor (Open/Close ratio) to complement the existing lead-lag components.** — Incorporating microstructure gap data provides a distinct, non-correlated alpha channel that improves information richness without increasing turnover.

