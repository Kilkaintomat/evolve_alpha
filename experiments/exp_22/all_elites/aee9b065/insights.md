# Factor `aee9b065` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a7f8ebad`; explore=`a663b3c6`; inspirations=`a8dac2d4`, `8d805f9d`

## Why this mutation
I am combining the high-conviction microstructure components from the parent with a new lead-lag spillover effect to improve information capture. I also introduced a volatility-capped rank to modulate turnover and address the poor Martin recency observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][medium]: The trend_quality component uses a simple 20-day mean/std ratio. Replacing this with the Parkinson range volatility (high/low) may offer a more robust measure of path quality and microstructure efficiency.
- [mechanism_design][beneficial][high]: Add a cross-sectional lead-lag component using CORR(ret, mkt_ret.shift(1), 60) to capture spillover effects, as current residual-momentum approaches are saturated.
- [parameter_tuning][fragile][high]: Negative martin_recency (-2.666) indicates poor risk-adjusted returns in recent blocks. Constrain the signal using a volatility-capped rank to avoid entering names with explosive variance.

## Concrete changes from the parent
1. **Replaced simple trend-quality with Parkinson range-based path quality; specifically using a ratio of EMA(Parkinson) over long-term average.** — Parkinson volatility is more robust to intraday noise than simple standard deviations, leading to a more consistent path quality signal.
2. **Integrated a cross-sectional market-spillover component using rolling correlation between stock returns and lagged market returns.** — Capturing lead-lag relationships introduces a non-redundant signal mechanism that exploits market spillover effects beyond simple momentum.
3. **Added a volatility-capping mechanism for the final rank; specifically using a 60-day volatility filter to suppress explosive names.** — Suppressing names with idiosyncratic variance spikes protects the book from high-volatility regimes and improves Martin recency.

