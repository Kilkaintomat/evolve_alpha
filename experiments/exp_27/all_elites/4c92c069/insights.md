# Factor `4c92c069` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a3f09a09`; explore=`988e53aa`; inspirations=`d7fb19ef`, `a43503af`

## Why this mutation
I am shifting the mechanism from high-turnover price-pressure to a macro-conditioned, volatility-normalized liquidity factor. By incorporating a macro-sensitivity layer (USDRUB correlation) and lengthening the smoothing window to 120 days, I directly address the style crowding and turnover penalties while introducing a novel structural anomaly.

## Insights used
- strategy_mutation
- turnover_reduction
- new_mechanism

## Concrete changes from the parent
1. **Replaced high-churn short-term price pressure with a macro-conditioned liquidity signal.** — Simple return-based signals are style-crowded. Conditioning on USDRUB macro sensitivity offers a structural edge that is less correlated with pure momentum.
2. **Increased signal smoothing from 40-day EMA to 120-day EMA.** — High autocorrelation and turnover indicate an over-reactive signal; longer smoothing filters noise and reduces the regularizer penalty.

