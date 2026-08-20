# Factor `b965ddc5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`fbf06af4`; inspirations=`58311449`, `54a33da6`

## Why this mutation
The current factor suffers from high turnover and poor risk-adjusted returns (martin_recency, MDD). I am introducing a volatility-scaled momentum core paired with a liquidity-adjusted volume component to improve signal stability and reduce drawdown, leveraging the insights from prior lineage regarding turnover reduction and volatility gating.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.
- Complement this by adding a multiplicative term: the correlation between price and volume (using helper.CORR) over a 20-day window.

## Concrete changes from the parent
1. **Implemented volatility-aware momentum scaling.** — Dividing the alpha signal by the trailing 20-day return standard deviation stabilizes the ranking against spikes in volatility, which helps improve Martin ratio and drawdown management.
2. **Incorporated price-volume correlation component.** — Adding a CORR(ret, volume, 20) term adds a structural price-volume interplay component, diversifying the momentum signal and improving the information content.
3. **Increased signal smoothing window.** — Expanding the smoothing window reduces high-frequency noise and lowers signal turnover, which directly reduces the turnover regularizer penalty and improves net performance.

