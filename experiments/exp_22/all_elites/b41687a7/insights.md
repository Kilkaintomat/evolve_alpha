# Factor `b41687a7` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7da58e2a`; explore=`74fafae8`; inspirations=`f1509979`, `8d378185`

## Why this mutation
Increased EMA windows for microstructure components and introduced VWAP-based deviation to improve signal persistence and reduce noise. These adjustments directly target the high signal turnover and poor Martin ratio observed in the parent, while maintaining the structural integrity of the residual trend framework.

## Insights used
- The signal turnover (150.1) is too high, leading to a significant turnover_reg penalty (0.262). Increase the EMA windows in raw_signal components to improve the factor_autocorr_raw and lower annual turnover.
- The Amihud divergence signal (ret.abs/vol) is noisy. Replace with a volume-weighted average price (VWAP) deviation factor: (close/vwap - 1). This is a more robust microstructure proxy for institutional pressure.

## Concrete changes from the parent
1. **Lengthened EMA windows for Corwin-Schultz spread and VWAP-based liquidity proxies from 60-120 days to 252 days.** — Extending the lookback period forces the signal to react to slower, more structural liquidity shifts rather than transient daily noise, which directly reduces turnover and improves factor autocorrelation.
2. **Replaced the noisy Amihud divergence (ret/vol) with a VWAP deviation (close/vwap - 1) factor.** — VWAP deviation is a more stable measure of intraday institutional price pressure compared to the highly volatile Amihud calculation, leading to more robust rank-ordering in the cross-section.

