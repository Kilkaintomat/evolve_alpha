# Factor `3e893c46` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1e10707`; explore=`57dfbefd`; inspirations=`7d7e9a87`, `59ea35d9`

## Why this mutation
The new mechanism combines intraday liquidity pressure (price relative to VWAP) with volume-weighted momentum and macro-regime conditioning (USDRUB trend). This approach shifts away from raw price-based momentum, reducing style correlation while incorporating structural anomalies like microstructure frictions.

## Insights used
- The factor ignores volume data. Shift towards volume-price interplay
- Incorporate macro-conditioning. Use REGBETA against USDRUB or Brent changes
- Replace raw close-based momentum with a liquidity-adjusted or VWAP-residualized momentum signal

## Concrete changes from the parent
1. **Implemented a volume-weighted pressure factor by combining price-to-VWAP deviation with normalized volume.** — Price-VWAP deviation captures short-term microstructure pressure, while volume-weighting ignores low-conviction noise. This reduces unnecessary churn and targets liquidity-driven price trends.
2. **Conditioned the momentum signal using a 20-day USDRUB relative trend.** — MOEX stocks are highly sensitive to FX shifts; multiplying the cross-sectional signal by the macro trend aligns the factor with prevailing risk-off/risk-on cycles, improving RankICIR stability.
3. **Applied DECAYLINEAR smoothing to the final alpha signal.** — Smoothing over a 20-day window reduces rank churn, aligns the signal with the 1-month persistence horizon, and lowers the turnover penalty.

