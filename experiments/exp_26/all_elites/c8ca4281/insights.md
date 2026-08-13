# Factor `c8ca4281` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3311ee17`; explore=`6a7b2efe`; inspirations=`7f4d7f07`, `046150f1`

## Why this mutation
The signal suffers from high turnover and inconsistent performance (martin_recency). By extending the decay, adding a regime filter based on market volatility, and using a logistic activation for liquidity tilts, we aim to stabilize the ranking and reduce the churn penalty.

## Insights used
- High signal_turnover_ann (103.7) significantly drags down fitness via turnover_reg. The current signal uses DECAYLINEAR(180) but still exhibits high churn. Increase decay window to 250+ or use EMA to slow signal.
- The martin_recency (-1.436) is poor, indicating inconsistent performance across blocks. Implement a volatility-regime filter (e.g., TS_STD(mkt) threshold) to abstain from trading during high-market-stress regimes.

## Concrete changes from the parent
1. **Increased the primary smoothing window from DECAYLINEAR(180) to DECAYLINEAR(252).** — Extending the signal horizon directly addresses the high turnover penalty by enforcing a longer memory, which historically stabilizes the factor against micro-noise.
2. **Added a market-state filter using a threshold on TS_STD(mkt_ret, 20).** — This acts as a risk-off gate during periods of high market volatility, preventing the model from trading in regimes where signal-to-noise ratios are typically degraded.
3. **Replaced linear liquidity tilt with a logistic activation function.** — Using a logistic function on Amihud metrics allows for non-linear weighting, preventing extreme outlier damping while better distinguishing between liquid and illiquid regimes.

