# Factor `11cc7b8d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`49bf367d`; explore=`e90a4649`; inspirations=`d32b8de0`, `b1ac8588`

## Why this mutation
The mutation addresses high signal turnover by replacing the 5-day reversal with a 20-day mean-reversion, reducing execution cost sensitivity. It also incorporates a structural volatility-weighted trend component to anchor performance across regimes and improve the recency-corrected Martin ratio.

## Insights used
- [strategy_mutation][beneficial][medium]: Current momentum (DECAYLINEAR, 40) is too fast for the MOEX environment's liquidity. Introduce long-term path quality metrics like trend R^2 or volatility term structure to anchor the signal.
- [strategy_mutation][fragile][medium]: The factor currently uses a 5-day return reversal. Given the 3bp execution cost, this is likely generating negative net alpha due to high churn. Swap to a 10-20 day window for lower turnover.

## Concrete changes from the parent
1. **Extended the reversal window from 5 to 20 days and replaced EMA smoothing with a longer decay parameter.** — Short-term signals on MOEX were being eroded by the 3bp execution costs; lengthening the window improves net alpha capture by focusing on lower-frequency, more persistent reversals.
2. **Integrated a 120-day Parkinson range volatility scalar for regime-dependent signal dampening.** — High volatility periods were driving drawdown issues; normalizing the signal by a long-term volatility proxy helps maintain stable exposure during market turbulence.

