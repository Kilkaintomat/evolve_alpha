# Factor `591f0eb9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a73163fe`; explore=`bff8937f`; inspirations=`a95cbf3b`, `591eb67a`

## Why this mutation
I am introducing a multi-lookback momentum blend and a volatility-scaled overnight gap to diversify the signal away from the rigid 120-day trend. By integrating a dynamic vol-dampener using 252-day volatility, I aim to stabilize the cross-sectional ranking and improve signal recency, addressing the high factor_autocorr_raw and poor martin_recency metrics.

## Insights used
- The signal has high turnover (139.2) and low autocorrelation (0.747), penalizing fitness. Strategy should emphasize longer-horizon features over microstructure noise to reduce churn.
- Current residual momentum uses a 60-day window. Introduce a multi-lookback momentum blend (e.g., 20d and 126d) to capture both short-term momentum and long-term trend persistence.
- The factor lacks calendar or macro-regime conditioning. Integrate USDRUB or oil (brent) correlation as a conditional multiplier to adapt to MOEX-specific macro regimes.

## Concrete changes from the parent
1. **Multi-lookback residual momentum blend: Replaced single 60-day trend with a weighted average of 21-day and 126-day momentum components.** — Combining different lookback periods captures both fast-moving momentum and persistent long-term trends, which increases the information content of the signal while reducing sensitivity to specific noise windows.
2. **Macro-regime conditioning: Multiplied the entire signal by the trailing 20-day trend of USDRUB.** — This acts as a regime filter, forcing the factor to align with the dominant macro trend of the ruble, which is a major driver of MOEX security performance.
3. **Robust volatility dampener: Replaced Parkinson-based EMA(60) with trailing 252-day realized volatility.** — Longer-term realized volatility provides a more stable denominator for signal scaling, reducing churn and creating a more robust risk-controlled factor.

