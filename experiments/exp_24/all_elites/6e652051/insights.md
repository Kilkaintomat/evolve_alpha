# Factor `6e652051` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9739acdd`; explore=`1e2dc28e`; inspirations=`387ab1af`, `f7f7e417`

## Why this mutation
I am combining price-volume microstructure insights with a longer-horizon decay mechanism to stabilize turnover while maintaining signal strength. By integrating a VWAP-to-Close deviation normalized by rolling volatility, I target the microstructure mispricing while mitigating the high-turnover failure identified in existing lineage.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- The factor has high turnover (209.3) and low autocorrelation (0.45), wasting performance on costs. Introduce a DECAYLINEAR smoothing to reduce churn and increase rank autocorrelation toward 0.9.
- The factor ignores market-residualization. Subtract beta-weighted market returns (REGBETA) to isolate stock-specific skill, addressing the negative b2_net_pnl and b2_sharpe performance.

## Concrete changes from the parent
1. **Integrated a VWAP-to-Close price deviation signal smoothed via DECAYLINEAR to improve information horizon.** — This targets price-volume microstructure frictions rather than raw price trends, reducing style overlap with standard momentum while providing a more stable, slower-churn signal.
2. **Added a market-residualization step using REGBETA to isolate idiosyncratic alpha.** — This directly addresses the poor beta-neutral performance observed in the lineage by removing market-driven noise from the raw signal.

