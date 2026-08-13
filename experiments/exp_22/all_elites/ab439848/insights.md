# Factor `ab439848` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17461277`; explore=`6e96a7c1`; inspirations=`e1d7e2b5`, `a8dac2d4`

## Why this mutation
This mutation preserves the structural strengths of the previous momentum-liquidity composite while introducing a regime-aware adaptive trend and a lower-turnover signal smoothing mechanism. By incorporating a volatility-adjusted scaling for trend components and a more robust WMA-based smoothing, we aim to improve RankIC stability and lower the signal_turnover_ann, addressing the identified high autocorrelation and inconsistent return profiles.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_reduction][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented adaptive weighting for trend components using sign-consistency, replacing static linear blending.** — Static weights often fail to adapt to regime changes; by weighting the fast (63d) and slow (252d) trends based on their recent sign consistency, the signal becomes more robust to shifting market conditions and improves ICIR.
2. **Replaced the high-churn DECAYLINEAR(20) smoothing with a slower Weighted Moving Average (WMA) and increased the lookback window.** — Aggressive smoothing was generating excess signal churn (59.7 annual turnover). By using a multi-period WMA, we allow the signal to persist longer, reducing transaction costs and improving the net_pnl while maintaining cross-sectional rank integrity.

