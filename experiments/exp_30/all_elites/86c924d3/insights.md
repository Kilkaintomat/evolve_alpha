# Factor `86c924d3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`57160801`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
The previous reversal signals were overly noisy and high-turnover. This mutation shifts to a volume-conditioned microstructure mechanism (Amihud-style liquidity friction) combined with a longer-term trend-following filter to ensure signal persistence and mitigate the negative selection PnL observed in recent lineage.

## Insights used
- The macro-correlation mechanism yields near-zero RankIC (0.0002). Correlation-based signals are often too slow and noisy. Replace the correlation logic with a price-volume interaction mechanism, such as abnormal volume or VWAP-close divergence.
- Signal turnover is excessive (910.3), leading to a high regularizer (2.276) and poor fitness. The current 20-bar EMA is insufficient for stabilization. Suggest increasing the smoothing window or adding a rank-correlation constraint.
- Selection PnL is negative (-0.2762), implying the ranking logic consistently underperforms. The strategy currently bets on mean reversion; suggest introducing a momentum filter to avoid picking names in a persistent bearish trap.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned momentum-reversal hybrid; specifically, used Amihud illiquidity to gate price-pressure signals.** — Conditioning reversal on liquidity prevents the signal from being overwhelmed by noise in illiquid names, while the hybrid structure avoids the bearish traps caused by pure mean-reversion strategies.
2. **Increased signal stabilization by increasing the EMA smoothing window and adding a long-term price-trend filter.** — Expanding the information horizon addresses the high turnover and short decay observed in the parent, allowing the signal to survive the 3bp execution cost.

