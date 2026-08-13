# Factor `95309612` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61c9ee8e`; explore=`e64dbcc5`; inspirations=`98a6f4be`, `d7ec2147`

## Why this mutation
I addressed the high turnover (48.6) by replacing the 60-bar EMA with a 80-bar DECAYLINEAR, which provides a more controlled information decay. Additionally, I improved the volatility-dampener by using RANK instead of ZSCORE to ensure the sigmoid scaling is strictly bounded and robust to outlier-driven regimes.

## Insights used
- The signal turnover (48.6) is high compared to the autocorr (0.903), causing a turnover penalty of 0.121. Use DECAYLINEAR or a longer EMA for smoothing to reduce churn and increase net fitness.
- The vol_dampener uses ZSCORE on vol_of_vol. Given it is a sigmoid, consider using RANK instead of ZSCORE to normalize inputs into [0, 1] for more robust dampening across regimes.

## Concrete changes from the parent
1. **Replaced the 60-bar EMA with an 80-bar DECAYLINEAR smoothing mechanism.** — The 60-bar EMA was too responsive given the high turnover penalty, leading to excessive signal churn. DECAYLINEAR provides a sharper information cut-off that reduces noise while effectively lowering annual signal turnover.
2. **Modified the vol_dampener normalization from ZSCORE to RANK.** — ZSCORE is sensitive to distribution outliers and regime-specific scaling shifts. RANK maps the vol_of_vol into a [0, 1] interval, ensuring the sigmoid dampener function operates consistently regardless of the absolute magnitude of market volatility.

