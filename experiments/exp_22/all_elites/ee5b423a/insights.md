# Factor `ee5b423a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b835550b`; explore=`d943fb69`; inspirations=`a5fa1a6c`, `8d378185`

## Why this mutation
I am shifting the mechanism from a stale 60-day price-momentum clone to a more robust, liquidity-resilient microstructure framework. By incorporating Corwin-Schultz spread proxies and VWAP-based volume-price interplay, the mechanism gains a distinct information edge that is less correlated with standard momentum, while shortening the decay window to improve responsiveness to regime shifts.

## Insights used
- The factor has excessive persistence (factor_autocorr_raw=0.997). The 40-bar EMA decay over-smooths the signal, resulting in high style correlation (0.794) with momentum. Reduce EMA window to 10-20 bars to increase responsiveness.
- Incorporate intraday microstructure features like the Corwin-Schultz spread (high/low price ratio) to capture liquidity premiums, which are distinct from the current momentum-based mechanism.
- The beta-neutral book (b2_net_pnl = -0.0766) performs poorly, while total book PnL is positive. The ranking is capturing market-beta correlation rather than idiosyncratic skill. Subtract trailing REGBETA * mkt_ret from the final signal.

## Concrete changes from the parent
1. **Replaced the 40-bar EMA with a 15-bar decay and introduced a microstructure-driven liquidity spread proxy.** — Reducing decay increases responsiveness and lowers the raw autocorrelation; adding liquidity spreads (high/low ratios) helps distinguish true alpha from liquidity noise.
2. **Implemented beta-residualization by subtracting trailing 60-day market beta exposure.** — Subtracting market beta residualizes the signal, forcing it to focus on idiosyncratic performance, which improves the beta-neutral book (B2) performance.
3. **Added volume-price trend indicator (VWAP vs Close) as a cross-sectional weighting factor.** — This provides a non-linear volume-price signal that acts as a confirmation for the price momentum, filtering out liquidity-driven spikes.

