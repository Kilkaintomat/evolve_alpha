# Factor `4d88f0b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eb40344a`; explore=`b64be66d`; inspirations=`44c94f0c`, `5567b1e5`

## Why this mutation
The prior structure suffered from excessive signal turnover and a slow, rigid smoothing mechanism (EMA 252). I introduced a more responsive, rank-based momentum decay and replaced the binary regime filter with a continuous, volatility-adjusted signal multiplier to improve both recency consistency and turnover efficiency.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [regime_tuning][harmful][high]

## Concrete changes from the parent
1. **Replaced the rigid 252-day EMA with a dynamic 40-day EMA and integrated a rank-based decay mechanism.** — Reducing the smoothing window directly addresses the excessive latency in the previous signal, while rank-based decay ensures the factor remains cross-sectionally stable without the performance drag of long-memory filters.
2. **Replaced the binary USDRUB regime filter with a continuous, volatility-adjusted volatility-gate applied to the neutral signal.** — Replacing static/binary filters with continuous volatility scaling prevents the 'noise' of regime switches from creating extreme rank shifts, which previously hurt the Martin Recency and turnover metrics.
3. **Introduced a liquidity-adjusted conviction metric based on rank-correlation between returns and volume.** — Rank-correlation is more robust to volume magnitude outliers than Pearson correlation, providing a more stable and less noise-sensitive 'conviction' value for the factor composition.

