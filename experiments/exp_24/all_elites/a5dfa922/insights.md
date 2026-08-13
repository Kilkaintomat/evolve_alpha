# Factor `a5dfa922` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d305f07f`; explore=`e29e74cc`; inspirations=`ee1e5806`, `b965ddc5`

## Why this mutation
The current mechanism is penalized by high turnover and suboptimal return consistency. I introduced a dynamic volatility-adjusted VWAP-deviation signal to capture intraday execution friction and replaced the static binary regime filter with a smoother continuous macro-conditioning (RUONIA changes) to improve signal persistence and Martin ratio.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_design

## Concrete changes from the parent
1. **Replaced the binary regime mask with a continuously scaled multiplier based on RUONIA rate changes, providing a smoother transition during macro-regime shifts.** — Binary masks often cause discontinuities in signal values, leading to excessive turnover. Continuous scaling mitigates this and aligns the signal magnitude with the overall market risk environment.
2. **Integrated a VWAP-deviation signal normalized by Parkinson volatility, replacing the noisy Amihud/CS interaction.** — Intraday execution pressure (VWAP deviation) provides a more direct measure of institutional flow than simple liquidity spread proxies, and Parkinson normalization better captures idiosyncratic tail risk.
3. **Shortened the recursive smoothing windows from [504, 756] to [120, 252] while preserving a decay-weighted structure.** — The original excessively long windows induced too much lag, causing the factor to miss recent regime shifts and resulting in poor information decay horizons. These shorter windows balance stabilization with responsiveness.

