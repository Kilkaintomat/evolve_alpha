# Factor `fd140a77` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f39c5d53`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `7dd1a8e7`

## Why this mutation
I am replacing the static Parkinson-based regime gate with a more responsive EMA-based volatility signal and integrating a cross-sectional lead-lag component to better capture idiosyncratic momentum. By using a dynamic thresholding approach for liquidity-beta, I expect to improve RankICIR while reducing the turnover penalty that has historically hampered this lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_recency][harmful][high]
- [policy_bias][rigid][low]

## Concrete changes from the parent
1. **Replaced the static regime gate with an EMA-based volatility signal and added a cross-sectional lead-lag momentum component.** — The original Parkinson regime gate caused periodic signal suppression. Using an EMA of the Parkinson range allows for smoother, regime-adaptive scaling. The lead-lag component adds fresh alpha by exploiting lagged cross-sectional market correlations.
2. **Transitioned from a rigid liquidity-beta penalty to a rank-based dynamic threshold.** — Static penalties are prone to drift as market regimes change. Ranking the liquidity-beta ensures the penalty scales relative to the current cross-section, maintaining consistent signal coverage.

