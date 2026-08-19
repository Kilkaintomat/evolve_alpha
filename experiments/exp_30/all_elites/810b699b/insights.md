# Factor `810b699b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e01d99ff`; explore=`6fdaac26`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
I am combining the beta-neutral idiosyncratic return model from the high-fitness Parent 1 with a new, stabilized liquidity-pressure mechanism derived from the VWAP-close divergence suggested in the lineage. This addresses the high turnover and low IC decay by using EMA smoothing and a more robust liquidity-normalization approach, moving away from the brittle raw volume/price interaction.

## Insights used
- turnover_optimization
- mechanism_design
- liquidity_normalization

## Concrete changes from the parent
1. **Implemented a residual momentum alpha combined with a VWAP-close microstructure pressure signal, normalized by 60-bar EMA liquidity.** — Residualizing returns via beta-neutralization creates a stock-specific signal, while adding the VWAP-close divergence captures intraday liquidity pressure. Using EMA instead of TS_MEAN for liquidity normalization significantly reduces rank noise and turnover.
2. **Applied EMA smoothing to the combined signal.** — High turnover was a primary failure mode; applying an exponential moving average (window 20) stabilizes the cross-sectional ranking and improves IC persistence.

