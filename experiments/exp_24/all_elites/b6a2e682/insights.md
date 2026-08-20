# Factor `b6a2e682` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`34b7bb08`; explore=`94989bd8`; inspirations=`e241f6ae`, `cfebdee1`

## Why this mutation
I am synthesizing the microstructure reliability of Parent 1 with the multi-scale regime filtering and path quality logic found in Parent 2. By introducing a non-linear scaling for signals and extending the DECAYLINEAR window, I target the high signal turnover and poor RankICIR stability noted in the lineage.

## Insights used
- turnover_regularization
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window to 120 bars.** — High signal turnover (15.4) is penalizing fitness; increasing the smoothing window reduces high-frequency churn and stabilizes the factor signal, making it more robust against transient noise.
2. **Replaced simple additive signals with a ZSCORE-normalized composite combined using a tanh non-linearity.** — Rank-averaging noisy microstructure signals limits predictive power. Normalizing components before combining them via non-linear squashing (tanh) prevents extreme outliers from dominating the cross-section, improving the RankICIR.
3. **Integrated an intraday 'Price-to-Range' factor [(Close-Low)/(High-Low)].** — This measure of intra-day sentiment captures mean reversion potential more effectively than relying solely on slow volume-based components, diversifying the alpha mechanism.

