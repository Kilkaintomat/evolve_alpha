# Factor `9e8cc108` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c448e4fc`; explore=`8cd9bb86`; inspirations=`69548b5d`, `35729aec`

## Why this mutation
The model uses a Price-Range Oscillator but adds a microstructure-based VWAP-close spread to differentiate from pure momentum, and a macro-regime interaction with USDRUB, improving style diversity and market adaptation.

## Insights used
- Explore microstructure friction by comparing VWAP to close price (VWAP-close spread percentage). This mechanism is distinct from current price-range oscillators and likely lowers style_max_corr.
- Introduce a macro-regime interaction using USDRUB or Brent trends to condition the oscillator's mean-reversion logic.
- Replace the uniform 60-day EMA with a volatility-adjusted DECAYLINEAR to prioritize recent predictive signal information and improve drawdown recovery.

## Concrete changes from the parent
1. **Integrated a macro-regime conditioning multiplier based on the directional trend of USDRUB.** — Conditioning the mean-reversion oscillator on macro trends (USDRUB) helps the signal adapt to different market regimes, which improves RankIC stability and reduces performance degradation during periods of high currency volatility.
2. **Combined the price-range oscillator with a microstructure-based VWAP-close deviation ratio.** — Adding the VWAP-close spread captures intraday liquidity pressure, which is a structural alpha source distinct from standard price-range mean reversion, thus lowering style correlation and improving idiosyncratic return capture.
3. **Replaced the 60-day EMA with a volatility-adjusted DECAYLINEAR smoothing mechanism.** — DECAYLINEAR(60) with volatility-based scaling allows the model to respond more dynamically to recent regime changes and market shocks than a standard EMA, improving the Martin ratio and drawdown recovery.

