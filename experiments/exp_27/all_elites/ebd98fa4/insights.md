# Factor `ebd98fa4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41dca9fd`; explore=`bfab8f49`; inspirations=`aba60e09`, `5ee490db`

## Why this mutation
The current signal has excessive autocorrelation and relies on slow momentum, leading to stagnation. By introducing a microstructure-based component (Corwin-Schultz spread) to identify liquidity-driven reversals and increasing signal responsiveness via shorter adaptive EMA windows, we introduce independent alpha while maintaining robust turnover control.

## Insights used
- The current signal relies on price-volume correlation. Introduce microstructure-based metrics like the Corwin-Schultz spread (high/low price ratio) to capture liquidity-driven reversals instead of pure trend momentum.
- Current momentum uses a 120-day EMA basis. The high autocorrelation (0.999) confirms excessive smoothing, leading to stale signals. Reduce EMA windows to increase responsiveness and signal diversity.
- Add a macro-conditioning factor by multiplying the current signal by the sign of the 60-day TREND of USDRUB or Brent to capture regime-dependent performance flips.

## Concrete changes from the parent
1. **Integration of a Corwin-Schultz-inspired liquidity-reversal component by using the high/low range ratio.** — This adds a microstructure signal that reacts to liquidity shocks, diversifying beyond long-term momentum which suffers from excessive churn lag.
2. **Reduction of the EMA smoothing window from 120 to 60 bars.** — This increases signal responsiveness and reduces the stagnation observed in the high-autocorrelation parent, allowing the factor to adapt faster to regime changes.
3. **Added a regime-adaptive multiplier based on the 60-day trend of USDRUB.** — Conditioning the factor signal on macro trends helps filter out noise and captures performance flips related to currency risk premium.

