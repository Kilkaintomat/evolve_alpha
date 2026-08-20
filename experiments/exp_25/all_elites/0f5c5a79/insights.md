# Factor `0f5c5a79` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`29172755`; explore=`3adc06e7`; inspirations=`b1dcc58a`, `233d70e0`

## Why this mutation
This evolution improves the existing Price-VWAP/Volume interplay by adding an overnight gap-reversal component to capture intraday noise and reducing turnover with a robust EMA-based smoothing. By replacing multiplicative signal interaction with additive Rank-normalized components, we prevent extreme outlier sensitivity while improving stability across diverse market regimes.

## Insights used
- mechanism_expansion
- volatility_filtering
- new_mechanism

## Concrete changes from the parent
1. **Introduced an overnight gap reversal component defined as the ratio of opening to closing prices.** — Overnight price movements often exhibit mean reversion relative to intraday trends. Incorporating this component (Open/Close ratio) adds an independent, non-correlated signal to the existing VWAP-pressure mechanism.
2. **Replaced multiplicative signal combination with an additive Rank-sum approach.** — Multiplicative interaction of signals (e.g., PricePressure * AbnormalVol) often leads to extreme skewness and sensitivity to outliers. Additive Rank-based combination ensures each signal contributes equally to the cross-sectional ordering.
3. **Added a 20-day EMA smoothing pass to the final ranking.** — Enforcing persistence through time-series smoothing reduces daily rebalancing churn, helping lower the signal turnover regularizer penalty and keeping the rank autocorrelation closer to the target 0.9.

