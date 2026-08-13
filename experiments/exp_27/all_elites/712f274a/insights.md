# Factor `712f274a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a85a3af2`; explore=`a8cfd831`; inspirations=`01b29d01`, `fbbe88a5`

## Why this mutation
I have replaced the brittle, volume-only reliance with a multi-factor structural mechanism that integrates price-volume divergence (VWAP vs close) and microstructure-based liquidity proxies (Amihud-style impact). This design shifts the factor from a simple volatility metric to an actionable liquidity-pressure signal, while incorporating beta-neutrality via residualization as suggested.

## Insights used
- mechanism_oversimplification
- mechanism_design
- new_mechanism

## Concrete changes from the parent
1. **Implemented a dual-component signal combining VWAP-close divergence and price-impact liquidity estimation.** — Moving from a single volume-volatility metric to a price-volume-dislocation measure allows the factor to capture microstructure frictions, reducing the reliance on simple volume patterns which have proven harmful in past iterations.
2. **Introduced beta-residualization using REGBETA against the IMOEX market index.** — Ensures the factor captures stock-specific informational alpha rather than market exposure, aligning the mechanism with the fitness objective of a beta-neutral book.
3. **Normalized the impact signal using average daily volume and intraday price range.** — Normalizing by volume and price range (High-Low) makes the signal robust to different liquidity regimes and prevents extreme values from dominating the cross-section.

