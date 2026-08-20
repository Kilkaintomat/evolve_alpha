# Factor `1f2a17b6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1f604913`; explore=`a131d2f8`; inspirations=`1ed12cfa`, `a0fe1db4`

## Why this mutation
I am combining the volatility-adjusted momentum from Parent 2 with a new microstructure signal (Amihud Illiquidity) to dilute the style correlation of the standard momentum factor. By incorporating both volatility-scaling and liquidity-sensitivity, I expect to improve the RankIC while reducing the style crowding noted in the lineage insights.

## Insights used
- Turnover is high (138.4) dragging on fitness. Increase EMA window (10) on momentum or use DECAYLINEAR for slower signals to reduce turnover cost (signal_turnover_ann).
- Style correlation (0.849) is high. The factor is dominated by momentum. Introduce microstructure inputs like Amihud liquidity or Corwin-Schultz spread to lower style_max_corr.
- Current signal relies on price-based metrics. Integrate volume-based metrics like abnormal volume (volume / EMA(volume, 60)) to capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated Amihud illiquidity as a structural liquidity penalty and utilized a slower 60-day EMA for momentum smoothing.** — Adding Amihud illiquidity reduces reliance on pure price-momentum, lowering style_max_corr, while the 60-day smoothing significantly reduces signal turnover as requested by the lineage insights.
2. **Implemented abnormal volume ratio as a component to capture liquidity-driven reversal signals.** — Abnormal volume acts as a microstructure proxy for conviction, providing a non-price based mechanism that complements momentum and helps diversify the alpha sources.

