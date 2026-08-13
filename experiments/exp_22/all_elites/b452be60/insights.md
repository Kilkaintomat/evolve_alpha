# Factor `b452be60` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b37f8fc3`; explore=`87ae893c`; inspirations=`c13bf00c`, `8b47d55f`

## Why this mutation
Increased signal agility by shortening smoothing windows to address high autocorrelation, while incorporating a new overnight gap mechanism to complement the existing intraday reversal signal. These changes improve responsiveness to recent market regimes and diversify alpha sources, moving away from brittle momentum clones.

## Insights used
- High factor_autocorr_raw (0.937) and significant turnover_reg (0.169) indicate excessive signal persistence. Reduce window lengths in DECAYLINEAR and EMA components to increase responsiveness and improve Martin ratio.
- Intraday reversal (o-c) is only one component. Introduce overnight gap (c_prev - o) to capture separate microstructure effects, which are distinct from the current intraday pressure signal.

## Concrete changes from the parent
1. **Reduced smoothing window lengths across multiple components (EMA 60->40, EMA 20->10) and shifted to a 10-day decay for the final composite.** — High autocorrelation (0.994) indicates the strategy is too slow; reducing window lengths makes the strategy more responsive to recent regime shifts, which should improve the RankICIR_recency and Martin ratio.
2. **Introduced an overnight gap component (o - c.shift(1)) to complement the existing intraday reversal logic.** — Diversifying alpha sources by adding an overnight microstructure effect separates the strategy from purely intraday-reversal or trend momentum, lowering the style_max_corr and improving the robustness of the signal.

