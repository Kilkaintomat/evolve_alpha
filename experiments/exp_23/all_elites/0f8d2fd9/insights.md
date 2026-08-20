# Factor `0f8d2fd9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`691f2b36`; explore=`db30e52a`; inspirations=`e1fdc0ed`, `06c098c4`

## Why this mutation
The existing strategy demonstrates strong performance but suffers from high churn and inconsistent regime adaptation. I introduce a Corwin-Schultz spread proxy to capture microstructure frictions and replace the static momentum window with a dynamic, turnover-optimized decay, balancing signal reactivity with structural persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy (high/low ratios over 2 days) to capture microstructure frictions.** — Replacing or complementing traditional Parkinson/turnover-based liquidity metrics with spread proxies captures informed trading patterns more directly, improving signal quality and robustness.
2. **Reduced decay lookback window for signal smoothing and introduced dynamic volatility normalization.** — Aggressive smoothing was causing high turnover and autocorrelation lags; reducing these windows improves reactivity, while terminal volatility normalization helps stabilize performance across regimes.

