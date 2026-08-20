# Factor `2c3abb49` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6657308a`; explore=`20a3793c`; inspirations=`cc7bf032`, `a71762e7`

## Why this mutation
This model integrates the structural price-volume insights from Parent 2 with the momentum stability of Parent 1, utilizing a longer 21-day window to reduce turnover and improve RankIC persistence. By incorporating VWAP-to-Close deviation, it captures price pressure anomalies beyond simple H/V correlation, improving both signal quality and risk-adjusted returns.

## Insights used
- The current IMAX10 factor has high turnover (signal_turnover_ann=117.5) and low rank autocorrelation. Introduce a decay function (e.g., DECAYLINEAR) to smooth the signal and reduce turnover regularizer impact.
- The factor ignores 'vwap' and 'turnover' ratios. Incorporating VWAP-to-close deviation could provide a more robust proxy for intraday price pressure than H/V correlation alone.
- Increasing the window to 10 or 21 days may improve the RankIC by capturing more structural price-volume relationships rather than microstructure anomalies.

## Concrete changes from the parent
1. **Implemented a dual-component alpha combining price-volume correlation (TS_CORR) and VWAP pressure (close/vwap - 1).** — This change diversifies the signal mechanism by blending historical price-volume relationship with immediate intraday price pressure, which helps in capturing liquidity-driven alpha while maintaining a broader structural perspective.
2. **Increased the observation window to 21 bars and applied DECAYLINEAR for signal smoothing.** — Extending the window to 21 bars (approximately one trading month) reduces sensitivity to daily microstructure noise and improves signal stability, which directly lowers the turnover regularizer penalty and improves long-term RankIC.

