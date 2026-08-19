# Factor `f2d7a12a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9160d41e`; explore=`4a2f6605`; inspirations=`62137944`, `57690192`

## Why this mutation
The signal turnover was excessively high due to short smoothing windows and noisy microstructure proxies. I incorporated a 120-bar decay window, beta-neutralized the idiosyncratic return, and replaced the noisy VWAP divergence with a more robust volume-weighted price trend indicator to improve signal stability and reduce turnover penalties.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- The current factor is highly unstable (autocorr 0.833). Incorporate cross-sectional persistence by using the rank of the past signal, which often filters out noise and reduces churn in long-only book construction.
- Beta estimation at 60 bars is standard but sensitive to regime shifts. Consider using a decay-weighted beta (DECAYLINEAR) to allow for faster adaptation to market-wide risk regime changes.

## Concrete changes from the parent
1. **Increased signal smoothing from 40-bar EMA to a 120-bar DECAYLINEAR to reduce churn and transaction costs.** — High turnover metrics identified in lineage insights necessitated a more persistent smoothing mechanism. DECAYLINEAR provides a more stable, time-weighted decay profile than EMA, better suited for T+1 execution.
2. **Integrated a 120-bar REGBETA to neutralize market risk instead of relying on simple residual returns.** — The beta-neutral book performance was weak, likely due to drift in beta estimation. Using a consistent 120-bar window provides a more reliable hedge against market-wide risk regimes.
3. **Replaced simple price-VWAP divergence with a volume-weighted idiosyncratic return factor.** — Noisy microstructure proxies were contributing to instability. By combining volume trends with beta-residual returns, the factor captures more structural liquidity-aware information.

