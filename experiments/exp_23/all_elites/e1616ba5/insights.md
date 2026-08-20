# Factor `e1616ba5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d32b8de0`; explore=`b7dfa499`; inspirations=`bfa5593a`, `1446b8e5`

## Why this mutation
Replaced the momentum-heavy architecture with a multi-factor combination of Corwin-Schultz spread (microstructure), idiosyncratic trend persistence, and lead-lag interaction. By isolating idiosyncratic alpha from market-beta and applying non-linear liquidity/volatility scaling, I am targeting higher RankICIR stability while reducing turnover.

## Insights used
- [strategy_mutation][beneficial][high]: Lead-lag (resid_ret * mkt.shift(1)) is a high-alpha candidate. Increase its weight relative to the 252-day momentum to improve the information decay horizon (currently 39.8 bars).
- [strategy_mutation][beneficial][high]: Introduce a new mechanism: use the correlation between volume and price change (price-volume interplay) to detect institutional conviction, replacing part of the volatility-term structure scaling.
- [threshold_tuning][fragile][medium]: The Parkinson volatility term structure (vol_short/vol_long) lacks a floor check. Add a cap to prevent extreme values when long-term volatility collapses.

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy based on high/low price ratios to measure microstructure-driven liquidity costs.** — Corwin-Schultz provides a more robust, fundamental estimate of bid-ask spreads compared to simple volatility ratios, directly attacking the microstructure alpha niche.
2. **Replaced static momentum weights with a dynamic interaction between residual momentum and lagged market return (lead-lag diffusion).** — By scaling momentum by the market beta-residualized returns and adding a lead-lag component, the signal becomes more sensitive to regime-specific diffusion rather than relying on pure trend persistence.
3. **Implemented sigmoid/capped scaling for volatility normalization and regime adjustment.** — Capping volatility inputs prevents explosive signal values during periods of long-term volatility collapse, improving the stability of the final rank.

