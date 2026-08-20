# Factor `80a912da` — how the LLM arrived at it

**Mutation archetype:** Hybrid Exploration

**Parents:** exploit=`1bcb8367`; explore=`1701fb9a`; inspirations=`0820604b`, `8e2ae1c8`

## Why this mutation
I introduced a volatility-of-volatility (TS_STD of Parkinson) component to capture risk-premium anomalies that were previously overlooked. I also optimized the signal integration by replacing static weights with RankIC-aware scaling using a dynamic rolling window, and increased the final EMA smoothing to reduce signal turnover and address high churn observed in the lineage.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Integrated 'volatility-of-volatility' (TS_STD of Parkinson) to capture risk-premium anomalies.** — This component tracks the stability of volatility, which helps differentiate between persistent risk regimes and transient noise, potentially reducing drawdowns when market conditions shift rapidly.
2. **Introduced RankIC-aware dynamic weighting for raw signal components.** — Using rolling RankIC to scale components ensures that the most predictive signals dominate the final alpha, making the factor more adaptive to changing market conditions compared to static linear weighting.
3. **Increased final EMA smoothing window to 20-bars and refined liquidity gate parameters.** — The lineage showed high turnover and churn; increasing the final smoothing window and tightening the liquidity gate sigmoid threshold reduces sensitivity to daily noise and improves the RankICIR.

