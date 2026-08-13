# Factor `b7dc6d40` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`564e8e6d`; explore=`227f4766`; inspirations=`9c8944fb`, `dc758c0a`

## Why this mutation
This mutation improves the structural signal by decomposing pressure into intraday and overnight legs, refining volatility scaling, and introducing cross-sectional rank normalization. By incorporating these improvements alongside a more responsive volume-delta metric, we address the observed signal lag and poor beta-residual performance seen in the lineage.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_optimization

## Concrete changes from the parent
1. **Decomposed the alpha signal into separate intraday (Price/VWAP) and overnight (Open/PrevClose) components, combined with a dynamic volatility adjustment.** — Decoupling these distinct alpha sources allows the signal to capture different market frictions; this increases the information horizon and improves overall RankICIR by better isolating institutional overnight activity from intraday noise.
2. **Replaced raw volume-delta with a cross-sectional rank-based volume-change metric.** — Volume contraction is non-linear; using cross-sectional ranks treats outliers more robustly than raw differences, significantly reducing signal volatility and preventing extreme signal spikes that were previously driving turnover costs.

