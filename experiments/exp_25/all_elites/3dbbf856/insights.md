# Factor `3dbbf856` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a4408bd`; explore=`3950e125`; inspirations=`0b6eb808`, `b5042fbc`

## Why this mutation
I am replacing the noisy, short-horizon signal with a more robust volume-price interplay mechanism, incorporating a volume-weighted price trend and a longer-term liquidity regime filter. This addresses the high turnover and low information horizon identified in the lineage, leveraging the success of the volume-price correlation signal seen in successful mutations to improve style-correlation stability and Martin ratio.

## Insights used
- The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to high turnover (90.2). Increase DECAYLINEAR to 40-60 bars to capture persistent microstructure trends and reduce costs.
- The factor ignores mean-reversion in volume. Introduce 'volume-price correlation' or 'abnormal volume' to enhance the identification of liquidity-driven price pressure signals.

## Concrete changes from the parent
1. **Replaced short-horizon reactive logic with a 60-bar volume-price conviction metric to capture structural liquidity trends.** — Short horizons lead to high churn and noisy signals. By extending the window to 60 bars using TS_CORR(ret, turnover, 60), the factor gains stability and aligns better with the T+1 execution constraint.
2. **Implemented a volume-conditioned price pressure signal using a 40-bar decay window.** — Combining price divergence (C-VWAP) with volume conviction creates a more robust signal than raw price pressure alone, and the decay window smooths volatility-induced noise in the ranking.

