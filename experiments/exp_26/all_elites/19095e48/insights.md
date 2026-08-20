# Factor `19095e48` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d72c9034`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `5da6211e`

## Why this mutation
I integrated a liquidity-sensitive microstructure mechanism (Amihud illiquidity) and a macro-regime interaction to lower style correlation and reduce reliance on fragile price-momentum. By replacing the high-churn RSI-like component with a more stable long-memory signal, I expect to reduce turnover and align the signal with more persistent market-microstructure anomalies.

## Insights used
- Factor turnover is high (33.9) relative to the target (<10). Current DECAYLINEAR(20) is insufficient to constrain churn.
- Style_max_corr (0.83) indicates high proximity to existing momentum/reversal styles. Incorporate macro-conditioned tilts (e.g., interaction with USDRUB or Brent) to reduce style correlation and gain independence.
- The illiquidity component (Amihud-style) currently uses residual_ret.abs() / value. This is a strong, distinct mechanism. Amplify its influence by increasing the median window (60 -> 120) for more stable illiquidity estimation.

## Concrete changes from the parent
1. **Increased the illiquidity window from 60 to 120 days to improve robustness and reduced churn.** — A longer estimation window for Amihud-style illiquidity creates a more stable, less sensitive indicator, which directly assists in meeting the goal of reducing signal turnover.
2. **Added a macro-regime interaction using USDRUB as a scaling factor for the momentum signal.** — Interacting the momentum signal with a macro-proxy (USDRUB) introduces non-momentum style components, which helps lower the style_max_corr and diversifies the alpha mechanism.
3. **Extended DECAYLINEAR smoothing window to 60 days.** — Longer decay windows enforce higher structural persistence, which helps in meeting the target rank autocorrelation (>0.9) and reducing the turnover regularizer penalty.

