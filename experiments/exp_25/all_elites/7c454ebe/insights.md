# Factor `7c454ebe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a570f2c`; explore=`15b7dd49`; inspirations=`014ce496`, `e126fdcd`

## Why this mutation
I am injecting a volatility-regime term and a short-term microstructure component (intraday price range) to break the high autocorrelation (0.945) and reduce turnover, while leveraging Amihud-based liquidity risk as established by its proven fitness. By dynamically scaling the mean-reversion signal with current volatility, the factor will better adapt its confidence in regimes of high vs. low noise.

## Insights used
- High factor_autocorr_raw (0.945) suggests a very slow signal. Introduce faster components or volatility-based scaling to increase turnover efficiency and reduce the current 56.3 annual turnover.
- Factor relies on long-term price mean-reversion. Add an intraday component, such as gap-close or open-to-close returns, to exploit overnight microstructure effects distinct from daily bar momentum.
- Price deviation window (20) is static. Utilize dynamic, regime-dependent windows (e.g., based on volatility regimes or macroeconomic context) to improve signal's adaptability across different market phases.

## Concrete changes from the parent
1. **Integrated intraday price range (high - low) as a volatility-regime proxy to weight the mean-reversion component.** — Adding intraday volatility components allows the factor to dynamically dampen momentum signals when market noise is high, which improves robustness across different regimes.
2. **Implemented a dual-component signal combining 60-day mean-reversion with a shorter 10-day overnight gap return.** — Combining a longer horizon for trend identification with a short-horizon gap capture diversifies the alpha source, reducing reliance on slow-moving signals and decreasing autocorrelation.

