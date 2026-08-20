# Factor `53a29a97` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17174cdf`; explore=`8b47d55f`; inspirations=`87ae893c`, `a0ac818c`

## Why this mutation
Used Parent 2 as a baseline to address high turnover and poor Martin recency evidenced in the lineage. Introduced a macro-conditional trigger based on USDRUB trends and transitioned to milder log-based volatility dampening to improve regime robustness.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced the aggressive linear inverse volatility scaling (1/x) with a logarithmic dampener log(1 + vol_term_struct).** — The linear inverse scaling was too sensitive to short-term spikes in Parkinson volatility, causing excessive ranking noise; the logarithmic dampener provides a smoother, more stable regime-scaling factor.
2. **Integrated a macro-conditional gate using a 60-bar USDRUB trend to modulate signal intensity.** — The poor Martin recency suggested high regime dependency; multiplying the alpha by the sign of the USDRUB 60-bar trend forces the model to adapt to broader macro-liquidity regimes.
3. **Increased EMA windows for gap and trend components from 5/40 to 20/60.** — High signal turnover (103.5) and low autocorrelation (0.844) indicated excessive reactivity; longer windows improve persistence and reduce churn-induced turnover costs.

