# Factor `51d9f814` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`ee04f8aa`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
I am introducing a liquidity-conditioned microstructure reversal factor that combines the Corwin-Schultz spread with abnormal volume to capture price-discovery anomalies while dampening turnover through longer-horizon decay. This mechanism directly addresses the high turnover of the parent and decouples from style-congested volatility factors by conditioning on volume-weighted liquidity.

## Insights used
- [strategy_mutation][harmful][high]: Current spread proxy has a style_max_corr of 0.962, indicating a near-duplicate of existing volatility factors. The mechanism lacks independence.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.
- [mechanism_design][beneficial][medium]: Corwin-Schultz proxy is a static volatility measure. Integrate liquidity-conditioned dynamics, such as volume-weighted spread or the interaction with daily turnover, to distinguish from standard vol-reversal.

## Concrete changes from the parent
1. **Integrated an abnormal volume multiplier into the microstructure volatility factor to condition the reversal signal on liquidity-driven price discovery.** — Conditioning volatility-based reversals on volume helps differentiate between noise and liquidity-driven price gaps, improving the structural predictive power and reducing style correlation with simple vol-reversal factors.
2. **Increased the smoothing horizon from 20 bars to 90 bars using a linear decay mechanism.** — A 90-bar decay window significantly increases signal persistence (lower turnover) and reduces the impact of daily microstructure noise, which was identified as a major source of the high turnover regularizer penalty.

