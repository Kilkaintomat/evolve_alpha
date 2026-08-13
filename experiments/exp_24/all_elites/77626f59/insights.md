# Factor `77626f59` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`458cd1b3`; explore=`2286e69f`; inspirations=`1a3ad880`, `926bd9cd`

## Why this mutation
The signal turnover is currently 34.1, far above the target of 10. I am replacing the volatile gap signal with a more robust cross-sectional lead-lag factor based on IMOEX returns and significantly lengthening the smoothing windows to force stability, while also using a SIGN-based conditional on residual returns to improve the directional edge.

## Insights used
- The signal_turnover_ann is 34.1, much higher than the target <10. The decay windows (200/60) are insufficient to dampen daily noise. Increase decay windows or apply stronger rank-based smoothing.
- Combine Amihud ratio with a volume-volatility interaction (e.g., volume/TS_STD(ret)). Current liquidity penalty is static; dynamic interactions better capture liquidity shocks that drive short-term price discovery.
- Introduce a cross-sectional lead-lag factor by correlating stock returns with lagged IMOEX returns (mkt_ret.shift(1)). This addresses the stale information flow often exploited in the MOEX liquidity profile.

## Concrete changes from the parent
1. **Replaced volatile gap signal with a cross-sectional lead-lag factor and increased decay windows.** — High turnover was driven by short-term gap signals and insufficient signal smoothing; increasing decay windows to 252 bars forces longer-term conviction and penalizes churn.
2. **Implemented dynamic liquidity-volatility interaction penalty.** — Replacing static Amihud penalties with volume/volatility dynamics better models the actual cost of liquidity during stress events, improving the quality of the selected names.

