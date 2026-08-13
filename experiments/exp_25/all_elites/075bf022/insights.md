# Factor `075bf022` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`13fd886f`; explore=`b0bd85d0`; inspirations=`435ad55b`, `9065ef9d`

## Why this mutation
I have combined the intraday structure from Parent 2 (open/high/low pressure) with a microstructure-based VWAP-to-Close ratio to improve style diversity and residualized the output using market-beta to enhance idiosyncratic alpha capture. This hybrid approach specifically addresses the high style correlation and low residual IC noted in the lineages while leveraging the stable microstructure signal.

## Insights used
- The factor relies on raw price differences. Implement intraday volatility scaling or normalize by price range (High-Low) to improve cross-sectional stability.
- Integrate volume-based data (e.g., VWAP vs Close or turnover-weighted indicators) to move into a new niche.
- Incorporate market-residualization (e.g., REGBETA(factor, mkt_ret)) to filter out common market movements and isolate idiosyncratic stock alpha.

## Concrete changes from the parent
1. **Integrated an intraday pressure indicator based on the High/Low/Open ratio with a normalized VWAP-Close dispersion metric.** — By combining microstructure pressure (H-O vs O-L) with VWAP-Close price dislocation, we capture more nuanced liquidity-driven information than raw momentum, diversifying the strategy away from saturated momentum niches.
2. **Added market-residualization using REGBETA to filter idiosyncratic signal.** — Residualizing against the market return ensures the factor captures stock-specific idiosyncratic performance rather than common market beta exposure, directly addressing the low residual IC issue.
3. **Implemented ZSCORE normalization and a small epsilon buffer to handle outliers in price-range-based ratios.** — This stabilizes the cross-sectional ranking and prevents extreme ratio values from dominating the signal, improving robustness across different market regimes.

