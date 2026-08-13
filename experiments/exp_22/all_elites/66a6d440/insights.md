# Factor `66a6d440` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c03d8f02`; explore=`31db0be0`; inspirations=`704d4035`, `3da2e1a0`

## Why this mutation
I am synthesizing the liquidity-aware structure of the successful Parent 1 with the price-volume interplay mechanism from Parent 2, while incorporating insights regarding turnover reduction and beta-residualization. By replacing the short, noisy 3-day window with a smoother, liquidity-conditioned approach, I expect to improve the signal-to-noise ratio and reduce turnover.

## Insights used
- The factor suffers from high signal turnover (40.1). High autocorrelation (0.979) suggests it is slow, yet turnover remains high due to noisy component blending. Reduce the weight of fast components.
- The factor relies on raw returns in the reversal component. Residualize the reversal component against market returns (mkt_ret) to improve beta-neutral performance (currently 1.167 Sharpe).
- The price-volume interplay is currently limited to high/volume. Explore VWAP-pressure (close vs vwap) or abnormally high volume relative to moving averages to capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated VWAP-vs-Close divergence to capture microstructure pressure.** — VWAP divergence often signals liquidity-driven selling or buying pressure, providing a more stable signal than raw price returns. This adds a new mechanism for identifying potential reversals.
2. **Residualized reversal signal against market beta.** — By removing beta-exposure from the reversal component, we isolate stock-specific idiosyncratic returns, which historically improves the beta-neutral book's Sharpe ratio.
3. **Replaced DECAYLINEAR(20) with a shorter, non-linear smoothing approach.** — High raw autocorrelation suggests the signal is already slow; a lighter touch in smoothing allows for better responsiveness while maintaining the required turnover constraints.

