# Factor `33acd7aa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`286ad8c7`; explore=`cc44f498`; inspirations=`9b6f20b7`, `1539c8ca`

## Why this mutation
The current factor suffers from high style correlation and excessive turnover, likely due to a narrow price-volume mechanism. By integrating a volume-conditioned reversal signal (TS_CORR) and replacing noisy volatility scaling (TS_STD) with a more robust range-based measure (Parkinson), we aim to broaden the alpha source and stabilize path quality.

## Insights used
- The factor has a style_max_corr of 0.921, indicating it is an effective clone of known momentum/liquidity factors. Mutate by replacing the Amihud/vwap_bias mechanism with market-regime or cross-sectional lead-lag features.
- The negative martin_recency (-2.413) suggests poor risk-adjusted performance across recent regimes. Replace TS_STD volatility scaling with a range-based vol metric like Parkinson's (H-L range) to improve drawdowns.
- The price-volume interaction is narrow. Introduce 'volume-conditioned reversal' (e.g., TS_CORR(ret, volume, 20)) to replace the redundant Amihud proxy and lower the style_max_corr.

## Concrete changes from the parent
1. **Replaced the Amihud liquidity proxy with a volume-conditioned reversal signal (TS_CORR(ret, volume, 20)).** — The Amihud proxy was contributing to high style correlation. A volume-conditioned reversal measure captures idiosyncratic price pressure more effectively, reducing reliance on simple liquidity ratios and helping diversify the factor's alpha sources.
2. **Shifted volatility scaling from TS_STD of returns to a Parkinson-range volatility estimator (log(H/L)).** — Parkinson volatility is more sensitive to intraday microstructure than simple return standard deviation and is less affected by overnight jumps. This should dampen erratic signals and improve the consistency of recent performance (Martin recency).

