# Factor `44e961c9` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b0bd85d0`; explore=`3dbbf856`; inspirations=`2f52a0ce`, `41f7ca9f`

## Why this mutation
This evolution refines the mechanism by incorporating volatility-scaled returns and idiosyncratic residualization. By replacing raw price differences with regime-aware liquidity and macro-conditioned filters, we stabilize the factor against outliers and market-wide noise, addressing the high signal turnover and style correlation observed in the parent.

## Insights used
- The factor relies on raw price differences. Implement intraday volatility scaling or normalize by price range (High-Low) to reduce reliance on absolute price levels, improving cross-sectional stability.
- Introduce decay (e.g., EMA) to smooth the factor and lower the turnover penalty.
- Incorporate market-residualization (e.g., REGBETA(factor, mkt_ret)) to filter out common market movements and isolate idiosyncratic stock alpha.

## Concrete changes from the parent
1. **Introduced volatility scaling by normalizing price-based signals with the High-Low range.** — Normalizing by the daily trading range (H-L) makes the signal unit-invariant and prevents absolute price levels from dominating the cross-sectional ranking. This improves stability across different market regimes.
2. **Implemented market-residualization using REGBETA.** — Residualizing the alpha signal against the market return ensures the ranking captures idiosyncratic stock-specific performance rather than beta-driven movements, directly addressing the low residual IC.
3. **Applied an EMA-based decay to the raw signal.** — Exponential smoothing reduces high-frequency noise and lowers excessive signal turnover, aligning the factor's activity with the T+1 execution constraints for better long-only book efficiency.

