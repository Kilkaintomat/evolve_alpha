# Factor `5d65d799` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fefb0b8`; explore=`d6dca84c`; inspirations=`9f790892`, `fa22de3e`

## Why this mutation
The mutation shifts the mechanism by integrating microstructure-aware liquidity components and macro-regime conditioning to reduce style crowding. By normalizing the signal with cross-sectional ZSCORE and introducing a regime-dependent USDRUB trend multiplier, we address the high style correlation and the poor tail-risk management identified in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a macro-conditioned regime tilt; specifically, interacted the momentum signal with the sign of the 60-day USDRUB trend to capture regime-dependent persistence.** — This mechanism allows the factor to adapt to macro environments common in the MOEX market, where currency trends significantly influence local asset momentum, helping to break out of style-crowded pure momentum factors.
2. **Normalized the liquidity-adjusted momentum signal using cross-sectional ZSCORE and shortened the smoothing window from 40 to 20.** — Using ZSCORE mitigates the impact of illiquid outliers in the Amihud proxy, while the shorter window increases signal responsiveness, directly addressing the rigid high autocorrelation observed in the parent.

