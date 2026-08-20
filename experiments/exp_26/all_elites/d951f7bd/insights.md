# Factor `d951f7bd` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`76236a91`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `6cd84bd7`

## Why this mutation
The prior parent exhibited excessive turnover and high correlation with style anchors, leading to poor risk-adjusted performance. This revision introduces a multi-factor combination of overnight-intraday decomposition and a more robust liquidity scaling mechanism to improve signal stability and reduce turnover costs.

## Insights used
- Factor turnover is too high (146.5). The 252-day EMA smoothing is insufficient at suppressing churn. Reduce sensitivity by using persistent rolling median estimators or longer-term trend decay.
- Incorporate overnight-intraday gap reversal as a separate mechanism. The current approach adds them linearly; split them to exploit the different information horizons of overnight gaps vs intraday trends.
- Amihud liquidity ranks are currently inverted. Use the inverse of turnover (1/turnover) directly to penalize name crowding, which improves the capture of small-cap idiosyncratic performance.

## Concrete changes from the parent
1. **Replaced the high-turnover linear combination with a split-horizon mechanism that separates overnight gaps from intraday momentum.** — Overnight and intraday returns carry distinct information; separating them allows for specific decay treatments, preventing the signal from becoming a noisy high-churn mishmash.
2. **Implemented an inverse-turnover liquidity weight instead of the Amihud rank.** — Using a direct inverse of turnover prevents signal saturation and better isolates names with higher idiosyncratic potential, reducing the crowding effect found in previous iterations.
3. **Introduced a 60-day rolling median EMA on the final signal to enforce low-churn regimes.** — By applying a robust median-based estimator before the final ranking, we filter out high-frequency noise and ensure the factor's turnover stays within acceptable bounds for the long-short book.

