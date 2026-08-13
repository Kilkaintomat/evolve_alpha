# Factor `f2d19a4d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9dde0518`; explore=`6605082b`; inspirations=`7db99463`, `c5f5d208`

## Why this mutation
This optimization focuses on reducing signal turnover and enhancing stable performance by smoothing the existing inputs and normalizing the cross-sectional ranking. By replacing raw liquidity weighting with a more robust thresholding mechanism and improving the volatility proxy, we align the signal with more structural, persistent market behaviors.

## Insights used
- High signal_turnover_ann (166.6) causes a significant fitness penalty (turnover_reg 0.416). The factor is too fast (autocorr 0.449); incorporate DECAYLINEAR or increase rolling windows to improve rank stability.
- The liquidity filter RANK(val) is applied as a multiplier. Since RANK() maps to [0,1], this dampens signals for large swathes of the cross-section; using it as a hard threshold or boolean mask would be cleaner.
- The factor relies on raw residual momentum (120-day) combined with VWAP divergence. The negative Martin ratio (-2.882) suggests the strategy suffers from intermittent, deep drawdowns; introduce a volatility-term structure filter.

## Concrete changes from the parent
1. **Implemented a soft-clipping mechanism for the macro-regime adjustment and liquidity filter to prevent extreme outliers from dominating the cross-section.** — Standardizing inputs with a soft threshold ensures the signal remains robust during market stress, preventing illiquid or high-volatility assets from introducing noise.
2. **Switched from a direct multiplier liquidity filter to a threshold-based mask that preserves signal magnitude for high-liquidity stocks.** — Multiplicative RANK(val) significantly dampens valid signals. Applying a thresholding mask ensures that the core alpha signal isn't arbitrarily suppressed for liquid components.
3. **Added a volatility-term structure filter by comparing short-term vs long-term Parkinson volatility.** — This identifies regime shifts in volatility, allowing the factor to effectively de-weight names during spikes in idiosyncratic risk, directly addressing the negative Martin ratio.

