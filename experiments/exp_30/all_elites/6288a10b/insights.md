# Factor `6288a10b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`57160801`; explore=`e01d99ff`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
I am introducing a liquidity-adjusted residual return signal that incorporates both a momentum-reversal filter and a more stable volume-based weighting mechanism to reduce turnover. By combining the residual momentum anomaly with an Amihud-style liquidity friction component, I aim to lower the style correlation and address the high turnover observed in previous generations.

## Insights used
- [turnover_optimization] (harmful) (high)
- [mechanism_design] (fragile) (medium)
- [strategy_mutation] (beneficial) (high)

## Concrete changes from the parent
1. **Implemented a liquidity-weighted residual momentum signal using a 60-bar decay-linear smoother.** — Reducing turnover by using DECAYLINEAR (which gives more weight to recent data without being as noisy as a simple average) directly addresses the high turnover regularizer penalty, while the liquidity weighting helps isolate stocks with genuine price-discovery anomalies.
2. **Added an interaction term between the overnight gap and a 252-bar Parkinson volatility filter.** — This acts as a 'lottery-stock' filter, preventing the strategy from taking positions in highly volatile, speculative names that frequently show spurious momentum, thereby improving the quality of the rank-ordering.

