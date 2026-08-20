# Factor `4b42e6ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`cf3b6caa`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
To address the high style correlation and excessive turnover, I integrated an Amihud liquidity measure interacted with a volatility-spread proxy. This provides a structural mechanism that is more distinct than simple price-reversal signals and should improve RankIC by filtering out noise-driven reversals.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity friction component into the microstructure reversal signal.** — Standard volatility-based reversal often picks up noise; by conditioning the reversal on liquidity (Amihud), we target stocks where price movements are more likely to be driven by liquidity imbalances rather than fundamental volatility, creating a more robust and less crowded alpha mechanism.
2. **Increased signal persistence by replacing 20-bar EMA with a 60-bar DECAYLINEAR smoothing.** — The 20-bar EMA was too responsive to daily noise, contributing to high turnover and regularization penalties. A 60-bar DECAYLINEAR provides a more stable, information-rich decay profile that better aligns with the 3bp commission structure.

