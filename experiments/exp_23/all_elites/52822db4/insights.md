# Factor `52822db4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88b7a847`; explore=`87270fc6`; inspirations=`39977272`, `237e0bd3`

## Why this mutation
The signal suffers from high signal turnover (61.9) due to a short EMA(30) window and volatile microstructure components. I am increasing the smoothing window to DECAYLINEAR(60) and replacing the binary regime tilt with a continuous sigmoid-like ZSCORE of volatility, which should stabilize the signal and improve the Martin ratio while preserving the style-independent microstructure mechanism.

## Insights used
- strategy_mutation: High turnover (61.9) reduces fitness significantly via turnover_reg (0.155). The current mechanism relies on volatile daily signals (EMA 30, price/vwap), creating excessive churn.
- strategy_mutation: The factor_autocorr_raw (0.856) is near the churning threshold. Lengthen the EMA window or replace it with a DECAYLINEAR to improve Signal-to-Noise without collapsing into a style clone.
- strategy_mutation: The regime_tilt uses SIGN(mkt_vol), which introduces a hard switch. Replace with a continuous ZSCORE or sigmoid function of volatility changes to smoothen the transition and improve Martin ratio.

## Concrete changes from the parent
1. **Replaced binary volatility regime tilt with a continuous ZSCORE of market volatility changes.** — Binary switches (SIGN) cause abrupt signal reversals that increase turnover and degrade consistency; a continuous ZSCORE allows for gradual adaptation to changing market regimes, improving the Martin ratio.
2. **Increased smoothing window from EMA(30) to DECAYLINEAR(60).** — The shorter EMA window was introducing too much noise and churn; DECAYLINEAR(60) provides a more robust signal decay that lowers turnover and increases signal-to-noise ratio.

