# Factor `c78d2b6c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`57dfbefd`; explore=`bf6ef393`; inspirations=`7d7e9a87`, `a56fcc4b`

## Why this mutation
I integrated a liquidity-conditioned directional signal with a macro-regime filter to improve the signal's predictive edge while reducing churn. The incorporation of volume-weighted relative price position and a binary FX trend filter targets both microstructure frictions and broader market regimes, directly addressing the turnover and drawdown consistency issues.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Implemented liquidity-weighted directional intensity, using relative volume to scale price-based signal components.** — Conditioning directional signals by relative liquidity filters out noisy, low-volume price movements, which significantly reduces signal churn and turnover-related penalties.
2. **Replaced linear macro-trend multipliers with a binary regime-gating mechanism.** — Binary filters (e.g., trend > 0) prevent noisy intermediate trend values from corrupting the signal, leading to more robust performance across different macro regimes and reducing drawdown volatility.
3. **Applied cross-sectional ZSCORE to the final factor output before returning.** — Ensuring the factor is cross-sectionally standardized promotes market-neutrality, preventing the factor from becoming a proxy for a single market style and improving the stability of the RankIC.

