# Factor `1b982cbd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a104652`; explore=`c9b81930`; inspirations=`0f6e8769`, `e844ef45`

## Why this mutation
I am combining the robust microstructure signal (VWAP deviation) with the proven price-volume correlation structure while increasing look-back windows to reduce the excessive signal turnover identified in the lineage. By replacing the brittle sign-flip logic with a neutral abstention (NaN) during market stress, I expect to improve both turnover metrics and risk-adjusted returns.

## Insights used
- The current 3-day correlation window is too short; signal_turnover_ann is 96 (high), causing a large regularizer penalty. Increase correlation windows (e.g., 20) to smooth turnover and improve the RankICIR.
- The factor relies solely on high/volume correlation. Incorporate vwap-gap features (close vs vwap) to introduce structural price-volume interplay and improve the beta-neutral book (currently negative B2 PnL).
- Current signal turnover is too high (124.7). The DECAYLINEAR(10) smoothing is insufficient. Increase the decay window or use an EMA with a half-life of 20-40 days to reduce turnover.

## Concrete changes from the parent
1. **Expanded correlation and smoothing look-back windows from 3-10 days to 30-60 days to stabilize signal persistence.** — Short windows capture noise that triggers high turnover and regularizer penalties. Longer windows align with the structural information horizon of price-volume anomalies, improving the recency-weighted RankICIR.
2. **Replaced hard sign-flipping market regimes with NaN-abstention and added VWAP-deviation to the core signal.** — Hard flipping causes excessive churn, while neutrality (NaN) allows the model to avoid high-risk regimes without incurring transaction costs. Adding VWAP-deviation captures microstructure inefficiency directly.

