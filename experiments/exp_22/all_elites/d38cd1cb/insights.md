# Factor `d38cd1cb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c9da624`; explore=`445c179b`; inspirations=`a95cbf3b`, `1437b029`

## Why this mutation
I am addressing the high turnover and suboptimal risk-management identified in the lineage by introducing a continuous tanh-based macro regime, shortening the risk-dampener window for better responsiveness, and incorporating a VWAP-deviation tactical reversal signal. This strategy moves away from binary regimes and slow-moving averages to improve signal sensitivity while maintaining structural stability.

## Insights used
- [parameter_optimization][rigid][medium]: The DECAYLINEAR(raw_signal, 40) is overly smoothing, as evidenced by factor_autocorr_raw of 0.998. Reduce the decay window to 10-20 to allow faster response to residual return regime shifts.
- [policy_bias_optimization][fragile][medium]: The usd_regime multiplier is binary (-1 or 1). This introduces hard regime-switching volatility. Replace with a continuous sigmoid or tanh mapping of USDRUB trend to smooth state transitions.
- [strategy_mutation][beneficial][medium]: The current alpha lacks a 'crowding' or 'price-pressure' signal. Introduce a VWAP-deviation term (close / vwap - 1) as a tactical reversal component to capture intraday mean-reversion.

## Concrete changes from the parent
1. **Replaced binary macro-regime trigger with a continuous tanh-based trend mapping.** — Binary triggers cause hard discontinuities in signal direction during volatile periods; tanh-mapping provides a smooth, bounded transition that preserves macro-sensitivity without introducing unnecessary rank volatility.
2. **Shortened the volatility dampener window and introduced a tactical VWAP-deviation reversal signal.** — Faster risk-dampening windows allow the factor to exit high-volatility regimes more quickly, while VWAP-deviation captures intraday price pressure and tactical mean-reversion, diversifying alpha beyond momentum.

