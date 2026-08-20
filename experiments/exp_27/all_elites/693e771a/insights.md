# Factor `693e771a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5bfdf648`; explore=`da8195dc`; inspirations=`a85a3af2`, `a8cfd831`

## Why this mutation
The prior factors suffered from high turnover and noise due to overly complex, heterogeneous signals. I replaced these with a single, robust liquidity-informed microstructure mechanism (Amihud-style) conditioned on Brent Crude trends to provide structural market context, addressing the poor beta-neutral performance observed in the parents.

## Insights used
- Current mechanism (Aroon-like price range) has low RankIC (0.01) and high turnover (107). Replace the range-based indicator with a volume-price correlation or VWAP-deviation metric to reduce turnover and increase signal persistence.
- Introduce a macro-conditioned tilt, as the beta-neutral book B2 is underperforming (-0.16 net_pnl). Incorporate correlation with USDRUB or Brent trends to better account for MOEX market context.
- Signal turnover is 107, causing a 0.268 penalty. The 10-bar window is too reactive. Increase the window size (e.g., 20-60) or apply EMA smoothing to the signal to decrease autocorrelation and turnover.

## Concrete changes from the parent
1. **Implemented a liquidity-based anomaly using Amihud-style return-to-volume ratio smoothed over a longer window (60 bars).** — This replaces the high-turnover range indicators of the parent. The longer 60-bar window provides higher persistence and lower turnover, which directly addresses the penalty identified in the lineage.
2. **Applied a Brent crude oil price trend-following filter to the liquidity signal.** — Incorporating exogenous macro factors like Brent provides the structural context missing in the previous pure-equity signals, helping stabilize returns across different market regimes.

