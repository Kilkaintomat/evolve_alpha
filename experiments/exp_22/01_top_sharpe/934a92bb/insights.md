# Factor `934a92bb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b452be60`; explore=`963d7276`; inspirations=`fcb96177`, `db9e0467`

## Why this mutation
The factor currently suffers from extremely high signal turnover (157.1). I have introduced a WMA_CN smoothing on the final raw signal and expanded internal lookback windows to stabilize the signal, specifically targeting the turnover regularizer improvement while retaining the successful macro-conditioned momentum mechanism.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented final signal smoothing using WMA_CN(20) to reduce signal churn.** — High annual turnover was significantly penalizing fitness. By applying a weighted moving average to the composite raw signal before the final cross-sectional rank, we create persistent signals that reduce trade frequency without sacrificing the alpha signal.
2. **Expanded lookback windows for trend and volatility components to 252 days.** — Previous 120-day windows were too noisy and contributed to high autocorrelation turnover. Extending these to 252 days aligns with the long-term nature of the macro-regime signals, improving overall rank stability.
3. **Introduced liquidity-weighted gap signal using volume context.** — Scaling the gap component by relative volume (value / TS_MEAN(value, 20)) ensures that overnight gaps are only prioritized when backed by institutional activity, reducing the impact of low-volume noise.

