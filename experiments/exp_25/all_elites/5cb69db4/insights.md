# Factor `5cb69db4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e4b30e2a`; explore=`fcb9c4cf`; inspirations=`8253c0c7`, `eb79035f`

## Why this mutation
Combining volume-weighted price pressure (Liquidity Shock) with macro-conditioned USDRUB sensitivity to improve signal alpha and differentiation. This hybrid approach replaces noisy squared-volatility metrics with more structural microstructure signals, aiming to reduce autocorrelation while increasing information persistence via a longer 60-bar window.

## Insights used
- [mechanism_design][harmful][high]: The current factor uses a volatile squared-transformation of price-volatility. The high autocorrelation (0.95) and poor fitness suggest the mechanism captures noise rather than alpha. Replace with liquidity-conditioned volume-price interplay.
- [strategy_mutation][harmful][high]: RankIC is near-zero (-0.0042). The correlation of price-volume changes is ineffective as a standalone predictor. Introduce volume-weighted price pressure, e.g., (close - vwap) / close, to capture liquidity shocks.
- [feature_engineering][beneficial][medium]: Current fitness is dragged down by shallow signal edge despite positive net_pnl. Incorporate macro-conditioned tilts (e.g., USDRUB sensitivity) to provide structural diversification beyond generic volatility-based momentum.

## Concrete changes from the parent
1. **Implemented a volume-weighted liquidity shock signal using (close - vwap) / close.** — Provides a direct measure of microstructure friction and institutional trading pressure compared to simple price-volatility, which was identified as a noisy and harmful mechanism.
2. **Added a macro-conditioned tilt using the cross-sectional correlation of stock returns with USDRUB, smoothed over a 60-bar window.** — Introduces structural diversification and improves the model's ability to capture regime-dependent relationships, moving beyond generic momentum styles.
3. **Applied EMA (alpha=0.1) smoothing to the final factor output.** — Significantly decreases signal turnover and churn, addressing the harmful high-turnover behavior (signal_turnover_ann=83.3) observed in previous price-volume factor variants.

