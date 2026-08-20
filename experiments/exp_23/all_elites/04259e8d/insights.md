# Factor `04259e8d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1d3dfb05`; explore=`d0474f9f`; inspirations=`e76ae531`, `9c95a0e5`

## Why this mutation
Replaced the volatile and high-turnover directional count mechanism with a robust microstructure-based signal using abnormal volume and overnight gap recovery. By removing macro-conditioning and incorporating a residualization step, the signal is now structurally aligned with alpha-capture rather than directional market bias.

## Insights used
- The signal ignores the overnight gap. Adding a term based on (open - previous_close) would capture market microstructure anomalies separate from the current intraday-return based logic.
- The beta-neutral book underperforms significantly. Add a residualization step: subtract the market return beta (REGBETA) from the final signal before ranking to ensure purely alpha-driven performance.
- Explore an 'abnormal volume' mechanism (current volume vs 60-day average) to identify stocks with impending price action.

## Concrete changes from the parent
1. **Replaced directional up-down count with a multi-factor combination of overnight gap recovery and abnormal volume.** — Directional counts are prone to high turnover and noise; shifting to gap recovery captures intraday reversal patterns, while abnormal volume isolates high-conviction momentum, improving signal quality and reducing style correlation.
2. **Implemented explicit beta-residualization using REGBETA.** — Prior strategies suffered from market bias; residualizing the returns against IMOEX ensures the factor captures stock-specific idiosyncratic alpha, directly addressing the negative beta-neutral performance.
3. **Normalized final signal using a 5-day Parkinson range volatility proxy.** — Standard deviation is slow; using Parkinson range (High-Low) provides a faster, more robust estimate of intraday volatility, which helps dampen noise before signal export.

