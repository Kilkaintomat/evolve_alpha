# Factor `337d580d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af7c81a8`; explore=`4a4bf172`; inspirations=`c9852d22`, `71a55c47`

## Why this mutation
I am replacing the saturated price-momentum mechanism with a VWAP-relative microstructure factor and incorporating a volatility-based range filter to address the high signal turnover and poor risk-adjusted performance of the previous iteration. This approach focuses on execution-side price pressure and intraday noise suppression to generate a more persistent, style-independent signal.

## Insights used
- The current factor (C - SHIFT(C, 20)) is a saturated momentum variant. Style_max_corr is high (0.893), indicating it is a clone of existing momentum mechanisms. Mutation must shift to volume/liquidity dynamics.
- Factor_autocorr_raw is 0.87, significantly below the 0.9 target for low-churn. The signal is too volatile, causing high turnover (64.5) and excessive turnover regularizer usage (0.161).
- Explore VWAP-based relative strength. Compare adj_close to vwap to measure execution-side price pressure rather than raw price returns, avoiding style-crowded plain momentum.

## Concrete changes from the parent
1. **Replaced raw return inputs with VWAP-relative price pressure metrics and intraday range volatility scaling.** — Moving from raw price returns to the distance between price and VWAP captures idiosyncratic execution-side pressure, which is less correlated with broad momentum and offers more persistent alpha. Scaling by the High-Low range normalizes for intraday volatility, reducing noise-induced turnover.
2. **Introduced a decay-weighted cross-sectional ranking system.** — Applying a 60-bar linear decay to the signal smooths the factor over time, which directly addresses the high turnover and low autocorrelation observed in parent strategies by reducing daily reshuffling.

