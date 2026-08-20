# Factor `93d5e5e1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c021bc42`; explore=`2ab1da82`; inspirations=`d6dca84c`, `653beeb9`

## Why this mutation
I am synthesizing the high-liquidity sensitivity of the price-volume discrepancy with the smoothing requirement identified in the lineage. By replacing the brittle vwap-close denominator and applying a decay-linear smoothing to the structural alpha, I am simultaneously reducing turnover and increasing signal persistence.

## Insights used
- The current factor suffers from high turnover (109.4) and low IC decay horizon (2.9 bars). Use a longer decay or more stable windowing to lower turnover and improve the turnover-penalized fitness.
- Introduce volatility-based normalization (e.g., divide by Parkinson range or ATR) to suppress the signal sensitivity to high-volatility regimes that currently drive the -3.497 martin_recency.
- Introduce a macro-conditioned tilt by multiplying the final factor by the trend of USDRUB over 20 days. This exploits the relationship between liquidity and local market FX context.

## Concrete changes from the parent
1. **Replaced the volatile vwap-close denominator with a relative liquidity-volume scaling factor and applied a 40-day DECAYLINEAR smoothing.** — The original denominator was prone to noise and extreme values; moving to a ratio-based scaling improves cross-sectional stability. Smoothing with a 40-day decay horizon directly addresses the high-turnover/low-decay-horizon problem noted in the lineage.
2. **Integrated a macro-conditioned tilt using the 20-day trend of USDRUB.** — This acts as a regime-aware modifier to the signal, allowing the model to tilt alpha based on the local currency context, which is a known structural driver in the MOEX environment.

