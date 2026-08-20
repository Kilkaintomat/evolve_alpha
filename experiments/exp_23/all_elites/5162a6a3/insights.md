# Factor `5162a6a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a418a543`; explore=`99a7078b`; inspirations=`fcc75cf5`, `ead4cba9`

## Why this mutation
I am combining the microstructure-sensitive price-VWAP divergence mechanism from the exploration parent with a more robust, regime-sensitive normalization using volume-turnover ratios and a shorter, more responsive smoothing window (30 instead of 80). This targets the observed decay in RankIC while mitigating the high signal turnover and poor beta-neutral performance noted in the lineage insights.

## Insights used
- The current signal relies on price-VWAP divergence, but beta-neutral performance (b2_net_pnl: -0.3544) is poor.
- Factor autocorrelation is 0.977, implying extremely slow turnover. While this lowers transaction costs, the low ICIR (0.053) suggests the signal quality is too low. Reduce DECAYLINEAR to ~40 to increase signal responsiveness.
- The negative b2_sharpe (-0.634) highlights that the current ranking does not effectively separate winner/loser names in a beta-neutral sense. Introduce a cross-sectional ZSCORE of relative volume (volume/median(volume, 60)) to refine the ranking.

## Concrete changes from the parent
1. **Shifted to a more responsive signal smoothing horizon by reducing the DECAYLINEAR window from 80 to 30.** — The 80-day window was overly aggressive in suppressing turnover at the cost of alpha decay and ICIR. A 30-day window better aligns with the observed 40-bar information decay horizon.
2. **Introduced a relative volume filter as a cross-sectional ZSCORE to scale the liquidity pressure signal.** — Scaling by volume/median_volume_60 (relative volume) isolates idiosyncratic liquidity shocks from market-wide volume trends, improving the ability of the signal to differentiate winner/loser names in beta-neutral space.

