# Factor `0c0a49b5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0a29ef8a`; explore=`baec2f44`; inspirations=`59f63c06`, `9e3f0d53`

## Why this mutation
I am shifting the mechanism from high-frequency intraday noise to a slower, path-dependent liquidity-adjusted trend metric. By incorporating a 60-day window and residualizing returns against the market, I address the turnover penalty and negative beta-neutral performance identified in the lineage.

## Insights used
- The current factor relies on simple intraday price-volume pressure (GTJA#111). While style_max_corr is low (0.039), the signal_turnover_ann is too high (203.5), causing a massive turnover penalty. Replace intraday pressure with longer-horizon liquidity-beta interactions.
- Factor autocorrelation (0.314) is low, leading to excessive daily reshuffling. The turnover regularizer (0.509) significantly drags fitness. Shift to a slower mechanism using decaying averages over 20-60 bars to reduce signal churn.
- B2_net_pnl (-0.1799) is negative, indicating the factor fails to capture non-market risk-adjusted returns effectively. Incorporate residualizing against IMOEX returns using REGBETA to isolate idiosyncratic alpha.

## Concrete changes from the parent
1. **Implemented a residualized 60-day price-volume trend divergence metric using REGBETA to remove market exposure.** — Residualizing against IMOEX using REGBETA directly addresses the negative B2_net_pnl by ensuring the signal captures idiosyncratic, rather than market-driven, performance.
2. **Replaced short-term SMA windows (4, 11) with a single 60-day decaying trend component.** — Expanding the time horizon to 60 days reduces daily signal noise and turnover, directly mitigating the turnover regularizer penalty observed in the parents.

