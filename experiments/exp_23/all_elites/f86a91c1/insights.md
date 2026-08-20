# Factor `f86a91c1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`25e6b831`; explore=`ee618511`; inspirations=`64d429af`, `bb7e2cd9`

## Why this mutation
The factor's high turnover regularizer signals excessive sensitivity to noise. By introducing a smoother, decay-weighted liquidity adjustment and normalizing the microstructure divergence using a robust ZSCORE, we lower the signal churn while preserving the predictive power of idiosyncratic momentum and overnight gaps.

## Insights used
- The signal turnover (199.1) is high, significantly reducing fitness. Introduce decay or increase the window of the Amihud filter and momentum components to stabilize ranking and lower churn.
- The factor utilizes raw vwap_divergence. Replace with a rolling ZSCORE of (close/vwap - 1) to ensure cross-sectional consistency and remove potential scale bias from high-priced stocks.
- The vol_ts term denominator (sqrt(vol_long) * vol_ts) is overly aggressive, causing extreme factor values. Constrain with a winsorization or clipping mechanism to prevent noise-driven ranking flips.

## Concrete changes from the parent
1. **Implemented a ZSCORE-based cross-sectional normalization for microstructure components.** — Replacing raw ratio-based signals with cross-sectional ZSCOREs ensures consistent signal intensity across different price levels, preventing high-priced stocks from dominating the ranking.
2. **Increased decay windows on the liquidity filter and momentum components.** — Lengthening the decay windows stabilizes the signal over time, reducing the high turnover (199.1) observed in the parent and lowering the turnover regularizer penalty.
3. **Added clipping to volatility-normalized components.** — Clipping extreme factor values prevents noise-driven outliers in the volatility term structure from causing large, unnecessary ranking flips.

