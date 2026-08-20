# Factor `fbb84f6c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1daa1e2c`; explore=`ccf2a15a`; inspirations=`a9bdc3aa`, `ca78de1a`

## Why this mutation
I have enhanced the signal responsiveness by reducing the DECAYLINEAR smoothing window to 20 bars to lower turnover, and I integrated an Amihud-based liquidity factor to capture microstructure frictions. These changes address the high turnover bottleneck and low RankIC noted in the insights.

## Insights used
- signal_turnover_ann is 27.1, significantly higher than the ideal <10x for stability. Increase the smoothing EMA(20) window or use a more persistent decay to reduce daily rebalancing churn.
- Current price-based signals dominate. Incorporate liquidity-sensitive metrics like Amihud or Corwin-Schultz (using high/low price data) to capture microstructure inefficiencies, as rank_ic is currently low at 0.0088.
- The signal is too slow (factor_autocorr_raw=0.987, signal_turnover_ann=27.1). The DECAYLINEAR(60) window on the alpha creates excessive persistence, hurting fitness via turnover regularization. Reduce smoothing window length to 10-20.

## Concrete changes from the parent
1. **Reduced smoothing window length from 60 to 20 bars in DECAYLINEAR to improve signal responsiveness.** — High autocorrelation and turnover (signal_turnover_ann=27.1) indicated the signal was too slow for the current market regime; adjusting the decay window reduces lag and turnover costs.
2. **Incorporated an Amihud illiquidity factor using rank-normalized (abs(ret)/value) median over 60 days.** — Liquidity-sensitive metrics capture microstructure inefficiencies that price-only signals miss, directly addressing the low RankIC (0.0088) and adding a new mechanism for better cross-sectional discrimination.

