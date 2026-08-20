# Factor `e2e73493` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`31a21ff8`; explore=`406b48cc`; inspirations=`e466e03f`, `5d671900`

## Why this mutation
The factor currently suffers from high turnover and style crowding (high correlation to momentum). By incorporating macro-conditioning (Brent trend interaction) and replacing the noisy Corwin-Schultz spread with a robust volatility-normalized liquidity metric, we aim to differentiate the mechanism and improve the Martin ratio while reducing churn.

## Insights used
- [turnover_optimization] (harmful) (high): Turnover is 47.1, far exceeding the 10x target for low-churn factors. High churn creates 0.118 regularization penalty. Mutation: Use longer rolling windows (e.g., 60-120 bar) for DECAYLINEAR to improve stability.
- [style_saturation] (rigid) (high): Style_max_corr is high (0.908), indicating a momentum-like clone. The factor is effectively capturing price momentum through session returns. Mutation: Introduce macro-conditioning (e.g., USDRUB or Brent trend) to differentiate the mechanism.
- [parameter_tuning] (beneficial) (medium): The 20-bar spread lookback is too short, leading to autocorrelation of 0.95 and high turnover. Mutation: Increase spread lookback to 60 days to match the relative volume window and improve signal persistence.

## Concrete changes from the parent
1. **Increased the smoothing window (DECAYLINEAR) from 30 to 90 bars and the infrastructure lookback (spread/volatility normalization) from 20 to 60 bars.** — Extending windows enforces lower churn and improves signal persistence, directly addressing the high turnover regularizer penalty observed in the parent metrics.
2. **Integrated a macro-conditioning layer using the trend of the Brent oil price to sign-adjust the core alpha signal.** — Conditioning on macro regimes reduces style crowding and differentiates the alpha from generic momentum clones, improving the style_max_corr metric.

