# Factor `539448df` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e44ff79b`; explore=`ed33b50a`; inspirations=`1b347e06`, `e2d4d08a`

## Why this mutation
I am combining the microstructure signal from the first parent with the liquidity-momentum interaction from the second. By integrating a beta-neutralization step and adjusting the smoothing windows, we address the harmful correlation to momentum and the high turnover issues identified in the metrics.

## Insights used
- [strategy_mutation][harmful][high]: Current signal (pressure * residual_ret) highly correlates with momentum (style_max_corr=0.921). Replace the residual_ret component with an Amihud-based or range-based liquidity proxy to decorrelate from momentum.
- [threshold_tuning][rigid][medium]: Signal turnover is 45.1, significantly exceeding the target ~10x. Increase DECAYLINEAR window from 20 to 60+ to force slower, more persistent rankings and reduce turnover costs.
- [strategy_mutation][harmful][high]: The indicator fails to capture residual return (ICIR -0.018). Introduce a beta-neutralization step by regressing the factor against mkt_ret to isolate stock-specific signals from market-beta noise.

## Concrete changes from the parent
1. **Integrated beta-neutralized liquidity volume and price-vwap pressure.** — By replacing simple returns with a combination of price/vwap pressure and a residualized liquidity proxy, we decouple from pure momentum styles and isolate idiosyncratic liquidity exhaustion signals.
2. **Increased signal persistence by extending smoothing windows.** — Expanding the DECAYLINEAR window to 65 bars forces long-term ranking stability, which directly targets the signal churn issue and improves the turnover-adjusted fitness.
3. **Added beta-neutralization for all signal components.** — Applying REGBETA to residualize against market returns ensures the final ranked signal captures stock-specific information, reducing market-beta correlated noise in the ranking.

