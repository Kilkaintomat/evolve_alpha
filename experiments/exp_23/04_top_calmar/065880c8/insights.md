# Factor `065880c8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9dde0518`; explore=`7db99463`; inspirations=`c5f5d208`, `6605082b`

## Why this mutation
I am introducing a rolling idiosyncratic volatility penalty into the signal construction to dampen turnover from volatile, noisy names, addressing the high turnover and negative Martin ratio. Additionally, I am recalibrating the momentum decay window to 126 bars to balance persistence with responsiveness, directly acting on the observed signal saturation and turnover costs.

## Insights used
- The signal has high turnover (130.5) and low autocorrelation (0.665), penalizing net fitness. Shift momentum decay from 252 toward 63-126 days to balance persistence and responsiveness.
- Martin_recency is negative (-1.901), indicating inconsistent performance across yearly blocks. Introduce a rolling drawdown-based penalty directly into signal weighting to improve consistency.
- Beta-neutral book B2 outperforms the long-only Sharpe. Consider weighting the factor by inverse idiosyncratic volatility to explicitly favor low-volatility names that naturally improve the long-only book's risk profile.

## Concrete changes from the parent
1. **Introduced an idiosyncratic volatility-based scaling factor using the standard deviation of residual returns.** — By scaling the signal by the inverse of idiosyncratic volatility, we favor assets with stable, predictable idiosyncratic alpha, which reduces churn in the long-only book and improves the Sharpe ratio.
2. **Reduced the momentum decay window from 252 bars to 126 bars using DECAYLINEAR.** — A shorter, linear decay improves signal responsiveness to recent changes in trend, mitigating signal lag and reducing the turnover regularizer penalty by aligning the signal with market information horizons.

