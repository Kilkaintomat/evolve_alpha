# Factor `0add1636` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0820604b`; explore=`d6cf3de8`; inspirations=`1bcb8367`, `fac46289`

## Why this mutation
The mutation addresses high turnover by replacing the reactive 3-day EMA with a 20-day decay-based smoothing and introduces a Corwin-Schultz spread estimator to replace the noisy turnover-weighted range proxy. By diversifying the signal with price-imbalance metrics and stabilizing the regime gate, we expect to improve Martin recency and reduce signal churn.

## Insights used
- Signal turnover (56.2) is significantly higher than the 10x target, causing a 0.141 penalty. The EMA(10) smoothing is insufficient given the noisy component combination.
- Introduce a 'volume-weighted price pressure' indicator (VWAP - Close) to exploit intraday microstructure inefficiencies that differ from the current overnight/intraday gap decomposition.
- Use a Corwin-Schultz spread estimator derived from high/low prices to better capture actual microstructure frictions.

## Concrete changes from the parent
1. **Replaced short-term EMA smoothing with a longer-window decay-based smoother; specifically changed from EMA(10) to DECAYLINEAR(..., 20).** — High turnover and excessive sensitivity to noise are major drivers of the penalty; longer smoothing windows stabilize the rank-based signal and reduce churn, improving fitness stability.
2. **Integrated an intraday price-VWAP imbalance indicator; calculated as (Close/VWAP - 1) weighted by relative volume.** — This exploits microstructure inefficiencies that are orthogonal to momentum, helping to diversify the mechanism and reduce reliance on overcrowded style factors.
3. **Implemented Corwin-Schultz spread estimation using log-high/low ratios; specifically replaced raw range proxies with a rolling 20-day EMA of log(High/Low).** — This provides a more robust estimate of microstructure friction than simple range-turnover interactions, allowing for a cleaner penalty term in the raw signal.

