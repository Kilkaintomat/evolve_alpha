# Factor `5f90cbf9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef50d377`; explore=`5cd0358a`; inspirations=`fc1ad6c8`, `ccdaa1c7`

## Why this mutation
I integrated a beta-residual return component to isolate idiosyncratic alpha from market beta, and introduced a dynamic volatility-scaling mechanism for the mean-reversion signal to reduce noise in high-volatility regimes. These refinements address the signal noise and turnover issues identified in the program lineage while preserving the core microstructure-inefficiency discovery mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover is high (80.0) compared to the archive's efficient range (<10). Increase the EMA window or use DECAYLINEAR to lower churning and improve the turnover regularizer impact.
- [strategy_mutation][beneficial][high]: The factor relies on raw return deviations. Replace with beta-residual returns (ret - REGBETA(ret, mkt_ret, 252) * mkt_ret.shift(1)) to ensure the signal captures idiosyncratic alpha rather than market beta.
- [strategy_mutation][beneficial][medium]: Integrate a 'path quality' constraint using TS_STD or drawdown-based scaling on the final signals to penalize names with high idiosyncratic noise, improving the Martin ratio.

## Concrete changes from the parent
1. **Replaced raw return inputs with beta-residual returns (ret - REGBETA * mkt).** — Using beta-residual returns helps isolate name-specific alpha from market-driven beta, improving signal purity and alignment with the beta-neutral book performance.
2. **Implemented volatility-based signal scaling using TS_STD to penalize path noise.** — Scaling the final signal by inverse trailing volatility penalizes names with high idiosyncratic noise, which should improve the Martin ratio and risk-adjusted return consistency.
3. **Extended smoothing windows (EMA 25 -> 50) and replaced simple mean-reversion with a longer-dated decay pattern.** — Increasing smoothing windows lowers signal turnover and regularizer costs, directly addressing the lineage-noted high signal turnover (80.0).

