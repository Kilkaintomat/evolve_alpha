# Factor `8dad451c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`baf48999`; explore=`fcb9c4cf`; inspirations=`8253c0c7`, `9c2184e4`

## Why this mutation
This factor improves upon basic price-reversal mechanisms by integrating liquidity-based price pressure (close/vwap) and macro-conditioned volatility, shifting away from simple autocorrelation towards more stable, microstructure-aware indicators. By using a longer lookback window and continuous scaling, we reduce signal turnover and enhance beta-residual consistency.

## Insights used
- Current mechanism is a simple RSI-like price reversal signature. Fitness (-1.758) is hindered by high turnover (114.4) and low IC (0.0077). Shift towards volume-price interplay or liquidity-based anomalies.
- The 6-bar window is too short, causing high turnover (114.4) and negative fitness due to turnover regularizer. Increase lookback window to 20-60 bars to reduce churn and improve signal stability.
- The use of GREATER(c-pc, 0) is a binary classification. Use a continuous ZSCORE or scaling of the difference (c-pc) to retain cross-sectional dispersion magnitude instead of clipping to 0/1.

## Concrete changes from the parent
1. **Replaced binary reversal triggers with a continuous liquidity-based price pressure metric; specifically calculated (close - vwap) / close scaled by a 60-bar EMA.** — Moving to a continuous price-vs-liquidity metric captures microstructure frictions more effectively than binary flags, and the 60-bar smoothing reduces high signal turnover.
2. **Integrated an exogenous macro-tilt using USDRUB trends; specifically incorporated the 60-bar return of the USDRUB exchange rate to condition the stock-level signal.** — Adding macro factors differentiates the signal from pure price-momentum/reversal clones, improving the factor's unique niche in the style library.

