# Factor `a1227964` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b835550b`; explore=`e6a2a78b`; inspirations=`d943fb69`, `a4be2591`

## Why this mutation
Combining microstructure insights (spread proxy) with volume-price interaction improves signal persistence and reduces turnover. The introduction of REGBETA residualization addresses the poor beta-neutral performance observed in ancestors, while Z-score normalization stabilizes the denominator against varying market liquidity.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (factor_autocorr_raw=0.997). The 40-bar EMA decay over-smooths the signal, resulting in high style correlation (0.794) with momentum. Reduce EMA window to 10-20 bars to increase responsiveness.
- [mechanism_expansion][beneficial][high]: Current mechanism relies on price-based channels and spreads. Introduce a measure of 'Volume-Price Trend' (e.g., VWAP vs Close ratio) to differentiate momentum from liquidity-driven price moves, improving the RankIC (currently 0.0301).
- [strategy_mutation][harmful][high]: The beta-neutral book (b2_net_pnl = -0.0766) performs poorly, while total book PnL is positive. The ranking is capturing market-beta correlation rather than idiosyncratic skill. Subtract trailing REGBETA * mkt_ret from the final signal.

## Concrete changes from the parent
1. **Reduced smoothing EMA window from 40 to 20 bars.** — This increases signal responsiveness and reduces persistence, directly addressing the excessive factor autocorrelation and high style correlation with momentum.
2. **Integrated a VWAP-based relative price measure and normalized cross-sectionally.** — Adding a volume-price trend component helps differentiate institutional liquidity demand from simple momentum, improving the RankIC by providing a more unique mechanism.
3. **Implemented beta-residualization by subtracting trailing 250-bar market beta exposure.** — Subtracting market-correlated returns ensures the factor reflects idiosyncratic stock-specific skill rather than market beta, addressing the poor beta-neutral book performance.

