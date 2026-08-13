# Factor `1b57eb3e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`967f0af6`; explore=`75355bf9`; inspirations=`926bd9cd`, `7af57e9b`

## Why this mutation
The current factor suffers from high crowding and a poor information decay horizon. By replacing the generic trend filter with a macro-contextual USDRUB beta and integrating a volume-turnover ratio based liquidity metric, we introduce more unique, non-crowded signals while addressing the observed high turnover and low Martin ratio.

## Insights used
- [strategy_mutation][harmful][high]: Current style_max_corr (0.908) indicates high crowding with momentum/reversal clones. The factor uses residual returns and liquidity, which are redundant. Switch to macro-conditioned tilts like USDRUB or brent-beta.
- [mechanism_discovery][beneficial][high]: The liquidity proxy liq_proxy uses 1/turnover. Direct inclusion of Amihud or intraday price-volume divergence metrics would provide more unique information than simple turnover inverse.
- [strategy_mutation][fragile][high]: The Martin_recency is negative (-1.659), revealing poor tail risk management. Introduce a capping mechanism or penalty for high-drawdown stocks using rank-based volatility filtering.

## Concrete changes from the parent
1. **Replaced the generic market trend filter with a USDRUB-beta normalized macro tilt.** — Moving away from crowded IMOEX-momentum signals toward exogenous macro-conditional tilts reduces style saturation and improves the signal's ability to capture regime-specific behaviors.
2. **Replaced simple inverse turnover with a volume-weighted liquidity score.** — Directly accounting for volume-price interplay provides a more robust signal than raw inverse turnover, helping to improve information decay and signal uniqueness.
3. **Added a Parkinson-range based volatility filtering cap on final scores.** — Penalizing high-range volatility names directly addresses the poor Martin ratio and tail-risk management issues observed in the current generation.

