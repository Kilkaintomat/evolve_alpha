# Factor `ad79d52d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`54aa56bb`; explore=`6d411e1d`; inspirations=`7f4d7f07`, `3560185a`

## Why this mutation
I am replacing the overly noisy WMA_CN persistence gate (which caused high turnover) with a more standard decay-based smoothing and introducing a cross-sectional liquidity-beta sensitivity measure. These changes directly address the high turnover regularizer while maintaining the structural integrity of the residual-momentum and microstructure-drift mechanisms.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the volatile WMA_CN smoothing with a robust DECAYLINEAR(60) persistence filter.** — The WMA_CN gate was identified as a source of high signal turnover (61.4). Moving to DECAYLINEAR(60) aligns with established information horizons and lowers the turnover penalty, improving net fitness.
2. **Introduced a liquidity-beta sensitivity factor by calculating the correlation of security returns with market-wide Amihud liquidity shocks.** — The original alpha lacked an explicit liquidity-risk mechanism. By conditioning the signal on sensitivity to market-wide liquidity shocks, we capture a risk-premium anomaly that diversifies the alpha further from pure momentum.

