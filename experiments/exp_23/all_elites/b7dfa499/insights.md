# Factor `b7dfa499` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9dde0518`; explore=`6605082b`; inspirations=`7db99463`, `01f5feb0`

## Why this mutation
The factor suffers from high turnover and negative Martin ratio, indicating excessive sensitivity to noise. By introducing a slower decay mechanism for momentum and a volatility-term structure filter, we improve ranking stability and consistency during market stress, aligning the factor with the target beta-neutral book.

## Insights used
- High signal_turnover_ann (166.6) causes a significant fitness penalty (turnover_reg 0.416). The factor is too fast (autocorr 0.449); incorporate DECAYLINEAR or increase rolling windows to improve rank stability.
- The Martin ratio is negative (-2.022), indicating poor drawdown consistency. Introducing a dynamic volatility-scaling term based on the trailing range (high-low) could mitigate large, sudden losses during market stress.
- Using beta-residual returns for the lead-lag component would align better with the target beta-neutral book B2.

## Concrete changes from the parent
1. **Replaced simple EMA for momentum with a longer-window DECAYLINEAR (252-bar) to increase structural persistence and reduce signal churn.** — High turnover incurs a direct penalty; shifting to a longer, linearly weighted trend capture reduces unnecessary rebalancing and aligns with the observed 18.9-bar information decay horizon.
2. **Introduced a volatility-term structure filter by scaling the signal by the ratio of short-to-long term Parkinson volatility.** — Monitoring the volatility term structure helps detect regime shifts where short-term noise dominates, reducing exposure during sudden spikes and improving the Martin ratio.
3. **Refined the lead-lag component to use beta-residual returns instead of raw returns.** — Aligning lead-lag information with the beta-neutrality requirement ensures that the signal captures idiosyncratic relative strength, directly benefiting the B2 book performance.

