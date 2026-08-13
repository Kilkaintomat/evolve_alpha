# Factor `d000a747` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`66798ee6`; explore=`b258a163`; inspirations=`3e2c0f94`, `227e3649`

## Why this mutation
I integrated an overnight return component to address the identified gap-inefficiency in MOEX and sharpened the signal tails using a non-linear transformation to improve RankIC without increasing turnover. I also replaced the rigid 20-bar volatility window with a more reactive 10-bar window to improve risk-adjusted consistency (Martin ratio).

## Insights used
- strategy_mutation
- turnover_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Integrated overnight gap return (open/close) as an additive alpha component.** — The overnight return is a structural inefficiency in the MOEX market; adding this component captures information that the previous trend-only signal missed, thereby enhancing the factor's independent alpha source.
2. **Applied a non-linear SIGNEDPOWER(..., 2) transformation to the combined signal.** — Sharpening the signal tails emphasizes high-conviction names, which improves the RankIC by intensifying the contrast between top and bottom-ranked stocks without altering the underlying signal's turnover characteristics.
3. **Reduced Parkinson volatility normalization window from 20 to 10 bars.** — A more reactive volatility adjustment better captures recent shifts in market stress, which helps in penalizing lottery-like stocks more effectively and stabilizes the drawdown profile.

