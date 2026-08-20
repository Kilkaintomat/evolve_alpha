# Factor `4019e82f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eab36a15`; explore=`7a162769`; inspirations=`3ac57855`, `16974c35`

## Why this mutation
This mutation introduces a cross-sectional lead-lag mechanism to lower style correlation and reduce reliance on slow residual momentum clones. It also implements a more responsive, volatility-adjusted gap alpha to improve signal specificity while maintaining the turnover gains achieved by previous smoothing refinements.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (0.853) is high, indicating the combined signal is a momentum clone. Replace the standard momentum component with a cross-sectional lead-lag feature to lower style correlation.
- [strategy_mutation][beneficial][high]: Introduce an intraday momentum signal (price slope from 10:00 to 16:00) to decouple from the 60-day residual momentum and lower the style_max_corr.
- [strategy_mutation][fragile][medium]: The Amihud gate uses a sigmoid intensity of 5.0, which may be too restrictive. Tuning this intensity parameter could improve coverage and capture more alpha in varied liquidity regimes.

## Concrete changes from the parent
1. **Added a cross-sectional lead-lag component using REGBETA of residual returns against lagged market returns to capture delayed info diffusion.** — Standard momentum signals are prone to crowding; lead-lag captures short-term microstructure inefficiencies that are less correlated with slow-moving price trends.
2. **Implemented an intraday slope indicator (close/open) to augment residual momentum.** — Decoupling intra-day behavior from the 60-day residual trend provides a faster-acting alpha component, reducing style overlap with classic momentum.
3. **Softened the Amihud liquidity gate intensity from 5.0 to 3.0.** — Lowering the intensity allows for broader universe coverage, ensuring that liquid stocks are not excessively penalized during modest market volatility.

