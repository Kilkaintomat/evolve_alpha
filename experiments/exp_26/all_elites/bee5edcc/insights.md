# Factor `bee5edcc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a86bfb5`; explore=`0734c973`; inspirations=`62a1979f`, `2332149d`

## Why this mutation
I am introducing a liquidity-aware smoothing mechanism and macro-conditioning to address the high turnover and liquidity-related drawdown issues observed in parent programs. By replacing the static Parkinson dampener with a liquidity-sensitive decay factor and adding a USDRUB trend-gating mechanism, I aim to improve the Martin ratio and reduce style correlation while preserving the strong momentum-reversion signal interplay.

## Insights used
- turnover_optimization
- mechanism_expansion
- risk_management

## Concrete changes from the parent
1. **Introduced liquidity-sensitive smoothing for the signal components; specifically, replace the static DECAYLINEAR with a liquidity-modulated EMA window.** — This reduces sensitivity to intraday liquidity noise, lowering high turnover (183.3) and improving signal stability without sacrificing predictive power.
2. **Integrated an Amihud-inspired liquidity penalty using the ratio of absolute returns to dollar turnover, effectively gating signals in thin, high-volatility regimes.** — This directly targets the high maximum drawdown (0.4295) by preventing position building during periods of extreme liquidity exhaustion, improving the risk-adjusted return.
3. **Added a macro-conditioning gate based on the 60-day USDRUB trend to dampen signal exposure when currency-driven macro volatility is elevated.** — Macro-regime sensitivity is crucial for MOEX stability; this gate protects the strategy from regime-specific noise and improves the consistent capture of alpha.

