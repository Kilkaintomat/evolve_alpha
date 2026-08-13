# Factor `7f3a48da` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d5fe04cf`; explore=`ad78ddf9`; inspirations=`d0a9e8fa`, `1fc5b2c9`

## Why this mutation
The current signal suffers from high turnover and regime-inconsistent mean reversion. I am replacing the volatile short-term exhaustion component with a path-quality metric (volatility-adjusted trend strength) and introducing a macro-regime filter to suppress trading during high-noise periods, targeting both stability and better alignment with residual returns.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Replaced short-term exhaustion with a volatility-adjusted trend strength metric; specifically used TS_STD(ret) / TS_MEAN(ret) to capture trend quality.** — High-frequency exhaustion signals are noisy and expensive to trade. A path-quality metric identifies persistent trends, which are more likely to survive transaction costs and align with the residual return.
2. **Introduced a macro-regime suppression filter using USDRUB volatility; suppressed trading when FX volatility exceeds its long-term average.** — Market-wide liquidity shocks often cause spurious signals in individual stocks. Suppressing trading during macro stress helps reduce turnover and avoids entering positions in high-noise regimes.
3. **Increased signal smoothing from DECAYLINEAR(20) to EMA(span=60).** — Aggressive smoothing forces the model to prioritize longer-term structural alpha over ephemeral microstructure noise, which is necessary to reduce gross turnover from 76.7 toward the 10x target.

